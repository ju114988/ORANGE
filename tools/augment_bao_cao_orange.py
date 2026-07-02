from pathlib import Path
import sys

from docx import Document

sys.path.insert(0, str(Path(__file__).parent))
from build_bao_cao_orange import (  # noqa: E402
    add_body,
    add_bullets,
    add_callout,
    add_code_block,
    add_heading,
    add_numbered,
    add_table,
)


DOCX_PATH = Path(r"D:\ORANGE\BAO_CAO_DO_AN_ORANGE.docx")
OUT_PATH = DOCX_PATH
LOG_PATH = Path(r"C:\Users\HUY\Downloads\2505.txt")


def read_support_log():
    if not LOG_PATH.exists():
        return []
    text = LOG_PATH.read_text(encoding="utf-8", errors="ignore")
    rows = []
    current_date = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if "/" in line and len(line) <= 6 and line[0].isdigit():
            current_date = line
            continue
        parts = line.split("_")
        if len(parts) >= 3:
            rows.append((current_date, parts[0], parts[1], "_".join(parts[2:]).strip()))
        else:
            rows.append((current_date, "", "", line))
    return rows[:20]


def add_glossary(doc):
    doc.add_page_break()
    add_heading(doc, "Bổ sung 1. Danh mục thuật ngữ và chữ viết tắt", 1)
    rows = [
        ("AI", "Artificial Intelligence - trí tuệ nhân tạo hỗ trợ gợi ý giá thuê."),
        ("API", "Application Programming Interface - giao diện để frontend và backend trao đổi dữ liệu."),
        ("CRUD", "Create, Read, Update, Delete - bốn nhóm thao tác cơ bản với dữ liệu."),
        ("MySQL", "Hệ quản trị cơ sở dữ liệu quan hệ được dùng để lưu dữ liệu ORANGE."),
        ("RBAC", "Role-Based Access Control - phân quyền dựa trên vai trò và quyền chức năng."),
        ("Token", "Chuỗi định danh phiên đăng nhập do backend cấp sau khi xác thực."),
        ("MAE", "Mean Absolute Error - sai số tuyệt đối trung bình của mô hình dự đoán."),
        ("R2", "Hệ số xác định, dùng để đánh giá mức độ phù hợp của mô hình hồi quy."),
        ("HTML Template", "Mẫu in hợp đồng/hóa đơn có biến thay thế như {{INVOICE_CODE}}, {{TENANT_NAME}}."),
    ]
    add_table(doc, ["Thuật ngữ", "Diễn giải"], rows, [3.0, 13.2])


def add_business_survey(doc):
    add_heading(doc, "Bổ sung 2. Khảo sát thực tế và phân tích nghiệp vụ", 1)
    add_body(doc, "Theo cấu trúc tham khảo trong CHUYENDE1.docx, phần khảo sát cần trình bày rõ bối cảnh vận hành trước khi đi vào thiết kế hệ thống. Đối với ORANGE, bài toán thực tế xoay quanh việc chủ trọ phải quản lý nhiều nhóm dữ liệu cùng lúc: phòng, người thuê, hợp đồng, hóa đơn, thanh toán, công nợ, doanh thu và giá thuê tham khảo.")
    add_body(doc, "Khi quản lý thủ công bằng sổ sách hoặc bảng tính, dữ liệu thường bị phân tán và khó kiểm soát lịch sử thay đổi. Người thuê cần hóa đơn minh bạch, chủ trọ cần nắm công nợ và trạng thái phòng, còn nhân viên vận hành cần giao diện thao tác nhanh để giảm sai sót.")
    rows = [
        ("Dữ liệu phân tán", "Thông tin phòng, khách thuê, hợp đồng và thanh toán nằm ở nhiều nơi.", "Tập trung dữ liệu trong MySQL và chuẩn hóa quan hệ bảng."),
        ("Khó theo dõi công nợ", "Hóa đơn nhiều kỳ và thanh toán có thể bị bỏ sót.", "Thiết kế module lập hóa đơn, xác nhận thanh toán và lịch sử hóa đơn."),
        ("Định giá cảm tính", "Giá thuê phụ thuộc kinh nghiệm cá nhân, thiếu dữ liệu so sánh.", "Bổ sung AI gợi ý giá theo diện tích, khu vực và tiện nghi."),
        ("Thiếu phân quyền", "Nhiều người dùng có mức quyền khác nhau nhưng dùng chung dữ liệu.", "Ẩn/hiện module theo permissions của tài khoản."),
        ("Khó in chứng từ", "Hợp đồng và hóa đơn cần mẫu riêng khi in.", "Cho phép import mẫu HTML và trộn dữ liệu trước khi in."),
    ]
    add_table(doc, ["Vấn đề", "Mô tả", "Hướng cải tiến trong ORANGE"], rows, [3.4, 6.0, 6.8])

    add_heading(doc, "Bổ sung 2.1. Quy trình nghiệp vụ hiện tại", 2)
    add_numbered(doc, [
        "Tiếp nhận phòng: tạo mã phòng, nhập diện tích, giá thuê, điện nước, trạng thái và tiện nghi.",
        "Tiếp nhận người thuê: ghi nhận họ tên, số điện thoại, giấy tờ và liên hệ khẩn cấp.",
        "Ký hợp đồng: xác định phòng thuê, thời hạn, tiền cọc, giá thuê và trạng thái hợp đồng.",
        "Lập hóa đơn: nhập kỳ hóa đơn, tiền thuê, điện nước, dịch vụ và tổng phải thu.",
        "Ghi nhận thanh toán: xác nhận thanh toán, lưu ngày thanh toán và cho phép in hóa đơn.",
        "Theo dõi doanh thu: tổng hợp doanh thu, công nợ, trạng thái phòng và tỷ lệ khai thác.",
        "Gợi ý giá thuê: nhập thông tin phòng, huấn luyện AI, nhận giá đề xuất và khoảng giá.",
    ])


def add_use_case_detail(doc):
    add_heading(doc, "Bổ sung 3. Tác nhân và đặc tả ca sử dụng", 1)
    actors = [
        ("Nhân viên hệ thống", "Tạo tài khoản, phân chức năng, hỗ trợ cấu hình và kiểm tra dữ liệu."),
        ("Chủ trọ", "Quản lý phòng, hợp đồng, hóa đơn, doanh thu và quyết định giá thuê."),
        ("Người thuê", "Xem hóa đơn, hợp đồng và lịch sử thanh toán của bản thân theo quyền được cấp."),
        ("Mô-đun AI", "Nhận đặc trưng phòng, huấn luyện model và trả về giá thuê đề xuất."),
    ]
    add_table(doc, ["Tác nhân", "Vai trò trong hệ thống"], actors, [4.2, 12.0])

    use_cases = [
        ("UC01", "Đăng nhập", "Xác thực tài khoản để truy cập hệ thống theo quyền."),
        ("UC02", "Quản lý phòng", "Thêm, sửa, xóa phòng; cập nhật trạng thái, giá, diện tích, tiện nghi và người thuê."),
        ("UC03", "Quản lý người thuê", "Lưu thông tin người thuê, phòng đang thuê và liên hệ khẩn cấp."),
        ("UC04", "Tạo hợp đồng", "Tạo hợp đồng thuê phòng với ngày bắt đầu, ngày kết thúc, tiền cọc và giá thuê."),
        ("UC05", "Gia hạn/kết thúc hợp đồng", "Gia hạn thời hạn hoặc chuyển hợp đồng sang lịch sử hoàn thành."),
        ("UC06", "Lập hóa đơn", "Tạo hóa đơn theo kỳ, hợp đồng, tiền thuê và chi phí điện nước/dịch vụ."),
        ("UC07", "Ghi nhận thanh toán", "Xác nhận thanh toán và cập nhật ngày thanh toán."),
        ("UC08", "Báo cáo doanh thu", "Tổng hợp doanh thu, công nợ và xuất CSV."),
        ("UC09", "AI gợi ý giá thuê", "Huấn luyện model và dự đoán giá thuê theo đặc trưng phòng."),
        ("UC10", "Quản lý tài khoản", "Tạo tài khoản, xem danh sách tài khoản và xóa tài khoản."),
        ("UC11", "Phân chức năng", "Cấp module/chức năng cho từng tài khoản."),
        ("UC12", "Import mẫu in", "Import mẫu hợp đồng/hóa đơn và in chứng từ đã điền dữ liệu."),
    ]
    add_table(doc, ["Mã", "Ca sử dụng", "Mô tả"], use_cases, [1.5, 4.5, 10.2])

    detail_rows = [
        ("UC02 - Quản lý phòng", "Người dùng có quyền rooms:write.", "Nhập dữ liệu phòng, chọn trạng thái, chọn tiện nghi, lưu.", "Phòng được cập nhật trong MySQL và hiển thị lại ở danh sách."),
        ("UC06 - Lập hóa đơn", "Có hợp đồng hiệu lực.", "Chọn kỳ hóa đơn, hợp đồng, nhập chỉ số và dịch vụ.", "Hóa đơn được tạo, trạng thái chờ thanh toán."),
        ("UC07 - Ghi nhận thanh toán", "Có hóa đơn chưa thanh toán.", "Bấm xác nhận thanh toán.", "Hóa đơn chuyển đã thanh toán, có ngày thanh toán và nút in."),
        ("UC09 - AI gợi ý giá thuê", "Có dữ liệu huấn luyện.", "Huấn luyện model, nhập thông tin phòng.", "Trả về giá đề xuất, khoảng giá, độ tin cậy và yếu tố ảnh hưởng."),
        ("UC11 - Phân chức năng", "Tài khoản quản trị/chủ trọ có quyền system:manage.", "Chọn tài khoản, tích quyền, lưu.", "Khi tài khoản đăng nhập chỉ thấy module được phân."),
    ]
    add_table(doc, ["Ca sử dụng", "Tiền điều kiện", "Luồng chính", "Hậu điều kiện"], detail_rows, [3.4, 4.0, 5.3, 3.5])


def add_requirement_matrix(doc):
    add_heading(doc, "Bổ sung 4. Ma trận yêu cầu và chức năng", 1)
    rows = [
        ("REQ01", "Quản lý danh sách phòng", "UC02", "rooms, room_amenities, amenities"),
        ("REQ02", "Cập nhật trạng thái phòng", "UC02", "rooms.status"),
        ("REQ03", "Quản lý người thuê", "UC03", "tenants"),
        ("REQ04", "Tạo/gia hạn/kết thúc hợp đồng", "UC04, UC05", "contracts"),
        ("REQ05", "Lập hóa đơn và ghi nhận thanh toán", "UC06, UC07", "invoices, invoice_items, payments"),
        ("REQ06", "Báo cáo doanh thu", "UC08", "invoices, payments"),
        ("REQ07", "AI gợi ý giá thuê", "UC09", "ai_price_training_samples, ai_price_models, price_suggestions"),
        ("REQ08", "Quản lý tài khoản và phân quyền", "UC10, UC11", "users, roles, permissions, user_permissions"),
        ("REQ09", "Import mẫu in", "UC12", "MAU_IN/*.html, localStorage template"),
        ("REQ10", "Demo nhanh", "Phụ lục", "DEMO/*.cmd"),
    ]
    add_table(doc, ["Mã yêu cầu", "Nội dung", "Ca sử dụng", "Dữ liệu/chức năng liên quan"], rows, [2.3, 4.8, 3.0, 6.1])


def add_business_rules(doc):
    add_heading(doc, "Bổ sung 5. Bảng quy tắc nghiệp vụ", 1)
    rows = [
        ("BR01", "Mã phòng không được trùng.", "Backend kiểm tra room_code khi tạo/sửa phòng."),
        ("BR02", "Phòng có thể ở một trong ba trạng thái chính: Trống, Đang thuê, Bảo trì.", "Frontend chọn trạng thái, backend lưu enum empty/occupied/maintenance."),
        ("BR03", "Hóa đơn chỉ được in sau khi xác nhận thanh toán.", "Nút in hóa đơn chỉ hiển thị khi invoice.paid = true."),
        ("BR04", "Kết thúc hợp đồng đưa phòng về trạng thái trống.", "terminateContract cập nhật contracts và rooms."),
        ("BR05", "Người dùng chỉ thấy module được phân quyền.", "applyModulePermissions ẩn module theo permissions."),
        ("BR06", "Model AI phải có tối thiểu 8 mẫu để huấn luyện.", "trainPriceModel kiểm tra số mẫu trước khi train."),
        ("BR07", "Mẫu in dùng biến thay thế cố định.", "Frontend fill template bằng các biến như {{ROOM_CODE}}, {{TOTAL_AMOUNT}}."),
        ("BR08", "Dữ liệu demo có thể reset về seed.", "npm run db:init chạy schema và seed."),
    ]
    add_table(doc, ["Mã", "Quy tắc", "Cách áp dụng trong ORANGE"], rows, [1.6, 6.0, 8.6])


def add_ai_input_spec(doc):
    add_heading(doc, "Bổ sung 6. Đặc tả dữ liệu đầu vào cho AI", 1)
    rows = [
        ("area / area_m2", "Số", "Diện tích phòng, đơn vị m2."),
        ("floor / floor_number", "Số", "Tầng phòng, dùng để điều chỉnh bất lợi/lợi thế."),
        ("maxOccupants / max_occupants", "Số", "Số người tối đa phù hợp với phòng."),
        ("marketArea / market_area", "Chuỗi", "Khu vực thị trường: hanoi_student, hanoi_central, hanoi_suburban, hcm_central, hcm_outer."),
        ("furnitureLevel / furniture_level", "Chuỗi", "basic, full hoặc premium."),
        ("hasAirConditioner", "Boolean", "Phòng có điều hòa hay không."),
        ("hasWaterHeater", "Boolean", "Phòng có nóng lạnh hay không."),
        ("amenityCount / amenity_count", "Số", "Tổng số tiện nghi hợp lệ."),
        ("observed_price", "Số", "Giá thuê thực tế dùng làm nhãn huấn luyện."),
    ]
    add_table(doc, ["Trường", "Kiểu", "Ý nghĩa"], rows, [4.2, 2.2, 9.8])
    add_callout(doc, "Dữ liệu hiện tại", "Tập seed của ORANGE có 80 mẫu huấn luyện AI. Các mẫu tham khảo web được ghi chú trong DEMO\\AI_NGUON_DU_LIEU_WEB.txt.")


def add_risks_and_references(doc):
    add_heading(doc, "Bổ sung 7. Rủi ro thiết kế và biện pháp kiểm soát", 1)
    rows = [
        ("Sai lệch dữ liệu thanh toán", "Cao", "Dùng transaction, kiểm tra trạng thái hóa đơn trước khi in."),
        ("Phân quyền frontend chưa đủ an toàn nếu dùng production", "Cao", "Cần bổ sung kiểm tra quyền ở từng API backend."),
        ("AI dự đoán lệch do dữ liệu ít", "Trung bình", "Bổ sung dữ liệu thật, đánh giá chéo và theo dõi MAE/RMSE."),
        ("Mật khẩu demo chưa hash production", "Cao", "Nâng cấp bcrypt/argon2 trước khi triển khai thật."),
        ("Import mẫu in sai biến", "Thấp", "Cung cấp danh sách biến và mẫu HTML chuẩn."),
        ("Dữ liệu seed bị reset", "Trung bình", "Chỉ chạy db:init khi demo hoặc có backup."),
    ]
    add_table(doc, ["Rủi ro", "Mức độ", "Kiểm soát"], rows, [5.5, 2.6, 8.1])

    add_heading(doc, "Bổ sung 8. Tài liệu tham khảo", 1)
    refs = [
        "CHUYENDE1.docx - tài liệu tham khảo cấu trúc báo cáo đồ án.",
        "D:\\ORANGE\\rental_ai_backend\\database\\schema.mysql.sql - lược đồ cơ sở dữ liệu ORANGE.",
        "D:\\ORANGE\\rental_ai_backend\\database\\seed.mysql.sql - dữ liệu mẫu và dữ liệu huấn luyện AI.",
        "D:\\ORANGE\\DEMO\\AI_NGUON_DU_LIEU_WEB.txt - nguồn dữ liệu tham khảo cho AI.",
        "Tài liệu MySQL và mysql2 Node.js dùng cho kết nối cơ sở dữ liệu.",
        "Tài liệu HTML/CSS/JavaScript dùng cho frontend web.",
    ]
    add_bullets(doc, refs)


def add_support_log_appendix(doc):
    add_heading(doc, "Bổ sung 9. Phụ lục nhật ký công việc tham khảo", 1)
    add_body(doc, "File 2505.txt có dạng nhật ký hỗ trợ theo ngày, gồm đơn vị, trạng thái và nội dung xử lý. Nội dung này không thuộc nghiệp vụ phòng trọ, nhưng được đưa vào phụ lục để minh họa cách ghi nhận công việc/hỗ trợ nếu ORANGE mở rộng thêm module nhật ký vận hành.")
    rows = read_support_log()
    if rows:
        add_table(doc, ["Ngày", "Đơn vị", "Trạng thái", "Nội dung"], rows, [1.7, 3.7, 2.4, 8.4])
    add_callout(doc, "Ghi chú", "File KB_009_A4_GiayChuyenTuyen ND75_YH.doc là mẫu giấy chuyển tuyến y tế, không cùng nghiệp vụ quản lý phòng trọ nên không đưa vào phần chức năng chính của ORANGE. Nếu cần dùng làm ví dụ mẫu in Word, cần xây thêm bộ chuyển đổi .doc/.docx sang HTML/PDF.")


def main():
    doc = Document(DOCX_PATH)
    add_glossary(doc)
    add_business_survey(doc)
    add_use_case_detail(doc)
    add_requirement_matrix(doc)
    add_business_rules(doc)
    add_ai_input_spec(doc)
    add_risks_and_references(doc)
    add_support_log_appendix(doc)
    doc.save(OUT_PATH)
    print(OUT_PATH)


if __name__ == "__main__":
    main()
