from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt


ROOT = Path("D:/ORANGE")
OUT = ROOT / "CHUYEN_DE_2_ORANGE_CHATBOT_RAG_WORD2VEC.docx"


def set_normal_style(document: Document) -> None:
    style = document.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(13)


def add_title(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(text)
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(16)


def add_heading(document: Document, text: str, level: int = 1) -> None:
    document.add_heading(text, level=level)


def add_bullets(document: Document, items) -> None:
    for item in items:
        document.add_paragraph(item, style="List Bullet")


def add_numbered(document: Document, items) -> None:
    for item in items:
        document.add_paragraph(item, style="List Number")


def add_table(document: Document, headers, rows) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for index, header in enumerate(headers):
        table.rows[0].cells[index].text = header
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = str(value)


def add_image_if_exists(document: Document, image_path: Path, caption: str) -> None:
    if not image_path.exists():
        return
    document.add_picture(str(image_path), width=Inches(5.8))
    paragraph = document.add_paragraph(caption)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in paragraph.runs:
        run.italic = True


def main() -> None:
    document = Document()
    set_normal_style(document)

    section = document.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(0.8)

    add_title(document, "CHUYÊN ĐỀ 2")
    add_title(document, "XÂY DỰNG HỆ THỐNG QUẢN LÝ PHÒNG TRỌ ORANGE")
    add_title(document, "TÍCH HỢP CHATBOT TƯ VẤN DỮ LIỆU RAG WORD2VEC")
    document.add_paragraph("")
    document.add_paragraph("Tên hệ thống: ORANGE - Quản lý phòng trọ và hỗ trợ AI")
    document.add_paragraph("Nội dung trọng tâm: triển khai ứng dụng thực tế, cơ sở dữ liệu MySQL, chatbot tư vấn dữ liệu dùng RAG kết hợp Word2Vec.")
    document.add_paragraph("Ngày hoàn thiện: 16/06/2026")
    document.add_page_break()

    add_heading(document, "1. Mở đầu")
    document.add_paragraph(
        "Trong quá trình quản lý phòng trọ, chủ trọ hoặc nhân viên thường phải tra cứu nhiều loại dữ liệu như tình trạng phòng, "
        "thông tin người thuê, hợp đồng, hóa đơn, công nợ và giá thuê. Nếu toàn bộ thao tác tra cứu đều thực hiện thủ công qua từng màn hình, "
        "thời gian xử lý sẽ tăng lên và dễ bỏ sót thông tin. Vì vậy, chuyên đề 2 tập trung xây dựng phiên bản ORANGE có khả năng chạy thực tế "
        "trên máy tính, sử dụng cơ sở dữ liệu MySQL và bổ sung chatbot tư vấn dữ liệu dựa trên kỹ thuật RAG kết hợp Word2Vec."
    )
    document.add_paragraph(
        "Mục tiêu của hệ thống là không chỉ hiển thị dữ liệu quản lý phòng trọ, mà còn cho phép người dùng hỏi bằng ngôn ngữ tự nhiên. "
        "Ví dụ: “Phòng nào đang trống?”, “Thông tin phòng P101”, “Hóa đơn nào chưa thanh toán?”, hoặc “AI gợi ý giá thuê dựa vào dữ liệu nào?”."
    )

    add_heading(document, "2. Mục tiêu chuyên đề")
    add_bullets(document, [
        "Xây dựng ứng dụng ORANGE có thể chạy thực tế trên máy tính bằng Node.js, frontend HTML/CSS/JavaScript và backend API.",
        "Thiết kế và triển khai cơ sở dữ liệu MySQL cho phòng trọ, người thuê, hợp đồng, hóa đơn, thanh toán, tài khoản và phân quyền.",
        "Bổ sung module Chatbot tư vấn dữ liệu sử dụng RAG và Word2Vec nội bộ.",
        "Cho phép chatbot truy xuất dữ liệu thật từ MySQL thay vì trả lời cố định.",
        "Đóng gói bộ cài, mã nguồn, cơ sở dữ liệu, tài liệu demo và báo cáo để phục vụ bảo vệ chuyên đề."
    ])

    add_heading(document, "3. Phạm vi chức năng")
    add_table(document, ["Nhóm chức năng", "Mô tả"], [
        ["Quản lý phòng", "Thêm, sửa, xóa phòng; cập nhật diện tích, giá thuê, tiện nghi, trạng thái và người thuê."],
        ["Quản lý người thuê", "Lưu thông tin người thuê, số điện thoại, phòng đang thuê và liên hệ khẩn cấp."],
        ["Tạo hợp đồng", "Tạo hợp đồng thuê phòng, quản lý tiền cọc, thời gian bắt đầu và kết thúc."],
        ["Gia hạn/kết thúc hợp đồng", "Theo dõi hợp đồng hiệu lực, gia hạn hoặc chuyển hợp đồng sang lịch sử hoàn thành."],
        ["Lập hóa đơn", "Tạo hóa đơn theo tháng gồm tiền thuê, điện nước, dịch vụ và khoản phát sinh."],
        ["Ghi nhận thanh toán", "Xác nhận thanh toán, cập nhật ngày thanh toán và trạng thái hóa đơn."],
        ["Gợi ý giá thuê AI", "Dự đoán khoảng giá thuê dựa trên diện tích, tầng, tiện nghi, khu vực và dữ liệu huấn luyện."],
        ["Chatbot tư vấn RAG", "Hỏi đáp dữ liệu phòng trọ bằng ngôn ngữ tự nhiên, truy xuất nguồn dữ liệu liên quan."],
        ["Cài đặt hệ thống", "Tạo tài khoản, phân vai trò và phân chức năng theo từng người dùng."],
    ])

    add_heading(document, "4. Kiến trúc hệ thống")
    document.add_paragraph(
        "ORANGE được triển khai theo mô hình web application cục bộ. Backend Node.js phục vụ đồng thời API và giao diện frontend. "
        "Cơ sở dữ liệu MySQL lưu toàn bộ dữ liệu nghiệp vụ. Frontend gọi API bằng địa chỉ động theo domain đang mở, nên có thể chạy trên "
        "localhost hoặc mở qua IP LAN khi cần demo trên máy khác."
    )
    add_table(document, ["Thành phần", "Công nghệ", "Vai trò"], [
        ["Frontend", "HTML, CSS, JavaScript", "Hiển thị giao diện, form nhập liệu, bảng dữ liệu, chatbot và phân quyền module."],
        ["Backend", "Node.js", "Cung cấp API, xử lý nghiệp vụ, phục vụ frontend, kết nối MySQL."],
        ["Database", "MySQL", "Lưu tài khoản, phòng, người thuê, hợp đồng, hóa đơn, thanh toán và dữ liệu AI."],
        ["AI gợi ý giá", "Ridge Linear Regression nội bộ", "Dự đoán giá thuê và hiển thị các yếu tố ảnh hưởng."],
        ["Chatbot RAG", "Word2Vec nội bộ + cosine similarity", "Truy xuất tài liệu liên quan và tạo câu trả lời có nguồn."],
    ])

    add_heading(document, "5. Thiết kế cơ sở dữ liệu")
    document.add_paragraph(
        "Cơ sở dữ liệu sử dụng tên orange_rental. Các bảng chính gồm roles, permissions, users, rooms, amenities, room_amenities, tenants, "
        "contracts, invoices, invoice_items, payments, price_suggestions, ai_price_training_samples và ai_price_models. "
        "Bảng permissions có thêm quyền rag:chat để quản lý quyền sử dụng module Chatbot tư vấn."
    )
    add_table(document, ["Bảng", "Ý nghĩa"], [
        ["users, roles, permissions", "Quản lý tài khoản, vai trò và phân quyền chức năng."],
        ["rooms, amenities, room_amenities", "Quản lý phòng, tiện nghi và giá tiện nghi theo từng phòng."],
        ["tenants", "Lưu thông tin người thuê và phòng đang thuê."],
        ["contracts", "Lưu hợp đồng thuê phòng, thời hạn, tiền cọc và trạng thái."],
        ["invoices, invoice_items, payments", "Quản lý hóa đơn, chi tiết khoản thu và lịch sử thanh toán."],
        ["ai_price_training_samples, ai_price_models", "Lưu dữ liệu huấn luyện và mô hình AI gợi ý giá thuê."],
    ])

    add_heading(document, "6. Module Chatbot tư vấn dữ liệu RAG Word2Vec")
    document.add_paragraph(
        "Chatbot trong ORANGE được xây dựng để hỗ trợ người dùng tra cứu nhanh thông tin trong hệ thống. Khác với chatbot trả lời mẫu, "
        "module này lấy dữ liệu thật từ MySQL, biến dữ liệu thành kho tri thức, sau đó truy xuất các tài liệu liên quan nhất trước khi tạo câu trả lời."
    )
    add_heading(document, "6.1. Quy trình xử lý", level=2)
    add_numbered(document, [
        "Người dùng nhập câu hỏi tại module Chatbot tư vấn.",
        "Frontend gửi câu hỏi tới API POST /api/chatbot/ask.",
        "Backend đọc dữ liệu phòng, người thuê, hợp đồng, hóa đơn và quy trình nghiệp vụ từ MySQL.",
        "Mỗi bản ghi được chuyển thành một tài liệu ngắn trong kho tri thức.",
        "Hệ thống tách từ câu hỏi và tài liệu, chuẩn hóa tiếng Việt không dấu để tăng khả năng so khớp.",
        "Word2Vec nội bộ tạo vector từ dựa trên ngữ cảnh xuất hiện của các từ trong kho dữ liệu.",
        "Câu hỏi và tài liệu được biểu diễn bằng vector trung bình.",
        "Hệ thống dùng cosine similarity để xếp hạng tài liệu liên quan.",
        "Backend tạo câu trả lời dựa trên dữ liệu truy xuất và trả về kèm danh sách nguồn."
    ])

    add_heading(document, "6.2. API chatbot", level=2)
    document.add_paragraph("Endpoint:")
    document.add_paragraph("POST http://localhost:4000/api/chatbot/ask")
    document.add_paragraph("Body JSON:")
    document.add_paragraph('{"question": "Thông tin phòng P101"}')
    document.add_paragraph("Kết quả gồm answer, sources và retrieval. Trường sources giúp chứng minh chatbot có truy xuất dữ liệu thay vì trả lời tùy ý.")

    add_heading(document, "6.3. Ví dụ câu hỏi demo", level=2)
    add_bullets(document, [
        "Phòng nào đang trống?",
        "Thông tin phòng P101",
        "Hóa đơn nào chưa thanh toán?",
        "Hợp đồng nào đang hiệu lực?",
        "Người thuê phòng P101 là ai?",
        "AI gợi ý giá thuê dựa vào dữ liệu nào?",
        "Quy trình lập hóa đơn như thế nào?"
    ])

    add_heading(document, "7. Triển khai thực tế")
    document.add_paragraph(
        "Hệ thống đã được đóng gói thành bộ cài để có thể triển khai trên máy khác. Bộ cài bao gồm ứng dụng ORANGE, mã nguồn, runtime Node.js, "
        "script cài đặt, script chạy, script dừng, file SQL và hướng dẫn sử dụng. Máy triển khai cần cài MySQL Server."
    )
    add_table(document, ["File", "Mục đích"], [
        ["CAI_DAT_ORANGE.cmd", "Tạo file cấu hình, tạo database orange_rental và nạp dữ liệu mẫu."],
        ["CHAY_ORANGE.cmd", "Chạy backend ORANGE ở chế độ nền và mở trình duyệt."],
        ["DUNG_ORANGE.cmd", "Dừng server ORANGE đang chạy trên cổng 4000."],
        ["HUONG_DAN_CAI_DAT_ORANGE.txt", "Hướng dẫn cài đặt trên máy khác."],
        ["schema.mysql.sql", "Định nghĩa cấu trúc cơ sở dữ liệu."],
        ["seed.mysql.sql", "Dữ liệu mẫu phục vụ demo."],
        ["migrate-rag-chatbot.sql", "Bổ sung quyền sử dụng chatbot RAG."],
    ])

    add_heading(document, "8. Kiểm thử")
    add_table(document, ["Kịch bản", "Kết quả mong đợi"], [
        ["Đăng nhập bằng nhanvien01", "Vào được hệ thống và thấy các module được phân quyền."],
        ["Hỏi chatbot: Thông tin phòng P101", "Chatbot trả trạng thái, diện tích, giá thuê, người thuê và tiện nghi."],
        ["Hỏi chatbot: Hóa đơn nào chưa thanh toán?", "Chatbot liệt kê hóa đơn chưa thanh toán hoặc tình trạng hóa đơn."],
        ["Tạo hóa đơn", "Hóa đơn mới xuất hiện ở danh sách ghi nhận thanh toán."],
        ["Xác nhận thanh toán", "Trạng thái hóa đơn đổi sang đã thanh toán và có ngày thanh toán."],
        ["Phân quyền rag:chat", "Tài khoản được cấp quyền mới nhìn thấy module Chatbot tư vấn."],
    ])

    add_heading(document, "9. Hình ảnh và biểu đồ minh họa")
    add_image_if_exists(document, ROOT / "UML_ACTIVITY_QUY_TRINH_CHO_THUE_PHONG.png", "Hình 1. Biểu đồ hoạt động quy trình cho thuê phòng")
    add_image_if_exists(document, ROOT / "UML_ACTIVITY_QUY_TRINH_LAP_HOA_DON_THANG.png", "Hình 2. Biểu đồ hoạt động quy trình lập hóa đơn tháng")
    add_image_if_exists(document, ROOT / "QUY_TRINH_CHO_THUE_PHONG.png", "Hình 3. Minh họa quy trình cho thuê phòng")

    add_heading(document, "10. Đánh giá kết quả")
    add_bullets(document, [
        "Ứng dụng ORANGE đã chạy được thực tế qua trình duyệt tại http://localhost:4000/.",
        "Dữ liệu nghiệp vụ được lưu trong MySQL, không còn chỉ là dữ liệu giả trên giao diện.",
        "Module Chatbot tư vấn có thể truy xuất dữ liệu thật và hiển thị nguồn liên quan.",
        "Bộ cài có thể mang sang máy khác, chỉ yêu cầu cài MySQL Server.",
        "Hệ thống có đủ tài liệu, mã nguồn, SQL và hướng dẫn demo phục vụ báo cáo."
    ])

    add_heading(document, "11. Kết luận")
    document.add_paragraph(
        "Chuyên đề 2 đã hoàn thiện phần triển khai thực tế của hệ thống ORANGE và bổ sung module Chatbot tư vấn dữ liệu dùng RAG Word2Vec. "
        "Kết quả đạt được là một hệ thống quản lý phòng trọ có cơ sở dữ liệu thật, có phân quyền, có bộ cài mang sang máy khác và có khả năng "
        "hỏi đáp dữ liệu bằng ngôn ngữ tự nhiên. Đây là nền tảng để tiếp tục mở rộng lên môi trường web server, bổ sung xác thực nâng cao, "
        "tích hợp mô hình ngôn ngữ lớn hoặc huấn luyện vector embedding chuyên sâu hơn trong các phiên bản sau."
    )

    document.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
