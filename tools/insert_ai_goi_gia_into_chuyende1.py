from collections import Counter
from pathlib import Path
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

sys.path.insert(0, str(Path(__file__).parent))
from build_bao_cao_ai_goi_y_gia import (  # noqa: E402
    format_money,
    parse_training_samples,
    predict,
    train_ridge,
)
from build_bao_cao_orange import (  # noqa: E402
    BORDER,
    INK,
    LIGHT_GRAY,
    add_run,
    clear_para,
    set_cell_margins,
    set_cell_shading,
    set_repeat_table_header,
    set_table_borders,
)


SOURCE = Path(r"C:\Users\HUY\Downloads\CHUYENDE1.docx")
OUT = Path(r"D:\ORANGE\CHUYENDE1_THEM_AI_GOI_GIA_ORANGE.docx")


def p_before(anchor, text="", style="Normal", bold=False, italic=False):
    paragraph = anchor.insert_paragraph_before("", style=style)
    paragraph.paragraph_format.space_after = Pt(6)
    if style == "Normal":
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    return paragraph


def bullet_before(anchor, text):
    return p_before(anchor, text, style="List Bullet")


def numbered_before(anchor, text):
    return p_before(anchor, text, style="List Number")


def table_before(doc, anchor, headers, rows, widths_cm, caption=None):
    if caption:
        caption_paragraph = p_before(anchor, caption, style="Caption")
        caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = False
    set_table_borders(table, BORDER)
    header_row = table.rows[0]
    set_repeat_table_header(header_row)
    for index, header in enumerate(headers):
        cell = header_row.cells[index]
        cell.width = Cm(widths_cm[index])
        set_cell_margins(cell)
        set_cell_shading(cell, LIGHT_GRAY)
        paragraph = clear_para(cell.paragraphs[0])
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_run(paragraph, header, bold=True, color=INK)

    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cells[index].width = Cm(widths_cm[index])
            set_cell_margins(cells[index])
            paragraph = clear_para(cells[index].paragraphs[0])
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_run(paragraph, str(value))

    anchor._p.addprevious(table._tbl)
    p_before(anchor, "")
    return table


def find_anchor(doc):
    matches = []
    for paragraph in doc.paragraphs:
        style_name = paragraph.style.name if paragraph.style else ""
        if paragraph.text.strip().upper() == "KẾT LUẬN" and style_name.startswith("Heading"):
            matches.append(paragraph)
    if matches:
        return matches[-1]
    raise RuntimeError("Không tìm thấy mục KẾT LUẬN để chèn phần AI.")


def market_distribution(samples):
    labels = {
        "hanoi_student": "Hà Nội - khu sinh viên",
        "hanoi_central": "Hà Nội - trung tâm",
        "hanoi_suburban": "Hà Nội - ngoại thành",
        "hcm_central": "TP.HCM - trung tâm",
        "hcm_outer": "TP.HCM - ngoại vi",
    }
    counter = Counter(sample["market_area"] for sample in samples)
    rows = []
    for code, count in sorted(counter.items()):
        prices = [sample["observed_price"] for sample in samples if sample["market_area"] == code]
        rows.append([labels.get(code, code), count, format_money(min(prices)), format_money(max(prices))])
    return rows


def insert_ai_section(doc):
    anchor = find_anchor(doc)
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

    p_before(anchor, "PHẦN BỔ SUNG: MODULE AI GỢI Ý GIÁ THUÊ", style="Heading 1")
    p_before(
        anchor,
        "Phần này bổ sung chi tiết cho chức năng AI gợi ý giá thuê trong dự án ORANGE. Nội dung tập trung vào mục tiêu nghiệp vụ, dữ liệu huấn luyện, thiết kế đặc trưng, thuật toán, cơ sở dữ liệu, API, giao diện sử dụng, kiểm thử và hướng nâng cấp thực tế.",
    )

    p_before(anchor, "AI.1. Mục tiêu và vai trò của module", style="Heading 2")
    p_before(
        anchor,
        "Module AI gợi ý giá thuê hỗ trợ chủ trọ và nhân viên quản lý xác định mức giá thuê hợp lý khi thêm phòng mới, điều chỉnh giá phòng hoặc đánh giá lại mặt bằng giá. Thay vì nhập giá hoàn toàn theo cảm tính, người dùng cung cấp thông tin mô tả phòng, hệ thống phân tích dữ liệu huấn luyện và trả về giá đề xuất kèm khoảng giá, độ tin cậy và các yếu tố ảnh hưởng.",
    )
    bullet_before(anchor, "Giảm rủi ro định giá quá cao làm phòng trống lâu hoặc định giá quá thấp làm giảm doanh thu.")
    bullet_before(anchor, "Tận dụng dữ liệu lịch sử hợp đồng, dữ liệu phòng demo và nguồn tham khảo thị trường.")
    bullet_before(anchor, "Giải thích được lý do đề xuất giá thông qua các yếu tố như diện tích, khu vực, nội thất và tiện nghi.")
    bullet_before(anchor, "Tích hợp trực tiếp với màn hình quản lý phòng và module Gợi ý giá thuê.")

    p_before(anchor, "AI.2. Dữ liệu huấn luyện", style="Heading 2")
    p_before(
        anchor,
        f"Dữ liệu huấn luyện được lưu trong bảng ai_price_training_samples của MySQL. Tập dữ liệu hiện có {len(samples)} mẫu, gồm dữ liệu nội bộ và dữ liệu tham khảo thủ công từ các listing phòng trọ công khai. Khoảng diện tích trong tập mẫu từ {int(min(areas))}m2 đến {int(max(areas))}m2, giá quan sát từ {format_money(min(prices))} đến {format_money(max(prices))}.",
    )
    table_before(
        doc,
        anchor,
        ["Trường dữ liệu", "Ý nghĩa", "Cách sử dụng"],
        [
            ["area_m2", "Diện tích phòng", "Đặc trưng số, ảnh hưởng trực tiếp đến giá thuê"],
            ["floor_number", "Tầng phòng", "Đặc trưng số phản ánh mức thuận tiện"],
            ["max_occupants", "Số người tối đa", "Đặc trưng số liên quan nhu cầu sử dụng"],
            ["market_area", "Khu vực thị trường", "Mã hóa theo từng vùng"],
            ["furniture_level", "Mức nội thất", "Mã hóa cơ bản, đầy đủ, cao cấp"],
            ["has_air_conditioner", "Có điều hòa", "Đặc trưng nhị phân 0/1"],
            ["has_balcony", "Có ban công", "Đặc trưng nhị phân 0/1"],
            ["has_water_heater", "Có nóng lạnh", "Đặc trưng nhị phân 0/1"],
            ["amenity_count", "Số lượng tiện nghi", "Đặc trưng tổng hợp về tiện nghi"],
            ["observed_price", "Giá thuê quan sát", "Nhãn mục tiêu để huấn luyện mô hình"],
        ],
        [3.7, 5.3, 6.8],
        "Bảng bổ sung AI-1. Dữ liệu đầu vào phục vụ huấn luyện",
    )
    table_before(
        doc,
        anchor,
        ["Khu vực", "Số mẫu", "Giá thấp nhất", "Giá cao nhất"],
        market_distribution(samples),
        [6.0, 2.4, 3.6, 3.8],
        "Bảng bổ sung AI-2. Phân bố dữ liệu huấn luyện theo khu vực",
    )

    p_before(anchor, "AI.3. Thiết kế đặc trưng đầu vào", style="Heading 2")
    p_before(
        anchor,
        "Hệ thống chuyển dữ liệu phòng thành vector đặc trưng gồm 14 biến: bias, diện tích, tầng, số người tối đa, nhóm khu vực, nhóm nội thất và nhóm tiện nghi. Các biến phân loại được mã hóa one-hot để mô hình tuyến tính học được mức chênh lệch giữa từng nhóm.",
    )
    table_before(
        doc,
        anchor,
        ["Nhóm đặc trưng", "Biến sử dụng", "Ý nghĩa"],
        [
            ["Quy mô phòng", "area_m2, max_occupants", "Phòng rộng hơn hoặc ở được nhiều người hơn thường có giá cao hơn."],
            ["Vị trí", "market_hanoi_central, market_hanoi_suburban, market_hcm_central, market_hcm_outer", "Thể hiện chênh lệch mặt bằng giá theo khu vực."],
            ["Nội thất", "furniture_full, furniture_premium", "Phòng đầy đủ hoặc cao cấp được cộng thêm giá trị so với mức cơ bản."],
            ["Tiện nghi", "has_air_conditioner, has_balcony, has_water_heater, amenity_count", "Phản ánh điều hòa, ban công, nóng lạnh và tổng số tiện nghi."],
            ["Tầng phòng", "floor_number", "Tầng phòng ảnh hưởng đến mức thuận tiện và sức hấp dẫn."],
        ],
        [3.2, 6.8, 6.2],
        "Bảng bổ sung AI-3. Nhóm đặc trưng của mô hình",
    )

    p_before(anchor, "AI.4. Thuật toán sử dụng", style="Heading 2")
    p_before(
        anchor,
        "Dự án sử dụng mô hình Ridge Linear Regression. Đây là hồi quy tuyến tính có thêm hệ số phạt L2 nhằm giảm hiện tượng trọng số quá lớn khi dữ liệu huấn luyện chưa nhiều. Thuật toán phù hợp với đồ án vì dễ triển khai bằng JavaScript thuần, huấn luyện nhanh, có thể lưu hệ số vào MySQL và giải thích được đóng góp của từng yếu tố.",
    )
    p_before(anchor, "Công thức tối ưu: minimize ||Xw - y||² + lambda * ||w||², trong đó X là ma trận đặc trưng đã chuẩn hóa, y là giá thuê quan sát, w là vector trọng số và lambda = 0.35 trong mã nguồn hiện tại.", italic=True)
    numbered_before(anchor, "Đọc toàn bộ mẫu huấn luyện từ bảng ai_price_training_samples.")
    numbered_before(anchor, "Chuyển từng mẫu thành vector đặc trưng theo danh sách aiFeatureNames.")
    numbered_before(anchor, "Tính trung bình và độ lệch chuẩn để chuẩn hóa dữ liệu.")
    numbered_before(anchor, "Tính ma trận XTX và vector XTy, cộng lambda vào đường chéo để tạo Ridge penalty.")
    numbered_before(anchor, "Giải hệ tuyến tính bằng khử Gauss để tìm vector trọng số.")
    numbered_before(anchor, "Tính MAE, RMSE và R2 để đánh giá chất lượng mô hình.")
    numbered_before(anchor, "Lưu model mới vào bảng ai_price_models và đặt model đó là model active.")

    p_before(anchor, "AI.5. Quy trình dự đoán giá thuê", style="Heading 2")
    p_before(
        anchor,
        "Khi người dùng nhập thông tin phòng trên giao diện, frontend gửi dữ liệu đến API POST /api/price-suggestions. Backend lấy model đang hoạt động, chuẩn hóa dữ liệu đầu vào theo thống kê đã lưu, nhân với vector trọng số để tính giá dự đoán, làm tròn theo bội số 10.000đ và trả về giá đề xuất.",
    )
    table_before(
        doc,
        anchor,
        ["Bước", "Xử lý", "Kết quả"],
        [
            ["1", "Nhận diện tích, tầng, số người, khu vực, nội thất, tiện nghi", "Payload đầu vào từ form gợi ý giá"],
            ["2", "Chuyển dữ liệu thành vector đặc trưng", "Vector số cho mô hình"],
            ["3", "Chuẩn hóa bằng means/scales đã lưu", "Vector cùng thang đo với dữ liệu huấn luyện"],
            ["4", "Tính tích vô hướng vector và trọng số", "Giá dự đoán thô"],
            ["5", "Làm tròn giá và tạo khoảng theo RMSE", "Giá đề xuất, giá thấp, giá cao"],
            ["6", "Tính độ tin cậy dựa trên R2 và tỷ lệ sai số", "Phần trăm tin cậy hiển thị trên giao diện"],
            ["7", "Lưu lịch sử gợi ý và yếu tố ảnh hưởng", "Dữ liệu phục vụ kiểm tra và báo cáo sau này"],
        ],
        [1.4, 8.0, 6.6],
        "Bảng bổ sung AI-4. Quy trình dự đoán giá thuê",
    )

    p_before(anchor, "AI.6. Thiết kế cơ sở dữ liệu và API", style="Heading 2")
    table_before(
        doc,
        anchor,
        ["Bảng", "Vai trò", "Trường chính"],
        [
            ["ai_price_training_samples", "Lưu dữ liệu huấn luyện", "sample_code, area_m2, market_area, furniture_level, observed_price, source"],
            ["ai_price_models", "Lưu model đã huấn luyện", "model_code, algorithm, weights_json, feature_means_json, feature_scales_json, mae, rmse, r2, is_active"],
            ["price_suggestions", "Lưu mỗi lần gợi ý giá", "suggestion_code, area_m2, suggested_price, low_price, high_price, confidence_percent"],
            ["price_suggestion_factors", "Lưu yếu tố giải thích", "suggestion_id, factor_name, factor_value"],
        ],
        [4.3, 4.8, 7.1],
        "Bảng bổ sung AI-5. Các bảng MySQL liên quan đến AI",
    )
    table_before(
        doc,
        anchor,
        ["API", "Phương thức", "Chức năng"],
        [
            ["/api/price-suggestions", "POST", "Nhận thông tin phòng và trả về giá đề xuất"],
            ["/api/ai/price-model", "GET", "Kiểm tra trạng thái model AI hiện tại"],
            ["/api/ai/price-model/train", "POST", "Huấn luyện lại model từ dữ liệu MySQL"],
        ],
        [5.2, 2.6, 8.4],
        "Bảng bổ sung AI-6. API của module AI gợi ý giá",
    )

    p_before(anchor, "AI.7. Kết quả thử nghiệm", style="Heading 2")
    table_before(
        doc,
        anchor,
        ["Chỉ số", "Giá trị", "Ý nghĩa"],
        [
            ["Số mẫu huấn luyện", len(samples), "Tổng số mẫu trong seed.mysql.sql"],
            ["MAE", format_money(trained["mae"]), "Sai số tuyệt đối trung bình"],
            ["RMSE", format_money(trained["rmse"]), "Sai số bình phương trung bình, dùng để tạo khoảng giá"],
            ["R2", f"{trained['r2']:.4f}", "Mức giải thích biến thiên giá thuê của mô hình"],
            ["Giá ví dụ", format_money(example["suggested"]), "Phòng 22m2, tầng 2, 2 người, khu sinh viên Hà Nội, nội thất đầy đủ"],
            ["Khoảng giá ví dụ", f"{format_money(example['low'])} - {format_money(example['high'])}", "Khoảng giá tham khảo dựa trên RMSE"],
            ["Độ tin cậy ví dụ", f"{example['confidence']}%", "Tính từ R2 và tỷ lệ sai số so với giá đề xuất"],
        ],
        [4.0, 4.2, 8.0],
        "Bảng bổ sung AI-7. Chỉ số thử nghiệm của mô hình",
    )
    p_before(
        anchor,
        "Các chỉ số trên được tính lại trực tiếp từ tập seed hiện có bằng cùng logic với mã nguồn backend. Do dữ liệu còn phục vụ demo, kết quả nên được xem là mức tham khảo kỹ thuật, chưa phải mô hình định giá thương mại hoàn chỉnh.",
    )

    p_before(anchor, "AI.8. Giao diện, phân quyền và chatbot", style="Heading 2")
    p_before(
        anchor,
        "Trên giao diện, module Gợi ý giá thuê có form nhập diện tích, tầng, số người tối đa, khu vực thị trường, mức nội thất và tiện nghi. Kết quả hiển thị gồm giá đề xuất, khoảng giá, độ tin cậy, nguồn dự đoán và danh sách yếu tố ảnh hưởng. Người dùng có quyền pricing:approve mới nhìn thấy module này sau khi đăng nhập.",
    )
    bullet_before(anchor, "Nút Huấn luyện AI gọi API /api/ai/price-model/train để tạo model mới.")
    bullet_before(anchor, "Nút Tính giá đề xuất gọi API /api/price-suggestions để dự đoán giá.")
    bullet_before(anchor, "Chatbot AI hiện giải thích nhanh theo kịch bản về lý do giá cao/thấp, chưa phải chatbot LLM độc lập.")
    bullet_before(anchor, "Nếu API chưa sẵn sàng, frontend có công thức dự phòng để demo không bị gián đoạn.")

    p_before(anchor, "AI.9. Kiểm thử chức năng AI", style="Heading 2")
    table_before(
        doc,
        anchor,
        ["Mã", "Tình huống kiểm thử", "Kết quả mong đợi"],
        [
            ["AI-01", "Bấm Huấn luyện AI khi có đủ dữ liệu", "Model mới được tạo và đặt active"],
            ["AI-02", "Nhập dữ liệu phòng hợp lệ và bấm Tính giá đề xuất", "Trả về giá đề xuất, khoảng giá, độ tin cậy và yếu tố ảnh hưởng"],
            ["AI-03", "Backend chưa có model active", "Hệ thống tự thử huấn luyện; nếu thất bại dùng fallback"],
            ["AI-04", "Dữ liệu huấn luyện dưới 8 mẫu", "API báo lỗi cần thêm dữ liệu"],
            ["AI-05", "Tài khoản không có quyền pricing:approve", "Module Gợi ý giá thuê bị ẩn"],
            ["AI-06", "Hỏi chatbot vì sao có giá này", "Chatbot giải thích dựa trên diện tích, khu vực và tiện nghi"],
        ],
        [1.8, 6.8, 7.6],
        "Bảng bổ sung AI-8. Kiểm thử module AI",
    )

    p_before(anchor, "AI.10. Đánh giá và hướng nâng cấp thật", style="Heading 2")
    p_before(
        anchor,
        "Module AI hiện đã đáp ứng yêu cầu đồ án ở mức có dữ liệu huấn luyện, có thuật toán học máy, có API huấn luyện/dự đoán, có lưu model trong MySQL và có giao diện sử dụng trực tiếp. Tuy nhiên, để triển khai thật cần mở rộng dữ liệu và bổ sung quy trình đánh giá mô hình chặt chẽ hơn.",
    )
    numbered_before(anchor, "Tự động ghi nhận dữ liệu sau mỗi hợp đồng: giá chào thuê, giá chốt, thời gian phòng trống và số lượt quan tâm.")
    numbered_before(anchor, "Tạo màn hình quản trị dữ liệu huấn luyện để thêm, sửa, loại bỏ mẫu nhiễu và gắn nguồn dữ liệu rõ ràng.")
    numbered_before(anchor, "Tách dữ liệu thành train/validation/test để đánh giá khách quan.")
    numbered_before(anchor, "Thử mô hình mạnh hơn như Random Forest, Gradient Boosting hoặc XGBoost khi dữ liệu đủ lớn.")
    numbered_before(anchor, "Tách AI thành service riêng bằng Python/FastAPI nếu cần mở rộng mô hình.")
    numbered_before(anchor, "Nâng cấp chatbot thành trợ lý AI dùng dữ liệu nội bộ để giải thích và đề xuất chiến lược giá.")


def build():
    doc = Document(str(SOURCE))
    insert_ai_section(doc)
    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build())
