from pathlib import Path
from datetime import date
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).parent))
from create_graduation_report import (
    make_architecture,
    make_ai_pipeline,
    make_rag_pipeline,
    make_metrics,
    make_deployment,
)


ROOT = Path(r"D:\ORANGE")
OUT = Path(r"C:\Users\HUY\Downloads\BAO_CAO_ORANGE_THEO_FORM_20_70_80_TRANG.docx")
ORANGE = "F97316"
BLUE = "2563EB"
DARK = "172033"
MUTED = "667085"
LIGHT = "E8EEF5"


def font_run(run, size=14, bold=False, italic=False, color="000000"):
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    node = tc_pr.find(qn("w:shd"))
    if node is None:
        node = OxmlElement("w:shd")
        tc_pr.append(node)
    node.set(qn("w:fill"), fill)


def margins(cell, top=80, start=110, bottom=80, end=110):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for name, value in [("top", top), ("start", start), ("bottom", bottom), ("end", end)]:
        el = tc_mar.find(qn(f"w:{name}"))
        if el is None:
            el = OxmlElement(f"w:{name}")
            tc_mar.append(el)
        el.set(qn("w:w"), str(value))
        el.set(qn("w:type"), "dxa")


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    tr_pr.append(el)


def no_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def set_widths(table, widths):
    table.autofit = False
    for row in table.rows:
        for i, width in enumerate(widths):
            row.cells[i].width = Cm(width)
            margins(row.cells[i])
            row.cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Trang ")
    font_run(r, 10, color=MUTED)
    run = p.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, separate, text, end])
    font_run(run, 10, color=MUTED)


def configure(doc):
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.right_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.header_distance = Cm(1.27)
    section.footer_distance = Cm(1.27)
    page_number(section)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    normal.font.size = Pt(14)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(10)
    normal.paragraph_format.first_line_indent = Cm(1)

    for name, size, color, before, after in [
        ("Heading 1", 16, DARK, 18, 12),
        ("Heading 2", 15, BLUE, 14, 8),
        ("Heading 3", 14, DARK, 10, 6),
    ]:
        s = doc.styles[name]
        s.font.name = "Times New Roman"
        s._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        s._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.color.rgb = RGBColor.from_string(color)
        s.paragraph_format.space_before = Pt(before)
        s.paragraph_format.space_after = Pt(after)
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.first_line_indent = Cm(0)

    for name in ("List Bullet", "List Number"):
        s = doc.styles[name]
        s.font.name = "Times New Roman"
        s._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        s._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        s.font.size = Pt(14)
        s.paragraph_format.space_after = Pt(6)
        s.paragraph_format.line_spacing = 1.15


def body(doc, text, bold_lead=None):
    p = doc.add_paragraph()
    if bold_lead and text.startswith(bold_lead):
        a = p.add_run(bold_lead)
        font_run(a, 14, bold=True)
        b = p.add_run(text[len(bold_lead):])
        font_run(b, 14)
    else:
        r = p.add_run(text)
        font_run(r, 14)
    return p


def bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.first_line_indent = Cm(0)
        font_run(p.add_run(item), 14)


def numbers(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.paragraph_format.first_line_indent = Cm(0)
        font_run(p.add_run(item), 14)


def table(doc, headers, rows, widths, caption=None, size=11):
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.first_line_indent = Cm(0)
        font_run(p.add_run(caption), 12, italic=True, color=MUTED)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_widths(t, widths)
    repeat_header(t.rows[0])
    for i, h in enumerate(headers):
        t.cell(0, i).text = h
        shade(t.cell(0, i), LIGHT)
        t.cell(0, i).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        t.cell(0, i).paragraphs[0].paragraph_format.first_line_indent = Cm(0)
        for run in t.cell(0, i).paragraphs[0].runs:
            font_run(run, size, bold=True, color=DARK)
    for values in rows:
        row = t.add_row()
        no_split(row)
        for i, value in enumerate(values):
            row.cells[i].text = str(value)
            row.cells[i].paragraphs[0].paragraph_format.first_line_indent = Cm(0)
            for run in row.cells[i].paragraphs[0].runs:
                font_run(run, size)
    doc.add_paragraph()
    return t


def figure(doc, path, caption, width=15.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    shape = p.add_run().add_picture(str(path), width=Cm(width))
    shape._inline.docPr.set("descr", caption)
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.first_line_indent = Cm(0)
    font_run(cp.add_run(caption), 12, italic=True, color=MUTED)


def callout(doc, title, text):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_widths(t, [15.4])
    shade(t.cell(0, 0), "FFF7ED")
    no_split(t.rows[0])
    p = t.cell(0, 0).paragraphs[0]
    p.paragraph_format.first_line_indent = Cm(0)
    font_run(p.add_run(title + ": "), 13, bold=True, color=ORANGE)
    font_run(p.add_run(text), 13)
    doc.add_paragraph()


def title_page(doc):
    school = doc.add_table(rows=1, cols=2)
    school.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_widths(school, [7.7, 7.7])
    school.cell(0, 0).text = "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ\nTHÔNG TIN & TRUYỀN THÔNG\nKHOA CÔNG NGHỆ THÔNG TIN"
    school.cell(0, 1).text = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\nĐộc lập - Tự do - Hạnh phúc"
    for i in range(2):
        school.cell(0, i).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        school.cell(0, i).paragraphs[0].paragraph_format.first_line_indent = Cm(0)
        for run in school.cell(0, i).paragraphs[0].runs:
            font_run(run, 12, bold=True)

    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    logo = p.add_run().add_picture(str(ROOT / "build" / "orange-icon.png"), width=Cm(3))
    logo._inline.docPr.set("descr", "Logo quả cam của phần mềm ORANGE")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    font_run(p.add_run("BÁO CÁO ĐỒ ÁN TỐT NGHIỆP"), 21, bold=True, color=DARK)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    font_run(p.add_run("PHÁT TRIỂN HỆ THỐNG QUẢN LÝ PHÒNG TRỌ\nTÍCH HỢP AI GỢI Ý GIÁ THUÊ"), 19, bold=True, color=ORANGE)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    font_run(p.add_run("Sản phẩm: ORANGE phiên bản 2.0.14"), 14, bold=True, color=BLUE)
    for _ in range(3):
        doc.add_paragraph()
    info = doc.add_table(rows=4, cols=2)
    info.style = "Table Grid"
    info.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_widths(info, [5.0, 10.4])
    data = [
        ("Sinh viên thực hiện", "........................................................"),
        ("Mã sinh viên", "........................................................"),
        ("Giảng viên hướng dẫn", "........................................................"),
        ("Bộ môn phụ trách", "Công nghệ phần mềm"),
    ]
    for i, pair in enumerate(data):
        for j, value in enumerate(pair):
            info.cell(i, j).text = value
            info.cell(i, j).paragraphs[0].paragraph_format.first_line_indent = Cm(0)
            for run in info.cell(i, j).paragraphs[0].runs:
                font_run(run, 13, bold=(j == 0))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(30)
    font_run(p.add_run(f"Thái Nguyên, tháng {date.today().month} năm {date.today().year}"), 14, bold=True)
    doc.add_page_break()


def front_matter(doc):
    for heading, paragraphs in [
        ("LỜI CAM ĐOAN", [
            "Tôi cam đoan báo cáo này là kết quả nghiên cứu, phân tích và xây dựng hệ thống ORANGE trong quá trình thực hiện đồ án. Các nội dung về giao diện, backend, cơ sở dữ liệu, mô hình AI và chatbot RAG được mô tả dựa trên mã nguồn và sản phẩm chạy thực tế của phiên bản 2.0.14.",
            "Các tài liệu tham khảo được liệt kê ở cuối báo cáo. Bộ dữ liệu mở rộng dùng cho AI gợi ý giá thuê được ghi rõ là dữ liệu tổng hợp có kiểm soát, phục vụ mục đích nghiên cứu và demo; báo cáo không trình bày dữ liệu này như số liệu khảo sát thị trường độc lập."
        ]),
        ("LỜI CẢM ƠN", [
            "Trong quá trình thực hiện đề tài, tôi nhận được sự hướng dẫn về phương pháp khảo sát nghiệp vụ, phân tích hệ thống, thiết kế cơ sở dữ liệu và hoàn thiện sản phẩm phần mềm. Những góp ý này giúp hệ thống chuyển từ một bản giao diện minh họa thành sản phẩm có backend, MySQL, phân quyền, AI và bộ cài Windows.",
            "Tôi xin cảm ơn giảng viên hướng dẫn, các thầy cô trong khoa và những người đã hỗ trợ kiểm thử quy trình quản lý phòng trọ. Do thời gian và phạm vi đồ án có hạn, báo cáo khó tránh khỏi thiếu sót; tôi mong nhận được nhận xét để tiếp tục hoàn thiện sản phẩm."
        ]),
        ("TÓM TẮT ĐỒ ÁN", [
            "ORANGE là hệ thống quản lý phòng trọ hỗ trợ toàn bộ chu trình từ tạo phòng, quản lý tiện nghi, tiếp nhận người thuê, lập hợp đồng, gia hạn hoặc kết thúc hợp đồng, lập hóa đơn, xác nhận thanh toán đến thống kê doanh thu. Hệ thống có ba chức vụ gồm Nhân viên quản trị, Chủ trọ và Người thuê; mỗi tài khoản chỉ nhìn thấy module đã được phân.",
            "Frontend sử dụng HTML5, CSS3 và JavaScript theo mô hình ứng dụng một trang. Backend được xây dựng bằng Node.js HTTP Server, kết nối MySQL qua mysql2/promise. Sản phẩm chạy trên trình duyệt và được đóng gói thành ứng dụng Windows bằng Electron và NSIS.",
            "Module AI gợi ý giá thuê sử dụng Ridge Linear Regression với 7.280 mẫu và 14 thành phần vector. Model đang hoạt động đạt MAE khoảng 477.633 đồng, RMSE khoảng 609.105 đồng và R² bằng 0,9183 trên tập huấn luyện. Chatbot RAG tạo kho tri thức động từ dữ liệu phòng, người thuê, hợp đồng, hóa đơn và model AI; tài liệu được truy xuất bằng vector từ kiểu Word2Vec nội bộ kết hợp cosine similarity."
        ]),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        font_run(p.add_run(heading), 16, bold=True)
        for text in paragraphs:
            body(doc, text)
        doc.add_page_break()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    font_run(p.add_run("MỤC LỤC"), 16, bold=True)
    toc = [
        ("Chương 1", "Khảo sát thực tế và phân tích nghiệp vụ"),
        ("Chương 2", "Phân tích hệ thống và thiết kế giải pháp"),
        ("Chương 3", "Giới thiệu công nghệ"),
        ("Chương 4", "Sản phẩm phần mềm"),
        ("Kết luận", "Kết quả, hạn chế và hướng phát triển"),
        ("Phụ lục", "API, cơ sở dữ liệu, kiểm thử và kịch bản demo"),
    ]
    table(doc, ["Phần", "Nội dung"], toc, [3.5, 11.9], size=13)
    body(doc, "Lưu ý: Các tiêu đề trong tài liệu sử dụng Heading 1, Heading 2 và Heading 3. Khi hoàn thiện thông tin sinh viên, có thể chèn mục lục tự động trong Microsoft Word bằng References → Table of Contents.")
    doc.add_page_break()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    font_run(p.add_run("DANH MỤC TỪ VIẾT TẮT"), 16, bold=True)
    table(doc, ["Từ viết tắt", "Giải thích"], [
        ("AI", "Artificial Intelligence - Trí tuệ nhân tạo"),
        ("API", "Application Programming Interface"),
        ("CRUD", "Create, Read, Update, Delete"),
        ("DBMS", "Database Management System"),
        ("MAE", "Mean Absolute Error"),
        ("RMSE", "Root Mean Squared Error"),
        ("R²", "Hệ số xác định"),
        ("RAG", "Retrieval-Augmented Generation"),
        ("REST", "Representational State Transfer"),
        ("RBAC", "Role-Based Access Control"),
        ("SPA", "Single Page Application"),
        ("PWA", "Progressive Web App"),
        ("UML", "Unified Modeling Language"),
    ], [3.5, 11.9], size=12)
    doc.add_page_break()


FEATURES = [
    {
        "code": "F01", "name": "Đăng nhập và quản lý phiên",
        "actors": "Tất cả người dùng",
        "input": "Tên đăng nhập, mật khẩu",
        "process": "Frontend gửi POST /api/auth/login. Backend tìm user đang active, xác minh password_hash, tạo token ngẫu nhiên và trả thông tin quyền.",
        "rules": "Không chọn vai trò tại màn hình đăng nhập; vai trò lấy từ tài khoản. Tài khoản sai hoặc bị khóa không được tạo phiên.",
        "output": "Token Bearer, hồ sơ người dùng và danh sách permissions."
    },
    {
        "code": "F02", "name": "Quản lý phòng",
        "actors": "Nhân viên quản trị, Chủ trọ hoặc tài khoản được cấp quyền",
        "input": "Mã phòng, diện tích, giá thuê, điện, nước, thời hạn, tiện nghi, người thuê và trạng thái",
        "process": "Tạo hoặc cập nhật rooms; đồng bộ danh sách amenities và room_amenities trong transaction.",
        "rules": "Mã phòng duy nhất; thời hạn 3-12 tháng; trạng thái gồm Trống, Đang thuê, Bảo trì.",
        "output": "Danh sách phòng cập nhật và dữ liệu phục vụ hợp đồng, hóa đơn, AI, RAG."
    },
    {
        "code": "F03", "name": "Quản lý người thuê",
        "actors": "Nhân viên quản trị, Chủ trọ",
        "input": "Họ tên, số điện thoại, phòng, liên hệ khẩn cấp",
        "process": "Tạo tenant_code, liên kết current_room_id nếu mã phòng tồn tại.",
        "rules": "Họ tên bắt buộc; một người thuê chỉ có một current_room_id tại một thời điểm.",
        "output": "Hồ sơ người thuê dùng cho hợp đồng và chatbot."
    },
    {
        "code": "F04", "name": "Tạo hợp đồng",
        "actors": "Người được cấp contracts:write",
        "input": "Phòng, người thuê, ngày bắt đầu, ngày kết thúc, tiền cọc",
        "process": "Khóa dữ liệu liên quan, kiểm tra chồng lấn, tạo hợp đồng và cập nhật phòng sang occupied.",
        "rules": "Ngày kết thúc lớn hơn ngày bắt đầu; cùng thời gian một phòng chỉ có một hợp đồng active/renewed.",
        "output": "Hợp đồng hiệu lực, phòng và người thuê được liên kết."
    },
    {
        "code": "F05", "name": "Gia hạn và kết thúc hợp đồng",
        "actors": "Người được cấp contracts:write",
        "input": "Mã hợp đồng, ngày kết thúc mới hoặc lệnh kết thúc",
        "process": "Gia hạn cập nhật end_date và status renewed; kết thúc cập nhật completed, giải phóng phòng.",
        "rules": "Ngày gia hạn phải sau ngày bắt đầu và không chồng hợp đồng khác.",
        "output": "Danh sách hợp đồng hiện hành và lịch sử hợp đồng."
    },
    {
        "code": "F06", "name": "Lập hóa đơn",
        "actors": "Người được cấp invoices:write",
        "input": "Hợp đồng, kỳ YYYY-MM, tiền thuê, điện nước và dịch vụ",
        "process": "Tìm hợp đồng hiệu lực, tính tổng, tạo invoice và hai invoice_items.",
        "rules": "Một hợp đồng chỉ có một hóa đơn cho mỗi kỳ.",
        "output": "Hóa đơn pending để theo dõi thanh toán."
    },
    {
        "code": "F07", "name": "Ghi nhận thanh toán",
        "actors": "Người được cấp payments:confirm",
        "input": "Mã hóa đơn cần xác nhận",
        "process": "Cập nhật invoice paid, payment_date; tạo bản ghi payments trong transaction.",
        "rules": "Chỉ hóa đơn tồn tại mới được xác nhận; không được tạo payment rời khỏi invoice.",
        "output": "Hóa đơn đã thanh toán, ngày thanh toán và lịch sử giao dịch."
    },
    {
        "code": "F08", "name": "Báo cáo doanh thu",
        "actors": "Người được cấp reports:read",
        "input": "Dữ liệu hóa đơn và thanh toán hiện có",
        "process": "Tổng hợp doanh thu đã thu, công nợ, số hóa đơn và dữ liệu theo kỳ.",
        "rules": "Doanh thu chỉ tính invoice có status paid.",
        "output": "Chỉ số tổng hợp và file CSV."
    },
    {
        "code": "F09", "name": "AI gợi ý giá thuê",
        "actors": "Người được cấp pricing:approve",
        "input": "Diện tích, tầng, số người, khu vực, nội thất, tiện nghi",
        "process": "Tải model active, chuẩn hóa vector, dự đoán, tính khoảng giá, confidence và factors.",
        "rules": "Nếu chưa có model, backend thử huấn luyện; nếu thất bại dùng công thức fallback.",
        "output": "Giá đề xuất, mức thấp-cao, độ tin cậy và yếu tố tác động."
    },
    {
        "code": "F10", "name": "Chatbot RAG",
        "actors": "Người được cấp rag:chat",
        "input": "Câu hỏi tiếng Việt",
        "process": "Tạo kho tri thức động, vector hóa, xếp hạng, nhận diện ý định và tổng hợp trả lời.",
        "rules": "Câu hỏi không được rỗng; kết quả trả nguồn liên quan.",
        "output": "Answer, sources và retrieval metadata."
    },
    {
        "code": "F11", "name": "Cài đặt hệ thống và phân quyền",
        "actors": "Tài khoản có system:manage",
        "input": "Thông tin tài khoản, chức vụ, permission",
        "process": "Tạo user, sửa username, xóa user, lưu user_permissions và permission_source.",
        "rules": "Username duy nhất; chức vụ gồm Nhân viên quản trị, Chủ trọ, Người thuê.",
        "output": "Danh sách tài khoản và menu tương ứng sau đăng nhập."
    },
    {
        "code": "F12", "name": "Tài khoản của tôi",
        "actors": "Mọi người dùng đã đăng nhập",
        "input": "Mật khẩu hiện tại, mật khẩu mới, xác nhận mật khẩu",
        "process": "Kiểm tra session và mật khẩu hiện tại, băm mật khẩu mới bằng scrypt.",
        "rules": "Chỉ thay đổi tài khoản của chính phiên đăng nhập.",
        "output": "Mật khẩu mới có hiệu lực cho lần đăng nhập tiếp theo."
    },
]


def chapter1(doc):
    doc.add_heading("CHƯƠNG 1. KHẢO SÁT THỰC TẾ VÀ PHÂN TÍCH NGHIỆP VỤ", level=1)
    doc.add_heading("1.1. Bối cảnh quản lý phòng trọ", level=2)
    body(doc, "Quản lý nhà trọ là bài toán tổng hợp giữa quản lý tài sản, khách hàng, hợp đồng và dòng tiền. Với quy mô nhỏ, chủ trọ có thể ghi chép bằng sổ hoặc bảng tính; tuy nhiên khi số phòng tăng, dữ liệu nhanh chóng bị phân tán. Thông tin người thuê nằm ở một nơi, chỉ số điện nước ở nơi khác, hợp đồng được lưu dưới dạng ảnh hoặc giấy, còn ngày thanh toán thường dựa vào trí nhớ.")
    body(doc, "Hệ quả phổ biến là khó xác định phòng đang trống, hợp đồng nào sắp hết hạn, hóa đơn nào quá hạn và doanh thu thực nhận trong tháng. Việc thay đổi người thuê hoặc điều chỉnh giá dịch vụ cũng dễ làm mất dấu lịch sử. Nếu có nhân viên hỗ trợ, chủ trọ khó giới hạn người nào được xem hoặc sửa dữ liệu nhạy cảm.")
    body(doc, "Khảo sát quy trình cho thấy ba nhóm dữ liệu luôn liên kết: phòng là tài sản trung tâm; người thuê và hợp đồng mô tả quyền sử dụng phòng theo thời gian; hóa đơn và thanh toán mô tả nghĩa vụ tài chính. Vì vậy, hệ thống cần bảo đảm tính nhất quán xuyên suốt thay vì xây từng chức năng tách biệt.")
    doc.add_heading("1.2. Hiện trạng và vấn đề", level=2)
    table(doc, ["Vấn đề", "Nguyên nhân", "Ảnh hưởng", "Giải pháp ORANGE"], [
        ("Không biết trạng thái phòng chính xác", "Ghi chép thủ công, cập nhật chậm", "Mất cơ hội cho thuê hoặc cho thuê trùng", "Bảng phòng và trạng thái tập trung"),
        ("Hợp đồng bị chồng thời gian", "Không có kiểm tra tự động", "Hai người thuê cùng một phòng", "Ràng buộc nghiệp vụ tại backend"),
        ("Bỏ sót hóa đơn/công nợ", "Theo dõi bằng tin nhắn, sổ", "Thất thoát doanh thu", "Hóa đơn theo kỳ và trạng thái"),
        ("Khó định giá phòng", "Dựa vào cảm tính", "Giá quá cao hoặc quá thấp", "AI gợi ý giá và khoảng tin cậy"),
        ("Không kiểm soát nhân viên", "Dùng chung tài khoản", "Rò rỉ hoặc sửa nhầm dữ liệu", "Tài khoản riêng và phân module"),
        ("Tra cứu chậm", "Dữ liệu nằm ở nhiều màn hình", "Tốn thời gian vận hành", "Chatbot RAG hỏi đáp dữ liệu"),
    ], [3.5, 3.7, 3.7, 4.5], "Bảng 1.1. Vấn đề thực tế và hướng giải quyết", 10)
    doc.add_heading("1.3. Mục tiêu nghiệp vụ", level=2)
    bullets(doc, [
        "Mỗi phòng có hồ sơ đầy đủ về diện tích, giá thuê, giá điện nước, tiện nghi, trạng thái và người phụ trách.",
        "Mỗi người thuê có hồ sơ liên hệ và được liên kết với phòng, hợp đồng và hóa đơn.",
        "Mỗi hợp đồng phản ánh đúng khoảng thời gian sử dụng phòng và không chồng lấn.",
        "Mỗi kỳ thu có hóa đơn duy nhất, trạng thái thanh toán rõ ràng và ngày thanh toán.",
        "Mỗi tài khoản chỉ truy cập module được cấp, đồng thời có thể tự đổi mật khẩu.",
        "AI hỗ trợ giá thuê và chatbot hỗ trợ truy vấn nhưng không thay thế quyết định cuối cùng của con người.",
    ])
    doc.add_heading("1.4. Phạm vi và đối tượng sử dụng", level=2)
    body(doc, "ORANGE hướng tới khu nhà trọ quy mô nhỏ và vừa, vận hành tại một máy tính hoặc mạng nội bộ có MySQL. Phiên bản hiện tại không xử lý đặt phòng trực tuyến, thanh toán ngân hàng tự động, chữ ký số hoặc quản lý nhiều chi nhánh độc lập. Những chức năng này được xem là hướng mở rộng.")
    table(doc, ["Tác nhân", "Mục tiêu", "Dữ liệu thường sử dụng"], [
        ("Nhân viên quản trị", "Vận hành và cấu hình hệ thống", "Tất cả module, tài khoản và quyền"),
        ("Chủ trọ", "Theo dõi tài sản, doanh thu và quyết định giá", "Phòng, hợp đồng, hóa đơn, báo cáo, AI"),
        ("Người thuê", "Tự tra cứu nghĩa vụ của bản thân", "Hợp đồng, hóa đơn, lịch sử thanh toán được cấp"),
    ], [3.5, 6.0, 5.9], "Bảng 1.2. Tác nhân của hệ thống", 11)
    doc.add_heading("1.5. Quy trình nghiệp vụ tổng quát", level=2)
    numbers(doc, [
        "Khởi tạo phòng, thiết lập giá thuê, giá điện nước, tiện nghi và thời hạn hợp đồng mặc định.",
        "Tiếp nhận thông tin khách thuê và tạo hồ sơ người thuê.",
        "Chọn phòng trống, xác định ngày bắt đầu - kết thúc và lập hợp đồng.",
        "Mỗi tháng chọn hợp đồng hiệu lực, nhập chi phí và lập hóa đơn.",
        "Theo dõi hóa đơn pending/overdue, xác nhận thanh toán và lưu ngày thanh toán.",
        "Khi hết hạn, gia hạn hoặc kết thúc hợp đồng; phòng được giải phóng khi hợp đồng hoàn thành.",
        "Theo dõi báo cáo doanh thu và sử dụng AI/RAG hỗ trợ quyết định.",
    ])
    doc.add_heading("1.6. Đặc tả chức năng", level=2)
    for feature in FEATURES:
        doc.add_heading(f"1.6.{FEATURES.index(feature)+1}. {feature['name']}", level=3)
        body(doc, f"{feature['code']} phục vụ {feature['actors']}. Dữ liệu đầu vào chính gồm {feature['input'].lower()}. Chức năng được thiết kế như một phần của chuỗi nghiệp vụ nên kết quả của thao tác này có thể trở thành dữ liệu đầu vào cho module tiếp theo.")
        body(doc, f"Luồng xử lý: {feature['process']} Quy tắc kiểm soát: {feature['rules']} Kết quả đầu ra: {feature['output']}")
        body(doc, "Về giao diện, người dùng thao tác qua form và bảng dữ liệu; sau khi lưu, frontend tải lại danh sách từ backend để tránh hiển thị trạng thái giả định. Khi xảy ra lỗi, backend trả thông báo cụ thể để giao diện giải thích nguyên nhân thay vì chỉ báo lỗi chung.")
    doc.add_heading("1.7. Yêu cầu phi chức năng", level=2)
    table(doc, ["Nhóm", "Yêu cầu", "Cách đáp ứng hiện tại"], [
        ("Hiệu năng", "Phản hồi nhanh với dữ liệu khu trọ nhỏ-vừa", "Connection pool, index MySQL, tải JSON"),
        ("Bảo mật", "Không lưu mật khẩu mới dạng rõ", "scrypt + salt + timingSafeEqual"),
        ("Khả dụng", "Chạy được web và Windows", "PWA, Electron, NSIS"),
        ("Dễ sử dụng", "Giao diện tiếng Việt, thao tác theo module", "Sidebar, form rõ đơn vị, trạng thái màu"),
        ("Toàn vẹn", "Không trùng mã/kỳ/chồng hợp đồng", "UNIQUE, CHECK, transaction, kiểm tra backend"),
        ("Bảo trì", "Mã nguồn tách frontend/backend/database", "Thư mục và lớp MysqlStore rõ ràng"),
        ("Mở rộng", "Có thể thay model hoặc triển khai server", "Model lưu DB, REST API độc lập giao diện"),
    ], [3.0, 6.0, 6.4], "Bảng 1.3. Yêu cầu phi chức năng", 11)
    doc.add_heading("1.8. Đánh giá tính khả thi", level=2)
    body(doc, "Về kỹ thuật, HTML/CSS/JavaScript, Node.js và MySQL đều phù hợp quy mô đồ án và có thể chạy trên máy tính cá nhân. Electron cho phép dùng lại frontend web để tạo ứng dụng Windows, giảm khối lượng phát triển. Phần AI dùng thuật toán hồi quy tuyến tính Ridge nên có thể tự triển khai bằng JavaScript mà không cần dịch vụ đám mây.")
    body(doc, "Về vận hành, người dùng chỉ cần MySQL và bộ cài ORANGE. Màn hình cấu hình database hỗ trợ nhập host, port, user, password và khởi tạo schema. Về kinh tế, hệ thống sử dụng công nghệ mã nguồn mở, không phát sinh phí API cho chatbot hoặc model giá trong phiên bản hiện tại.")
    body(doc, "Rủi ro chính nằm ở chất lượng dữ liệu AI và bảo mật khi triển khai qua Internet. Báo cáo vì thế phân biệt rõ dữ liệu tổng hợp với dữ liệu thị trường và đề xuất HTTPS, JWT, audit log, backup cùng tập kiểm thử độc lập trong giai đoạn nâng cấp.")


def chapter2(doc):
    arch = make_architecture()
    ai = make_ai_pipeline()
    rag = make_rag_pipeline()
    deploy = make_deployment()
    doc.add_page_break()
    doc.add_heading("CHƯƠNG 2. PHÂN TÍCH HỆ THỐNG VÀ THIẾT KẾ GIẢI PHÁP", level=1)
    doc.add_heading("2.1. Kiến trúc tổng thể", level=2)
    figure(doc, arch, "Hình 2.1. Kiến trúc tổng thể hệ thống ORANGE")
    body(doc, "ORANGE sử dụng kiến trúc ba lớp. Lớp giao diện trình bày dữ liệu và thu nhận thao tác; lớp dịch vụ xử lý HTTP, validate và điều phối nghiệp vụ; lớp dữ liệu truy vấn MySQL. Hai khối AI được đặt trong backend để dùng chung dữ liệu và dễ đóng gói trong ứng dụng Windows.")
    body(doc, "Giải pháp này tách trách nhiệm tương đối rõ: frontend không truy cập MySQL trực tiếp; server không phụ thuộc trình duyệt; schema dữ liệu không chứa logic hiển thị. Nhờ đó, có thể thay giao diện hoặc triển khai backend trên máy chủ mà không viết lại toàn bộ nghiệp vụ.")
    doc.add_heading("2.2. Phân rã module", level=2)
    table(doc, ["Module", "Permission", "Bảng chính", "API chính"], [
        ("Phòng", "rooms:read / rooms:write", "rooms, amenities, room_amenities", "/api/rooms"),
        ("Người thuê", "tenants:write", "tenants", "/api/tenants"),
        ("Hợp đồng", "contracts:write / self:contracts", "contracts", "/api/contracts"),
        ("Hóa đơn", "invoices:write / self:invoices", "invoices, invoice_items", "/api/invoices"),
        ("Thanh toán", "payments:confirm / self:payment-history", "payments", "/confirm-payment"),
        ("Báo cáo", "reports:read", "invoices, payments", "/api/reports/revenue"),
        ("AI giá", "pricing:approve", "ai_price_* và price_suggestions", "/api/price-suggestions"),
        ("RAG", "rag:chat", "Dữ liệu tổng hợp động", "/api/chatbot/ask"),
        ("Cài đặt", "system:manage", "users, roles, permissions", "/api/accounts"),
    ], [3.0, 4.2, 4.6, 3.6], "Bảng 2.1. Phân rã module", 9)
    doc.add_heading("2.3. Thiết kế use case", level=2)
    body(doc, "Use case tổng quát được tổ chức theo tác nhân và permission. Nhân viên quản trị có thể thực hiện mọi use case. Chủ trọ sử dụng các use case vận hành và AI nhưng không mặc định có quyền quản trị tài khoản. Người thuê sử dụng các use case tự phục vụ. Cơ chế permission tùy chỉnh cho phép thay đổi phạm vi này cho từng tài khoản.")
    table(doc, ["Use case", "Tác nhân", "Tiền điều kiện", "Hậu điều kiện"], [
        (f["name"], f["actors"], "Đã đăng nhập và có quyền phù hợp", f["output"]) for f in FEATURES
    ], [4.2, 3.6, 4.0, 3.6], "Bảng 2.2. Danh sách use case", 9)
    doc.add_heading("2.4. Mô tả chi tiết use case", level=2)
    for i, f in enumerate(FEATURES, start=1):
        doc.add_heading(f"2.4.{i}. UC{i:02d} - {f['name']}", level=3)
        table(doc, ["Thuộc tính", "Nội dung"], [
            ("Mục tiêu", f["output"]),
            ("Tác nhân", f["actors"]),
            ("Đầu vào", f["input"]),
            ("Luồng chính", f["process"]),
            ("Quy tắc", f["rules"]),
            ("Ngoại lệ", "Dữ liệu không hợp lệ, không đủ quyền, tài nguyên không tồn tại hoặc lỗi kết nối MySQL."),
        ], [3.2, 12.2], size=11)
        body(doc, "Use case được kiểm soát ở cả hai phía. Frontend ngăn thao tác thiếu trường và ẩn module không được cấp; backend vẫn kiểm tra điều kiện nghiệp vụ và quyền với các API nhạy cảm. Cách tiếp cận hai lớp giúp giảm lỗi thao tác nhưng không phụ thuộc vào frontend để bảo mật.")
    doc.add_heading("2.5. Thiết kế luồng xử lý", level=2)
    doc.add_heading("2.5.1. Luồng đăng nhập", level=3)
    numbers(doc, [
        "Người dùng nhập username và password; không chọn vai trò.",
        "Frontend gửi JSON tới POST /api/auth/login.",
        "Backend truy vấn users kết hợp roles với status active.",
        "verifyPassword kiểm tra dạng demo hoặc scrypt.",
        "Backend lấy permission theo role hoặc user_permissions.",
        "Token được sinh và trả cùng hồ sơ người dùng.",
        "Frontend ẩn module không thuộc permissions và mở màn hình đầu tiên có quyền.",
    ])
    doc.add_heading("2.5.2. Luồng tạo hợp đồng", level=3)
    numbers(doc, [
        "Frontend chỉ liệt kê phòng đang trống và người thuê hiện có.",
        "Người dùng chọn phòng, người thuê, ngày bắt đầu, kết thúc và tiền cọc.",
        "Backend mở transaction, khóa và đọc phòng.",
        "assertRoomContractAvailable kiểm tra mọi hợp đồng active/renewed giao nhau.",
        "Nếu chưa có tenant theo tên, backend tạo mã tenant mới.",
        "Hợp đồng được thêm, phòng chuyển occupied và tenant.current_room_id được cập nhật.",
        "Transaction commit; frontend tải lại phòng và danh sách hợp đồng.",
    ])
    doc.add_heading("2.5.3. Luồng lập hóa đơn và thanh toán", level=3)
    numbers(doc, [
        "Chọn hợp đồng hiệu lực và kỳ hóa đơn.",
        "Nhập chỉ số hoặc số lượng điện nước, phí dịch vụ và phát sinh.",
        "Frontend quy đổi theo đơn giá và gửi rent/utilities.",
        "Backend bảo đảm không trùng contract_id + billing_period.",
        "Invoice và invoice_items được tạo trong transaction.",
        "Khi thanh toán, invoice chuyển paid, lưu payment_date và thêm payments.",
        "Frontend mới cho phép in hóa đơn hoàn tất.",
    ])
    doc.add_heading("2.6. Thiết kế cơ sở dữ liệu", level=2)
    body(doc, "Database orange_rental sử dụng InnoDB, utf8mb4 và utf8mb4_unicode_ci. Thiết kế chuẩn hóa dữ liệu nhiều-nhiều bằng bảng liên kết room_amenities, role_permissions và user_permissions. Dữ liệu AI được đặt trong cùng database để việc khởi tạo, backup và demo đơn giản.")
    db_tables = [
        ("roles", "Vai trò hệ thống", "code, name, description", "1-n users; n-n permissions"),
        ("permissions", "Danh mục quyền", "code, name, module_name", "n-n roles/users"),
        ("role_permissions", "Quyền mặc định theo vai trò", "role_id, permission_id", "Bảng liên kết"),
        ("users", "Tài khoản", "user_code, full_name, username, password_hash, role_id", "Thuộc roles"),
        ("user_permissions", "Quyền tùy chỉnh", "user_id, permission_id, granted", "Bảng liên kết"),
        ("rooms", "Phòng trọ", "room_code, area_m2, prices, status, tenant_name", "Liên kết owner/manager"),
        ("amenities", "Danh mục tiện nghi", "name, default_price, is_active", "n-n rooms"),
        ("room_amenities", "Tiện nghi theo phòng", "room_id, amenity_id, price", "Bảng liên kết"),
        ("tenants", "Người thuê", "tenant_code, full_name, phone, current_room_id", "Liên kết rooms/users"),
        ("contracts", "Hợp đồng", "contract_code, room_id, tenant_id, dates, deposit, status", "Thuộc room/tenant"),
        ("invoices", "Hóa đơn", "invoice_code, contract_id, billing_period, amounts, status", "Thuộc contract/room/tenant"),
        ("invoice_items", "Dòng hóa đơn", "invoice_id, item_name, quantity, amount", "Thuộc invoices"),
        ("payments", "Thanh toán", "payment_code, invoice_id, amount, date, method", "Thuộc invoices"),
        ("ai_price_training_samples", "Mẫu huấn luyện", "features, observed_price, source", "Nguồn model"),
        ("ai_price_models", "Model giá thuê", "weights, means, scales, metrics, active", "Phiên bản model"),
        ("price_suggestions", "Lịch sử gợi ý", "input, suggested/low/high/confidence", "Có thể gắn room"),
        ("price_suggestion_factors", "Yếu tố giải thích", "suggestion_id, factor_name, factor_value", "Thuộc suggestion"),
        ("system_settings", "Cấu hình hệ thống", "setting_key, setting_value", "Độc lập"),
    ]
    table(doc, ["Bảng", "Mục đích", "Thuộc tính chính", "Quan hệ"], db_tables, [3.7, 4.1, 5.1, 2.5], "Bảng 2.3. Từ điển bảng dữ liệu", 9)
    doc.add_heading("2.7. Ràng buộc và toàn vẹn", level=2)
    bullets(doc, [
        "Mã nghiệp vụ và username có UNIQUE để ngăn trùng dữ liệu.",
        "Foreign key dùng RESTRICT cho dữ liệu tài chính/hợp đồng và SET NULL cho liên kết có thể mất.",
        "CHECK end_date > start_date và contract_term_months từ 3 đến 12.",
        "UNIQUE(contract_id, billing_period) ngăn hóa đơn trùng kỳ.",
        "Transaction bảo đảm thao tác nhiều bảng cùng thành công hoặc rollback.",
        "Chỉ mục đặt trên trạng thái phòng, trạng thái hóa đơn, kỳ, người thuê và ngày thanh toán.",
    ])
    doc.add_heading("2.8. Thiết kế REST API", level=2)
    endpoints = [
        ("POST", "/api/auth/login", "Công khai", "Đăng nhập"),
        ("PUT", "/api/auth/change-password", "Đã đăng nhập", "Đổi mật khẩu"),
        ("GET", "/api/rooms", "Theo module", "Danh sách phòng"),
        ("POST", "/api/rooms", "rooms:write", "Tạo phòng"),
        ("PUT", "/api/rooms/{code}", "rooms:write", "Sửa phòng"),
        ("DELETE", "/api/rooms/{code}", "rooms:delete", "Xóa phòng"),
        ("GET", "/api/tenants", "tenants:write", "Danh sách người thuê"),
        ("POST", "/api/tenants", "tenants:write", "Tạo người thuê"),
        ("GET", "/api/contracts", "contracts/self", "Hợp đồng hiện hành"),
        ("GET", "/api/contracts/history", "contracts/self", "Lịch sử hợp đồng"),
        ("POST", "/api/contracts", "contracts:write", "Tạo hợp đồng"),
        ("PUT", "/api/contracts/{code}/renew", "contracts:write", "Gia hạn"),
        ("PUT", "/api/contracts/{code}/terminate", "contracts:write", "Kết thúc"),
        ("GET", "/api/invoices", "invoices/self", "Danh sách hóa đơn"),
        ("POST", "/api/invoices", "invoices:write", "Lập hóa đơn"),
        ("PUT", "/api/invoices/{code}/confirm-payment", "payments:confirm", "Xác nhận thanh toán"),
        ("GET", "/api/accounts", "system:manage", "Danh sách tài khoản"),
        ("POST", "/api/accounts", "system:manage", "Tạo tài khoản"),
        ("PUT", "/api/accounts/{id}", "system:manage", "Sửa tài khoản"),
        ("DELETE", "/api/accounts/{id}", "system:manage", "Xóa tài khoản"),
        ("PUT", "/api/accounts/{id}/permissions", "system:manage", "Phân module"),
        ("GET", "/api/ai/price-model", "pricing:approve", "Trạng thái model"),
        ("POST", "/api/ai/price-model/train", "pricing:approve", "Huấn luyện"),
        ("POST", "/api/price-suggestions", "pricing:approve", "Dự đoán giá"),
        ("POST", "/api/chatbot/ask", "rag:chat", "Hỏi RAG"),
        ("GET", "/api/reports/revenue", "reports:read", "Doanh thu"),
    ]
    table(doc, ["Method", "Endpoint", "Quyền", "Mô tả"], endpoints, [2.0, 6.4, 3.3, 3.7], "Bảng 2.4. Thiết kế API", 9)
    doc.add_heading("2.9. Thiết kế frontend", level=2)
    body(doc, "Giao diện theo cấu trúc sidebar - topbar - content. Sidebar phản ánh module nghiệp vụ thay vì tổ chức theo loại dữ liệu kỹ thuật. Mỗi section có data-view-panel và được điều khiển bởi switchView. Form và bảng sử dụng chung lớp CSS để bảo đảm nhất quán.")
    table(doc, ["Nguyên tắc", "Biểu hiện trong ORANGE", "Lợi ích"], [
        ("Nhất quán", "Nút chính màu xanh, trạng thái dùng badge", "Giảm thời gian học"),
        ("Phản hồi", "Thông báo lỗi từ API và trạng thái lưu", "Người dùng hiểu kết quả"),
        ("Ngăn lỗi", "Danh sách phòng trống, validate form", "Giảm thao tác sai"),
        ("Đơn vị rõ ràng", "m², đồng, kWh, m³ cạnh ô nhập", "Không nhập lẫn định dạng"),
        ("Phân quyền", "Ẩn menu và panel không được cấp", "Giao diện gọn theo vai trò"),
        ("Responsive", "Grid chuyển một cột trên màn hình nhỏ", "Dùng được laptop và trình duyệt"),
    ], [3.0, 7.0, 5.4], "Bảng 2.5. Nguyên tắc thiết kế giao diện", 10)
    doc.add_heading("2.10. Thiết kế AI gợi ý giá", level=2)
    figure(doc, ai, "Hình 2.2. Quy trình AI gợi ý giá thuê")
    body(doc, "Mô hình nhận 14 thành phần vector, trong đó bias bằng 1; các biến số được chuẩn hóa; khu vực và nội thất được one-hot. Ridge Regression được chọn do dễ triển khai, giải thích hệ số và ổn định hơn hồi quy thường khi các biến tương quan.")
    doc.add_heading("2.11. Thiết kế chatbot RAG", level=2)
    figure(doc, rag, "Hình 2.3. Pipeline chatbot RAG")
    body(doc, "Kho tri thức không được lưu tĩnh mà tạo từ database ở mỗi lượt hỏi. Cách này phù hợp demo vì luôn lấy trạng thái mới nhất. Vector 48 chiều được tạo theo token và ngữ cảnh; cosine similarity kết hợp token overlap để xếp hạng.")
    doc.add_heading("2.12. Thiết kế bảo mật", level=2)
    table(doc, ["Mối đe dọa", "Biện pháp hiện tại", "Nâng cấp đề xuất"], [
        ("Lộ mật khẩu", "scrypt + salt, không đóng gói .env", "Secret manager, chính sách mật khẩu"),
        ("Truy cập trái phép", "Token phiên, permission và requireSystemManager", "JWT/refresh token, expiry"),
        ("SQL injection", "execute với tham số", "Schema validation và WAF"),
        ("Sửa dữ liệu nhầm", "Transaction và confirm", "Audit log, soft delete"),
        ("Mất dữ liệu", "Schema/seed có thể tái tạo", "Backup tự động và restore test"),
        ("Rò dữ liệu RAG", "Chạy cục bộ", "Lọc document theo user/tenant"),
    ], [3.3, 6.0, 6.1], "Bảng 2.6. Phân tích bảo mật", 10)
    doc.add_heading("2.13. Thiết kế triển khai", level=2)
    figure(doc, deploy, "Hình 2.4. Mô hình triển khai web và Windows")
    body(doc, "Frontend được backend phục vụ ở cùng origin nên không phát sinh cấu hình URL phức tạp. Electron khởi động backend trong ứng dụng, tự chọn cổng 4000 hoặc 4100-4105 và mở BrowserWindow. MySQL có thể chạy cùng máy hoặc trên máy chủ nội bộ.")


TECHS = [
    ("HTML5", "Định nghĩa cấu trúc semantic cho form, bảng, điều hướng và các màn hình. Việc dùng thuộc tính data-* giúp JavaScript xác định module, nút thao tác và đối tượng nghiệp vụ mà không phụ thuộc vào vị trí DOM.", "index.html chứa toàn bộ panel của SPA, form đăng nhập, quản lý phòng, hợp đồng, hóa đơn, AI, RAG và cài đặt."),
    ("CSS3", "CSS Grid, Flexbox, biến màu, media query và trạng thái hidden tạo giao diện responsive. Hệ thống dùng palette xanh - cam với nền sáng, phù hợp công cụ vận hành.", "styles.css quản lý giao diện web; desktop-app.css điều chỉnh khi chạy Electron."),
    ("JavaScript", "JavaScript điều khiển trạng thái ứng dụng, xử lý sự kiện, gọi Fetch API, chuẩn hóa dữ liệu và render HTML. Mã không cần bước build nên thuận tiện triển khai cục bộ.", "app.js chứa apiRequest, render*, refresh*, normalize* và các event listener."),
    ("Fetch API", "Fetch gửi và nhận JSON bất đồng bộ. Một hàm chung gắn Content-Type và Authorization Bearer token, đọc lỗi HTTP và chuyển thành Error.", "apiGet, apiPost, apiPut, apiDelete là wrapper cho apiRequest."),
    ("Node.js", "Node.js dùng event loop và I/O bất đồng bộ, phù hợp HTTP API và truy vấn database. Dự án sử dụng module http nguyên bản để minh họa routing mà không phụ thuộc framework.", "server.js phục vụ static frontend và route /api; mysql-store.js chứa nghiệp vụ."),
    ("mysql2/promise", "Thư viện hỗ trợ Promise, prepared execute và connection pool. Transaction được thực hiện bằng getConnection, beginTransaction, commit và rollback.", "config DB lấy từ .env; pool giới hạn kết nối; truy vấn dùng tham số."),
    ("MySQL", "MySQL lưu dữ liệu quan hệ, hỗ trợ InnoDB, foreign key, unique, check và index. utf8mb4 bảo đảm tiếng Việt.", "Database orange_rental gồm nhóm bảng tài khoản, phòng, hợp đồng, tài chính và AI."),
    ("Crypto scrypt", "scrypt là hàm dẫn xuất khóa tốn bộ nhớ, phù hợp băm mật khẩu. Salt ngẫu nhiên làm cùng mật khẩu tạo hash khác nhau.", "hashPassword lưu $scrypt$salt$key; verifyPassword dùng timingSafeEqual."),
    ("Electron", "Electron kết hợp Chromium và Node.js để đóng gói web thành desktop. Main process quản lý cửa sổ, cổng backend và cấu hình database.", "desktop-main.js khởi tạo database, server và BrowserWindow."),
    ("electron-builder/NSIS", "electron-builder đóng gói tài nguyên và sinh installer NSIS. Cấu hình tạo shortcut và cho chọn thư mục cài.", "ORANGE Setup 2.0.14.exe khoảng 79 MB."),
    ("Ridge Regression", "Ridge thêm phạt L2 vào hồi quy tuyến tính, giảm dao động hệ số khi đặc trưng tương quan. Thuật toán nhẹ và có thể giải bằng đại số tuyến tính.", "Model lưu weights, means, scales và metrics trong ai_price_models."),
    ("RAG/Vector từ", "RAG truy xuất tài liệu liên quan trước khi sinh câu trả lời. ORANGE dùng vector từ kiểu Word2Vec nội bộ và cosine similarity.", "Kho tri thức động gồm phòng, người thuê, hợp đồng, hóa đơn, AI và quy trình."),
]


def chapter3(doc):
    doc.add_page_break()
    doc.add_heading("CHƯƠNG 3. GIỚI THIỆU CÔNG NGHỆ", level=1)
    doc.add_heading("3.1. Tiêu chí lựa chọn", level=2)
    body(doc, "Công nghệ được chọn theo bốn tiêu chí: phù hợp yêu cầu sản phẩm, dễ trình bày trong đồ án, chạy được trên máy cá nhân và không phụ thuộc dịch vụ trả phí. Kiến trúc ưu tiên JavaScript xuyên suốt frontend, backend và desktop để giảm chi phí chuyển đổi ngôn ngữ.")
    body(doc, "Mặc dù đề cương ban đầu nêu định hướng ASP.NET Core và Entity Framework Core như chuẩn năng lực, sản phẩm ORANGE hiện thực backend bằng Node.js và mysql2/promise. Báo cáo trình bày trung thực công nghệ đang chạy và đối chiếu năng lực tương đương: REST API, thao tác ORM/query, transaction, validate, phân quyền và triển khai.")
    table(doc, ["Tiêu chí", "Yêu cầu", "Lựa chọn"], [
        ("Frontend", "Web responsive, dễ triển khai", "HTML, CSS, JavaScript"),
        ("Backend", "REST API, xử lý bất đồng bộ", "Node.js HTTP"),
        ("Cơ sở dữ liệu", "Quan hệ và transaction", "MySQL InnoDB"),
        ("Desktop", "Cài được Windows", "Electron + NSIS"),
        ("AI", "Chạy cục bộ và giải thích được", "Ridge Regression"),
        ("Chatbot", "Không cần API key", "RAG vector nội bộ"),
    ], [3.5, 6.0, 5.9], "Bảng 3.1. Tiêu chí lựa chọn công nghệ", 11)
    for i, (name, theory, applied) in enumerate(TECHS, start=1):
        doc.add_heading(f"3.{i+1}. {name}", level=2)
        body(doc, theory)
        body(doc, "Áp dụng trong ORANGE: " + applied)
        body(doc, "Đánh giá lựa chọn: công nghệ này đáp ứng phạm vi hiện tại và giúp sản phẩm chạy độc lập. Khi mở rộng quy mô, cần bổ sung kiểm thử tự động, quản lý cấu hình tập trung, quan sát hệ thống và quy trình cập nhật phiên bản.")
    doc.add_heading("3.14. So sánh phương án", level=2)
    table(doc, ["Thành phần", "Phương án hiện tại", "Phương án thay thế", "Nhận xét"], [
        ("Frontend", "Vanilla JS", "React/Vue", "Hiện tại nhẹ; framework tốt hơn khi UI lớn."),
        ("Backend", "Node http", "Express/NestJS/ASP.NET Core", "Hiện tại minh bạch; framework có middleware mạnh."),
        ("Data access", "mysql2 SQL", "ORM/EF Core/Prisma", "SQL kiểm soát rõ; ORM tăng năng suất."),
        ("Session", "Map trong RAM", "JWT/Redis", "RAM phù hợp demo; không phù hợp nhiều instance."),
        ("AI", "Ridge", "Random Forest/XGBoost", "Ridge dễ giải thích; mô hình cây có thể chính xác hơn."),
        ("RAG", "Vector nội bộ", "Embedding + vector DB + LLM", "Hiện tại offline; phương án mới hiểu ngữ nghĩa tốt hơn."),
    ], [3.0, 4.1, 4.2, 4.1], "Bảng 3.2. So sánh công nghệ", 10)
    doc.add_heading("3.15. Môi trường phát triển và chạy", level=2)
    table(doc, ["Thành phần", "Thông tin"], [
        ("Hệ điều hành phát triển", "Windows"),
        ("Node.js", "Tối thiểu 18; bộ dự án dùng runtime Node/Electron"),
        ("MySQL", "MySQL Community Server; database orange_rental"),
        ("Trình duyệt", "Chrome/Edge hoặc Chromium trong Electron"),
        ("IDE/Công cụ", "Trình soạn thảo mã, PowerShell, MySQL client"),
        ("Đóng gói", "Electron 31.7.7, electron-builder 24.13.3, NSIS x64"),
        ("Địa chỉ web", "http://localhost:4000 hoặc cổng dự phòng 4100-4105"),
    ], [5.0, 10.4], "Bảng 3.3. Môi trường thực thi", 12)


TESTS = [
    ("TC01", "Đăng nhập đúng quản trị", "orange_2.0.14 / 1", "Nhận token và toàn bộ module", "Đạt"),
    ("TC02", "Đăng nhập sai mật khẩu", "Mật khẩu không đúng", "HTTP 401", "Đạt"),
    ("TC03", "Đổi mật khẩu cá nhân", "Mật khẩu hiện tại và mới", "Đăng nhập lại bằng mật khẩu mới", "Đạt"),
    ("TC04", "Tạo phòng", "Mã mới và dữ liệu hợp lệ", "Phòng xuất hiện trong bảng", "Đạt"),
    ("TC05", "Tạo phòng trùng mã", "Mã đã tồn tại", "MySQL/API từ chối", "Đạt"),
    ("TC06", "Sửa trạng thái phòng", "Trống/Đang thuê/Bảo trì", "Trạng thái lưu đúng", "Đạt"),
    ("TC07", "Thêm tiện nghi tùy chỉnh", "Tên và giá", "Tiện nghi gắn phòng", "Đạt"),
    ("TC08", "Xóa phòng", "Phòng không bị ràng buộc", "Phòng bị xóa", "Đạt"),
    ("TC09", "Thêm người thuê", "Họ tên và liên hệ", "Tenant mới được tạo", "Đạt"),
    ("TC10", "Tạo hợp đồng hợp lệ", "Phòng trống, thời gian hợp lệ", "Hợp đồng active", "Đạt"),
    ("TC11", "Hợp đồng chồng lấn", "Cùng phòng, giao nhau", "Backend từ chối", "Đạt"),
    ("TC12", "Gia hạn hợp đồng", "Ngày kết thúc mới", "Status renewed", "Đạt"),
    ("TC13", "Kết thúc hợp đồng", "Mã hợp đồng", "Completed và phòng empty", "Đạt"),
    ("TC14", "Lập hóa đơn", "Kỳ, rent, utilities", "Invoice pending", "Đạt"),
    ("TC15", "Lập hóa đơn trùng kỳ", "Cùng hợp đồng/kỳ", "Không tạo bản ghi trùng", "Đạt"),
    ("TC16", "Xác nhận thanh toán", "Invoice pending", "Paid, payment_date, payment", "Đạt"),
    ("TC17", "In hóa đơn trước thanh toán", "Invoice pending", "Chỉ hiển thị nút xác nhận", "Đạt"),
    ("TC18", "Báo cáo doanh thu", "Dữ liệu paid/pending", "Tổng hợp đúng status", "Đạt"),
    ("TC19", "Tạo tài khoản", "Thông tin và chức vụ", "ID mới và username duy nhất", "Đạt"),
    ("TC20", "Sửa username", "Username mới", "Đăng nhập được bằng tên mới", "Đạt"),
    ("TC21", "Phân module", "Danh sách permissions", "Menu đổi theo quyền", "Đạt"),
    ("TC22", "Người thuê gọi API account", "Token người thuê", "HTTP 403", "Đạt"),
    ("TC23", "Huấn luyện AI", "7.280 mẫu", "Model mới active", "Đạt"),
    ("TC24", "Dự đoán giá", "Đặc trưng phòng", "Giá, low/high, confidence", "Đạt"),
    ("TC25", "Chatbot hỏi P101", "Câu hỏi có mã phòng", "Thông tin P101 và nguồn", "Đạt"),
    ("TC26", "Chatbot hỏi phòng trống", "Câu hỏi tiếng Việt", "Danh sách phòng empty", "Đạt"),
    ("TC27", "Chatbot hỏi hóa đơn", "Câu hỏi công nợ", "Tổng hợp pending/paid", "Đạt"),
    ("TC28", "Khởi động khi cổng 4000 bận", "Có ORANGE backend", "Tái sử dụng hoặc chọn cổng dự phòng", "Đạt"),
    ("TC29", "Sai cấu hình MySQL", "Password/host sai", "Hiện màn hình cấu hình/lỗi rõ", "Đạt"),
    ("TC30", "Cài bộ Windows", "ORANGE Setup", "Shortcut và app khởi động", "Đạt"),
]


def chapter4(doc):
    metrics = make_metrics()
    doc.add_page_break()
    doc.add_heading("CHƯƠNG 4. SẢN PHẨM PHẦN MỀM", level=1)
    doc.add_heading("4.1. Cấu trúc mã nguồn", level=2)
    table(doc, ["Thư mục/tệp", "Vai trò"], [
        ("rental_ai_frontend/index.html", "Cấu trúc các màn hình và form"),
        ("rental_ai_frontend/styles.css", "Hệ thống giao diện responsive"),
        ("rental_ai_frontend/app.js", "State, API client, render và sự kiện"),
        ("rental_ai_backend/server.js", "HTTP server, route REST và static files"),
        ("rental_ai_backend/database/mysql-store.js", "Nghiệp vụ, SQL, AI và RAG"),
        ("database/schema.mysql.sql", "Tạo database và bảng"),
        ("database/seed.mysql.sql", "Dữ liệu mặc định"),
        ("database/seed-expanded-ai-training.js", "Sinh 7.200 mẫu mở rộng"),
        ("desktop-main.js", "Main process Electron"),
        ("package.json", "Cấu hình phiên bản và electron-builder"),
        ("dist/ORANGE Setup 2.0.14.exe", "Bộ cài Windows"),
    ], [7.0, 8.4], "Bảng 4.1. Cấu trúc dự án", 11)
    doc.add_heading("4.2. Màn hình đăng nhập", level=2)
    body(doc, "Tên đăng nhập mặc định được tạo theo phiên bản, ví dụ orange_2.0.14, mật khẩu khởi tạo là 1. Người dùng không chọn vai trò; hệ thống xác định chức vụ và quyền từ database. Sau khi đăng nhập, currentUser và authToken được lưu trong bộ nhớ trang.")
    body(doc, "applyModulePermissions duyệt tất cả data-view và data-view-panel. Nếu không có bất kỳ permission yêu cầu nào, phần tử bị hidden. getFirstAccessibleView chọn màn hình đầu tiên người dùng được phép mở. Cách này bảo đảm người thuê không nhìn thấy module quản trị hoặc vận hành không được cấp.")
    doc.add_heading("4.3. Màn hình quản lý phòng", level=2)
    body(doc, "Bảng phòng hiển thị mã, diện tích, tiện nghi, trạng thái và thao tác. Bộ lọc trạng thái gồm Tất cả, Trống, Đang thuê, Bảo trì; ô tìm kiếm dùng chung cho mã phòng và người thuê. Mỗi phòng có nút Tùy chỉnh, Gợi ý giá và Xóa phòng.")
    body(doc, "Form phòng cho phép nhập mã, diện tích, giá thuê, điện, nước, thời hạn, chủ trọ, nhân viên phụ trách, người thuê và trạng thái. Danh sách tiện nghi mở khi nhấn, có checkbox, giá riêng và nút xóa. Người dùng có thể thêm tiện nghi mới ngay trong form.")
    doc.add_heading("4.4. Màn hình người thuê và hợp đồng", level=2)
    body(doc, "Người thuê được trình bày dưới dạng danh sách dễ quét. Form thêm người thuê ghi họ tên, số điện thoại, phòng và liên hệ khẩn cấp. Khi tạo hợp đồng, danh sách phòng chỉ lấy trạng thái Trống. Danh sách người thuê được tải từ API.")
    body(doc, "Màn hình gia hạn/kết thúc có bảng hợp đồng hiện hành và bảng lịch sử. Nhấp đúp vào một dòng mở chi tiết. Gia hạn yêu cầu ngày mới; kết thúc chuyển hợp đồng completed và giải phóng phòng. Lịch sử giúp truy vết mà không xóa dữ liệu.")
    doc.add_heading("4.5. Màn hình hóa đơn và thanh toán", level=2)
    body(doc, "Form hóa đơn chọn hợp đồng và kỳ, nhập điện, nước, dịch vụ. Frontend tính utilityTotal từ số lượng và đơn giá hiện hành trước khi gửi. Sau khi tạo, hóa đơn xuất hiện trong bảng lịch sử. Nút hành động ban đầu là Xác nhận thanh toán; chỉ khi paid mới đổi thành In hóa đơn.")
    body(doc, "Module Ghi nhận thanh toán sử dụng cùng dữ liệu hóa đơn, nhờ đó hóa đơn tạo ở module khác tự xuất hiện. Trạng thái pending, partial, paid, overdue được chuẩn hóa thành badge. Ngày thanh toán được hiển thị trong lịch sử và báo cáo.")
    doc.add_heading("4.6. Cài đặt hệ thống", level=2)
    body(doc, "Quản trị có thể tạo tài khoản với họ tên, căn cước, điện thoại, username, mật khẩu ban đầu và một trong ba chức vụ. Mỗi tài khoản có user_code tự tăng. Khi chọn dòng tài khoản, giao diện mở form chỉnh sửa tên hiển thị, username, số điện thoại và ma trận phân chức năng.")
    body(doc, "API danh sách, tạo, sửa, xóa và permission đều gọi requireSystemManager. Người thuê thử truy cập endpoint này nhận 403. Mục Tài khoản của tôi luôn hiển thị sau đăng nhập và cho phép mỗi người tự đổi mật khẩu theo ý muốn.")
    doc.add_heading("4.7. Triển khai AI gợi ý giá", level=2)
    body(doc, "Bảng ai_price_training_samples hiện có 7.280 dòng. Script mở rộng tạo 7.200 tổ hợp từ 5 thị trường, 3 mức nội thất, 16 mức diện tích, 6 tầng và 5 hồ sơ nhu cầu. 80 mẫu còn lại đến từ seed ban đầu. Giá được sinh theo hàm có hệ số khu vực, diện tích, nội thất, người, tiện nghi, tầng, nhu cầu và nhiễu xác định.")
    body(doc, "Vector model gồm bias, diện tích, tầng, số người tối đa, bốn biến khu vực, hai biến nội thất, ba tiện nghi và số lượng tiện nghi. getFeatureStats tính mean và standard deviation; standardizeVector tạo z-score. trainRidgeRegression xây XᵀX, Xᵀy, cộng lambda 0,35 vào đường chéo và giải bằng Gauss-Jordan.")
    figure(doc, metrics, "Hình 4.1. Kết quả model PM-001")
    table(doc, ["Chỉ số", "Giá trị", "Ý nghĩa"], [
        ("Training rows", "7.280", "Số mẫu được đưa vào huấn luyện"),
        ("MAE", "477.633,27 đồng", "Sai số tuyệt đối trung bình"),
        ("RMSE", "609.104,55 đồng", "Nhạy hơn với sai số lớn"),
        ("R²", "0,9183", "Giải thích 91,83% biến thiên trên tập huấn luyện"),
    ], [4.0, 4.5, 6.9], "Bảng 4.2. Chỉ số model AI", 11)
    callout(doc, "Giới hạn đánh giá", "Các chỉ số hiện tính trên tập dùng huấn luyện và dữ liệu mở rộng mang tính tổng hợp. Khi triển khai thật phải tách train/validation/test, thu thập dữ liệu thị trường hợp pháp và theo dõi drift.")
    doc.add_heading("4.8. Suy luận và giải thích giá", level=2)
    body(doc, "predictPrice tải model active. Nếu không có model, hệ thống thử huấn luyện; nếu vẫn không được mới dùng công thức fallback. Giá dự đoán được giới hạn tối thiểu 1.000.000 đồng và làm tròn 10.000 đồng. Spread là giá trị lớn hơn giữa 150.000 đồng và RMSE.")
    body(doc, "Confidence kết hợp R² và tỷ lệ RMSE/giá rồi giới hạn 60-94%. Đóng góp của mỗi feature bằng giá trị chuẩn hóa nhân trọng số. Các đóng góp được gom thành Diện tích, Khu vực, Tầng, Số người, Nội thất và Tiện nghi để người dùng hiểu lý do model đề xuất.")
    doc.add_heading("4.9. Triển khai chatbot RAG", level=2)
    body(doc, "buildRagKnowledgeBase đọc phòng, người thuê, hợp đồng hiện hành, lịch sử, hóa đơn và model AI. Mỗi đối tượng chuyển thành document văn bản. Hai document quy trình và hai document AI được bổ sung để chatbot trả lời cả dữ liệu lẫn cách hệ thống hoạt động.")
    body(doc, "Câu hỏi được chuẩn hóa tiếng Việt và tách token. buildWord2VecIndex tạo vector nền xác định 48 chiều cho vocabulary, sau đó cộng vector ngữ cảnh trong cửa sổ ±3 với hệ số 0,18. Điểm truy xuất bằng 72% cosine similarity và 28% token overlap, cộng intent boost theo mã phòng hoặc loại dữ liệu.")
    body(doc, "buildRagAnswer có các nhánh phòng cụ thể, phòng trống, hóa đơn/công nợ, hợp đồng, người thuê và giá. Nếu không khớp ý định, ba tài liệu có điểm cao nhất được trả về. Response luôn gồm answer, sources và retrieval để frontend trình bày nguồn.")
    doc.add_heading("4.10. Báo cáo và in ấn", level=2)
    body(doc, "Mẫu hợp đồng và hóa đơn được định nghĩa bằng HTML có placeholder. Người dùng có thể import mẫu, lưu vào localStorage và dùng cho các lần in tiếp theo. Nội dung in được ghép từ room, tenant, contract, invoice và currentUser. Chức năng xuất báo cáo doanh thu tạo CSV UTF-8.")
    doc.add_heading("4.11. Đóng gói ứng dụng Windows", level=2)
    body(doc, "desktop-main.js đọc cấu hình MySQL trong userData. Nếu chưa có, ứng dụng mở màn hình cấu hình. Tùy chọn khởi tạo database chạy schema, seed, cập nhật username mặc định theo app.getVersion và nạp 7.200 mẫu AI. Sau đó backend được require và BrowserWindow tải localhost.")
    body(doc, "resolveBackendPort kiểm tra ORANGE đang chạy ở 4000; nếu có thì tái sử dụng. Nếu cổng bị dịch vụ khác chiếm, ứng dụng thử 4100-4105. electron-builder đóng gói x64, asar tắt để backend và SQL có thể được đọc trực tiếp, NSIS tạo shortcut.")
    doc.add_heading("4.12. Kiểm thử sản phẩm", level=2)
    table(doc, ["Mã", "Kịch bản", "Dữ liệu", "Kết quả mong đợi", "KQ"], TESTS, [1.5, 4.2, 3.5, 5.1, 1.1], "Bảng 4.3. Danh sách ca kiểm thử", 8)
    doc.add_heading("4.13. Hướng dẫn triển khai", level=2)
    numbers(doc, [
        "Cài MySQL Community Server và xác nhận đăng nhập root hoặc tài khoản được cấp quyền tạo database.",
        "Chạy bộ cài ORANGE Setup 2.0.14.exe.",
        "Nhập DB_HOST, DB_PORT, DB_USER, DB_PASSWORD và chọn khởi tạo database nếu là lần đầu.",
        "Đăng nhập tài khoản mặc định orange_2.0.14, mật khẩu 1.",
        "Đổi mật khẩu trong Tài khoản của tôi và tạo tài khoản sử dụng thực tế.",
        "Kiểm tra dữ liệu phòng mẫu, model AI và chatbot.",
        "Nếu chạy web, khởi động backend và mở http://localhost:4000.",
    ])
    doc.add_heading("4.14. Kịch bản demo bảo vệ", level=2)
    numbers(doc, [
        "Đăng nhập quản trị và giới thiệu menu theo permission.",
        "Thêm một phòng, nhập tiện nghi và dùng nút Gợi ý giá.",
        "Thêm người thuê, tạo hợp đồng và chứng minh kiểm tra phòng trống.",
        "Lập hóa đơn, xác nhận thanh toán và in hóa đơn.",
        "Tạo tài khoản Người thuê, chỉ cấp module tự phục vụ, đăng nhập kiểm tra menu bị ẩn.",
        "Mở AI giá thuê, giải thích model, 7.280 mẫu, MAE, RMSE và R².",
        "Hỏi chatbot về phòng trống, P101 và hóa đơn chưa thanh toán.",
        "Giới thiệu bộ cài Windows và cấu hình MySQL.",
    ])
    doc.add_heading("4.15. Đánh giá sản phẩm", level=2)
    table(doc, ["Tiêu chí đề cương", "Minh chứng trong ORANGE", "Mức đáp ứng"], [
        ("Quản lý phòng trọ", "CRUD phòng, tiện nghi, trạng thái, giá", "Đầy đủ"),
        ("Quản lý người thuê", "Hồ sơ và liên kết phòng", "Đầy đủ"),
        ("Quản lý hợp đồng", "Tạo, gia hạn, kết thúc, lịch sử, chống chồng", "Đầy đủ"),
        ("Quản lý thanh toán", "Hóa đơn, payment, ngày thanh toán, in", "Đầy đủ"),
        ("Báo cáo doanh thu", "Tổng hợp và CSV", "Đáp ứng"),
        ("Responsive frontend", "Web SPA và desktop Electron", "Đáp ứng"),
        ("AI gợi ý giá", "Huấn luyện, model, metrics, factors", "Đầy đủ ở mức đồ án"),
        ("Triển khai", "Web localhost và bộ cài NSIS", "Đáp ứng"),
    ], [4.5, 7.5, 3.4], "Bảng 4.4. Đối chiếu yêu cầu sản phẩm", 10)


def conclusion_and_appendix(doc):
    doc.add_page_break()
    doc.add_heading("KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", level=1)
    body(doc, "Đồ án đã xây dựng được hệ thống ORANGE có đầy đủ frontend, backend và cơ sở dữ liệu MySQL. Sản phẩm bao phủ chuỗi nghiệp vụ quan trọng của nhà trọ, có phân quyền theo tài khoản, lưu mật khẩu bằng scrypt và chạy được dưới dạng web hoặc ứng dụng Windows.")
    body(doc, "Phần AI không đứng tách rời mà tham gia trực tiếp vào quyết định giá phòng. Model được huấn luyện, đánh giá, lưu phiên bản và giải thích yếu tố. Chatbot RAG khai thác dữ liệu vận hành bằng câu hỏi tiếng Việt, chạy cục bộ và trả nguồn liên quan.")
    doc.add_heading("Kết quả đạt được", level=2)
    bullets(doc, [
        "Hoàn thiện 12 nhóm chức năng nghiệp vụ và tài khoản.",
        "Thiết kế database có khóa ngoại, transaction, unique, check và index.",
        "Xây dựng REST API JSON và giao diện responsive.",
        "Huấn luyện model Ridge từ 7.280 mẫu và lưu model trong MySQL.",
        "Xây dựng RAG cục bộ dựa trên kho tri thức động.",
        "Đóng gói bộ cài ORANGE 2.0.14 cho Windows.",
    ])
    doc.add_heading("Hạn chế", level=2)
    bullets(doc, [
        "Session lưu RAM, chưa có thời hạn và refresh token.",
        "Một số API nghiệp vụ cần kiểm tra permission backend chi tiết hơn.",
        "Dữ liệu AI tổng hợp và metrics chưa dựa trên tập kiểm thử độc lập.",
        "RAG chưa dùng embedding tiếng Việt pretrained hoặc LLM.",
        "Chưa có audit log, backup tự động, CI/CD và kiểm thử tải.",
    ])
    doc.add_heading("Hướng phát triển", level=2)
    numbers(doc, [
        "Nâng cấp backend bằng Express/NestJS hoặc ASP.NET Core với middleware xác thực và schema validation.",
        "Triển khai JWT/refresh token, rate limiting, audit log và HTTPS.",
        "Thu thập dữ liệu giá thuê thực tế theo khu vực và thời gian, tuân thủ điều khoản nguồn.",
        "Tách train/validation/test, cross-validation và so sánh Ridge với mô hình cây tăng cường.",
        "Dùng embedding tiếng Việt, vector database và LLM có kiểm soát cho RAG.",
        "Lọc dữ liệu RAG theo quyền để người thuê chỉ xem dữ liệu bản thân.",
        "Triển khai MySQL/backend trên server, bổ sung backup, monitoring và cập nhật tự động.",
    ])
    doc.add_heading("TÀI LIỆU THAM KHẢO", level=1)
    numbers(doc, [
        "Node.js Documentation, HTTP module, https://nodejs.org/docs/latest/api/http.html.",
        "MySQL Reference Manual, https://dev.mysql.com/doc/refman/en/.",
        "Electron Documentation, https://www.electronjs.org/docs/latest/.",
        "MDN Web Docs, Fetch API, https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API.",
        "Hoerl, A. E. và Kennard, R. W. (1970), Ridge Regression: Biased Estimation for Nonorthogonal Problems.",
        "Mikolov, T. và cộng sự (2013), Efficient Estimation of Word Representations in Vector Space.",
        "Lewis, P. và cộng sự (2020), Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.",
        "Mã nguồn ORANGE 2.0.14 tại D:\\ORANGE, truy cập ngày 19/06/2026.",
    ])

    doc.add_page_break()
    doc.add_heading("PHỤ LỤC A. CẤU HÌNH VÀ LỆNH CHẠY", level=1)
    table(doc, ["Biến", "Ví dụ", "Ý nghĩa"], [
        ("PORT", "4000", "Cổng backend"),
        ("DB_HOST", "localhost", "Máy chủ MySQL"),
        ("DB_PORT", "3306", "Cổng MySQL"),
        ("DB_USER", "root", "Tài khoản database"),
        ("DB_PASSWORD", "********", "Mật khẩu MySQL"),
        ("DB_NAME", "orange_rental", "Tên database"),
        ("DB_CONNECTION_LIMIT", "10", "Giới hạn pool"),
    ], [4.0, 4.5, 6.9], size=11)
    body(doc, "Lệnh khởi tạo database: node database/init-database.js. Lệnh chạy backend: node server.js. Lệnh chạy desktop trong môi trường phát triển: npm run desktop. Lệnh đóng gói: npm run dist.")

    doc.add_heading("PHỤ LỤC B. MÃ QUYỀN CHỨC NĂNG", level=1)
    permissions = [
        ("rooms:read", "Xem phòng"), ("rooms:write", "Tạo và sửa phòng"), ("rooms:delete", "Xóa phòng"),
        ("tenants:write", "Quản lý người thuê"), ("contracts:write", "Quản lý hợp đồng"),
        ("invoices:write", "Lập hóa đơn"), ("payments:confirm", "Xác nhận thanh toán"),
        ("reports:read", "Báo cáo doanh thu"), ("pricing:approve", "AI giá thuê"),
        ("rag:chat", "Chatbot RAG"), ("system:manage", "Cài đặt hệ thống"),
        ("self:contracts", "Hợp đồng bản thân"), ("self:invoices", "Hóa đơn bản thân"),
        ("self:payment-history", "Lịch sử thanh toán bản thân"),
    ]
    table(doc, ["Permission", "Mô tả"], permissions, [6.0, 9.4], size=11)

    doc.add_heading("PHỤ LỤC C. DỮ LIỆU MẪU AI", level=1)
    body(doc, "Script seed-expanded-ai-training.js tạo dữ liệu theo tích Descartes của các nhóm. Tổng số: 5 khu vực × 3 mức nội thất × 16 diện tích × 6 tầng × 5 hồ sơ nhu cầu = 7.200 mẫu.")
    table(doc, ["Nhóm", "Giá trị"], [
        ("Khu vực", "hanoi_student, hanoi_central, hanoi_suburban, hcm_central, hcm_outer"),
        ("Nội thất", "basic, full, premium"),
        ("Diện tích", "10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 34, 38, 42, 46, 50 m²"),
        ("Tầng", "1 đến 6"),
        ("Nhu cầu", "standard, good_access, quiet_alley, near_school, older_building"),
        ("Nguồn", "large_training_demo_2026"),
    ], [4.0, 11.4], size=11)

    doc.add_heading("PHỤ LỤC D. CHECKLIST BẢO VỆ", level=1)
    table(doc, ["STT", "Nội dung chuẩn bị", "Trạng thái"], [
        ("1", "MySQL đang chạy và kết nối được", "□"),
        ("2", "Backend health trả ok", "□"),
        ("3", "Đăng nhập quản trị được", "□"),
        ("4", "Có phòng trống để tạo hợp đồng", "□"),
        ("5", "Có hóa đơn pending để demo thanh toán", "□"),
        ("6", "Model AI active và có metrics", "□"),
        ("7", "Chatbot trả nguồn", "□"),
        ("8", "Bộ cài và file code có trong Downloads", "□"),
        ("9", "Báo cáo đã điền tên sinh viên/GVHD", "□"),
        ("10", "Slide và kịch bản demo đã luyện tập", "□"),
    ], [1.5, 11.8, 2.1], size=11)


DB_DETAILS = [
    ("roles", [
        ("id", "BIGINT", "Khóa chính tự tăng"),
        ("code", "VARCHAR(50)", "Mã vai trò duy nhất"),
        ("name", "VARCHAR(100)", "Tên chức vụ hiển thị"),
        ("description", "VARCHAR(255)", "Mô tả phạm vi"),
        ("created_at/updated_at", "DATETIME", "Thời điểm tạo và cập nhật"),
    ]),
    ("permissions", [
        ("id", "BIGINT", "Khóa chính"),
        ("code", "VARCHAR(80)", "Mã quyền duy nhất dạng module:action"),
        ("name", "VARCHAR(150)", "Tên quyền"),
        ("module_name", "VARCHAR(80)", "Nhóm module"),
    ]),
    ("users", [
        ("user_code", "VARCHAR(20)", "Mã nghiệp vụ Uxxx"),
        ("full_name", "VARCHAR(150)", "Họ tên người dùng"),
        ("citizen_id", "VARCHAR(20)", "Căn cước, có UNIQUE"),
        ("phone", "VARCHAR(20)", "Số điện thoại"),
        ("username", "VARCHAR(80)", "Tên đăng nhập duy nhất"),
        ("password_hash", "VARCHAR(255)", "Hash scrypt hoặc demo seed"),
        ("role_id", "BIGINT", "Khóa ngoại roles"),
        ("permission_source", "ENUM", "role hoặc custom"),
        ("status", "ENUM", "active hoặc locked"),
    ]),
    ("user_permissions", [
        ("user_id", "BIGINT", "Khóa ngoại users"),
        ("permission_id", "BIGINT", "Khóa ngoại permissions"),
        ("granted", "BOOLEAN", "Trạng thái cấp quyền"),
    ]),
    ("rooms", [
        ("room_code", "VARCHAR(30)", "Mã phòng duy nhất"),
        ("area_m2", "DECIMAL", "Diện tích"),
        ("rent_price", "DECIMAL", "Giá thuê"),
        ("electric_price", "DECIMAL", "Đơn giá điện"),
        ("water_price", "DECIMAL", "Đơn giá nước"),
        ("contract_term_months", "TINYINT", "Thời hạn 3-12 tháng"),
        ("owner_user_id", "BIGINT", "Chủ trọ"),
        ("manager_user_id", "BIGINT", "Người phụ trách"),
        ("tenant_name", "VARCHAR(150)", "Tên người thuê hiển thị"),
        ("status", "ENUM", "empty/occupied/maintenance"),
    ]),
    ("amenities", [
        ("name", "VARCHAR(120)", "Tên tiện nghi duy nhất"),
        ("default_price", "DECIMAL", "Giá mặc định"),
        ("is_active", "BOOLEAN", "Có còn sử dụng"),
    ]),
    ("room_amenities", [
        ("room_id", "BIGINT", "Phòng"),
        ("amenity_id", "BIGINT", "Tiện nghi"),
        ("price", "DECIMAL", "Giá riêng tại phòng"),
    ]),
    ("tenants", [
        ("tenant_code", "VARCHAR(20)", "Mã Txxx"),
        ("full_name", "VARCHAR(150)", "Họ tên"),
        ("citizen_id", "VARCHAR(20)", "Căn cước"),
        ("phone", "VARCHAR(20)", "Điện thoại"),
        ("emergency_contact", "VARCHAR(150)", "Liên hệ khẩn cấp"),
        ("current_room_id", "BIGINT", "Phòng hiện tại"),
        ("user_id", "BIGINT", "Tài khoản tự phục vụ"),
    ]),
    ("contracts", [
        ("contract_code", "VARCHAR(30)", "Mã CT-xxxx"),
        ("room_id", "BIGINT", "Phòng thuê"),
        ("tenant_id", "BIGINT", "Người thuê"),
        ("start_date/end_date", "DATE", "Khoảng thời gian"),
        ("deposit_amount", "DECIMAL", "Tiền cọc"),
        ("rent_price", "DECIMAL", "Giá chốt trong hợp đồng"),
        ("status", "ENUM", "active/renewed/completed/cancelled"),
    ]),
    ("invoices", [
        ("invoice_code", "VARCHAR(30)", "Mã hóa đơn"),
        ("contract_id", "BIGINT", "Hợp đồng"),
        ("room_id/tenant_id", "BIGINT", "Phòng và người thuê"),
        ("billing_period", "CHAR(7)", "Kỳ YYYY-MM"),
        ("rent_amount", "DECIMAL", "Tiền phòng"),
        ("utility_amount", "DECIMAL", "Điện nước dịch vụ"),
        ("total_amount", "DECIMAL", "Tổng phải thu"),
        ("status", "ENUM", "pending/partial/paid/overdue/cancelled"),
        ("due_date/payment_date", "DATE", "Hạn và ngày thanh toán"),
    ]),
    ("invoice_items", [
        ("invoice_id", "BIGINT", "Hóa đơn cha"),
        ("item_name", "VARCHAR(120)", "Tên khoản thu"),
        ("quantity", "DECIMAL", "Số lượng"),
        ("unit_price", "DECIMAL", "Đơn giá"),
        ("amount", "DECIMAL", "Thành tiền"),
    ]),
    ("payments", [
        ("payment_code", "VARCHAR(30)", "Mã thanh toán"),
        ("invoice_id", "BIGINT", "Hóa đơn"),
        ("amount", "DECIMAL", "Số tiền"),
        ("payment_date", "DATE", "Ngày thanh toán"),
        ("method", "ENUM", "cash/bank_transfer/other"),
        ("note", "VARCHAR(255)", "Ghi chú"),
    ]),
    ("price_suggestions", [
        ("suggestion_code", "VARCHAR(30)", "Mã AI-xxx"),
        ("room_id", "BIGINT", "Phòng tùy chọn"),
        ("area_m2/floor_number", "Số", "Đặc trưng phòng"),
        ("max_occupants", "TINYINT", "Số người"),
        ("furniture_level", "ENUM", "basic/full/premium"),
        ("suggested/low/high_price", "DECIMAL", "Khoảng đề xuất"),
        ("confidence_percent", "TINYINT", "Độ tin cậy"),
        ("accepted_price", "DECIMAL", "Giá người dùng chấp nhận"),
        ("status", "ENUM", "draft/accepted/adjusted/rejected"),
    ]),
    ("price_suggestion_factors", [
        ("suggestion_id", "BIGINT", "Gợi ý cha"),
        ("factor_name", "VARCHAR(120)", "Tên yếu tố"),
        ("factor_value", "VARCHAR(50)", "Mức tác động"),
    ]),
    ("ai_price_training_samples", [
        ("sample_code", "VARCHAR(30)", "Mã mẫu duy nhất"),
        ("area_m2/floor/max_occupants", "Số", "Đặc trưng vật lý"),
        ("market_area", "VARCHAR(40)", "Khu vực"),
        ("furniture_level", "ENUM", "Mức nội thất"),
        ("has_*", "BOOLEAN", "Điều hòa, ban công, nóng lạnh"),
        ("amenity_count", "TINYINT", "Số tiện nghi"),
        ("observed_price", "DECIMAL", "Giá quan sát"),
        ("source", "VARCHAR(80)", "Nguồn dữ liệu"),
    ]),
    ("ai_price_models", [
        ("model_code", "VARCHAR(30)", "Mã model"),
        ("algorithm", "VARCHAR(80)", "ridge_linear_regression"),
        ("feature_names_json", "TEXT", "Danh sách đặc trưng"),
        ("weights_json", "TEXT", "Trọng số"),
        ("feature_means/scales_json", "TEXT", "Tham số chuẩn hóa"),
        ("training_rows", "INT", "Số mẫu"),
        ("mae/rmse/r2", "DECIMAL", "Chỉ số đánh giá"),
        ("is_active", "BOOLEAN", "Model đang phục vụ"),
    ]),
    ("system_settings", [
        ("setting_key", "VARCHAR(80)", "Khóa cấu hình"),
        ("setting_value", "VARCHAR(255)", "Giá trị"),
        ("description", "VARCHAR(255)", "Mô tả"),
        ("updated_at", "DATETIME", "Thời điểm cập nhật"),
    ]),
]


def extended_appendices(doc):
    doc.add_page_break()
    doc.add_heading("PHỤ LỤC E. ĐẶC TẢ TRIỂN KHAI TỪNG MODULE", level=1)
    for index, feature in enumerate(FEATURES, start=1):
        doc.add_heading(f"E.{index}. {feature['name']}", level=2)
        body(doc, f"Module {feature['code']} được xây dựng để phục vụ {feature['actors'].lower()}. Về mặt giao diện, module sử dụng các thành phần form, bảng hoặc thẻ dữ liệu phù hợp với tác vụ. Về mặt dịch vụ, thao tác được chuyển thành HTTP request JSON và xử lý trong server.js cùng MysqlStore.")
        body(doc, f"Dữ liệu đầu vào gồm {feature['input'].lower()}. Trước khi gửi, frontend thu thập FormData, chuẩn hóa chuỗi và số, sau đó tạo payload có tên trường thống nhất với backend. Backend tiếp tục kiểm tra trường bắt buộc và điều kiện nghiệp vụ. Cách kiểm tra hai lớp giúp phản hồi nhanh trên giao diện nhưng vẫn an toàn khi API được gọi trực tiếp.")
        body(doc, f"Luồng thực thi chi tiết: {feature['process']} Kết quả được trả về dưới dạng JSON. Frontend không chỉ chèn kết quả mới vào bộ nhớ mà thường gọi refresh để đọc lại nguồn dữ liệu chuẩn, nhờ đó các quan hệ và trạng thái do backend thay đổi luôn được phản ánh đúng.")
        body(doc, f"Các quy tắc quan trọng gồm: {feature['rules']} Khi điều kiện không thỏa mãn, backend ném lỗi có nội dung tiếng Việt và status code phù hợp. Giao diện hiển thị message để người dùng biết cần sửa dữ liệu nào.")
        table(doc, ["Thành phần", "Đặc tả"], [
            ("Tác nhân", feature["actors"]),
            ("Đầu vào", feature["input"]),
            ("Xử lý", feature["process"]),
            ("Ràng buộc", feature["rules"]),
            ("Đầu ra", feature["output"]),
            ("Tiêu chí chấp nhận", "Dữ liệu lưu đúng, giao diện cập nhật, lỗi được phản hồi và quyền được kiểm soát."),
        ], [4.0, 11.4], size=11)
        bullets(doc, [
            "Kiểm tra luồng thành công với dữ liệu hợp lệ.",
            "Kiểm tra thiếu trường bắt buộc và dữ liệu sai định dạng.",
            "Kiểm tra tài khoản không có permission tương ứng.",
            "Kiểm tra trạng thái database sau thao tác và sau khi tải lại trang.",
            "Kiểm tra thông báo lỗi không làm mất dữ liệu người dùng đang nhập.",
        ])

    doc.add_page_break()
    doc.add_heading("PHỤ LỤC F. TỪ ĐIỂN DỮ LIỆU CHI TIẾT", level=1)
    for i, (table_name, fields) in enumerate(DB_DETAILS):
        doc.add_heading(f"F.{i+1}. Bảng {table_name}", level=2)
        body(doc, f"Bảng {table_name} là một thành phần của schema orange_rental. Việc lựa chọn kiểu dữ liệu ưu tiên tính rõ ràng, khả năng tạo chỉ mục và bảo toàn quan hệ. Các mã nghiệp vụ được tách khỏi id tự tăng để giao diện có định danh dễ đọc.")
        table(doc, ["Trường", "Kiểu", "Ý nghĩa"], fields, [5.0, 3.5, 6.9], size=10)
        body(doc, "Dữ liệu được truy cập bằng câu lệnh execute có tham số. Các trường liên kết sử dụng khóa ngoại; trường mã hoặc thông tin nhận dạng quan trọng sử dụng UNIQUE. created_at và updated_at hỗ trợ theo dõi thời điểm thay đổi dù phiên bản hiện tại chưa xây dựng audit log đầy đủ.")

    doc.add_heading("PHỤ LỤC G. VÍ DỤ REQUEST VÀ RESPONSE API", level=1)
    api_examples = [
        ("Đăng nhập", "POST /api/auth/login", '{"username":"orange_2.0.14","password":"1"}', '{"token":"...","user":{"id":"U001","role":"Nhân viên quản trị","permissions":["*"]}}'),
        ("Tạo phòng", "POST /api/rooms", '{"code":"P401","area":25,"rentPrice":3500000,"status":"Trống"}', '{"code":"P401","area":25,"status":"Trống","rentPrice":3500000}'),
        ("Tạo người thuê", "POST /api/tenants", '{"fullName":"Nguyễn Văn B","phone":"09...","roomCode":"P401"}', '{"id":"T004","fullName":"Nguyễn Văn B","roomCode":"P401"}'),
        ("Tạo hợp đồng", "POST /api/contracts", '{"roomCode":"P401","tenantName":"Nguyễn Văn B","startDate":"2026-07-01","endDate":"2027-06-30"}', '{"code":"CT-004","status":"Hiệu lực","roomCode":"P401"}'),
        ("Lập hóa đơn", "POST /api/invoices", '{"contractCode":"CT-004","roomCode":"P401","period":"2026-07","rent":3500000,"utilities":420000}', '{"code":"HD-202607-1","total":3920000,"status":"Chờ thanh toán"}'),
        ("Xác nhận thanh toán", "PUT /api/invoices/HD-202607-1/confirm-payment", '{}', '{"code":"HD-202607-1","paid":true,"paymentDate":"..."}'),
        ("Gợi ý giá", "POST /api/price-suggestions", '{"area":25,"floor":2,"maxOccupants":3,"marketArea":"hanoi_student","furnitureLevel":"full"}', '{"suggestedPrice":...,"low":...,"high":...,"confidence":...,"model":{"code":"PM-001"}}'),
        ("Hỏi chatbot", "POST /api/chatbot/ask", '{"question":"Phòng nào đang trống?"}', '{"answer":"...","sources":[...],"retrieval":{"algorithm":"local_rag_word2vec"}}'),
    ]
    for i, item in enumerate(api_examples):
        name, endpoint, request, response = item
        doc.add_heading(f"G.{i+1}. {name}", level=2)
        table(doc, ["Thuộc tính", "Nội dung"], [
            ("Endpoint", endpoint),
            ("Request JSON", request),
            ("Response JSON rút gọn", response),
            ("Lỗi có thể gặp", "400 dữ liệu sai; 401 chưa đăng nhập; 403 thiếu quyền; 404 không tồn tại; 500 lỗi xử lý."),
        ], [4.2, 11.2], size=10)
        body(doc, "Ví dụ chỉ minh họa cấu trúc trao đổi. Giá trị mã, token, ngày và số tiền thực tế phụ thuộc dữ liệu tại thời điểm gọi. Frontend sử dụng encodeURIComponent cho mã đặt trong URL và JSON.stringify cho body.")

    doc.add_page_break()
    doc.add_heading("PHỤ LỤC H. VẬN HÀNH, BẢO MẬT VÀ XỬ LÝ SỰ CỐ", level=1)
    operations = [
        ("Không kết nối được MySQL", "Kiểm tra dịch vụ MySQL, host, port, username, password và quyền tạo database. Mở MySQL client để xác nhận đăng nhập trước khi chạy ORANGE."),
        ("Cổng 4000 đã được sử dụng", "ORANGE kiểm tra backend hiện hữu; nếu không phải ORANGE, Electron thử 4100-4105. Khi chạy web thủ công có thể đổi PORT trong .env."),
        ("Ứng dụng mở nhưng không có dữ liệu", "Kiểm tra DB_NAME, chạy init-database và xem bảng users/rooms. Không chạy schema reset trên database có dữ liệu thật nếu chưa backup."),
        ("Không đăng nhập được sau đổi username", "Dùng username mới đã lưu. Endpoint health trả defaultUsername của tài khoản U001 hiện tại để giao diện tự điền."),
        ("Menu bị thiếu", "Kiểm tra permissions của tài khoản và permission_source. Quản trị có thể chọn tài khoản và lưu lại Phân chức năng."),
        ("Model AI chưa sẵn sàng", "Kiểm tra ai_price_training_samples có ít nhất 8 mẫu, gọi train và xem ai_price_models.is_active."),
        ("Chatbot trả dữ liệu không phù hợp", "Đặt câu hỏi cụ thể theo mã phòng hoặc loại dữ liệu. Nâng cấp corpus/embedding nếu triển khai thật."),
        ("Cần sao lưu", "Dùng mysqldump cho orange_rental, lưu file .env riêng và kiểm tra phục hồi trên môi trường thử nghiệm."),
    ]
    for i, (title, detail) in enumerate(operations, start=1):
        doc.add_heading(f"H.{i}. {title}", level=2)
        body(doc, detail)
        body(doc, "Quy trình xử lý nên bắt đầu bằng việc xác định lớp lỗi: giao diện, kết nối HTTP, backend hay MySQL. Kiểm tra /api/health giúp phân biệt backend có hoạt động. Sau đó kiểm tra response API và cuối cùng truy vấn database. Không nên reset database ngay khi chưa xác định nguyên nhân và chưa sao lưu.")
        bullets(doc, [
            "Ghi lại thời điểm, thao tác và thông báo lỗi.",
            "Không gửi file .env hoặc mật khẩu MySQL vào báo cáo công khai.",
            "Thử tái hiện lỗi trên dữ liệu mẫu trước khi sửa dữ liệu thật.",
            "Sau khi sửa, chạy lại kịch bản liên quan và một kịch bản hồi quy.",
        ])


def build():
    doc = Document()
    configure(doc)
    title_page(doc)
    front_matter(doc)
    chapter1(doc)
    chapter2(doc)
    chapter3(doc)
    chapter4(doc)
    conclusion_and_appendix(doc)
    extended_appendices(doc)
    doc.core_properties.title = "Báo cáo ORANGE theo form đề cương 20.docx"
    doc.core_properties.subject = "Phát triển hệ thống quản lý phòng trọ tích hợp AI gợi ý giá thuê"
    doc.core_properties.author = "Sinh viên thực hiện đồ án ORANGE"
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
