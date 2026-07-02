from pathlib import Path
from datetime import date

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


OUT = Path(r"C:\Users\HUY\Downloads\BAO_CAO_ORANGE_THEO_FORM_20_1.docx")

BLUE = "1F4E79"
LIGHT_BLUE = "D9EAF7"
LIGHT_GRAY = "F2F4F7"
ORANGE = "F97316"
TEXT = "111827"
MUTED = "4B5563"


def set_run_font(run, size=13, bold=False, italic=False, color=TEXT):
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run._element.get_or_add_rPr().rFonts.set(qn("w:cs"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=90, start=110, bottom=90, end=110):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for name, value in [("top", top), ("start", start), ("bottom", bottom), ("end", end)]:
        node = tc_mar.find(qn(f"w:{name}"))
        if node is None:
            node = OxmlElement(f"w:{name}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_text(cell, text, size=11, bold=False, color=TEXT, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    run = p.add_run(str(text))
    set_run_font(run, size=size, bold=bold, color=color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_margins(cell)


def set_table_widths(table, widths_cm):
    table.autofit = False
    for row in table.rows:
        for index, width in enumerate(widths_cm):
            if index < len(row.cells):
                row.cells[index].width = Cm(width)


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def no_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def add_paragraph(doc, text="", size=13, bold=False, italic=False, color=TEXT,
                  align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=6,
                  first_indent=True):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.15
    if first_indent:
        p.paragraph_format.first_line_indent = Cm(0.75)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, italic=italic, color=color)
    return p


def add_center(doc, text, size=13, bold=False, color=TEXT, before=0, after=6):
    return add_paragraph(
        doc, text, size=size, bold=bold, color=color,
        align=WD_ALIGN_PARAGRAPH.CENTER, before=before, after=after,
        first_indent=False,
    )


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    if level == 1:
        set_run_font(r, size=15, bold=True, color=BLUE)
    elif level == 2:
        set_run_font(r, size=13, bold=True, color=BLUE)
    else:
        set_run_font(r, size=13, bold=True, color=TEXT)
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(item)
        set_run_font(r, size=13)


def add_table(doc, headers, rows, widths_cm=None, font_size=10.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    repeat_header(table.rows[0])
    no_split(table.rows[0])
    for i, header in enumerate(headers):
        set_cell_text(
            table.cell(0, i), header, size=font_size, bold=True,
            color=TEXT, align=WD_ALIGN_PARAGRAPH.CENTER,
        )
        set_cell_shading(table.cell(0, i), LIGHT_BLUE)
    for row_values in rows:
        row = table.add_row()
        no_split(row)
        for i, value in enumerate(row_values):
            align = WD_ALIGN_PARAGRAPH.CENTER if i == 0 or str(value).strip() in {"x", "Đạt", "Hoàn thành"} else WD_ALIGN_PARAGRAPH.LEFT
            set_cell_text(row.cells[i], value, size=font_size, align=align)
    if widths_cm:
        set_table_widths(table, widths_cm)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def configure_document(doc):
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.0)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(1.0)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:cs"), "Times New Roman")
    normal.font.size = Pt(13)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    for style_name, size, color, before, after in [
        ("Heading 1", 15, BLUE, 10, 6),
        ("Heading 2", 13, BLUE, 8, 4),
        ("Heading 3", 13, TEXT, 6, 3),
    ]:
        style = doc.styles[style_name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        style._element.rPr.rFonts.set(qn("w:cs"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run("ORANGE - Đề cương đề tài theo form 20 (1)")
    set_run_font(r, size=9, italic=True, color=MUTED)


def add_header_block(doc):
    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    set_table_widths(table, [8.2, 8.2])
    left = "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN & TRUYỀN THÔNG\nKHOA CÔNG NGHỆ THÔNG TIN"
    right = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\nĐộc lập - Tự do - Hạnh phúc"
    for cell, text in [(table.cell(0, 0), left), (table.cell(0, 1), right)]:
        set_cell_text(cell, text, size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_shading(cell, LIGHT_GRAY)


def build():
    doc = Document()
    configure_document(doc)

    add_header_block(doc)
    add_center(doc, "ĐỀ CƯƠNG ĐỀ TÀI THAY THẾ ĐỒ ÁN", size=15, bold=True, color=BLUE, before=12, after=8)
    add_center(doc, "Bộ môn phụ trách: Công nghệ phần mềm", size=13, bold=True, after=2)
    add_center(doc, "Định hướng: Phát triển ứng dụng", size=13, bold=True, after=2)
    add_center(doc, "Người xây dựng: Lê Minh Huy", size=13, bold=True, after=10)

    add_heading(doc, "Đề tài: Phát triển hệ thống quản lý phòng trọ tích hợp AI gợi ý giá thuê", level=2)

    add_heading(doc, "1. Mục tiêu", level=1)
    add_paragraph(
        doc,
        "Đề tài xây dựng hệ thống ORANGE nhằm hỗ trợ quản lý phòng trọ theo quy trình khép kín: "
        "quản lý phòng, người thuê, hợp đồng, hóa đơn, thanh toán, báo cáo doanh thu và phân quyền người dùng. "
        "Hệ thống giúp chủ trọ và nhân viên giảm thao tác ghi chép thủ công, hạn chế sai lệch dữ liệu, theo dõi "
        "trạng thái phòng theo thời gian thực và chuẩn hóa quy trình lập hóa đơn hằng tháng.",
    )
    add_paragraph(
        doc,
        "Điểm nổi bật của sản phẩm là mô-đun AI gợi ý giá thuê dựa trên dữ liệu diện tích, tầng, tiện nghi, "
        "mức nội thất, khu vực và nhu cầu thị trường. Ngoài ra, chatbot tư vấn dữ liệu sử dụng hướng RAG/Word2Vec "
        "để hỗ trợ tra cứu thông tin phòng trọ, hợp đồng, hóa đơn và quy trình vận hành. Sản phẩm có thể chạy dưới "
        "dạng web trên localhost hoặc ứng dụng Windows cài trên laptop bằng Electron.",
    )

    add_heading(doc, "2. Chuẩn năng lực yêu cầu", level=1)
    add_table(
        doc,
        ["STT", "Nội dung", "Thuộc học phần / Tự nghiên cứu", "Chung", "Điểm định mức"],
        [
            ("1", "Vận dụng quy trình khảo sát, phân tích bài toán và mô tả nghiệp vụ quản lý phòng trọ.", "Phân tích và thiết kế hệ thống", "x", "1,5"),
            ("2", "Vận dụng kỹ thuật thiết kế UML để xây dựng biểu đồ ca sử dụng, lớp, hoạt động, trình tự và triển khai.", "Phân tích thiết kế hệ thống; Phát triển phần mềm hướng đối tượng", "x", "1,5"),
            ("3", "Thiết kế cơ sở dữ liệu quan hệ MySQL, ràng buộc khóa chính, khóa ngoại, dữ liệu mẫu và quy tắc chống trùng hợp đồng.", "Cơ sở dữ liệu", "x", "1,0"),
            ("4", "Xây dựng backend Node.js, REST API, validate dữ liệu, lưu mật khẩu và kết nối MySQL bằng mysql2/promise.", "Lập trình web; Tự nghiên cứu Node.js/MySQL", "", "1,5"),
            ("5", "Xây dựng frontend HTML, CSS, JavaScript theo mô hình ứng dụng một trang, giao diện tiếng Việt và phân quyền theo module.", "Thiết kế web; Phát triển phần mềm mã mở", "", "1,5"),
            ("6", "Tích hợp AI gợi ý giá thuê bằng Ridge Linear Regression và chatbot truy xuất dữ liệu RAG/Word2Vec.", "Trí tuệ nhân tạo; Tự nghiên cứu mô hình gợi ý", "", "1,5"),
            ("7", "Đóng gói, triển khai và demo sản phẩm trên Windows bằng Electron, MySQL và bộ cài NSIS.", "Triển khai và bảo trì phần mềm", "", "1,0"),
        ],
        widths_cm=[1.0, 6.1, 5.3, 1.4, 2.0],
        font_size=9.5,
    )

    add_heading(doc, "3. Yêu cầu về sản phẩm", level=1)
    add_heading(doc, "a. Mô tả tóm tắt về sản phẩm cần đạt được", level=2)
    add_paragraph(
        doc,
        "ORANGE là phần mềm quản lý phòng trọ phục vụ chủ trọ, nhân viên quản lý và người thuê. "
        "Sau khi đăng nhập, người dùng chỉ nhìn thấy các module được phân quyền. Quản trị viên có thể tạo tài khoản, "
        "phân chức năng, sửa tên đăng nhập và cho phép người dùng tự đổi mật khẩu. Dữ liệu được lưu trong MySQL để "
        "phục vụ demo thật thay vì chỉ chạy giao diện tĩnh.",
    )
    add_paragraph(
        doc,
        "Sản phẩm cần đạt được gồm giao diện frontend, backend API, cơ sở dữ liệu MySQL, dữ liệu mẫu, chức năng in "
        "hợp đồng/hóa đơn, mô-đun AI gợi ý giá thuê, chatbot tư vấn dữ liệu và bộ cài Windows. Khi có hóa đơn phát sinh, "
        "module ghi nhận thanh toán hiển thị danh sách hóa đơn và trạng thái; chỉ khi xác nhận thanh toán mới cho phép in hóa đơn.",
    )

    add_heading(doc, "b. Mô tả chi tiết yêu cầu về sản phẩm", level=2)
    add_table(
        doc,
        ["STT", "Yêu cầu", "Mô tả kết quả cần đạt", "Định mức điểm"],
        [
            ("1", "Đăng nhập và phân quyền", "Có tài khoản quản trị gốc, đăng nhập bằng username/mật khẩu, phân quyền module theo từng tài khoản.", "1,0"),
            ("2", "Quản lý phòng", "Thêm, sửa, xóa phòng; nhập mã phòng, diện tích, giá thuê, giá điện nước, tiện nghi, người thuê và trạng thái phòng.", "1,2"),
            ("3", "Quản lý người thuê", "Thêm và cập nhật thông tin người thuê, cho phép nhập tự do tên người thuê, liên kết dữ liệu phòng/hợp đồng.", "0,8"),
            ("4", "Tạo hợp đồng", "Tạo hợp đồng thuê phòng, in hợp đồng, kiểm soát một phòng chỉ có một người thuê trong cùng khoảng thời gian.", "1,2"),
            ("5", "Gia hạn/kết thúc hợp đồng", "Hiển thị danh sách hợp đồng, xem chi tiết bằng thao tác chọn hợp đồng, gia hạn hoặc chuyển vào lịch sử hoàn thành.", "1,0"),
            ("6", "Lập hóa đơn", "Lập hóa đơn theo kỳ, tính tiền thuê, điện, nước, dịch vụ và khoản phát sinh; tránh tạo trùng hóa đơn cùng kỳ.", "1,0"),
            ("7", "Ghi nhận thanh toán", "Hiển thị hóa đơn được tạo từ các module khác, cập nhật trạng thái chờ thanh toán/quá hạn/đã thanh toán và ngày thanh toán.", "0,8"),
            ("8", "Báo cáo doanh thu", "Tổng hợp doanh thu, công nợ, lịch sử hóa đơn và dữ liệu phục vụ theo dõi vận hành.", "0,8"),
            ("9", "AI gợi ý giá thuê", "Huấn luyện dữ liệu, tính giá đề xuất, hiển thị khoảng giá, độ tin cậy, yếu tố ảnh hưởng và chatbot giải thích kết quả.", "1,2"),
            ("10", "Chatbot RAG/Word2Vec", "Truy xuất dữ liệu phòng trọ, hợp đồng, hóa đơn và hướng dẫn nghiệp vụ để trả lời câu hỏi hỗ trợ demo.", "0,7"),
            ("11", "Cài đặt hệ thống", "Tạo tài khoản, gắn ID người dùng, chọn chức vụ: Nhân viên quản trị, Chủ trọ, Người thuê; sửa username và đổi mật khẩu.", "0,8"),
            ("12", "Triển khai thực tế", "Có MySQL schema, dữ liệu mẫu, file chạy web, ứng dụng Electron và bộ cài Windows phục vụ báo cáo/demo.", "0,5"),
        ],
        widths_cm=[0.9, 3.7, 9.0, 2.0],
        font_size=9.2,
    )

    add_heading(doc, "4. Yêu cầu về quyển báo cáo", level=1)
    add_paragraph(doc, "Cấu trúc quyển báo cáo đề xuất trình bày theo các chương sau:", first_indent=False)
    add_bullets(
        doc,
        [
            "Chương 1. Khảo sát thực tế và phân tích nghiệp vụ: trình bày bối cảnh quản lý phòng trọ, tác nhân sử dụng, quy trình cho thuê, lập hóa đơn và các vấn đề cần giải quyết.",
            "Chương 2. Phân tích hệ thống và thiết kế giải pháp: mô tả danh sách chức năng, biểu đồ UML, mô hình dữ liệu, kiến trúc frontend/backend/database và nguyên tắc phân quyền.",
            "Chương 3. Giới thiệu công nghệ: trình bày HTML/CSS/JavaScript, Node.js, MySQL, Electron, mô hình AI gợi ý giá thuê, Ridge Regression và chatbot RAG/Word2Vec.",
            "Chương 4. Sản phẩm phần mềm: mô tả giao diện, luồng thao tác, dữ liệu demo, kiểm thử chức năng, bộ cài Windows và kết quả vận hành.",
        ],
    )
    add_table(
        doc,
        ["STT", "Tiêu chí", "Điểm định mức"],
        [
            ("1", "Có đầy đủ các phần theo quy định của trường/khoa và đúng form đề cương.", "0,5"),
            ("2", "Nội dung đáp ứng yêu cầu giáo viên hướng dẫn, khối lượng hợp lý, thể hiện rõ sản phẩm thật.", "2,0"),
            ("3", "Chất lượng phân tích nghiệp vụ, thiết kế hệ thống, cơ sở dữ liệu, frontend, backend và AI.", "3,0"),
            ("4", "Trình bày đúng quy định, định dạng thống nhất, chính tả rõ ràng, bảng/biểu đồ dễ đọc.", "2,0"),
            ("5", "Tính nguyên bản, mô tả trung thực mã nguồn, dữ liệu huấn luyện và kết quả demo.", "2,5"),
        ],
        widths_cm=[1.0, 12.8, 2.0],
        font_size=10.0,
    )

    add_heading(doc, "5. Tiến độ thực hiện", level=1)
    add_table(
        doc,
        ["STT", "Công việc", "Kết quả dự kiến", "Thời gian", "Trạng thái", "Xác nhận tiến độ"],
        [
            ("1", "Khảo sát thực tế và phân tích yêu cầu", "Tài liệu mô tả nghiệp vụ, danh sách tác nhân, danh sách chức năng.", "Tuần 1", "Hoàn thành", "Ngày ... / Ký tên"),
            ("2", "Phân tích và thiết kế hệ thống", "Biểu đồ use case, hoạt động, lớp, trình tự; mô tả module và phân quyền.", "Tuần 2", "Hoàn thành", "Ngày ... / Ký tên"),
            ("3", "Thiết kế giao diện và cơ sở dữ liệu", "Prototype frontend, schema MySQL, dữ liệu mẫu, quy tắc ràng buộc hợp đồng/hóa đơn.", "Tuần 3", "Hoàn thành", "Ngày ... / Ký tên"),
            ("4", "Xây dựng backend", "REST API Node.js, kết nối MySQL, đăng nhập, phân quyền, CRUD nghiệp vụ.", "Tuần 4", "Hoàn thành", "Ngày ... / Ký tên"),
            ("5", "Xây dựng frontend", "Giao diện quản lý phòng, người thuê, hợp đồng, hóa đơn, thanh toán, báo cáo, cài đặt.", "Tuần 5", "Hoàn thành", "Ngày ... / Ký tên"),
            ("6", "Tích hợp AI và chatbot", "AI gợi ý giá thuê, dữ liệu huấn luyện, chatbot RAG/Word2Vec và phần giải thích kết quả.", "Tuần 6", "Hoàn thành", "Ngày ... / Ký tên"),
            ("7", "Kiểm thử và sửa lỗi", "Kiểm tra nút thao tác, đăng nhập, tạo tài khoản, lập hóa đơn, thêm người thuê, kiểm soát trùng hợp đồng.", "Tuần 7", "Hoàn thành", "Ngày ... / Ký tên"),
            ("8", "Đóng gói và hoàn thiện báo cáo", "Bộ cài Windows, mã nguồn, SQL, dữ liệu mẫu, báo cáo Word và tài liệu demo.", "Tuần 8", "Hoàn thành", "Ngày ... / Ký tên"),
        ],
        widths_cm=[0.9, 4.2, 6.3, 1.5, 1.8, 2.6],
        font_size=8.8,
    )

    add_paragraph(doc, "", after=6, first_indent=False)
    sign = doc.add_table(rows=1, cols=3)
    sign.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_widths(sign, [5.2, 5.2, 5.2])
    for cell, text in zip(
        sign.rows[0].cells,
        ["Lãnh đạo khoa\n(Ký, ghi rõ họ tên)", "Giáo viên phụ trách\n(Ký, ghi rõ họ tên)", "Người xây dựng\n(Ký, ghi rõ họ tên)"],
    ):
        set_cell_text(cell, text, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_shading(cell, "FFFFFF")

    add_paragraph(
        doc,
        "\nĐề tài giao cho sinh viên: Lê Minh Huy. Nội dung có thể điều chỉnh theo góp ý của giáo viên phụ trách "
        "và quy định trình bày chính thức của khoa trước khi nộp bản cuối.",
        size=12,
        italic=True,
        color=MUTED,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        first_indent=False,
    )

    doc.core_properties.title = "Báo cáo ORANGE theo form 20 (1)"
    doc.core_properties.subject = "Đề cương đề tài thay thế đồ án - ORANGE"
    doc.core_properties.author = "Lê Minh Huy"
    doc.core_properties.comments = "Created for ORANGE project report form."
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
