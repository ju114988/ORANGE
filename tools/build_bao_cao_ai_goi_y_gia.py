import ast
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

sys.path.insert(0, str(Path(__file__).parent))
from build_bao_cao_orange import (  # noqa: E402
    add_body,
    add_bullets,
    add_callout,
    add_code_block,
    add_heading,
    add_numbered,
    add_run,
    add_table,
    clear_para,
    setup_styles,
)


ROOT = Path(r"D:\ORANGE")
OUT_PATH = ROOT / "BAO_CAO_AI_GOI_Y_GIA_THUE_ORANGE.docx"
SEED_PATH = ROOT / "rental_ai_backend" / "database" / "seed.mysql.sql"

FEATURE_NAMES = [
    "bias",
    "area_m2",
    "floor_number",
    "max_occupants",
    "market_hanoi_central",
    "market_hanoi_suburban",
    "market_hcm_central",
    "market_hcm_outer",
    "furniture_full",
    "furniture_premium",
    "has_air_conditioner",
    "has_balcony",
    "has_water_heater",
    "amenity_count",
]


def parse_training_samples():
    text = SEED_PATH.read_text(encoding="utf-8")
    start = text.index("INSERT INTO ai_price_training_samples")
    values_start = text.index("VALUES", start) + len("VALUES")
    values_end = text.index(";", values_start)
    values_block = text[values_start:values_end]
    rows = []
    for match in re.finditer(r"\(([^()]*)\)", values_block, re.S):
        row_text = match.group(1)
        row_text = re.sub(r"\bTRUE\b", "True", row_text)
        row_text = re.sub(r"\bFALSE\b", "False", row_text)
        item = ast.literal_eval("(" + row_text + ")")
        rows.append(
            {
                "sample_code": item[0],
                "area_m2": float(item[1]),
                "floor_number": int(item[2]),
                "max_occupants": int(item[3]),
                "market_area": item[4],
                "furniture_level": item[5],
                "has_air_conditioner": bool(item[6]),
                "has_balcony": bool(item[7]),
                "has_water_heater": bool(item[8]),
                "amenity_count": int(item[9]),
                "observed_price": float(item[10]),
                "source": item[11],
            }
        )
    return rows


def sample_to_feature_vector(sample):
    market_area = sample.get("market_area", "hanoi_student")
    furniture_level = sample.get("furniture_level", "basic")
    return [
        1.0,
        float(sample.get("area_m2", 0)),
        float(sample.get("floor_number", 1)),
        float(sample.get("max_occupants", 1)),
        1.0 if market_area == "hanoi_central" else 0.0,
        1.0 if market_area == "hanoi_suburban" else 0.0,
        1.0 if market_area == "hcm_central" else 0.0,
        1.0 if market_area == "hcm_outer" else 0.0,
        1.0 if furniture_level == "full" else 0.0,
        1.0 if furniture_level == "premium" else 0.0,
        1.0 if sample.get("has_air_conditioner") else 0.0,
        1.0 if sample.get("has_balcony") else 0.0,
        1.0 if sample.get("has_water_heater") else 0.0,
        float(sample.get("amenity_count", 0)),
    ]


def feature_stats(vectors):
    means = [0.0] * len(FEATURE_NAMES)
    scales = [1.0] * len(FEATURE_NAMES)
    for column in range(1, len(FEATURE_NAMES)):
        means[column] = sum(vector[column] for vector in vectors) / len(vectors)
        variance = sum((vector[column] - means[column]) ** 2 for vector in vectors) / len(vectors)
        scales[column] = math.sqrt(variance) or 1.0
    return means, scales


def standardize(vector, means, scales):
    return [1.0 if index == 0 else (value - means[index]) / scales[index] for index, value in enumerate(vector)]


def solve_linear_system(matrix, vector):
    size = len(vector)
    augmented = [row[:] + [vector[index]] for index, row in enumerate(matrix)]
    for pivot_index in range(size):
        max_row = pivot_index
        for row in range(pivot_index + 1, size):
            if abs(augmented[row][pivot_index]) > abs(augmented[max_row][pivot_index]):
                max_row = row
        augmented[pivot_index], augmented[max_row] = augmented[max_row], augmented[pivot_index]
        pivot = augmented[pivot_index][pivot_index] or 1e-12
        for column in range(pivot_index, size + 1):
            augmented[pivot_index][column] /= pivot
        for row in range(size):
            if row == pivot_index:
                continue
            factor = augmented[row][pivot_index]
            for column in range(pivot_index, size + 1):
                augmented[row][column] -= factor * augmented[pivot_index][column]
    return [row[size] for row in augmented]


def train_ridge(samples, lambda_value=0.35):
    raw_vectors = [sample_to_feature_vector(sample) for sample in samples]
    targets = [sample["observed_price"] for sample in samples]
    means, scales = feature_stats(raw_vectors)
    vectors = [standardize(vector, means, scales) for vector in raw_vectors]
    size = len(FEATURE_NAMES)
    xtx = [[0.0] * size for _ in range(size)]
    xty = [0.0] * size
    for row_index, vector in enumerate(vectors):
        for i in range(size):
            xty[i] += vector[i] * targets[row_index]
            for j in range(size):
                xtx[i][j] += vector[i] * vector[j]
    for i in range(1, size):
        xtx[i][i] += lambda_value
    weights = solve_linear_system(xtx, xty)
    predictions = [sum(value * weights[index] for index, value in enumerate(vector)) for vector in vectors]
    errors = [prediction - targets[index] for index, prediction in enumerate(predictions)]
    mae = sum(abs(error) for error in errors) / len(errors)
    rmse = math.sqrt(sum(error**2 for error in errors) / len(errors))
    target_mean = sum(targets) / len(targets)
    ss_res = sum(error**2 for error in errors)
    ss_tot = sum((target - target_mean) ** 2 for target in targets) or 1
    r2 = 1 - ss_res / ss_tot
    return {
        "weights": weights,
        "means": means,
        "scales": scales,
        "mae": mae,
        "rmse": rmse,
        "r2": r2,
        "training_rows": len(samples),
    }


def format_money(value):
    return f"{int(round(value)):,}".replace(",", ".") + "đ"


def round_money(value):
    return round(float(value) / 10000) * 10000


def predict(trained, input_sample):
    raw = sample_to_feature_vector(input_sample)
    vector = standardize(raw, trained["means"], trained["scales"])
    value = sum(item * trained["weights"][index] for index, item in enumerate(vector))
    suggested = max(1000000, round_money(value))
    spread = max(150000, round_money(trained["rmse"] or 180000))
    confidence = max(60, min(94, round(72 + trained["r2"] * 18 - (trained["rmse"] / suggested) * 100)))
    return {
        "suggested": suggested,
        "low": max(0, suggested - spread),
        "high": suggested + spread,
        "confidence": confidence,
    }


def add_title(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run("BÁO CÁO MODULE AI GỢI Ý GIÁ THUÊ")
    run.bold = True
    run.font.size = Pt(18)
    run.font.color.rgb = RGBColor.from_string("1F4D78")

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.paragraph_format.space_after = Pt(16)
    add_run(sub, "Dự án ORANGE - Hệ thống quản lý phòng trọ tích hợp AI", italic=True, color="4B5563")

    meta = doc.add_table(rows=4, cols=2)
    meta.style = "Table Grid"
    rows = [
        ("Tên module", "AI gợi ý giá thuê phòng trọ"),
        ("Hệ thống", "ORANGE"),
        ("Công nghệ chính", "JavaScript frontend, Node.js HTTP API, MySQL, mô hình Ridge Linear Regression"),
        ("Ngày lập báo cáo", date.today().strftime("%d/%m/%Y")),
    ]
    for index, row in enumerate(rows):
        meta.rows[index].cells[0].text = row[0]
        meta.rows[index].cells[1].text = row[1]
    doc.add_paragraph()


def add_market_distribution_table(doc, samples):
    labels = {
        "hanoi_student": "Hà Nội - khu sinh viên",
        "hanoi_central": "Hà Nội - trung tâm",
        "hanoi_suburban": "Hà Nội - ngoại thành",
        "hcm_central": "TP.HCM - trung tâm",
        "hcm_outer": "TP.HCM - ngoại vi",
    }
    market_counter = Counter(sample["market_area"] for sample in samples)
    rows = []
    for code, count in sorted(market_counter.items()):
        prices = [sample["observed_price"] for sample in samples if sample["market_area"] == code]
        rows.append([labels.get(code, code), count, format_money(min(prices)), format_money(max(prices))])
    add_table(
        doc,
        ["Khu vực", "Số mẫu", "Giá thấp nhất", "Giá cao nhất"],
        rows,
        [6.0, 2.5, 3.8, 3.9],
        "Bảng 1. Phân bố dữ liệu huấn luyện theo khu vực thị trường",
    )


def build():
    samples = parse_training_samples()
    trained = train_ridge(samples)
    prices = [sample["observed_price"] for sample in samples]
    areas = [sample["area_m2"] for sample in samples]
    example = predict(
        trained,
        {
            "area_m2": 22,
            "floor_number": 2,
            "max_occupants": 2,
            "market_area": "hanoi_student",
            "furniture_level": "full",
            "has_air_conditioner": True,
            "has_balcony": False,
            "has_water_heater": True,
            "amenity_count": 4,
        },
    )

    doc = Document()
    setup_styles(doc)
    section = doc.sections[0]
    section.header.paragraphs[0].text = "ORANGE - Báo cáo module AI gợi ý giá thuê"
    section.footer.paragraphs[0].text = "Tài liệu phục vụ đồ án quản lý phòng trọ tích hợp AI"

    add_title(doc)

    add_heading(doc, "1. Mục tiêu của module", 1)
    add_body(
        doc,
        "Module AI gợi ý giá thuê được xây dựng nhằm hỗ trợ chủ trọ và nhân viên quản lý xác định mức giá thuê hợp lý khi tạo mới phòng, điều chỉnh giá phòng hoặc đánh giá lại mặt bằng giá. Thay vì nhập giá hoàn toàn thủ công, người dùng cung cấp các thông tin mô tả phòng, hệ thống phân tích dữ liệu huấn luyện và trả về giá đề xuất kèm khoảng giá, độ tin cậy và các yếu tố ảnh hưởng.",
    )
    add_bullets(
        doc,
        [
            "Giảm phụ thuộc vào cảm tính khi định giá phòng trọ.",
            "Tận dụng dữ liệu lịch sử hợp đồng, dữ liệu demo và nguồn tham khảo thị trường.",
            "Giải thích được lý do đề xuất giá qua danh sách yếu tố ảnh hưởng.",
            "Tích hợp trực tiếp vào giao diện quản lý phòng và module gợi ý giá thuê.",
        ],
    )

    add_heading(doc, "2. Bài toán nghiệp vụ", 1)
    add_body(
        doc,
        "Trong quản lý phòng trọ, giá thuê chịu ảnh hưởng bởi nhiều yếu tố như diện tích, vị trí, số người tối đa, tầng, mức nội thất và tiện nghi. Nếu định giá quá cao, phòng dễ bị trống lâu; nếu định giá quá thấp, chủ trọ mất doanh thu. Vì vậy, hệ thống cần một mô-đun hỗ trợ ra quyết định, đưa ra mức giá tham khảo dựa trên dữ liệu thay vì chỉ dựa vào kinh nghiệm.",
    )
    add_callout(
        doc,
        "Đầu ra chính",
        "Giá đề xuất, khoảng giá thấp - cao, độ tin cậy, nguồn dự đoán và các yếu tố làm tăng hoặc giảm giá.",
    )

    add_heading(doc, "3. Dữ liệu đầu vào", 1)
    add_body(
        doc,
        "Dữ liệu huấn luyện được lưu trong bảng ai_price_training_samples của MySQL. Tập dữ liệu hiện có 80 mẫu, bao gồm dữ liệu nội bộ từ phòng/hợp đồng demo và dữ liệu tham khảo thủ công từ các listing công khai trên web. Khoảng diện tích trong tập mẫu từ "
        + f"{int(min(areas))}m2 đến {int(max(areas))}m2, giá quan sát từ {format_money(min(prices))} đến {format_money(max(prices))}.",
    )
    add_table(
        doc,
        ["Trường dữ liệu", "Ý nghĩa", "Cách sử dụng trong AI"],
        [
            ["area_m2", "Diện tích phòng", "Đặc trưng số, tác động trực tiếp đến giá"],
            ["floor_number", "Tầng phòng", "Đặc trưng số, phản ánh mức thuận tiện"],
            ["max_occupants", "Số người tối đa", "Đặc trưng số, liên quan nhu cầu sử dụng"],
            ["market_area", "Khu vực thị trường", "Mã hóa one-hot theo từng vùng"],
            ["furniture_level", "Mức nội thất", "Mã hóa thành cơ bản, đầy đủ, cao cấp"],
            ["has_air_conditioner", "Có điều hòa", "Đặc trưng nhị phân 0/1"],
            ["has_balcony", "Có ban công", "Đặc trưng nhị phân 0/1"],
            ["has_water_heater", "Có nóng lạnh", "Đặc trưng nhị phân 0/1"],
            ["amenity_count", "Số lượng tiện nghi", "Đặc trưng số tổng hợp"],
            ["observed_price", "Giá thuê thực tế/tham khảo", "Nhãn mục tiêu để huấn luyện"],
        ],
        [4.0, 5.6, 6.6],
        "Bảng 2. Các trường dữ liệu phục vụ huấn luyện AI",
    )
    add_market_distribution_table(doc, samples)

    add_heading(doc, "4. Nguồn dữ liệu huấn luyện", 1)
    add_body(
        doc,
        "Tập dữ liệu được chia thành hai nhóm. Nhóm thứ nhất là dữ liệu nội bộ của hệ thống, bao gồm giá phòng demo, hợp đồng mẫu và các mức giá được dùng trong quy trình lập hóa đơn. Nhóm thứ hai là dữ liệu tham khảo thị trường, được quy đổi thủ công từ các trang đăng tin phòng trọ công khai như Dân Trí, Phongtro.vn, StudentJob, Phongtro123, Nhà Tốt, BDS123 và một số nguồn tham khảo khác.",
    )
    add_bullets(
        doc,
        [
            "Không thực hiện scrape hàng loạt; dữ liệu web chỉ dùng để làm giàu tập mẫu demo.",
            "Mỗi mẫu được chuẩn hóa về cùng cấu trúc: diện tích, khu vực, mức nội thất, tiện nghi và giá quan sát.",
            "Khi triển khai thật cần ưu tiên dữ liệu nội bộ đã xác minh: lịch sử hợp đồng, thời gian phòng trống, tỷ lệ chốt thuê và phản hồi người thuê.",
        ],
    )

    add_heading(doc, "5. Thiết kế đặc trưng", 1)
    add_body(
        doc,
        "Mã nguồn định nghĩa 14 đặc trưng đầu vào trong biến aiFeatureNames. Đặc trưng bias được dùng làm hệ số chặn của mô hình. Các trường dạng phân loại như khu vực và mức nội thất được chuyển thành các cột nhị phân để mô hình tuyến tính có thể học mức chênh lệch giá giữa từng nhóm.",
    )
    add_table(
        doc,
        ["Nhóm đặc trưng", "Các biến", "Giải thích"],
        [
            ["Quy mô phòng", "area_m2, max_occupants", "Phòng rộng hơn hoặc cho nhiều người ở hơn thường có giá cao hơn."],
            ["Vị trí", "market_hanoi_central, market_hanoi_suburban, market_hcm_central, market_hcm_outer", "Mỗi khu vực có mặt bằng giá khác nhau; khu sinh viên Hà Nội là nhóm nền."],
            ["Nội thất", "furniture_full, furniture_premium", "Phòng đầy đủ hoặc cao cấp được cộng thêm giá trị so với mức cơ bản."],
            ["Tiện nghi", "has_air_conditioner, has_balcony, has_water_heater, amenity_count", "Phản ánh điều hòa, ban công, nóng lạnh và số tiện nghi tổng hợp."],
            ["Tầng phòng", "floor_number", "Phòng ở tầng cao có thể bị giảm sức hấp dẫn nếu không có thang máy."],
        ],
        [3.4, 6.3, 6.5],
        "Bảng 3. Nhóm đặc trưng đầu vào của mô hình",
    )

    add_heading(doc, "6. Thuật toán sử dụng", 1)
    add_body(
        doc,
        "Dự án sử dụng mô hình Ridge Linear Regression. Đây là hồi quy tuyến tính có thêm hệ số phạt L2 nhằm giảm hiện tượng hệ số quá lớn khi dữ liệu huấn luyện chưa nhiều. Thuật toán phù hợp với đồ án vì dễ triển khai bằng JavaScript thuần, huấn luyện nhanh, có thể lưu hệ số vào MySQL và giải thích được mức đóng góp của từng yếu tố.",
    )
    add_code_block(
        doc,
        "Mục tiêu tối ưu:\n"
        "minimize ||Xw - y||^2 + lambda * ||w||^2\n\n"
        "Trong đó:\n"
        "- X: ma trận đặc trưng đã chuẩn hóa\n"
        "- y: giá thuê quan sát\n"
        "- w: vector trọng số cần học\n"
        "- lambda = 0.35 trong mã nguồn hiện tại",
    )
    add_numbered(
        doc,
        [
            "Đọc toàn bộ mẫu huấn luyện từ bảng ai_price_training_samples.",
            "Chuyển từng mẫu thành vector đặc trưng theo danh sách aiFeatureNames.",
            "Tính trung bình và độ lệch chuẩn từng đặc trưng để chuẩn hóa dữ liệu.",
            "Tính ma trận XTX và vector XTy, cộng lambda vào đường chéo để tạo Ridge penalty.",
            "Giải hệ tuyến tính bằng phương pháp khử Gauss để tìm vector trọng số.",
            "Tính MAE, RMSE và R2 để đánh giá chất lượng mô hình.",
            "Lưu model mới vào bảng ai_price_models và tắt các model cũ.",
        ],
    )

    add_heading(doc, "7. Quy trình dự đoán giá", 1)
    add_body(
        doc,
        "Khi người dùng nhập thông tin phòng trên giao diện, frontend gửi dữ liệu đến API POST /api/price-suggestions. Backend lấy model đang hoạt động trong MySQL, chuẩn hóa dữ liệu đầu vào theo thống kê đã lưu, nhân với vector trọng số để tính giá dự đoán, sau đó làm tròn theo bội số 10.000đ.",
    )
    add_table(
        doc,
        ["Bước", "Xử lý", "Kết quả"],
        [
            ["1", "Nhận diện tích, tầng, số người, khu vực, nội thất, tiện nghi", "Payload đầu vào từ form gợi ý giá"],
            ["2", "Chuyển dữ liệu thành vector 14 đặc trưng", "Vector số cho mô hình"],
            ["3", "Chuẩn hóa bằng feature_means_json và feature_scales_json", "Vector cùng thang đo với dữ liệu huấn luyện"],
            ["4", "Tính tích vô hướng vector * weights_json", "Giá dự đoán thô"],
            ["5", "Làm tròn giá, tạo khoảng thấp - cao theo RMSE", "Giá đề xuất và khoảng giá"],
            ["6", "Tính độ tin cậy dựa trên R2 và tỷ lệ sai số", "Phần trăm tin cậy hiển thị trên giao diện"],
            ["7", "Lưu lịch sử vào price_suggestions và price_suggestion_factors", "Có dữ liệu phục vụ kiểm tra và báo cáo sau này"],
        ],
        [1.4, 8.0, 6.8],
        "Bảng 4. Luồng dự đoán giá thuê",
    )

    add_heading(doc, "8. Thiết kế cơ sở dữ liệu", 1)
    add_table(
        doc,
        ["Bảng", "Vai trò", "Các trường chính"],
        [
            ["ai_price_training_samples", "Lưu dữ liệu huấn luyện", "sample_code, area_m2, market_area, furniture_level, observed_price, source"],
            ["ai_price_models", "Lưu model đã huấn luyện", "model_code, algorithm, weights_json, feature_means_json, feature_scales_json, mae, rmse, r2, is_active"],
            ["price_suggestions", "Lưu mỗi lần hệ thống gợi ý giá", "suggestion_code, area_m2, suggested_price, low_price, high_price, confidence_percent"],
            ["price_suggestion_factors", "Lưu yếu tố giải thích", "suggestion_id, factor_name, factor_value"],
        ],
        [4.4, 4.8, 7.0],
        "Bảng 5. Các bảng MySQL liên quan đến AI",
    )

    add_heading(doc, "9. API tích hợp", 1)
    add_table(
        doc,
        ["API", "Phương thức", "Chức năng", "Kết quả trả về"],
        [
            ["/api/price-suggestions", "POST", "Nhận thông tin phòng và dự đoán giá", "suggestedPrice, low, high, confidence, factors, model"],
            ["/api/ai/price-model", "GET", "Kiểm tra trạng thái model AI", "trained, trainingSamples, model"],
            ["/api/ai/price-model/train", "POST", "Huấn luyện lại model từ dữ liệu MySQL", "model_code, algorithm, trainingRows, mae, rmse, r2"],
        ],
        [4.8, 2.4, 5.1, 3.9],
        "Bảng 6. Các API chính của module AI",
    )

    add_heading(doc, "10. Giao diện sử dụng", 1)
    add_body(
        doc,
        "Trên frontend, module Gợi ý giá thuê gồm form nhập diện tích, tầng, số người tối đa, khu vực thị trường, mức nội thất và các tiện nghi. Người dùng bấm Tính giá đề xuất để nhận kết quả. Giao diện hiển thị giá đề xuất, khoảng giá, độ tin cậy, nguồn dự đoán và danh sách yếu tố ảnh hưởng. Ngoài ra, màn hình có nút Huấn luyện AI để cập nhật model và một chatbot đơn giản để giải thích nhanh lý do gợi ý giá.",
    )
    add_bullets(
        doc,
        [
            "Nếu backend/API sẵn sàng, frontend dùng kết quả từ model đã huấn luyện.",
            "Nếu API lỗi, frontend có công thức dự phòng để demo không bị gián đoạn.",
            "Quyền truy cập module được điều khiển bằng quyền pricing:approve trong phần cài đặt hệ thống.",
        ],
    )

    add_heading(doc, "11. Kết quả thử nghiệm", 1)
    add_table(
        doc,
        ["Chỉ số", "Giá trị", "Ý nghĩa"],
        [
            ["Số mẫu huấn luyện", trained["training_rows"], "Tổng số mẫu trong seed.mysql.sql"],
            ["MAE", format_money(trained["mae"]), "Sai số tuyệt đối trung bình"],
            ["RMSE", format_money(trained["rmse"]), "Sai số bình phương trung bình, dùng để tạo khoảng giá"],
            ["R2", f"{trained['r2']:.4f}", "Mức giải thích biến thiên giá thuê của mô hình"],
            ["Giá ví dụ", format_money(example["suggested"]), "Phòng 22m2, tầng 2, 2 người, khu sinh viên Hà Nội, nội thất đầy đủ"],
            ["Khoảng giá ví dụ", f"{format_money(example['low'])} - {format_money(example['high'])}", "Khoảng tham khảo dựa trên RMSE"],
            ["Độ tin cậy ví dụ", f"{example['confidence']}%", "Tính từ R2 và tỷ lệ sai số so với giá đề xuất"],
        ],
        [4.0, 4.4, 7.8],
        "Bảng 7. Chỉ số thử nghiệm của mô hình trên tập dữ liệu hiện tại",
    )
    add_body(
        doc,
        "Các chỉ số trên được tính lại trực tiếp từ tập seed hiện có bằng cùng logic với mã nguồn backend. Do tập dữ liệu còn nhỏ và phần lớn phục vụ demo, kết quả chỉ nên xem là mức tham khảo kỹ thuật, chưa phải mô hình định giá thương mại hoàn chỉnh.",
    )

    add_heading(doc, "12. Cơ chế giải thích kết quả", 1)
    add_body(
        doc,
        "Sau khi dự đoán, backend tính mức đóng góp của từng nhóm đặc trưng bằng cách nhân giá trị đặc trưng đã chuẩn hóa với trọng số tương ứng. Các đóng góp được gom thành các nhóm dễ hiểu: diện tích, khu vực, tầng phòng, số người tối đa, nội thất và tiện nghi. Cách làm này giúp người dùng biết giá tăng hoặc giảm do yếu tố nào, thay vì chỉ nhận một con số cuối cùng.",
    )
    add_table(
        doc,
        ["Yếu tố hiển thị", "Nguồn tính", "Ý nghĩa với người dùng"],
        [
            ["Diện tích", "area_m2", "Phòng rộng hơn thường được đề xuất giá cao hơn."],
            ["Khu vực", "Các biến market_*", "So sánh mặt bằng giá giữa khu sinh viên, trung tâm, ngoại thành và ngoại vi."],
            ["Tầng phòng", "floor_number", "Phản ánh mức thuận tiện khi di chuyển."],
            ["Số người tối đa", "max_occupants", "Phòng ở được nhiều người có khả năng chịu giá cao hơn."],
            ["Nội thất", "furniture_full, furniture_premium", "Nội thất đầy đủ/cao cấp làm tăng giá trị phòng."],
            ["Tiện nghi", "Điều hòa, ban công, nóng lạnh, amenity_count", "Tổng hợp các tiện nghi có trong phòng."],
        ],
        [3.7, 4.7, 7.8],
        "Bảng 8. Cách giải thích kết quả AI trên giao diện",
    )

    add_heading(doc, "13. Kiểm thử module", 1)
    add_table(
        doc,
        ["Mã kiểm thử", "Tình huống", "Kết quả mong đợi"],
        [
            ["AI-01", "Bấm Huấn luyện AI khi có đủ dữ liệu", "Model mới được tạo, model cũ chuyển is_active = false"],
            ["AI-02", "Nhập phòng 22m2, đầy đủ nội thất, có điều hòa/nóng lạnh", "Trả giá đề xuất, khoảng giá và độ tin cậy"],
            ["AI-03", "Backend chưa có model active", "Hệ thống tự thử huấn luyện; nếu thất bại dùng công thức fallback"],
            ["AI-04", "Dữ liệu huấn luyện dưới 8 mẫu", "API báo lỗi cần thêm dữ liệu huấn luyện"],
            ["AI-05", "Tài khoản không có quyền pricing:approve", "Module Gợi ý giá thuê bị ẩn khỏi thanh chức năng"],
            ["AI-06", "Hỏi chatbot 'vì sao giá này'", "Chatbot giải thích dựa trên diện tích, tiện nghi và khu vực"],
        ],
        [2.0, 6.3, 7.9],
        "Bảng 9. Các ca kiểm thử chính",
    )

    add_heading(doc, "14. Đánh giá ưu điểm và hạn chế", 1)
    add_table(
        doc,
        ["Nội dung", "Ưu điểm", "Hạn chế hiện tại"],
        [
            ["Thuật toán", "Ridge Regression nhẹ, dễ chạy trong Node.js, dễ giải thích", "Chưa bắt được quan hệ phi tuyến phức tạp"],
            ["Dữ liệu", "Có 80 mẫu demo, phủ Hà Nội và TP.HCM", "Dữ liệu web quy đổi thủ công, chưa có quy trình kiểm chứng tự động"],
            ["Tích hợp", "Có API huấn luyện, API dự đoán, lưu lịch sử vào MySQL", "Chưa có màn hình quản trị riêng cho dữ liệu huấn luyện"],
            ["Giải thích", "Có factors và chatbot giải thích nhanh", "Chatbot hiện là logic kịch bản, chưa dùng LLM thật"],
            ["Vận hành", "Có fallback khi chưa có model", "Chưa có versioning/rollback model chi tiết ngoài is_active"],
        ],
        [3.0, 6.2, 7.0],
        "Bảng 10. Đánh giá module AI",
    )

    add_heading(doc, "15. Phương án nâng cấp thật", 1)
    add_body(
        doc,
        "Để đưa module AI từ mức demo lên mức triển khai thật, cần bổ sung quy trình dữ liệu và mô hình đầy đủ hơn. Trọng tâm không chỉ là đổi thuật toán, mà là bảo đảm dữ liệu đầu vào sạch, có nhãn đúng và phản ánh chính xác hành vi thuê phòng thực tế.",
    )
    add_numbered(
        doc,
        [
            "Tự động ghi nhận dữ liệu sau mỗi hợp đồng: giá chào thuê, giá chốt, thời gian trống, số lượt quan tâm và lý do điều chỉnh giá.",
            "Tạo màn hình quản trị dữ liệu huấn luyện để thêm, sửa, loại bỏ mẫu nhiễu và gắn nguồn dữ liệu rõ ràng.",
            "Tách dữ liệu thành train/validation/test để đánh giá khách quan, không chỉ đo trên tập huấn luyện.",
            "Thử các mô hình mạnh hơn như Random Forest, Gradient Boosting hoặc XGBoost nếu dữ liệu đủ lớn.",
            "Tích hợp API AI riêng để triển khai mô hình bằng Python/FastAPI, sau đó backend Node.js gọi sang service AI.",
            "Nâng cấp chatbot thành trợ lý AI dùng dữ liệu nội bộ, có thể giải thích vì sao giá cao/thấp và đề xuất cách tối ưu doanh thu.",
            "Thêm cơ chế theo dõi sai lệch sau triển khai: so sánh giá AI đề xuất với giá thực tế được người thuê chấp nhận.",
        ],
    )

    add_heading(doc, "16. Kết luận", 1)
    add_body(
        doc,
        "Module AI gợi ý giá thuê trong ORANGE đã đáp ứng được mục tiêu của đồ án: có dữ liệu huấn luyện, có thuật toán học máy, có API huấn luyện/dự đoán, có lưu trữ model trong MySQL và có giao diện sử dụng trực tiếp. Mô hình Ridge Regression phù hợp với giai đoạn hiện tại vì đơn giản, dễ kiểm chứng và giải thích được kết quả. Khi phát triển tiếp, phần quan trọng nhất là mở rộng dữ liệu thật và bổ sung quy trình đánh giá mô hình trước khi áp dụng vào vận hành thực tế.",
    )

    add_heading(doc, "Tài liệu tham khảo", 1)
    add_bullets(
        doc,
        [
            r"D:\ORANGE\rental_ai_backend\database\mysql-store.js - mã nguồn xử lý huấn luyện và dự đoán AI.",
            r"D:\ORANGE\rental_ai_backend\database\schema.mysql.sql - thiết kế bảng MySQL liên quan đến AI.",
            r"D:\ORANGE\rental_ai_backend\database\seed.mysql.sql - dữ liệu huấn luyện mẫu TR-0001 đến TR-0080.",
            r"D:\ORANGE\DEMO\AI_NGUON_DU_LIEU_WEB.txt - ghi chú nguồn dữ liệu web tham khảo.",
            r"D:\ORANGE\rental_ai_frontend\index.html và app.js - giao diện module Gợi ý giá thuê.",
        ],
    )

    doc.save(OUT_PATH)
    return OUT_PATH


if __name__ == "__main__":
    print(build())
