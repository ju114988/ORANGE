from pathlib import Path
from datetime import date
import math
import textwrap

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.shared import Cm, Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


ROOT = Path(r"D:\ORANGE")
OUT = Path(r"C:\Users\HUY\Downloads\BAO_CAO_DO_AN_TOT_NGHIEP_ORANGE_2.0.14.docx")
ASSET_DIR = ROOT / "_report_assets"
ASSET_DIR.mkdir(exist_ok=True)

ORANGE = "#F97316"
DARK = "#172033"
BLUE = "#2563EB"
GREEN = "#059669"
LIGHT = "#F5F7FA"
MUTED = "#667085"
RED = "#C2413A"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill.replace("#", ""))


def set_cell_margins(cell, top=100, start=120, bottom=100, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_widths(table, widths_cm):
    table.autofit = False
    for row in table.rows:
        for index, width in enumerate(widths_cm):
            row.cells[index].width = Cm(width)
            set_cell_margins(row.cells[index])
            row.cells[index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_row_cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def create_numbering_instance(doc):
    numbering = doc.part.numbering_part.element
    num_ids = [
        int(node.get(qn("w:numId")))
        for node in numbering.findall(qn("w:num"))
    ]
    num_id = max(num_ids, default=0) + 1
    base_num = numbering.find(f"{qn('w:num')}[@{qn('w:numId')}='5']")
    if base_num is None:
        base_num = numbering.findall(qn("w:num"))[0]
    abstract_id = base_num.find(qn("w:abstractNumId")).get(qn("w:val"))
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(num_id))
    abstract_ref = OxmlElement("w:abstractNumId")
    abstract_ref.set(qn("w:val"), abstract_id)
    num.append(abstract_ref)
    numbering.append(num)
    return num_id


def set_run_font(run, size=13, bold=False, color="000000", italic=False):
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor.from_string(color.replace("#", ""))


def add_field(paragraph, field_code):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = field_code
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, separate, text, end])
    set_run_font(run, 10, color=MUTED)


def add_page_number(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Trang ")
    set_run_font(r, 10, color=MUTED)
    add_field(p, "PAGE")


def add_header(section):
    header = section.header
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("ORANGE 2.0.14 | Hệ thống quản lý phòng trọ tích hợp AI")
    set_run_font(r, 9, color=MUTED)


FONT_REGULAR = r"C:\Windows\Fonts\arial.ttf"
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def draw_centered(draw, xy, text, fnt, fill):
    box = draw.textbbox((0, 0), text, font=fnt)
    draw.text((xy[0] - (box[2] - box[0]) / 2, xy[1]), text, font=fnt, fill=fill)


def pil_box(draw, box, title, lines, color=BLUE):
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=20, fill="white", outline=color, width=4)
    draw_centered(draw, ((x1 + x2) / 2, y1 + 18), title, font(29, True), color)
    y = y1 + 72
    for line in lines:
        for wrapped in textwrap.wrap(line, width=max(14, int((x2 - x1) / 17))):
            draw.text((x1 + 20, y), wrapped, font=font(22), fill=DARK)
            y += 31


def pil_arrow(draw, start, end, color=MUTED, width=5):
    draw.line([start, end], fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    length = 18
    a1 = angle + math.pi * 0.82
    a2 = angle - math.pi * 0.82
    p1 = (end[0] + length * math.cos(a1), end[1] + length * math.sin(a1))
    p2 = (end[0] + length * math.cos(a2), end[1] + length * math.sin(a2))
    draw.polygon([end, p1, p2], fill=color)


def make_architecture():
    image = Image.new("RGB", (1800, 1050), "white")
    draw = ImageDraw.Draw(image)
    draw_centered(draw, (900, 30), "Kiến trúc tổng thể hệ thống ORANGE", font(42, True), DARK)
    pil_box(draw, (60, 180, 500, 510), "Lớp giao diện", [
        "HTML5, CSS3, JavaScript",
        "SPA theo module nghiệp vụ",
        "Fetch API, responsive UI",
        "PWA + Electron desktop"
    ], ORANGE)
    pil_box(draw, (680, 180, 1120, 510), "Lớp dịch vụ", [
        "Node.js HTTP Server",
        "REST API JSON",
        "Xác thực phiên đăng nhập",
        "Điều phối nghiệp vụ"
    ], BLUE)
    pil_box(draw, (1300, 180, 1740, 510), "Lớp dữ liệu", [
        "MySQL orange_rental",
        "Khóa ngoại, chỉ mục",
        "Giao dịch và ràng buộc",
        "Dữ liệu nghiệp vụ + AI"
    ], GREEN)
    pil_box(draw, (300, 680, 760, 980), "Dịch vụ AI giá thuê", [
        "Ridge Linear Regression",
        "Chuẩn hóa đặc trưng",
        "Khoảng giá + độ tin cậy",
        "Giải thích yếu tố tác động"
    ], RED)
    pil_box(draw, (1040, 680, 1500, 980), "Chatbot RAG nội bộ", [
        "Kho tri thức động",
        "Vector từ kiểu Word2Vec",
        "Cosine similarity",
        "Trả lời kèm nguồn"
    ], "#7C3AED")
    pil_arrow(draw, (500, 345), (680, 345))
    pil_arrow(draw, (1120, 345), (1300, 345))
    pil_arrow(draw, (830, 510), (620, 680))
    pil_arrow(draw, (970, 510), (1180, 680))
    pil_arrow(draw, (760, 830), (1040, 830))
    path = ASSET_DIR / "architecture.png"
    image.save(path)
    return path


def make_ai_pipeline():
    image = Image.new("RGB", (1800, 850), "white")
    draw = ImageDraw.Draw(image)
    draw_centered(draw, (900, 25), "Quy trình huấn luyện và dự đoán giá thuê", font(42, True), DARK)
    titles = ["Dữ liệu", "Tiền xử lý", "Huấn luyện", "Đánh giá", "Dự đoán"]
    lines = [
        ["7.280 mẫu", "Giá quan sát", "14 đặc trưng"],
        ["Mã hóa one-hot", "Chuẩn hóa z-score", "Tạo vector X"],
        ["Ridge Regression", "λ = 0,35", "Giải hệ tuyến tính"],
        ["MAE, RMSE", "R²", "Chọn model active"],
        ["Giá đề xuất", "Khoảng thấp-cao", "Độ tin cậy"]
    ]
    colors = [ORANGE, "#0EA5E9", "#7C3AED", GREEN, RED]
    xs = [35, 390, 745, 1100, 1455]
    for i, x in enumerate(xs):
        pil_box(draw, (x, 220, x + 310, 620), titles[i], lines[i], colors[i])
        if i < len(xs) - 1:
            pil_arrow(draw, (x + 310, 420), (xs[i + 1], 420))
    draw_centered(draw, (900, 700),
                  "Đầu ra làm tròn 10.000 đồng; biên giá dựa trên RMSE; confidence giới hạn 60-94%.",
                  font(25), MUTED)
    path = ASSET_DIR / "ai_pipeline.png"
    image.save(path)
    return path


def make_rag_pipeline():
    image = Image.new("RGB", (1800, 900), "white")
    draw = ImageDraw.Draw(image)
    draw_centered(draw, (900, 25), "Pipeline chatbot RAG dữ liệu phòng trọ", font(42, True), DARK)
    pil_box(draw, (50, 170, 390, 480), "Nguồn dữ liệu", [
        "Phòng, tiện nghi",
        "Người thuê",
        "Hợp đồng, hóa đơn",
        "Model AI và quy trình"
    ], ORANGE)
    pil_box(draw, (520, 170, 860, 480), "Lập chỉ mục", [
        "Chuẩn hóa tiếng Việt",
        "Tách token",
        "Vector 48 chiều",
        "Cửa sổ ngữ cảnh ±3"
    ], BLUE)
    pil_box(draw, (990, 170, 1330, 480), "Truy xuất", [
        "Vector câu hỏi",
        "Cosine similarity 72%",
        "Token overlap 28%",
        "Xếp hạng tài liệu"
    ], "#7C3AED")
    pil_box(draw, (1400, 510, 1740, 800), "Sinh câu trả lời", [
        "Nhận diện ý định",
        "Tổng hợp dữ liệu thật",
        "Top nguồn liên quan",
        "Trả JSON cho frontend"
    ], GREEN)
    pil_box(draw, (700, 540, 1050, 830), "Câu hỏi người dùng", [
        "Mã phòng cụ thể",
        "Phòng trống",
        "Công nợ, hóa đơn",
        "Hợp đồng, giá thuê"
    ], RED)
    pil_arrow(draw, (390, 325), (520, 325))
    pil_arrow(draw, (860, 325), (990, 325))
    pil_arrow(draw, (875, 540), (1110, 480))
    pil_arrow(draw, (1330, 325), (1550, 510))
    path = ASSET_DIR / "rag_pipeline.png"
    image.save(path)
    return path


def make_metrics():
    image = Image.new("RGB", (1650, 760), "white")
    draw = ImageDraw.Draw(image)
    draw_centered(draw, (825, 25), "Kết quả mô hình AI gợi ý giá thuê PM-001", font(42, True), DARK)
    draw.text((130, 115), "Sai số dự đoán (đồng)", font=font(29, True), fill=DARK)
    base_y = 600
    max_h = 390
    for x, label, value, color in [(250, "MAE", 477633, ORANGE), (520, "RMSE", 609105, RED)]:
        height = int(value / 650000 * max_h)
        draw.rounded_rectangle((x, base_y - height, x + 150, base_y), radius=10, fill=color)
        draw_centered(draw, (x + 75, base_y + 20), label, font(27, True), DARK)
        draw_centered(draw, (x + 75, base_y - height - 42), f"{value:,}".replace(",", "."), font(24, True), color)
    draw.text((1010, 115), "Hệ số xác định R²", font=font(29, True), fill=DARK)
    draw.rounded_rectangle((1080, 220, 1450, 580), radius=20, fill="#ECFDF5", outline=GREEN, width=5)
    draw_centered(draw, (1265, 335), "0,9183", font(60, True), GREEN)
    draw_centered(draw, (1265, 430), "≈ 91,83%", font(32, True), DARK)
    draw_centered(draw, (825, 690),
                  "7.280 mẫu huấn luyện | Dữ liệu mở rộng tổng hợp phục vụ demo và nghiên cứu",
                  font(23), MUTED)
    path = ASSET_DIR / "model_metrics.png"
    image.save(path)
    return path


def make_deployment():
    image = Image.new("RGB", (1800, 850), "white")
    draw = ImageDraw.Draw(image)
    draw_centered(draw, (900, 25), "Mô hình triển khai web và ứng dụng Windows", font(42, True), DARK)
    pil_box(draw, (70, 130, 500, 420), "Trình duyệt Web", [
        "http://localhost:4000",
        "PWA manifest",
        "Service Worker",
        "Cùng mã nguồn frontend"
    ], BLUE)
    pil_box(draw, (70, 510, 500, 800), "Ứng dụng Windows", [
        "Electron 31",
        "Bộ cài NSIS x64",
        "Shortcut Desktop/Start",
        "Quản lý cổng tự động"
    ], ORANGE)
    pil_box(draw, (700, 300, 1140, 650), "Backend ORANGE", [
        "Node.js server.js",
        "REST API + static files",
        "Port 4000/4100-4105",
        "File cấu hình .env"
    ], "#7C3AED")
    pil_box(draw, (1350, 300, 1740, 650), "MySQL", [
        "Database orange_rental",
        "Schema + seed tự động",
        "Dữ liệu nghiệp vụ",
        "Model và mẫu AI"
    ], GREEN)
    pil_arrow(draw, (500, 275), (700, 420))
    pil_arrow(draw, (500, 650), (700, 535))
    pil_arrow(draw, (1140, 475), (1350, 475))
    path = ASSET_DIR / "deployment.png"
    image.save(path)
    return path


def configure_document(doc):
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2)
    sec.bottom_margin = Cm(2)
    sec.left_margin = Cm(3)
    sec.right_margin = Cm(2)
    sec.header_distance = Cm(0.9)
    sec.footer_distance = Cm(1)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    normal.font.size = Pt(13)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.line_spacing = 1.3
    normal.paragraph_format.space_after = Pt(6)

    for style_name, size, color, before, after in [
        ("Heading 1", 16, DARK, 16, 8),
        ("Heading 2", 14, BLUE, 12, 6),
        ("Heading 3", 13, "1F4D78", 8, 4),
    ]:
        style = doc.styles[style_name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color.replace("#", ""))
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    for name in ("List Bullet", "List Number"):
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        style.font.size = Pt(13)
        style.paragraph_format.space_after = Pt(4)

    if "Caption ORANGE" not in [s.name for s in doc.styles]:
        cap = doc.styles.add_style("Caption ORANGE", WD_STYLE_TYPE.PARAGRAPH)
        cap.font.name = "Times New Roman"
        cap._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        cap._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        cap.font.size = Pt(11)
        cap.font.italic = True
        cap.font.color.rgb = RGBColor.from_string(MUTED.replace("#", ""))
        cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(3)
        cap.paragraph_format.space_after = Pt(8)

    for section in doc.sections:
        add_header(section)
        add_page_number(section)


def add_cover(doc, logo):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("TRƯỜNG ........................................................")
    set_run_font(r, 13, bold=True, color=DARK)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("KHOA ............................................................")
    set_run_font(r, 13, bold=True, color=DARK)

    doc.add_paragraph().add_run("")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    logo_shape = p.add_run().add_picture(str(logo), width=Cm(2.5))
    logo_shape._inline.docPr.set("descr", "Logo quả cam của phần mềm ORANGE")

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run("BÁO CÁO ĐỒ ÁN TỐT NGHIỆP")
    set_run_font(r, 20, bold=True, color=DARK)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run("XÂY DỰNG HỆ THỐNG QUẢN LÝ PHÒNG TRỌ")
    set_run_font(r, 18, bold=True, color=ORANGE)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("TÍCH HỢP AI GỢI Ý GIÁ THUÊ VÀ CHATBOT RAG")
    set_run_font(r, 18, bold=True, color=ORANGE)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    r = p.add_run("Sản phẩm: ORANGE | Phiên bản 2.0.14")
    set_run_font(r, 13, bold=True, color=BLUE)

    for _ in range(2):
        doc.add_paragraph()

    table = doc.add_table(rows=4, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    set_table_widths(table, [4.3, 9.7])
    rows = [
        ("Sinh viên thực hiện", "........................................................"),
        ("Mã sinh viên", "........................................................"),
        ("Giảng viên hướng dẫn", "........................................................"),
        ("Chuyên ngành", "Công nghệ thông tin"),
    ]
    for i, (label, value) in enumerate(rows):
        table.cell(i, 0).text = label
        table.cell(i, 1).text = value
        set_cell_shading(table.cell(i, 0), "F2F4F7")
        for run in table.cell(i, 0).paragraphs[0].runs:
            set_run_font(run, 12, bold=True, color=DARK)
        for run in table.cell(i, 1).paragraphs[0].runs:
            set_run_font(run, 12)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(30)
    r = p.add_run(f"Việt Nam, tháng {date.today().month} năm {date.today().year}")
    set_run_font(r, 13, bold=True, color=DARK)
    doc.add_page_break()


def add_title(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run(text.upper())
    set_run_font(r, 16, bold=True, color=DARK)
    return p


def add_body(doc, text, bold_lead=None):
    p = doc.add_paragraph()
    if bold_lead and text.startswith(bold_lead):
        r1 = p.add_run(bold_lead)
        set_run_font(r1, 13, bold=True)
        r2 = p.add_run(text[len(bold_lead):])
        set_run_font(r2, 13)
    else:
        r = p.add_run(text)
        set_run_font(r, 13)
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        r = p.add_run(item)
        set_run_font(r, 13)


def add_numbers(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        r = p.add_run(item)
        set_run_font(r, 13)


def add_figure(doc, image, caption, width_cm=15.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    shape = p.add_run().add_picture(str(image), width=Cm(width_cm))
    shape._inline.docPr.set("descr", caption)
    c = doc.add_paragraph(caption, style="Caption ORANGE")
    return c


def add_table(doc, headers, rows, widths, caption=None):
    if caption:
        p = doc.add_paragraph(caption, style="Caption ORANGE")
        p.paragraph_format.keep_with_next = True
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_widths(table, widths)
    set_repeat_table_header(table.rows[0])
    for i, header in enumerate(headers):
        table.cell(0, i).text = header
        set_cell_shading(table.cell(0, i), "E8EEF5")
        table.cell(0, i).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in table.cell(0, i).paragraphs[0].runs:
            set_run_font(run, 11, bold=True, color=DARK)
    for row_data in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row_data):
            cells[i].text = str(value)
            for run in cells[i].paragraphs[0].runs:
                set_run_font(run, 10.5)
            if i == 0 and len(headers) > 2:
                cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()
    return table


def add_callout(doc, title, text, fill="FFF7ED"):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_widths(table, [15.5])
    set_cell_shading(table.cell(0, 0), fill)
    p = table.cell(0, 0).paragraphs[0]
    r = p.add_run(f"{title}: ")
    set_run_font(r, 12, bold=True, color=ORANGE)
    r = p.add_run(text)
    set_run_font(r, 12, color=DARK)
    doc.add_paragraph()


def build_report():
    architecture = make_architecture()
    ai_pipeline = make_ai_pipeline()
    rag_pipeline = make_rag_pipeline()
    metrics = make_metrics()
    deployment = make_deployment()
    logo = ROOT / "build" / "orange-icon.png"

    doc = Document()
    configure_document(doc)
    add_cover(doc, logo)

    add_title(doc, "Lời cam đoan")
    add_body(doc, "Báo cáo này trình bày quá trình phân tích, thiết kế và xây dựng hệ thống ORANGE - phần mềm quản lý phòng trọ tích hợp trí tuệ nhân tạo. Nội dung kỹ thuật được tổng hợp từ mã nguồn, cơ sở dữ liệu và sản phẩm chạy thực tế của phiên bản 2.0.14. Các số liệu đánh giá mô hình AI được lấy từ model đang hoạt động trong cơ sở dữ liệu tại thời điểm lập báo cáo. Những phần tham khảo từ tài liệu công nghệ được ghi trong danh mục tài liệu tham khảo.")
    add_body(doc, "Sinh viên chịu trách nhiệm về tính trung thực của nội dung, mã nguồn và kết quả thực nghiệm; đồng thời thừa nhận rằng bộ dữ liệu mở rộng dùng để huấn luyện giá thuê hiện mang tính tổng hợp có kiểm soát, chưa thay thế cho tập dữ liệu thị trường được thu thập và kiểm định độc lập.")
    doc.add_page_break()

    add_title(doc, "Tóm tắt đồ án")
    add_body(doc, "Đồ án xây dựng hệ thống ORANGE nhằm số hóa quy trình quản lý phòng trọ từ lúc tạo phòng, tiếp nhận người thuê, lập hợp đồng, gia hạn hoặc kết thúc hợp đồng, lập hóa đơn, xác nhận thanh toán đến theo dõi doanh thu. Hệ thống hỗ trợ ba nhóm người dùng gồm Nhân viên quản trị, Chủ trọ và Người thuê. Quyền truy cập module được cấu hình theo từng tài khoản, nhờ đó giao diện sau đăng nhập chỉ hiển thị các chức năng đã được cấp.")
    add_body(doc, "Frontend được phát triển bằng HTML5, CSS3 và JavaScript, tổ chức theo mô hình ứng dụng một trang. Backend sử dụng Node.js HTTP Server cung cấp REST API và giao tiếp với MySQL qua thư viện mysql2/promise. Sản phẩm có thể chạy trên trình duyệt tại localhost hoặc được đóng gói thành ứng dụng Windows bằng Electron và NSIS.")
    add_body(doc, "Điểm nổi bật của đồ án là module AI gợi ý giá thuê. Hệ thống huấn luyện Ridge Linear Regression từ 7.280 mẫu với các đặc trưng diện tích, tầng, số người tối đa, khu vực, mức nội thất và tiện nghi. Model PM-001 đạt MAE 477.633 đồng, RMSE 609.105 đồng và R² 0,9183. Ngoài ra, chatbot RAG xây dựng kho tri thức động từ dữ liệu phòng, người thuê, hợp đồng, hóa đơn và quy trình nghiệp vụ; sau đó biểu diễn câu hỏi và tài liệu bằng vector từ kiểu Word2Vec nội bộ, xếp hạng theo cosine similarity và độ trùng token.")
    add_callout(doc, "Kết quả chính", "ORANGE 2.0.14 đã hình thành một sản phẩm có thể cài đặt trên Windows, dùng cơ sở dữ liệu MySQL thật, có phân quyền, xử lý nghiệp vụ xuyên suốt và tích hợp hai chức năng AI có thể demo trực tiếp.")

    add_title(doc, "Mục lục")
    toc_items = [
        "Chương 1. Tổng quan đề tài",
        "Chương 2. Phân tích yêu cầu và nghiệp vụ",
        "Chương 3. Kiến trúc và công nghệ sử dụng",
        "Chương 4. Thiết kế và triển khai frontend",
        "Chương 5. Thiết kế backend và cơ sở dữ liệu",
        "Chương 6. Xây dựng AI gợi ý giá thuê",
        "Chương 7. Xây dựng chatbot RAG tư vấn dữ liệu",
        "Chương 8. Kiểm thử, đóng gói và triển khai",
        "Chương 9. Đánh giá và hướng phát triển",
        "Phụ lục A. Danh sách API",
        "Phụ lục B. Kịch bản demo bảo vệ đồ án",
    ]
    add_numbers(doc, toc_items)
    add_title(doc, "Danh mục từ viết tắt")
    add_table(doc, ["Từ viết tắt", "Giải thích"], [
        ("AI", "Artificial Intelligence - Trí tuệ nhân tạo"),
        ("API", "Application Programming Interface"),
        ("CRUD", "Create, Read, Update, Delete"),
        ("DBMS", "Hệ quản trị cơ sở dữ liệu"),
        ("MAE", "Mean Absolute Error"),
        ("RMSE", "Root Mean Squared Error"),
        ("R²", "Hệ số xác định"),
        ("RAG", "Retrieval-Augmented Generation"),
        ("REST", "Representational State Transfer"),
        ("SPA", "Single Page Application"),
        ("PWA", "Progressive Web App"),
        ("RBAC", "Role-Based Access Control"),
    ], [3.2, 12.3])

    doc.add_page_break()
    doc.add_heading("CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI", level=1)
    doc.add_heading("1.1. Bối cảnh và lý do chọn đề tài", level=2)
    add_body(doc, "Hoạt động cho thuê phòng trọ thường được quản lý bằng sổ giấy, bảng tính hoặc các ứng dụng rời rạc. Khi số lượng phòng và người thuê tăng, chủ trọ dễ gặp các vấn đề như trùng hợp đồng, bỏ sót hóa đơn, khó theo dõi công nợ, thiếu lịch sử thanh toán và không có cơ sở định lượng để xác định mức giá phù hợp. Việc phân quyền cho nhân viên cũng khó kiểm soát nếu mọi người dùng chung một tài khoản.")
    add_body(doc, "ORANGE được xây dựng để giải quyết đồng thời ba bài toán: quản lý nghiệp vụ phòng trọ tập trung, hỗ trợ ra quyết định giá thuê bằng mô hình học máy và cung cấp giao diện hỏi đáp dữ liệu tự nhiên. Đề tài có tính thực tiễn vì bao phủ chu trình vận hành hằng ngày, đồng thời có giá trị nghiên cứu khi kết hợp mô hình hồi quy và kỹ thuật truy xuất tăng cường.")
    doc.add_heading("1.2. Mục tiêu", level=2)
    add_bullets(doc, [
        "Xây dựng phần mềm quản lý phòng, tiện nghi, người thuê, hợp đồng, hóa đơn, thanh toán và doanh thu trên một cơ sở dữ liệu thống nhất.",
        "Thiết kế cơ chế phân quyền để mỗi tài khoản chỉ nhìn thấy module được cấp.",
        "Tạo mô hình AI gợi ý giá thuê có thể huấn luyện, lưu phiên bản, đánh giá và giải thích kết quả.",
        "Xây dựng chatbot RAG trả lời câu hỏi từ dữ liệu thật của hệ thống và hiển thị nguồn tham chiếu.",
        "Đóng gói sản phẩm thành bộ cài Windows nhưng vẫn giữ khả năng chạy trên trình duyệt.",
    ])
    doc.add_heading("1.3. Phạm vi", level=2)
    add_body(doc, "Phạm vi nghiệp vụ tập trung vào mô hình nhà trọ hoặc khu phòng cho thuê quy mô nhỏ và vừa. Hệ thống quản lý một cơ sở dữ liệu MySQL cục bộ, phù hợp cho demo và triển khai tại một máy chủ nội bộ. Thanh toán hiện được xác nhận trong phần mềm, chưa tích hợp cổng thanh toán ngân hàng. Dữ liệu huấn luyện mở rộng là dữ liệu tổng hợp theo quy tắc, do đó kết quả AI được xem là công cụ tham khảo chứ chưa phải định giá thương mại.")
    doc.add_heading("1.4. Phương pháp thực hiện", level=2)
    add_numbers(doc, [
        "Khảo sát quy trình cho thuê phòng, lập hợp đồng, lập hóa đơn và thanh toán.",
        "Phân rã hệ thống thành các module nghiệp vụ và xác định quyền truy cập.",
        "Thiết kế schema MySQL với khóa ngoại, ràng buộc và chỉ mục.",
        "Xây dựng frontend, backend REST API và kết nối dữ liệu.",
        "Xây dựng, huấn luyện và đánh giá mô hình AI gợi ý giá.",
        "Tích hợp chatbot RAG, đóng gói Electron và kiểm thử end-to-end.",
    ])

    doc.add_heading("CHƯƠNG 2. PHÂN TÍCH YÊU CẦU VÀ NGHIỆP VỤ", level=1)
    doc.add_heading("2.1. Tác nhân hệ thống", level=2)
    add_table(doc, ["Tác nhân", "Trách nhiệm chính", "Phạm vi mặc định"], [
        ("Nhân viên quản trị", "Quản lý toàn bộ dữ liệu, tài khoản và phân chức năng.", "Toàn quyền hệ thống."),
        ("Chủ trọ", "Theo dõi phòng, hợp đồng, hóa đơn, doanh thu và AI giá thuê.", "Các module vận hành, không mặc định quản trị tài khoản."),
        ("Người thuê", "Theo dõi hợp đồng, hóa đơn và lịch sử thanh toán của bản thân.", "Các chức năng tự phục vụ được cấp."),
    ], [3.4, 7.2, 4.9], "Bảng 2.1. Tác nhân và phạm vi sử dụng")
    doc.add_heading("2.2. Danh sách chức năng", level=2)
    add_table(doc, ["Mã", "Chức năng", "Mô tả"], [
        ("F01", "Đăng nhập", "Xác thực tên đăng nhập, mật khẩu và tải danh sách quyền."),
        ("F02", "Quản lý phòng", "Thêm, sửa, xóa phòng; cập nhật trạng thái, giá và tiện nghi."),
        ("F03", "Quản lý người thuê", "Lưu họ tên, điện thoại, phòng và liên hệ khẩn cấp."),
        ("F04", "Tạo hợp đồng", "Tạo hợp đồng theo phòng trống và người thuê."),
        ("F05", "Gia hạn/kết thúc", "Gia hạn ngày kết thúc hoặc chuyển hợp đồng sang lịch sử."),
        ("F06", "Lập hóa đơn", "Tính tiền thuê, điện nước, dịch vụ theo kỳ."),
        ("F07", "Ghi nhận thanh toán", "Xác nhận thanh toán và lưu ngày thanh toán."),
        ("F08", "Báo cáo doanh thu", "Tổng hợp doanh thu, công nợ và xuất CSV."),
        ("F09", "AI gợi ý giá thuê", "Huấn luyện model và đề xuất khoảng giá."),
        ("F10", "Chatbot RAG", "Hỏi đáp dữ liệu phòng trọ kèm nguồn liên quan."),
        ("F11", "Cài đặt hệ thống", "Tạo, sửa, xóa tài khoản và phân module."),
        ("F12", "Tài khoản của tôi", "Người dùng tự đổi mật khẩu."),
    ], [1.4, 4.1, 10.0], "Bảng 2.2. Danh sách chức năng của ORANGE")
    doc.add_heading("2.3. Quy tắc nghiệp vụ quan trọng", level=2)
    add_bullets(doc, [
        "Một phòng không được có hai hợp đồng hiệu lực bị chồng lấn thời gian.",
        "Thời hạn hợp đồng mặc định của phòng nằm trong khoảng từ 3 đến 12 tháng.",
        "Mỗi hợp đồng chỉ có một hóa đơn cho một kỳ YYYY-MM.",
        "Chỉ hóa đơn đã xác nhận thanh toán mới có ngày thanh toán và đủ điều kiện in bản hoàn tất.",
        "Tài khoản không có quyền module sẽ không nhìn thấy module đó sau đăng nhập.",
        "Chỉ người có quyền system:manage mới được quản trị danh sách tài khoản.",
        "Người dùng chỉ tự đổi mật khẩu của chính mình bằng cách xác nhận mật khẩu hiện tại.",
    ])
    doc.add_heading("2.4. Quy trình cho thuê", level=2)
    add_numbers(doc, [
        "Kiểm tra danh sách phòng trống và mức giá hiện hành.",
        "Tiếp nhận thông tin người thuê và giấy tờ cần thiết.",
        "Tạo hợp đồng, kiểm tra chồng lấn thời gian và cập nhật phòng sang trạng thái đang thuê.",
        "Lập hóa đơn theo tháng từ hợp đồng hiệu lực.",
        "Theo dõi thanh toán, gia hạn hoặc kết thúc hợp đồng.",
    ])

    doc.add_heading("CHƯƠNG 3. KIẾN TRÚC VÀ CÔNG NGHỆ SỬ DỤNG", level=1)
    doc.add_heading("3.1. Kiến trúc tổng thể", level=2)
    add_figure(doc, architecture, "Hình 3.1. Kiến trúc phân lớp của hệ thống ORANGE")
    add_body(doc, "Hệ thống được tổ chức theo kiến trúc ba lớp. Lớp giao diện chịu trách nhiệm hiển thị và tương tác; lớp dịch vụ tiếp nhận HTTP request, kiểm tra dữ liệu và gọi nghiệp vụ; lớp dữ liệu thực thi truy vấn MySQL và giao dịch. Hai dịch vụ AI được tích hợp trong backend để dùng chung nguồn dữ liệu, tránh phát sinh một hạ tầng riêng trong phạm vi đồ án.")
    doc.add_heading("3.2. Công nghệ frontend", level=2)
    add_table(doc, ["Công nghệ", "Vai trò", "Lý do lựa chọn"], [
        ("HTML5", "Xây dựng cấu trúc form, bảng, điều hướng và nội dung.", "Nhẹ, chuẩn web, dễ đóng gói Electron."),
        ("CSS3", "Thiết kế responsive, màu sắc, trạng thái và bố cục.", "Không phụ thuộc framework, kiểm soát giao diện trực tiếp."),
        ("JavaScript", "Quản lý trạng thái, gọi API, render dữ liệu và sự kiện.", "Phù hợp SPA nhỏ, giảm độ phức tạp build."),
        ("Fetch API", "Gửi request JSON tới backend.", "API chuẩn trình duyệt, hỗ trợ Promise."),
        ("PWA", "Manifest và Service Worker.", "Tăng khả năng cài đặt và chạy như ứng dụng."),
    ], [3.2, 5.1, 7.2])
    doc.add_heading("3.3. Công nghệ backend và dữ liệu", level=2)
    add_table(doc, ["Công nghệ", "Vai trò", "Đặc điểm trong dự án"], [
        ("Node.js", "Chạy HTTP server và logic nghiệp vụ.", "Dùng module http nguyên bản, CommonJS."),
        ("mysql2/promise", "Kết nối MySQL bất đồng bộ.", "Connection pool, execute có tham số, transaction."),
        ("MySQL", "Lưu dữ liệu nghiệp vụ và model AI.", "InnoDB, utf8mb4, khóa ngoại, CHECK, index."),
        ("Crypto scrypt", "Băm và xác minh mật khẩu.", "Salt ngẫu nhiên 16 byte, so sánh timingSafeEqual."),
        ("Electron", "Đóng gói web thành ứng dụng Windows.", "Khởi động backend, chọn cổng, mở BrowserWindow."),
        ("electron-builder/NSIS", "Sinh bộ cài .exe.", "Shortcut, icon và chọn thư mục cài đặt."),
    ], [3.3, 5.0, 7.2])
    doc.add_heading("3.4. Lựa chọn kiến trúc", level=2)
    add_body(doc, "Việc không sử dụng framework frontend hoặc backend lớn giúp bộ mã dễ đọc trong bối cảnh đồ án, đồng thời giảm số lớp trừu tượng. Đổi lại, dự án phải tự xử lý routing, xác thực, validate và quản lý trạng thái. Đây là lựa chọn phù hợp cho phiên bản demo, nhưng khi mở rộng nhiều người dùng đồng thời nên chuyển sang framework có middleware, schema validation và test automation tốt hơn.")

    doc.add_heading("CHƯƠNG 4. THIẾT KẾ VÀ TRIỂN KHAI FRONTEND", level=1)
    doc.add_heading("4.1. Cấu trúc giao diện", level=2)
    add_body(doc, "Frontend gồm index.html định nghĩa các màn hình, styles.css quản lý hệ thống giao diện, desktop-app.css tối ưu khi chạy Electron và app.js chứa dữ liệu trạng thái, hàm gọi API, render bảng, xử lý form và phân quyền. Ứng dụng sử dụng một shell chung gồm sidebar, topbar và vùng nội dung. Mỗi module là một section mang thuộc tính data-view-panel; hàm switchView chỉ kích hoạt section tương ứng.")
    add_table(doc, ["Module giao diện", "Thành phần chính", "Tương tác nổi bật"], [
        ("Đăng nhập", "Tên đăng nhập, mật khẩu.", "Nhận token và user permissions."),
        ("Quản lý phòng", "Bảng phòng, bộ lọc, form chỉnh sửa.", "Tiện nghi động, trạng thái, giá và người thuê."),
        ("Người thuê", "Danh sách thẻ và form thêm.", "Tìm kiếm theo tên, phòng, điện thoại."),
        ("Hợp đồng", "Form tạo, bảng hiệu lực, lịch sử.", "Nhấp đúp xem chi tiết, gia hạn/kết thúc."),
        ("Hóa đơn", "Form kỳ hóa đơn và bảng lịch sử.", "Xác nhận thanh toán trước khi in."),
        ("AI giá thuê", "Form đặc trưng, kết quả, chatbot.", "Hiển thị khoảng giá, confidence, factors."),
        ("Cài đặt", "Danh sách tài khoản và permission matrix.", "Sửa tên đăng nhập, phân module."),
        ("Tài khoản của tôi", "Ba ô mật khẩu.", "Đổi mật khẩu cá nhân."),
    ], [3.5, 5.5, 6.5], "Bảng 4.1. Các module frontend")
    doc.add_heading("4.2. Quản lý trạng thái và đồng bộ dữ liệu", level=2)
    add_body(doc, "app.js duy trì các mảng rooms, tenants, contracts, completedContracts, createdInvoices và accounts. Sau mỗi thao tác tạo hoặc cập nhật, frontend không tự giả định kết quả mà gọi lại endpoint GET để tải trạng thái chuẩn từ server. Các hàm normalizeRoom, normalizeTenant, normalizeContract, normalizeInvoice và normalizeAccount chuyển đổi dữ liệu API thành định dạng hiển thị.")
    add_body(doc, "Hàm apiRequest thống nhất cách gửi Content-Type application/json, gắn Authorization Bearer token và chuyển lỗi HTTP thành thông báo người dùng. Các hàm apiGet, apiPost, apiPut và apiDelete là lớp tiện ích mỏng giúp mã xử lý form ngắn gọn hơn.")
    doc.add_heading("4.3. Phân quyền ở giao diện", level=2)
    add_body(doc, "viewPermissionRequirements ánh xạ từng màn hình với một hoặc nhiều permission. applyModulePermissions ẩn cả nút menu và panel nếu người dùng không có quyền. Dấu * biểu thị toàn quyền. Màn hình Tài khoản của tôi là ngoại lệ: mọi tài khoản đã đăng nhập đều được truy cập để tự đổi mật khẩu.")
    add_callout(doc, "Nguyên tắc bảo mật", "Ẩn module ở frontend chỉ cải thiện trải nghiệm, không thay thế kiểm tra quyền ở backend. Các API quản trị tài khoản tiếp tục gọi requireSystemManager trước khi thao tác.")
    doc.add_heading("4.4. Thiết kế trải nghiệm người dùng", level=2)
    add_bullets(doc, [
        "Thanh điều hướng cố định theo module, trạng thái active rõ ràng.",
        "Form sử dụng đơn vị hiển thị cạnh trường số để người dùng chỉ nhập giá trị.",
        "Danh sách tiện nghi có thể cuộn và cho phép thêm tiện nghi tùy chỉnh.",
        "Các bảng có trạng thái màu cho phòng, hợp đồng và hóa đơn.",
        "Thông báo lỗi lấy trực tiếp từ backend để phản ánh đúng nguyên nhân.",
        "Mẫu hợp đồng và hóa đơn có thể import, lưu localStorage và in từ trình duyệt.",
    ])
    doc.add_heading("4.5. Khả năng chạy web và desktop", level=2)
    add_body(doc, "Cùng một frontend được phục vụ qua Node.js tại localhost và được Electron mở trong BrowserWindow. manifest.webmanifest và service-worker.js hỗ trợ hướng PWA. Cách tổ chức này giảm chi phí duy trì hai codebase riêng cho web và desktop.")

    doc.add_heading("CHƯƠNG 5. THIẾT KẾ BACKEND VÀ CƠ SỞ DỮ LIỆU", level=1)
    doc.add_heading("5.1. Tổ chức backend", level=2)
    add_body(doc, "server.js đóng vai trò bộ điều phối HTTP. Mỗi request được chuẩn hóa pathname, ghép method thành route key rồi chuyển tới hàm trong MysqlStore. mysql-store.js tập trung truy vấn, transaction, kiểm tra quy tắc nghiệp vụ, AI và RAG. config.js đọc biến môi trường. Thư mục database chứa schema, dữ liệu seed, migration và chương trình tạo dữ liệu huấn luyện.")
    doc.add_heading("5.2. Thiết kế REST API", level=2)
    add_body(doc, "API sử dụng JSON, mã trạng thái HTTP và đường dẫn theo tài nguyên. Các thao tác danh sách dùng GET; tạo mới dùng POST; cập nhật dùng PUT; xóa dùng DELETE. Lỗi được trả về dưới dạng {error: message}. Backend cũng phục vụ file frontend khi đường dẫn không bắt đầu bằng /api.")
    add_table(doc, ["Nhóm API", "Endpoint tiêu biểu", "Ý nghĩa"], [
        ("Xác thực", "POST /api/auth/login; PUT /api/auth/change-password", "Đăng nhập và đổi mật khẩu cá nhân."),
        ("Phòng", "GET/POST /api/rooms; PUT/DELETE /api/rooms/{code}", "CRUD phòng và tiện nghi."),
        ("Hợp đồng", "POST /api/contracts; PUT .../renew; PUT .../terminate", "Tạo và thay đổi vòng đời hợp đồng."),
        ("Hóa đơn", "POST /api/invoices; PUT .../confirm-payment", "Lập hóa đơn và thanh toán."),
        ("Tài khoản", "GET/POST/PUT/DELETE /api/accounts", "Quản trị người dùng."),
        ("AI", "POST /api/ai/price-model/train; POST /api/price-suggestions", "Huấn luyện và suy luận."),
        ("RAG", "POST /api/chatbot/ask", "Hỏi đáp dữ liệu."),
    ], [2.9, 7.1, 5.5])
    doc.add_heading("5.3. Cơ sở dữ liệu MySQL", level=2)
    add_body(doc, "Cơ sở dữ liệu orange_rental sử dụng charset utf8mb4 và collation utf8mb4_unicode_ci để lưu tiếng Việt. Các bảng được chia thành bốn nhóm: xác thực - phân quyền; phòng - người thuê - hợp đồng; hóa đơn - thanh toán; AI - cấu hình.")
    add_table(doc, ["Nhóm", "Bảng", "Vai trò"], [
        ("Phân quyền", "roles, permissions, role_permissions, users, user_permissions", "RBAC kết hợp quyền tùy chỉnh theo tài khoản."),
        ("Phòng trọ", "rooms, amenities, room_amenities, tenants", "Thông tin phòng, tiện nghi và người thuê."),
        ("Hợp đồng", "contracts", "Thời gian thuê, cọc, giá và trạng thái."),
        ("Tài chính", "invoices, invoice_items, payments", "Công nợ, chi tiết phí và thanh toán."),
        ("AI giá", "ai_price_training_samples, ai_price_models, price_suggestions, price_suggestion_factors", "Mẫu huấn luyện, model và lịch sử gợi ý."),
        ("Cấu hình", "system_settings", "Các giá trị cấu hình theo khóa."),
    ], [3.0, 6.1, 6.4], "Bảng 5.1. Nhóm bảng dữ liệu")
    doc.add_heading("5.4. Toàn vẹn dữ liệu", level=2)
    add_bullets(doc, [
        "UNIQUE bảo đảm không trùng mã người dùng, username, mã phòng, mã hợp đồng và mã hóa đơn.",
        "Khóa ngoại bảo đảm hợp đồng tham chiếu phòng và người thuê hợp lệ.",
        "CHECK end_date > start_date ngăn hợp đồng sai thời gian.",
        "CHECK contract_term_months BETWEEN 3 AND 12 bảo đảm thời hạn hợp lệ.",
        "UNIQUE(contract_id, billing_period) ngăn lập hai hóa đơn cho cùng hợp đồng trong một kỳ.",
        "Chỉ mục theo trạng thái, kỳ hóa đơn, người thuê và ngày thanh toán tăng tốc truy vấn thường dùng.",
    ])
    doc.add_heading("5.5. Transaction và quy tắc chồng lấn", level=2)
    add_body(doc, "Các thao tác liên quan nhiều bảng được bọc transaction. Khi tạo hợp đồng, backend khóa và kiểm tra phòng, tìm hợp đồng có khoảng thời gian giao nhau, tạo hoặc liên kết người thuê, ghi hợp đồng, cập nhật trạng thái phòng và current_room_id. Nếu bất kỳ bước nào lỗi, transaction rollback để tránh dữ liệu nửa chừng.")
    add_body(doc, "Điều kiện chồng lấn được hiểu là hợp đồng cũ có start_date nhỏ hơn hoặc bằng endDate mới và end_date lớn hơn hoặc bằng startDate mới, đồng thời trạng thái thuộc active hoặc renewed. Quy tắc này bảo đảm tại một khoảng thời gian chỉ có một người thuê hợp lệ cho một phòng.")
    doc.add_heading("5.6. Xác thực và bảo mật mật khẩu", level=2)
    add_body(doc, "Sau đăng nhập, server sinh token ngẫu nhiên và lưu ánh xạ token - userCode trong bộ nhớ. Mật khẩu mới được băm bằng crypto.scryptSync với salt ngẫu nhiên 16 byte, lưu theo định dạng $scrypt$salt$derivedKey. Khi xác minh, hệ thống sử dụng timingSafeEqual để giảm rủi ro tấn công timing. Tài khoản seed mặc định vẫn hỗ trợ dạng $demo$1 để thuận tiện khởi tạo, nhưng sau lần đổi mật khẩu sẽ chuyển sang scrypt.")
    add_callout(doc, "Giới hạn hiện tại", "Session lưu trong RAM nên bị mất khi backend khởi động lại và không phù hợp cụm nhiều máy chủ. Phiên bản sản xuất nên dùng JWT ngắn hạn kết hợp refresh token hoặc session store như Redis.")

    doc.add_heading("CHƯƠNG 6. XÂY DỰNG AI GỢI Ý GIÁ THUÊ", level=1)
    doc.add_heading("6.1. Bài toán", level=2)
    add_body(doc, "Mục tiêu của module AI là ước lượng giá thuê phù hợp từ các thuộc tính quan sát được của phòng. Đây là bài toán hồi quy có biến đích observed_price. Kết quả không chỉ là một con số mà gồm giá đề xuất, khoảng giá thấp - cao, độ tin cậy, thông tin model và các yếu tố ảnh hưởng.")
    doc.add_heading("6.2. Bộ dữ liệu", level=2)
    add_body(doc, "Bảng ai_price_training_samples hiện chứa 7.280 mẫu. Trong đó 7.200 mẫu mở rộng được sinh có tính quyết định từ tổ hợp 5 khu vực thị trường, 3 mức nội thất, 16 mức diện tích, 6 tầng và 5 hồ sơ nhu cầu. Giá quan sát được tạo từ hàm cơ sở kết hợp điều chỉnh khu vực, diện tích, nội thất, số người, tiện nghi, tầng, hồ sơ nhu cầu và nhiễu xác định.")
    add_table(doc, ["Nhóm đặc trưng", "Biến", "Cách biểu diễn"], [
        ("Liên tục", "area_m2, floor_number, max_occupants, amenity_count", "Chuẩn hóa theo trung bình và độ lệch chuẩn."),
        ("Khu vực", "Hà Nội trung tâm/ngoại thành, TP.HCM trung tâm/ngoài trung tâm", "One-hot; hanoi_student là mốc."),
        ("Nội thất", "full, premium", "One-hot; basic là mốc."),
        ("Tiện nghi", "has_air_conditioner, has_balcony, has_water_heater", "Biến nhị phân 0/1."),
        ("Hằng số", "bias", "Giữ nguyên 1, không chuẩn hóa."),
    ], [3.1, 6.2, 6.2], "Bảng 6.1. Các đặc trưng của mô hình")
    add_callout(doc, "Tính minh bạch dữ liệu", "Nguồn large_training_demo_2026 là dữ liệu tổng hợp phục vụ đồ án. Báo cáo không coi đây là dữ liệu khảo sát thị trường thật. Hướng phát triển cần thu thập tin đăng hợp pháp, làm sạch địa chỉ và kiểm định theo thời gian.")
    doc.add_heading("6.3. Tiền xử lý", level=2)
    add_body(doc, "Mỗi mẫu được biến đổi thành vector 14 chiều gồm bias và 13 biến số. Các cột từ vị trí 1 được chuẩn hóa z-score theo công thức z = (x - μ) / σ. Việc chuẩn hóa giúp các biến có đơn vị khác nhau không làm mất cân bằng quá trình tối ưu và làm cho hệ số Ridge ổn định hơn.")
    doc.add_heading("6.4. Thuật toán Ridge Linear Regression", level=2)
    add_body(doc, "Mô hình giải bài toán tối thiểu hóa tổng bình phương sai số có thêm thành phần phạt L2. Dạng đóng của nghiệm là w = (XᵀX + λI)⁻¹Xᵀy. Trong ORANGE, λ = 0,35 và hệ số bias không bị phạt. Ma trận tuyến tính được giải bằng khử Gauss-Jordan có chọn pivot lớn nhất theo trị tuyệt đối.")
    add_figure(doc, ai_pipeline, "Hình 6.1. Pipeline huấn luyện và dự đoán giá thuê")
    doc.add_heading("6.5. Đánh giá mô hình", level=2)
    add_body(doc, "Hệ thống tính ba chỉ số. MAE là trung bình trị tuyệt đối sai số, phản ánh mức chênh lệch dễ hiểu theo đơn vị đồng. RMSE phạt mạnh các sai số lớn. R² cho biết tỷ lệ biến thiên giá được mô hình giải thích.")
    add_figure(doc, metrics, "Hình 6.2. Chỉ số đánh giá model PM-001")
    add_table(doc, ["Chỉ số", "Kết quả", "Diễn giải"], [
        ("Số mẫu", "7.280", "Quy mô dữ liệu dùng huấn luyện."),
        ("MAE", "477.633 đồng", "Sai lệch tuyệt đối trung bình khoảng 0,48 triệu đồng."),
        ("RMSE", "609.105 đồng", "Sai số lớn bị phạt mạnh hơn MAE."),
        ("R²", "0,9183", "Model giải thích khoảng 91,83% biến thiên trên tập huấn luyện."),
    ], [3.0, 4.0, 8.5], "Bảng 6.2. Kết quả model đang hoạt động")
    add_body(doc, "R² cao cho thấy mô hình phù hợp với cấu trúc dữ liệu đã sinh. Tuy nhiên, các chỉ số hiện được tính trên chính tập huấn luyện, chưa có train/validation/test split. Vì dữ liệu chủ yếu tổng hợp từ một công thức, kết quả này không được suy rộng trực tiếp sang thị trường thật.")
    doc.add_heading("6.6. Cơ chế suy luận và giải thích", level=2)
    add_body(doc, "Khi nhận input, backend tải model active, chuẩn hóa vector bằng mean và scale đã lưu, nhân với weights để tạo giá dự đoán. Giá được giới hạn tối thiểu 1.000.000 đồng và làm tròn theo 10.000 đồng. Khoảng giá dùng spread lớn hơn giữa 150.000 đồng và RMSE. Confidence được tính từ R², tỷ lệ RMSE trên giá và giới hạn trong 60-94%.")
    add_body(doc, "Để giải thích, hệ thống tính đóng góp của từng feature bằng vector chuẩn hóa nhân trọng số. Các biến cùng nhóm được cộng thành Khu vực, Nội thất và Tiện nghi. Frontend hiển thị sáu yếu tố: diện tích, khu vực, tầng, số người tối đa, nội thất và tiện nghi.")
    doc.add_heading("6.7. Quản lý vòng đời model", level=2)
    add_body(doc, "Mỗi lần huấn luyện, backend tạo mã PM-xxx, vô hiệu hóa model active trước đó và lưu feature_names, weights, means, scales, số mẫu, MAE, RMSE, R². Cơ chế này cho phép truy vết phiên bản và tái sử dụng model mà không cần huấn luyện lại mỗi lần dự đoán.")

    doc.add_heading("CHƯƠNG 7. XÂY DỰNG CHATBOT RAG TƯ VẤN DỮ LIỆU", level=1)
    doc.add_heading("7.1. Mục đích", level=2)
    add_body(doc, "Chatbot giúp người dùng truy vấn dữ liệu bằng tiếng Việt thay vì phải mở từng module. Các câu hỏi điển hình gồm: phòng nào đang trống, thông tin phòng P101, hóa đơn nào chưa thanh toán, hợp đồng sắp hết hạn hoặc AI gợi ý giá dựa trên dữ liệu nào.")
    doc.add_heading("7.2. Xây dựng kho tri thức động", level=2)
    add_body(doc, "Mỗi lượt hỏi, buildRagKnowledgeBase đọc dữ liệu mới nhất từ rooms, tenants, contracts, invoices và model AI. Mỗi bản ghi được chuyển thành một document có id, type, title và content. Hệ thống bổ sung hai tài liệu quy trình cùng tài liệu mô tả AI giá và chatbot. Vì kho tri thức được tạo động, câu trả lời phản ánh trạng thái hiện tại của MySQL.")
    doc.add_heading("7.3. Biểu diễn từ kiểu Word2Vec nội bộ", level=2)
    add_body(doc, "ORANGE không tải mô hình Word2Vec huấn luyện trước từ bên ngoài. Thay vào đó, hệ thống tạo vector nền xác định cho từng token, sau đó cộng thông tin ngữ cảnh trong cửa sổ ba từ ở mỗi phía với hệ số 0,18 và chuẩn hóa vector. Kích thước vector là 48. Cách làm mô phỏng nguyên lý phân bố ngữ nghĩa của Word2Vec ở quy mô nhỏ, giúp demo chạy hoàn toàn cục bộ.")
    add_callout(doc, "Cách gọi chính xác", "Trong báo cáo nên dùng cụm 'vector từ kiểu Word2Vec nội bộ' hoặc 'Word2Vec-inspired'. Không nên tuyên bố hệ thống dùng mô hình Word2Vec pretrained chuẩn nếu chưa huấn luyện bằng skip-gram/CBOW trên corpus lớn.")
    doc.add_heading("7.4. Truy xuất tài liệu", level=2)
    add_body(doc, "Vector câu hỏi là trung bình chuẩn hóa của các token. Mỗi document cũng được biểu diễn tương tự. Điểm xếp hạng bằng 0,72 nhân cosine similarity cộng 0,28 nhân tỷ lệ token overlap. Sau đó hệ thống tăng điểm theo ý định, ví dụ câu hỏi chứa mã phòng, từ phòng trống, hóa đơn hoặc hợp đồng.")
    add_figure(doc, rag_pipeline, "Hình 7.1. Pipeline RAG của chatbot ORANGE")
    doc.add_heading("7.5. Sinh câu trả lời", level=2)
    add_body(doc, "buildRagAnswer nhận diện các ý định có cấu trúc. Nếu có mã phòng, hệ thống trả thông tin đúng phòng. Với câu hỏi phòng trống, hóa đơn, hợp đồng, người thuê hoặc giá, backend tổng hợp trực tiếp từ dữ liệu đã tải. Nếu không thuộc ý định định sẵn, hệ thống trả ba tài liệu liên quan nhất. Kết quả API gồm answer, sources và retrieval metadata.")
    doc.add_heading("7.6. Ưu điểm và hạn chế", level=2)
    add_table(doc, ["Khía cạnh", "Ưu điểm", "Hạn chế"], [
        ("Dữ liệu", "Luôn đồng bộ MySQL, không cần tạo vector database.", "Mỗi lượt hỏi phải xây lại chỉ mục."),
        ("Triển khai", "Chạy offline, không cần API key.", "Khả năng hiểu ngữ nghĩa còn hạn chế."),
        ("Minh bạch", "Trả top nguồn và điểm truy xuất.", "Sinh câu trả lời chủ yếu theo mẫu."),
        ("Bảo mật", "Dữ liệu không gửi ra dịch vụ ngoài.", "Cần bổ sung lọc dữ liệu theo quyền người hỏi."),
    ], [3.0, 6.2, 6.3])

    doc.add_heading("CHƯƠNG 8. KIỂM THỬ, ĐÓNG GÓI VÀ TRIỂN KHAI", level=1)
    doc.add_heading("8.1. Chiến lược kiểm thử", level=2)
    add_body(doc, "Quá trình phát triển sử dụng kiểm thử theo lớp: kiểm tra cú pháp JavaScript bằng node --check; kiểm thử API bằng HTTP request; kiểm tra trực tiếp MySQL; và kiểm thử giao diện trên trình duyệt. Các luồng quan trọng được thử theo trạng thái trước - thao tác - trạng thái sau.")
    add_table(doc, ["Mã TC", "Kịch bản", "Kết quả mong đợi"], [
        ("TC01", "Đăng nhập đúng tài khoản quản trị.", "Nhận token, hiển thị đủ module."),
        ("TC02", "Người thuê truy cập API danh sách tài khoản.", "Backend trả 403."),
        ("TC03", "Quản trị sửa họ tên và username.", "Lưu thành công, username mới đăng nhập được."),
        ("TC04", "Người dùng tự đổi mật khẩu.", "Mật khẩu cũ hết hiệu lực, mật khẩu mới đăng nhập được."),
        ("TC05", "Tạo hợp đồng chồng lấn cùng phòng.", "Backend từ chối."),
        ("TC06", "Lập hóa đơn trùng kỳ.", "Trả lại hóa đơn hiện có hoặc ngăn tạo trùng."),
        ("TC07", "Xác nhận thanh toán.", "Status paid, lưu payment_date và payment."),
        ("TC08", "Huấn luyện model AI.", "Tạo model mới và đặt active."),
        ("TC09", "Hỏi chatbot về phòng.", "Trả câu trả lời và sources."),
    ], [2.0, 7.0, 6.5], "Bảng 8.1. Kịch bản kiểm thử chức năng")
    doc.add_heading("8.2. Triển khai web", level=2)
    add_numbers(doc, [
        "Cài MySQL và tạo thông tin kết nối trong file .env.",
        "Chạy chương trình database/init-database.js để tạo schema, seed và dữ liệu AI.",
        "Khởi động backend bằng node server.js.",
        "Mở http://localhost:4000 trên trình duyệt.",
        "Đăng nhập bằng tài khoản mặc định theo phiên bản, ví dụ orange_2.0.14, mật khẩu 1.",
    ])
    doc.add_heading("8.3. Triển khai ứng dụng Windows", level=2)
    add_figure(doc, deployment, "Hình 8.1. Mô hình triển khai ORANGE")
    add_body(doc, "Electron main process kiểm tra cổng 4000; nếu cổng đang có ORANGE backend thì tái sử dụng, nếu không sẽ chọn lần lượt 4100-4105. Ứng dụng đọc cấu hình MySQL từ thư mục userData, có màn hình nhập cấu hình và tùy chọn khởi tạo database. Backend được require trực tiếp vào tiến trình Electron, sau đó BrowserWindow tải URL localhost.")
    add_body(doc, "electron-builder đóng gói bản x64 bằng NSIS. Bộ cài ORANGE Setup 2.0.14.exe có kích thước khoảng 79 MB, cho phép chọn thư mục cài đặt, tạo shortcut Desktop và Start Menu. File .env không được đóng gói vào ứng dụng để tránh lộ mật khẩu MySQL.")
    doc.add_heading("8.4. Dữ liệu demo hiện tại", level=2)
    add_table(doc, ["Đối tượng", "Số lượng tại thời điểm báo cáo"], [
        ("Phòng", "5"),
        ("Người thuê", "3"),
        ("Hợp đồng", "3"),
        ("Hóa đơn", "2"),
        ("Tài khoản", "2"),
        ("Mẫu huấn luyện AI", "7.280"),
    ], [7.5, 8.0])

    doc.add_heading("CHƯƠNG 9. ĐÁNH GIÁ VÀ HƯỚNG PHÁT TRIỂN", level=1)
    doc.add_heading("9.1. Kết quả đạt được", level=2)
    add_bullets(doc, [
        "Hoàn thiện chuỗi nghiệp vụ từ phòng đến thanh toán và báo cáo.",
        "Dữ liệu lưu thật trên MySQL, có ràng buộc và transaction.",
        "Phân quyền theo tài khoản và ẩn module tương ứng.",
        "Mật khẩu người dùng có thể tự đổi và được băm bằng scrypt.",
        "AI gợi ý giá có quy trình huấn luyện, đánh giá, lưu model và giải thích.",
        "Chatbot RAG chạy cục bộ, truy xuất dữ liệu thật và trả nguồn.",
        "Sản phẩm chạy được trên web và bộ cài Windows.",
    ])
    doc.add_heading("9.2. Hạn chế", level=2)
    add_bullets(doc, [
        "Session lưu trong bộ nhớ và chưa có cơ chế hết hạn rõ ràng.",
        "Một số API nghiệp vụ chưa kiểm tra quyền chi tiết ở backend.",
        "Dữ liệu AI chủ yếu là dữ liệu tổng hợp, chưa đại diện đầy đủ biến động thị trường.",
        "Đánh giá model chưa tách tập kiểm thử độc lập và chưa dùng cross-validation.",
        "RAG chưa sử dụng embedding pretrained hoặc mô hình ngôn ngữ sinh tự do.",
        "Ứng dụng desktop vẫn yêu cầu MySQL cài trên máy hoặc máy chủ truy cập được.",
        "Chưa có hệ thống log, audit trail, backup tự động và CI/CD.",
    ])
    doc.add_heading("9.3. Hướng phát triển", level=2)
    add_numbers(doc, [
        "Chuẩn hóa backend bằng framework như Express/NestJS, middleware xác thực và schema validation.",
        "Bổ sung JWT/refresh token, rate limiting, audit log và mã hóa cấu hình nhạy cảm.",
        "Thu thập dữ liệu thị trường hợp pháp theo quận, thời gian và loại phòng; xây pipeline làm sạch.",
        "Tách train/validation/test, cross-validation và theo dõi drift của giá thuê.",
        "So sánh Ridge với Random Forest, Gradient Boosting, XGBoost và mô hình định lượng bất định.",
        "Nâng cấp RAG bằng embedding tiếng Việt, vector database và LLM cục bộ hoặc API có kiểm soát.",
        "Lọc kho tri thức theo quyền người dùng để bảo đảm người thuê chỉ truy cập dữ liệu bản thân.",
        "Triển khai backend/MySQL trên máy chủ, dùng HTTPS và cơ chế sao lưu định kỳ.",
        "Bổ sung ứng dụng di động hoặc giao diện PWA cho người thuê.",
    ])
    doc.add_heading("9.4. Kết luận", level=2)
    add_body(doc, "ORANGE 2.0.14 chứng minh khả năng xây dựng một hệ thống quản lý phòng trọ tích hợp AI ở mức sản phẩm chạy được. Đồ án không dừng ở giao diện minh họa mà có backend, cơ sở dữ liệu, kiểm soát nghiệp vụ, bộ cài Windows và model AI lưu trong MySQL. Phần AI giá thuê cung cấp một quy trình học máy rõ ràng, còn chatbot RAG cho thấy cách khai thác dữ liệu vận hành bằng ngôn ngữ tự nhiên.")
    add_body(doc, "Giá trị lớn nhất của đề tài là sự kết nối giữa bài toán quản lý thực tế và kỹ thuật AI. Với việc bổ sung dữ liệu thị trường thật, kiểm thử bảo mật và kiến trúc triển khai nhiều người dùng, ORANGE có thể phát triển từ sản phẩm đồ án thành nền tảng vận hành cho nhà trọ quy mô nhỏ và vừa.")

    doc.add_heading("TÀI LIỆU THAM KHẢO", level=1)
    refs = [
        "Node.js Documentation, HTTP module: https://nodejs.org/docs/latest/api/http.html",
        "MySQL Reference Manual: https://dev.mysql.com/doc/refman/en/",
        "Electron Documentation: https://www.electronjs.org/docs/latest/",
        "MDN Web Docs, Fetch API: https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API",
        "Hoerl, A. E. và Kennard, R. W. (1970), Ridge Regression: Biased Estimation for Nonorthogonal Problems.",
        "Mikolov, T. và cộng sự (2013), Efficient Estimation of Word Representations in Vector Space.",
        "Lewis, P. và cộng sự (2020), Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.",
        "Mã nguồn ORANGE 2.0.14 tại D:\\ORANGE, truy cập ngày 19/06/2026.",
    ]
    add_numbers(doc, refs)

    doc.add_heading("PHỤ LỤC A. DANH SÁCH API", level=1)
    api_rows = [
        ("POST", "/api/auth/login", "Đăng nhập."),
        ("PUT", "/api/auth/change-password", "Đổi mật khẩu cá nhân."),
        ("GET/POST", "/api/rooms", "Danh sách hoặc tạo phòng."),
        ("PUT/DELETE", "/api/rooms/{code}", "Sửa hoặc xóa phòng."),
        ("GET/POST", "/api/tenants", "Danh sách hoặc tạo người thuê."),
        ("GET/POST", "/api/contracts", "Danh sách hoặc tạo hợp đồng."),
        ("GET", "/api/contracts/history", "Lịch sử hợp đồng."),
        ("PUT", "/api/contracts/{code}/renew", "Gia hạn hợp đồng."),
        ("PUT", "/api/contracts/{code}/terminate", "Kết thúc hợp đồng."),
        ("GET/POST", "/api/invoices", "Danh sách hoặc lập hóa đơn."),
        ("PUT", "/api/invoices/{code}/confirm-payment", "Xác nhận thanh toán."),
        ("GET/POST", "/api/accounts", "Danh sách hoặc tạo tài khoản."),
        ("PUT/DELETE", "/api/accounts/{id}", "Sửa hoặc xóa tài khoản."),
        ("PUT", "/api/accounts/{id}/permissions", "Phân chức năng."),
        ("GET", "/api/ai/price-model", "Trạng thái model."),
        ("POST", "/api/ai/price-model/train", "Huấn luyện model."),
        ("POST", "/api/price-suggestions", "Gợi ý giá thuê."),
        ("POST", "/api/chatbot/ask", "Hỏi chatbot RAG."),
        ("GET", "/api/reports/revenue", "Báo cáo doanh thu."),
    ]
    add_table(doc, ["Method", "Endpoint", "Mô tả"], api_rows, [2.4, 7.7, 5.4])

    doc.add_heading("PHỤ LỤC B. KỊCH BẢN DEMO BẢO VỆ ĐỒ ÁN", level=1)
    add_numbers(doc, [
        "Khởi động ORANGE và đăng nhập bằng tài khoản quản trị của phiên bản.",
        "Mở Quản lý phòng, thêm một phòng mới với diện tích, giá điện nước và tiện nghi.",
        "Thêm người thuê và tạo hợp đồng cho phòng trống.",
        "Lập hóa đơn theo tháng, nhập điện nước, sau đó xác nhận thanh toán và in hóa đơn.",
        "Mở Cài đặt hệ thống, tạo tài khoản Người thuê và chỉ cấp các module tự phục vụ.",
        "Đăng nhập tài khoản mới để chứng minh module không được cấp đã bị ẩn.",
        "Mở AI gợi ý giá, nhập đặc trưng phòng và giải thích giá đề xuất, khoảng giá, confidence.",
        "Mở chatbot RAG, hỏi phòng trống, thông tin P101 và hóa đơn chưa thanh toán.",
        "Trình bày model PM-001, 7.280 mẫu, MAE, RMSE và R²; nhấn mạnh giới hạn dữ liệu tổng hợp.",
        "Kết thúc bằng sơ đồ triển khai web/Windows và định hướng nâng cấp dữ liệu thật.",
    ])
    add_callout(doc, "Thông điệp khi bảo vệ", "Sản phẩm có đủ ba lớp frontend - backend - database, chạy được thực tế và AI được tích hợp vào luồng nghiệp vụ, không phải một mô hình tách rời.")

    doc.core_properties.title = "Báo cáo đồ án tốt nghiệp ORANGE 2.0.14"
    doc.core_properties.subject = "Hệ thống quản lý phòng trọ tích hợp AI gợi ý giá thuê và chatbot RAG"
    doc.core_properties.author = "Sinh viên thực hiện đồ án ORANGE"
    doc.core_properties.keywords = "ORANGE, quản lý phòng trọ, AI, Ridge Regression, RAG, Word2Vec, Node.js, MySQL, Electron"
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build_report()
