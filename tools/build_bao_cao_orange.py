from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


OUT_DIR = Path(r"D:\ORANGE")
DOCX_PATH = OUT_DIR / "BAO_CAO_DO_AN_ORANGE.docx"


BLUE = "2E74B5"
DARK_BLUE = "1F4D78"
LIGHT_BLUE = "E8EEF5"
LIGHT_GRAY = "F2F4F7"
BORDER = "C9D2DC"
INK = "111827"
MUTED = "4B5563"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in [("top", top), ("start", start), ("bottom", bottom), ("end", end)]:
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table, color=BORDER):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        tag = f"w:{edge}"
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "6")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)


def set_table_width(table, widths_cm):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for row in table.rows:
        for index, width in enumerate(widths_cm):
            if index < len(row.cells):
                row.cells[index].width = Cm(width)
                set_cell_margins(row.cells[index])
                row.cells[index].vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def clear_para(paragraph):
    paragraph.text = ""
    return paragraph


def add_run(paragraph, text, bold=False, italic=False, color=None, size=None):
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    if size:
        run.font.size = Pt(size)
    return run


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.add_run(text)
    return p


def add_body(doc, text, style=None):
    p = doc.add_paragraph(style=style or "Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(text)
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(item)


def add_numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.add_run(item)


def add_callout(doc, title, body):
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    set_table_borders(table, "D6DAE0")
    set_table_width(table, [16.2])
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F4F6F9")
    p = clear_para(cell.paragraphs[0])
    add_run(p, f"{title}: ", bold=True, color=DARK_BLUE)
    add_run(p, body)
    doc.add_paragraph()
    return table


def add_table(doc, headers, rows, widths_cm, caption=None):
    if caption:
        p = doc.add_paragraph(style="Caption")
        p.add_run(caption)
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    set_table_borders(table)
    set_table_width(table, widths_cm)
    header_row = table.rows[0]
    set_repeat_table_header(header_row)
    for i, header in enumerate(headers):
        cell = header_row.cells[i]
        set_cell_shading(cell, LIGHT_GRAY)
        p = clear_para(cell.paragraphs[0])
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_run(p, header, bold=True, color=INK)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].width = Cm(widths_cm[i])
            set_cell_margins(cells[i])
            cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = clear_para(cells[i].paragraphs[0])
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_run(p, str(value))
    doc.add_paragraph()
    return table


def add_code_block(doc, text):
    table = doc.add_table(rows=1, cols=1)
    set_table_borders(table, "DADCE0")
    set_table_width(table, [16.2])
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F8FAFC")
    p = clear_para(cell.paragraphs[0])
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(text)
    run.font.name = "Consolas"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    run.font.size = Pt(9)
    doc.add_paragraph()


def setup_styles(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    for style_name, size, color, before, after in [
        ("Heading 1", 16, BLUE, 16, 8),
        ("Heading 2", 13, BLUE, 12, 6),
        ("Heading 3", 12, DARK_BLUE, 8, 4),
    ]:
        style = doc.styles[style_name]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    for style_name in ["List Bullet", "List Number"]:
        style = doc.styles[style_name]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        style.font.size = Pt(11)
        style.paragraph_format.left_indent = Inches(0.5)
        style.paragraph_format.first_line_indent = Inches(-0.25)
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.line_spacing = 1.167

    caption = doc.styles["Caption"]
    caption.font.name = "Calibri"
    caption._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    caption.font.size = Pt(9)
    caption.font.italic = True
    caption.font.color.rgb = RGBColor.from_string(MUTED)
    caption.paragraph_format.space_before = Pt(4)
    caption.paragraph_format.space_after = Pt(4)


def add_header_footer(doc):
    for section in doc.sections:
        header = section.header
        p = header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        add_run(p, "Báo cáo đồ án ORANGE", color=MUTED, size=9)
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_run(fp, "Phần mềm quản lý phòng trọ ORANGE", color=MUTED, size=9)


def add_cover(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(p, "TRƯỜNG ........................................", bold=True, size=13)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(p, "KHOA/CƠ SỞ ĐÀO TẠO ........................................", bold=True, size=13)

    doc.add_paragraph()
    doc.add_paragraph()

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(title, "BÁO CÁO ĐỒ ÁN", bold=True, color=BLUE, size=24)
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(subtitle, "XÂY DỰNG PHẦN MỀM QUẢN LÝ PHÒNG TRỌ ORANGE", bold=True, color=DARK_BLUE, size=18)

    doc.add_paragraph()
    add_callout(
        doc,
        "Tóm tắt",
        "Đồ án xây dựng phần mềm quản lý phòng trọ theo mô hình web application, có backend Node.js, cơ sở dữ liệu MySQL, phân quyền người dùng, quản lý hợp đồng, lập hóa đơn, ghi nhận thanh toán, mẫu in hóa đơn/hợp đồng và mô-đun AI gợi ý giá thuê.",
    )

    info = [
        ("Sinh viên thực hiện", "........................................"),
        ("Mã sinh viên", "........................................"),
        ("Lớp", "........................................"),
        ("Giảng viên hướng dẫn", "........................................"),
        ("Tên dự án", "ORANGE - Phần mềm quản lý phòng trọ"),
        ("Thời gian hoàn thành", "2026"),
    ]
    add_table(doc, ["Thông tin", "Nội dung"], info, [4.2, 12.0])

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(p, "Hà Nội, 2026", italic=True)
    doc.add_page_break()


def add_front_matter(doc):
    add_heading(doc, "Lời cảm ơn", 1)
    add_body(doc, "Em xin gửi lời cảm ơn tới giảng viên hướng dẫn và các thầy cô đã định hướng kiến thức trong quá trình học tập, giúp em có nền tảng để thực hiện đồ án. Báo cáo này tổng hợp quá trình phân tích, thiết kế và cài đặt phần mềm quản lý phòng trọ ORANGE. Trong quá trình thực hiện, em đã vận dụng kiến thức về phân tích hệ thống, thiết kế cơ sở dữ liệu, lập trình web, backend API, bảo mật phân quyền và mô hình AI gợi ý giá thuê.")

    add_heading(doc, "Lời cam đoan", 1)
    add_body(doc, "Em cam đoan nội dung báo cáo phản ánh đúng quá trình xây dựng đồ án. Các dữ liệu demo, mẫu huấn luyện AI và nguồn tham khảo được ghi chú trong thư mục dự án. Phần mềm được triển khai phục vụ mục đích học tập, demo và có thể tiếp tục nâng cấp để sử dụng trong môi trường thực tế.")

    add_heading(doc, "Mục lục", 1)
    toc = [
        "Chương 1. Tổng quan đề tài",
        "Chương 2. Khảo sát và phân tích yêu cầu",
        "Chương 3. Phân tích thiết kế hệ thống",
        "Chương 4. Thiết kế cơ sở dữ liệu",
        "Chương 5. Cài đặt và triển khai phần mềm",
        "Chương 6. Mô-đun AI gợi ý giá thuê",
        "Chương 7. Kiểm thử và đánh giá",
        "Chương 8. Kết luận và hướng phát triển",
        "Phụ lục. Hướng dẫn demo và cấu trúc thư mục",
    ]
    add_numbered(doc, toc)
    doc.add_page_break()


def chapter_1(doc):
    add_heading(doc, "Chương 1. Tổng quan đề tài", 1)
    add_heading(doc, "1.1. Lý do chọn đề tài", 2)
    add_body(doc, "Nhu cầu thuê phòng trọ tại các khu vực đô thị, khu sinh viên và khu lao động ngày càng tăng. Chủ trọ thường phải quản lý nhiều phòng, nhiều hợp đồng, nhiều khoản thu như tiền thuê, điện, nước, dịch vụ, cọc và phát sinh. Nếu quản lý bằng sổ tay hoặc bảng tính rời rạc, dữ liệu dễ sai lệch, khó theo dõi công nợ và mất thời gian khi lập hóa đơn hoặc tra cứu hợp đồng.")
    add_body(doc, "Đề tài ORANGE được xây dựng nhằm tạo một phần mềm quản lý phòng trọ có giao diện trực quan, dữ liệu tập trung, hỗ trợ phân quyền theo vai trò, in hợp đồng/hóa đơn và có mô-đun AI hỗ trợ gợi ý giá thuê. Đây là hướng tiếp cận phù hợp với yêu cầu số hóa nghiệp vụ quản lý nhà trọ quy mô nhỏ và vừa.")

    add_heading(doc, "1.2. Mục tiêu đề tài", 2)
    add_bullets(doc, [
        "Xây dựng giao diện web quản lý phòng trọ dễ sử dụng, hỗ trợ tiếng Việt có dấu.",
        "Quản lý phòng, người thuê, hợp đồng, hóa đơn, thanh toán và báo cáo doanh thu.",
        "Thiết kế backend API kết nối MySQL để dữ liệu được lưu thật, không chỉ demo trên bộ nhớ tạm.",
        "Thiết kế phân quyền để mỗi tài khoản chỉ nhìn thấy module/chức năng được cấp.",
        "Bổ sung AI gợi ý giá thuê dựa trên dữ liệu huấn luyện và thông tin phòng.",
        "Hỗ trợ import mẫu in hợp đồng và hóa đơn phục vụ nghiệp vụ thực tế.",
    ])

    add_heading(doc, "1.3. Phạm vi thực hiện", 2)
    add_body(doc, "Đồ án tập trung vào quản lý vận hành phòng trọ, chưa mở rộng sang thanh toán ngân hàng tự động, chữ ký số, ứng dụng di động native hoặc tích hợp bản đồ. Hệ thống được triển khai trên máy local, backend chạy tại cổng 4000, cơ sở dữ liệu MySQL tên orange_rental.")

    add_heading(doc, "1.4. Công nghệ sử dụng", 2)
    rows = [
        ("Frontend", "HTML, CSS, JavaScript thuần", "Xây dựng giao diện web, xử lý tương tác, gọi API backend."),
        ("Backend", "Node.js HTTP server", "Xử lý API, phân quyền, nghiệp vụ phòng/hợp đồng/hóa đơn."),
        ("Database", "MySQL + mysql2", "Lưu dữ liệu thật: người dùng, phòng, hợp đồng, hóa đơn, thanh toán, AI."),
        ("AI", "Ridge Linear Regression tự cài đặt", "Huấn luyện và dự đoán giá thuê theo đặc trưng phòng/khu vực."),
        ("Demo", "CMD scripts", "Chạy phần mềm, nạp dữ liệu mẫu, huấn luyện AI, kiểm tra demo."),
    ]
    add_table(doc, ["Thành phần", "Công nghệ", "Vai trò"], rows, [3.2, 4.1, 8.9])


def chapter_2(doc):
    add_heading(doc, "Chương 2. Khảo sát và phân tích yêu cầu", 1)
    add_heading(doc, "2.1. Mô tả bài toán", 2)
    add_body(doc, "Bài toán quản lý phòng trọ bao gồm nhiều nghiệp vụ lặp lại: cập nhật trạng thái phòng, quản lý tiện nghi, lập hợp đồng thuê, theo dõi thời hạn hợp đồng, lập hóa đơn hằng tháng, ghi nhận thanh toán, xem doanh thu và cấp tài khoản cho từng vai trò. Người quản lý cần một hệ thống thống nhất để giảm sai sót và tiết kiệm thời gian.")

    add_heading(doc, "2.2. Đối tượng sử dụng", 2)
    rows = [
        ("Nhân viên hệ thống", "Tạo tài khoản, phân chức năng, hỗ trợ cấu hình và vận hành hệ thống."),
        ("Chủ trọ", "Quản lý phòng, người thuê, hợp đồng, hóa đơn, thanh toán và báo cáo."),
        ("Người thuê", "Xem thông tin liên quan đến hóa đơn, hợp đồng và lịch sử thanh toán của bản thân theo quyền được cấp."),
    ]
    add_table(doc, ["Vai trò", "Nhu cầu sử dụng"], rows, [4.2, 12.0])

    add_heading(doc, "2.3. Danh sách chức năng", 2)
    rows = [
        ("F01", "Đăng nhập", "Người dùng xác thực bằng tên đăng nhập và mật khẩu để truy cập hệ thống."),
        ("F02", "Quản lý phòng", "Thêm, sửa, xóa phòng; cập nhật diện tích, giá, điện nước, trạng thái, tiện nghi và người thuê."),
        ("F03", "Quản lý người thuê", "Tạo, cập nhật và tra cứu thông tin người thuê."),
        ("F04", "Tạo hợp đồng", "Tạo hợp đồng thuê phòng theo phòng, người thuê, ngày bắt đầu, ngày kết thúc, tiền cọc."),
        ("F05", "Gia hạn/kết thúc hợp đồng", "Gia hạn thời hạn hợp đồng hoặc chuyển hợp đồng sang lịch sử hoàn thành."),
        ("F06", "Lập hóa đơn", "Tạo hóa đơn theo hợp đồng, kỳ hóa đơn, tiền thuê, điện nước và dịch vụ."),
        ("F07", "Ghi nhận thanh toán", "Xác nhận thanh toán, cập nhật trạng thái hóa đơn và ngày thanh toán."),
        ("F08", "Báo cáo doanh thu", "Tổng hợp doanh thu, công nợ và xuất dữ liệu báo cáo dạng CSV."),
        ("F09", "Gợi ý giá thuê AI", "Huấn luyện model và gợi ý giá thuê theo diện tích, tiện nghi, nội thất, khu vực."),
        ("F10", "Cài đặt hệ thống", "Tạo tài khoản, xem danh sách tài khoản, phân module/chức năng cho từng tài khoản."),
        ("F11", "In hợp đồng/hóa đơn", "Import mẫu HTML và in chứng từ đã điền dữ liệu."),
    ]
    add_table(doc, ["Mã", "Chức năng", "Mô tả"], rows, [1.5, 4.2, 10.5])

    add_heading(doc, "2.4. Yêu cầu phi chức năng", 2)
    add_bullets(doc, [
        "Giao diện tiếng Việt có dấu, bố cục rõ ràng, phù hợp với nghiệp vụ quản lý phòng trọ.",
        "Dữ liệu được lưu trong MySQL, có thể nạp lại dữ liệu mẫu phục vụ demo.",
        "Phân quyền có hiệu lực ngay sau khi đăng nhập; module không được cấp quyền phải bị ẩn.",
        "Các thao tác chính cần phản hồi rõ ràng và có thể kiểm tra qua API.",
        "Mẫu in hợp đồng/hóa đơn phải tùy chỉnh được bằng file HTML.",
        "AI có thể huấn luyện lại từ dữ liệu mẫu và trả về nguồn dự đoán trained_model.",
    ])


def chapter_3(doc):
    add_heading(doc, "Chương 3. Phân tích thiết kế hệ thống", 1)
    add_heading(doc, "3.1. Kiến trúc tổng thể", 2)
    add_body(doc, "Hệ thống ORANGE được thiết kế theo mô hình web ba lớp: giao diện người dùng, backend API và cơ sở dữ liệu MySQL. Frontend hiển thị các module theo quyền của tài khoản; backend xử lý nghiệp vụ và truy vấn dữ liệu; MySQL lưu trữ trạng thái thực tế của toàn bộ hệ thống.")
    add_code_block(doc, "Người dùng → Frontend HTML/CSS/JS → Backend Node.js API → MySQL orange_rental\n                                      ↘ Mẫu in HTML\n                                      ↘ Model AI gợi ý giá thuê")

    add_heading(doc, "3.2. Luồng đăng nhập và phân quyền", 2)
    add_numbered(doc, [
        "Người dùng nhập tên đăng nhập và mật khẩu.",
        "Backend kiểm tra tài khoản trong bảng users và roles.",
        "Backend trả token phiên đăng nhập cùng danh sách permissions.",
        "Frontend dùng permissions để ẩn/hiện module tương ứng.",
        "Khi lưu phân chức năng cho tài khoản, dữ liệu được cập nhật vào user_permissions.",
    ])

    add_heading(doc, "3.3. Luồng quản lý phòng", 2)
    add_body(doc, "Module quản lý phòng cho phép tạo phòng mới hoặc tùy chỉnh phòng có sẵn. Người dùng có thể nhập mã phòng, diện tích, giá thuê, giá điện nước, người thuê, trạng thái phòng và tiện nghi. Trạng thái phòng được chọn trực tiếp gồm Trống, Đang thuê và Bảo trì.")
    add_callout(doc, "Cập nhật mới", "Danh sách tiện nghi mặc định đã được tinh gọn, chỉ giữ các tiện nghi hợp lệ như Điều hòa, Nóng lạnh và Nội thất cơ bản. Các dịch vụ không cần thiết đã được loại bỏ khỏi giao diện và dữ liệu demo.")

    add_heading(doc, "3.4. Luồng hợp đồng và hóa đơn", 2)
    add_body(doc, "Khi tạo hợp đồng, hệ thống gắn phòng với người thuê, thời hạn, tiền cọc và giá thuê. Hóa đơn được lập từ hợp đồng hiệu lực, gồm kỳ hóa đơn, tiền thuê và tổng tiền điện nước/dịch vụ. Khi xác nhận thanh toán, hóa đơn chuyển sang trạng thái đã thanh toán và ghi nhận ngày thanh toán.")
    rows = [
        ("Hợp đồng", "Tạo mới", "Ghi nhận phòng, người thuê, thời hạn, cọc và giá thuê."),
        ("Hợp đồng", "Gia hạn", "Cập nhật ngày kết thúc và trạng thái hợp đồng."),
        ("Hợp đồng", "Kết thúc", "Chuyển hợp đồng sang lịch sử, cập nhật phòng về trạng thái trống."),
        ("Hóa đơn", "Lập hóa đơn", "Tạo hóa đơn theo kỳ, hợp đồng và tổng chi phí."),
        ("Hóa đơn", "Thanh toán", "Xác nhận thanh toán và cho phép in hóa đơn."),
    ]
    add_table(doc, ["Nghiệp vụ", "Thao tác", "Kết quả"], rows, [3.0, 4.0, 9.2])

    add_heading(doc, "3.5. Import mẫu in", 2)
    add_body(doc, "Hệ thống hỗ trợ import mẫu hợp đồng và hóa đơn dạng HTML. Mẫu dùng các biến như {{CONTRACT_CODE}}, {{ROOM_CODE}}, {{TENANT_NAME}}, {{INVOICE_CODE}}, {{TOTAL_AMOUNT}}. Khi người dùng bấm in, frontend trộn dữ liệu thực tế vào mẫu và mở cửa sổ in riêng.")


def chapter_4(doc):
    add_heading(doc, "Chương 4. Thiết kế cơ sở dữ liệu", 1)
    add_heading(doc, "4.1. Tổng quan cơ sở dữ liệu", 2)
    add_body(doc, "Cơ sở dữ liệu MySQL của hệ thống có tên orange_rental. Các bảng được chia thành nhóm: phân quyền, quản lý phòng, người thuê/hợp đồng, hóa đơn/thanh toán, AI gợi ý giá và cấu hình hệ thống. File tạo bảng là schema.mysql.sql, file dữ liệu mẫu là seed.mysql.sql.")

    rows = [
        ("Phân quyền", "roles, permissions, role_permissions, users, user_permissions", "Lưu vai trò, tài khoản và quyền chức năng."),
        ("Phòng", "rooms, amenities, room_amenities", "Lưu thông tin phòng, giá thuê, trạng thái và tiện nghi."),
        ("Người thuê", "tenants", "Lưu hồ sơ người thuê và phòng hiện tại."),
        ("Hợp đồng", "contracts", "Lưu thời hạn, giá thuê, tiền cọc và trạng thái hợp đồng."),
        ("Hóa đơn", "invoices, invoice_items, payments", "Lưu hóa đơn, chi tiết khoản thu và thanh toán."),
        ("AI", "price_suggestions, price_suggestion_factors, ai_price_training_samples, ai_price_models", "Lưu dữ liệu gợi ý giá, mẫu huấn luyện và model AI."),
        ("Cấu hình", "system_settings", "Lưu các tham số cấu hình hệ thống."),
    ]
    add_table(doc, ["Nhóm", "Bảng", "Mục đích"], rows, [3.0, 6.2, 7.0])

    add_heading(doc, "4.2. Mô tả một số bảng chính", 2)
    rows = [
        ("users", "user_code, full_name, phone, username, password_hash, role_id, status", "Quản lý tài khoản đăng nhập."),
        ("rooms", "room_code, area_m2, rent_price, electric_price, water_price, tenant_name, status", "Quản lý phòng trọ và trạng thái phòng."),
        ("contracts", "contract_code, room_id, tenant_id, start_date, end_date, deposit_amount, rent_price, status", "Quản lý hợp đồng thuê phòng."),
        ("invoices", "invoice_code, contract_id, room_id, tenant_id, billing_period, rent_amount, utility_amount, total_amount, status", "Quản lý hóa đơn theo kỳ."),
        ("payments", "payment_code, invoice_id, amount, payment_date, method, note", "Ghi nhận thanh toán hóa đơn."),
        ("ai_price_training_samples", "sample_code, area_m2, floor_number, max_occupants, market_area, furniture_level, observed_price", "Lưu mẫu huấn luyện AI gợi ý giá."),
        ("ai_price_models", "model_code, algorithm, weights_json, feature_means_json, training_rows, mae, rmse, r2", "Lưu model AI đã huấn luyện."),
    ]
    add_table(doc, ["Bảng", "Trường chính", "Ý nghĩa"], rows, [3.4, 7.2, 5.6])

    add_heading(doc, "4.3. Ràng buộc và quan hệ", 2)
    add_bullets(doc, [
        "users liên kết roles để xác định vai trò mặc định.",
        "user_permissions liên kết users và permissions để phân quyền riêng từng tài khoản.",
        "rooms liên kết room_amenities và amenities để quản lý tiện nghi theo từng phòng.",
        "contracts liên kết rooms và tenants để xác định hợp đồng thuê.",
        "invoices liên kết contracts, rooms và tenants để lập hóa đơn theo hợp đồng.",
        "payments liên kết invoices để ghi nhận lịch sử thanh toán.",
        "ai_price_models lưu model đang active để backend dùng khi dự đoán giá thuê.",
    ])


def chapter_5(doc):
    add_heading(doc, "Chương 5. Cài đặt và triển khai phần mềm", 1)
    add_heading(doc, "5.1. Cấu trúc thư mục", 2)
    add_code_block(doc, r"""D:\ORANGE
├─ rental_ai_frontend
│  ├─ index.html
│  ├─ styles.css
│  └─ app.js
├─ rental_ai_backend
│  ├─ server.js
│  ├─ config.js
│  ├─ package.json
│  └─ database
│     ├─ schema.mysql.sql
│     ├─ seed.mysql.sql
│     ├─ init-database.js
│     └─ mysql-store.js
├─ MAU_IN
│  ├─ mau_hop_dong.html
│  └─ mau_hoa_don.html
└─ DEMO
   ├─ 01_CHAY_PHAN_MEM_ORANGE.cmd
   ├─ 02_NAP_DU_LIEU_MAU.cmd
   ├─ 03_HUAN_LUYEN_AI.cmd
   └─ 04_KIEM_TRA_DEMO.cmd""")

    add_heading(doc, "5.2. Backend API", 2)
    rows = [
        ("GET /api/health", "Kiểm tra backend và database."),
        ("POST /api/auth/login", "Đăng nhập và trả token cùng thông tin tài khoản."),
        ("GET/POST/PUT/DELETE /api/rooms", "Quản lý phòng trọ."),
        ("GET/POST /api/tenants", "Quản lý người thuê."),
        ("GET/POST /api/contracts", "Tạo và lấy danh sách hợp đồng."),
        ("PUT /api/contracts/:code/renew", "Gia hạn hợp đồng."),
        ("PUT /api/contracts/:code/terminate", "Kết thúc hợp đồng."),
        ("GET/POST /api/invoices", "Lập và lấy danh sách hóa đơn."),
        ("PUT /api/invoices/:code/confirm-payment", "Xác nhận thanh toán hóa đơn."),
        ("GET/POST /api/ai/price-model", "Xem trạng thái và huấn luyện model AI."),
        ("POST /api/price-suggestions", "Gợi ý giá thuê từ model AI."),
    ]
    add_table(doc, ["API", "Chức năng"], rows, [6.0, 10.2])

    add_heading(doc, "5.3. Frontend", 2)
    add_body(doc, "Frontend được xây dựng bằng HTML, CSS và JavaScript thuần, không phụ thuộc framework. Cách làm này phù hợp với đồ án demo vì dễ chạy, dễ mở trực tiếp, dễ kiểm tra từng module. Giao diện gồm sidebar module, vùng nội dung chính, các bảng dữ liệu, form nhập liệu và các nút thao tác.")
    add_bullets(doc, [
        "Sidebar hiển thị module theo quyền được cấp.",
        "Form quản lý phòng có trường tiện nghi, giá điện nước, trạng thái phòng và thời hạn hợp đồng.",
        "Module hóa đơn chỉ cho in sau khi xác nhận thanh toán.",
        "Module cài đặt hệ thống cho tạo tài khoản và phân chức năng.",
        "Module AI có nút huấn luyện, hiển thị số mẫu, sai số và nguồn dự đoán.",
    ])

    add_heading(doc, "5.4. Demo và vận hành", 2)
    add_body(doc, "Dự án được đóng gói trong thư mục D:\\ORANGE để dễ tìm và phục vụ demo. Người dùng có thể bấm file ORANGE_PHAN_MEM.cmd để chạy phần mềm, hoặc dùng các file trong thư mục DEMO để nạp dữ liệu, huấn luyện AI và kiểm tra hệ thống.")


def chapter_6(doc):
    add_heading(doc, "Chương 6. Mô-đun AI gợi ý giá thuê", 1)
    add_heading(doc, "6.1. Mục tiêu", 2)
    add_body(doc, "Mô-đun AI hỗ trợ chủ trọ tham khảo giá thuê hợp lý dựa trên thông tin phòng, khu vực thị trường và tiện nghi. Chức năng này không thay thế hoàn toàn quyết định kinh doanh, nhưng giúp người quản lý có mức giá đề xuất ban đầu và khoảng giá tham khảo.")

    add_heading(doc, "6.2. Dữ liệu huấn luyện", 2)
    add_body(doc, "Dữ liệu huấn luyện được lưu trong bảng ai_price_training_samples. Tập dữ liệu demo hiện có 80 mẫu, bao gồm dữ liệu nội bộ và dữ liệu tham khảo từ các nguồn web công khai. Các mẫu được quy đổi thành cấu trúc thống nhất để phục vụ huấn luyện.")
    rows = [
        ("area_m2", "Diện tích phòng theo mét vuông."),
        ("floor_number", "Tầng của phòng."),
        ("max_occupants", "Số người tối đa."),
        ("market_area", "Khu vực thị trường: Hà Nội sinh viên, Hà Nội trung tâm, Hà Nội ngoại thành, TP.HCM trung tâm, TP.HCM ngoại vi."),
        ("furniture_level", "Mức nội thất: basic, full, premium."),
        ("has_air_conditioner, has_water_heater", "Có điều hòa, nóng lạnh."),
        ("amenity_count", "Số lượng tiện nghi."),
        ("observed_price", "Giá thuê quan sát được, dùng làm nhãn huấn luyện."),
    ]
    add_table(doc, ["Đặc trưng", "Ý nghĩa"], rows, [5.2, 11.0])

    add_heading(doc, "6.3. Thuật toán", 2)
    add_body(doc, "Backend cài đặt mô hình Ridge Linear Regression. Thuật toán biến đổi dữ liệu đầu vào thành vector đặc trưng, chuẩn hóa theo trung bình và độ lệch chuẩn, sau đó giải hệ tuyến tính có điều chuẩn để hạn chế overfitting. Model đã huấn luyện được lưu trong bảng ai_price_models dưới dạng JSON gồm weights, feature_means và feature_scales.")
    add_code_block(doc, "Giá dự đoán = w0 + w1*area + w2*floor + ... + wn*feature_n\nModel active được dùng khi POST /api/price-suggestions.")

    add_heading(doc, "6.4. Kết quả demo", 2)
    rows = [
        ("Số mẫu huấn luyện", "80"),
        ("Thuật toán", "ridge_linear_regression"),
        ("Sai số trung bình MAE", "Khoảng 354.243đ trên tập demo"),
        ("R2", "Khoảng 0,8562 trên tập demo"),
        ("Nguồn dự đoán", "trained_model khi model đã được huấn luyện"),
    ]
    add_table(doc, ["Chỉ số", "Giá trị"], rows, [5.0, 11.2])
    add_callout(doc, "Đánh giá", "AI trong đồ án là mô hình demo có dữ liệu huấn luyện hữu hạn. Khi triển khai thực tế cần bổ sung lịch sử hợp đồng thật, dữ liệu thị trường được xác minh, đánh giá chéo và cơ chế cập nhật model định kỳ.")


def chapter_7(doc):
    add_heading(doc, "Chương 7. Kiểm thử và đánh giá", 1)
    add_heading(doc, "7.1. Phạm vi kiểm thử", 2)
    add_body(doc, "Kiểm thử tập trung vào các luồng quan trọng: đăng nhập, phân quyền, quản lý phòng, tạo hợp đồng, lập hóa đơn, xác nhận thanh toán, in chứng từ, huấn luyện AI và truy cập dữ liệu MySQL.")

    rows = [
        ("TC01", "Đăng nhập chủ trọ", "Nhập chutro01/12345678", "Đăng nhập thành công, hiển thị module theo quyền."),
        ("TC02", "Phân quyền người thuê", "Đăng nhập tài khoản người thuê", "Chỉ hiện module được cấp quyền."),
        ("TC03", "Sửa trạng thái phòng", "Chọn phòng, đổi trạng thái sang Bảo trì", "Trạng thái lưu xuống MySQL và hiển thị lại đúng."),
        ("TC04", "Lập hóa đơn", "Chọn hợp đồng và nhập chỉ số", "Hóa đơn xuất hiện trong lịch sử hóa đơn."),
        ("TC05", "Xác nhận thanh toán", "Bấm xác nhận thanh toán", "Hóa đơn chuyển đã thanh toán, có ngày thanh toán và nút in."),
        ("TC06", "Import mẫu in", "Import mau_hop_dong.html hoặc mau_hoa_don.html", "Nút in dùng mẫu mới để tạo tài liệu in."),
        ("TC07", "Huấn luyện AI", "Bấm Huấn luyện AI", "Model active được tạo, trạng thái hiển thị số mẫu và sai số."),
        ("TC08", "Gợi ý giá", "Nhập thông tin phòng/khu vực", "API trả suggestedPrice, khoảng giá, confidence và source trained_model."),
    ]
    add_table(doc, ["Mã", "Trường hợp", "Thao tác", "Kết quả mong đợi"], rows, [1.4, 4.0, 5.0, 5.8])

    add_heading(doc, "7.2. Đánh giá", 2)
    add_bullets(doc, [
        "Các module chính đã hoạt động theo luồng nghiệp vụ quản lý phòng trọ.",
        "Dữ liệu được lưu trong MySQL, có thể kiểm tra qua API và nạp lại bằng db:init.",
        "Phân quyền module đã có hiệu lực ở frontend sau đăng nhập.",
        "Mẫu in giúp tách dữ liệu nghiệp vụ khỏi thiết kế chứng từ.",
        "AI đã có quy trình huấn luyện và dự đoán thật, không chỉ là công thức tĩnh.",
    ])


def chapter_8(doc):
    add_heading(doc, "Chương 8. Kết luận và hướng phát triển", 1)
    add_heading(doc, "8.1. Kết luận", 2)
    add_body(doc, "Đồ án ORANGE đã xây dựng được phần mềm quản lý phòng trọ có đầy đủ các nghiệp vụ cốt lõi: quản lý phòng, người thuê, hợp đồng, hóa đơn, thanh toán, doanh thu, phân quyền và gợi ý giá thuê bằng AI. Hệ thống đã được chuyển từ demo frontend đơn thuần sang mô hình có backend thật và cơ sở dữ liệu MySQL.")
    add_body(doc, "Điểm nổi bật của đồ án là có cấu trúc dự án rõ ràng, dữ liệu demo đầy đủ, file chạy nhanh phục vụ trình bày, cơ chế phân quyền theo tài khoản, khả năng import mẫu in và mô-đun AI có huấn luyện từ dữ liệu mẫu.")

    add_heading(doc, "8.2. Hạn chế", 2)
    add_bullets(doc, [
        "Mật khẩu demo chưa hash bằng bcrypt/argon2 như hệ thống production.",
        "Chưa có giao diện quản trị đầy đủ cho toàn bộ cấu hình hệ thống.",
        "AI mới dùng dữ liệu demo và dữ liệu tham khảo, chưa có dữ liệu vận hành dài hạn.",
        "Chưa tích hợp thanh toán trực tuyến, chữ ký số hoặc gửi hóa đơn tự động.",
        "Chưa có bộ test tự động đầy đủ cho toàn bộ API.",
    ])

    add_heading(doc, "8.3. Hướng phát triển", 2)
    add_bullets(doc, [
        "Bổ sung hash mật khẩu, refresh token và phân quyền backend chặt hơn.",
        "Thêm dashboard thống kê theo tháng/quý/năm, biểu đồ doanh thu và công nợ.",
        "Tích hợp gửi hóa đơn qua email/Zalo và xuất PDF chính thức.",
        "Bổ sung lịch sử thay đổi phòng, hợp đồng và hóa đơn.",
        "Mở rộng AI bằng dữ liệu thật, đánh giá chéo, lưu version model và giải thích dự đoán chi tiết hơn.",
        "Triển khai lên server hoặc Docker để dùng trong môi trường nhiều máy.",
    ])


def appendix(doc):
    add_heading(doc, "Phụ lục. Hướng dẫn demo và cấu trúc vận hành", 1)
    add_heading(doc, "A.1. Thông tin chạy demo", 2)
    rows = [
        ("Link web", "http://localhost:4000/"),
        ("Thư mục dự án", r"D:\ORANGE"),
        ("Database", "orange_rental"),
        ("Host MySQL", "localhost:3306"),
        ("File chạy phần mềm", r"D:\ORANGE\ORANGE_PHAN_MEM.cmd"),
        ("File nạp dữ liệu mẫu", r"D:\ORANGE\DEMO\02_NAP_DU_LIEU_MAU.cmd"),
        ("File huấn luyện AI", r"D:\ORANGE\DEMO\03_HUAN_LUYEN_AI.cmd"),
        ("File kiểm tra demo", r"D:\ORANGE\DEMO\04_KIEM_TRA_DEMO.cmd"),
    ]
    add_table(doc, ["Mục", "Giá trị"], rows, [5.0, 11.2])

    add_heading(doc, "A.2. Tài khoản demo", 2)
    rows = [
        ("nhanvien01", "12345678", "Nhân viên hệ thống"),
        ("chutro01", "12345678", "Chủ trọ"),
        ("nguoithue01", "12345678", "Người thuê"),
    ]
    add_table(doc, ["Tên đăng nhập", "Mật khẩu", "Vai trò"], rows, [5.2, 4.0, 7.0])

    add_heading(doc, "A.3. File quan trọng", 2)
    add_bullets(doc, [
        r"D:\ORANGE\rental_ai_frontend\index.html: giao diện chính.",
        r"D:\ORANGE\rental_ai_frontend\app.js: logic frontend, gọi API, phân quyền và in mẫu.",
        r"D:\ORANGE\rental_ai_backend\server.js: backend HTTP API.",
        r"D:\ORANGE\rental_ai_backend\database\mysql-store.js: lớp truy cập MySQL và nghiệp vụ.",
        r"D:\ORANGE\rental_ai_backend\database\schema.mysql.sql: script tạo bảng.",
        r"D:\ORANGE\rental_ai_backend\database\seed.mysql.sql: dữ liệu mẫu.",
        r"D:\ORANGE\MAU_IN\mau_hop_dong.html và mau_hoa_don.html: mẫu in.",
        r"D:\ORANGE\DEMO\AI_NGUON_DU_LIEU_WEB.txt: nguồn dữ liệu tham khảo cho AI.",
    ])

    add_heading(doc, "A.4. Lệnh chạy thủ công", 2)
    add_code_block(doc, r"""cd /d D:\ORANGE\rental_ai_backend
D:\js\npm.cmd run db:init
D:\js\npm.cmd start""")


def build():
    doc = Document()
    setup_styles(doc)
    add_cover(doc)
    add_front_matter(doc)
    chapter_1(doc)
    chapter_2(doc)
    chapter_3(doc)
    chapter_4(doc)
    chapter_5(doc)
    chapter_6(doc)
    chapter_7(doc)
    chapter_8(doc)
    appendix(doc)
    add_header_footer(doc)
    doc.core_properties.title = "Báo cáo đồ án ORANGE"
    doc.core_properties.subject = "Phần mềm quản lý phòng trọ"
    doc.core_properties.author = "ORANGE Project"
    doc.save(DOCX_PATH)
    print(DOCX_PATH)


if __name__ == "__main__":
    build()
