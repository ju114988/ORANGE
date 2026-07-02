from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(r"D:\ORANGE\UML_ACTIVITY_QUY_TRINH_LAP_HOA_DON_THANG.png")


def load_font(name, size):
    path = Path(r"C:\Windows\Fonts") / name
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


FONT_TITLE = load_font("arialbd.ttf", 48)
FONT_HEAD = load_font("arialbd.ttf", 28)
FONT_BOLD = load_font("arialbd.ttf", 24)
FONT = load_font("arial.ttf", 23)
FONT_SMALL = load_font("arial.ttf", 19)


def center_text(draw, box, text, font, fill="#172033", line_gap=6):
    x1, y1, x2, y2 = box
    max_w = x2 - x1 - 28
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textbbox((0, 0), trial, font=font)[2] <= max_w:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    total_h = len(lines) * font.size + (len(lines) - 1) * line_gap
    y = y1 + (y2 - y1 - total_h) / 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        draw.text((x1 + (x2 - x1 - (bbox[2] - bbox[0])) / 2, y), line, font=font, fill=fill)
        y += font.size + line_gap


def action(draw, box, text, fill="#ffffff", outline="#334155"):
    draw.rounded_rectangle(box, radius=28, fill=fill, outline=outline, width=3)
    center_text(draw, box, text, FONT)


def decision(draw, cx, cy, w, h, text):
    points = [(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)]
    draw.polygon(points, fill="#fff7ed", outline="#d97706")
    draw.line(points + [points[0]], fill="#d97706", width=3)
    center_text(draw, (cx - w / 2 + 18, cy - h / 2 + 18, cx + w / 2 - 18, cy + h / 2 - 18), text, FONT_SMALL)


def label(draw, text, x, y):
    bbox = draw.textbbox((0, 0), text, font=FONT_SMALL)
    pad_x, pad_y = 12, 5
    draw.rounded_rectangle(
        (x - (bbox[2] - bbox[0]) / 2 - pad_x, y - 13, x + (bbox[2] - bbox[0]) / 2 + pad_x, y + 15),
        radius=12,
        fill="#ffffff",
        outline="#cbd5e1",
    )
    draw.text((x - (bbox[2] - bbox[0]) / 2, y - 10), text, font=FONT_SMALL, fill="#475569")


def arrow_head(draw, p1, p2, color="#334155"):
    x1, y1 = p1
    x2, y2 = p2
    if abs(x2 - x1) > abs(y2 - y1):
        direction = 1 if x2 > x1 else -1
        head = [(x2, y2), (x2 - direction * 18, y2 - 10), (x2 - direction * 18, y2 + 10)]
    else:
        direction = 1 if y2 > y1 else -1
        head = [(x2, y2), (x2 - 10, y2 - direction * 18), (x2 + 10, y2 - direction * 18)]
    draw.polygon(head, fill=color)


def arrow(draw, start, end, text=None, label_xy=None, color="#334155"):
    draw.line((*start, *end), fill=color, width=4)
    arrow_head(draw, start, end, color)
    if text and label_xy:
        label(draw, text, *label_xy)


def poly_arrow(draw, points, text=None, label_xy=None, color="#334155"):
    for i in range(len(points) - 1):
        draw.line((*points[i], *points[i + 1]), fill=color, width=4)
    arrow_head(draw, points[-2], points[-1], color)
    if text and label_xy:
        label(draw, text, *label_xy)


def final_node(draw, x, y):
    draw.ellipse((x - 22, y - 22, x + 22, y + 22), fill="#ffffff", outline="#172033", width=5)
    draw.ellipse((x - 12, y - 12, x + 12, y + 12), fill="#172033")


def build():
    width, height = 1900, 1660
    img = Image.new("RGB", (width, height), "#eef3f8")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle((45, 40, width - 45, height - 45), radius=24, fill="#ffffff", outline="#ccd6e5", width=2)
    center_text(draw, (90, 70, width - 90, 135), "UML Activity Diagram - Quy trình lập hóa đơn tháng", FONT_TITLE, "#1d4ed8")
    center_text(draw, (90, 130, width - 90, 170), "ORANGE - Hệ thống quản lý phòng trọ tích hợp AI gợi ý giá thuê", FONT_SMALL, "#64748b")

    top = 210
    bottom = 1545
    lane_x = [80, 620, 1240, 1820]
    headers = [
        ("Nhân viên / Chủ trọ", "#eff6ff", "#2563eb"),
        ("Hệ thống ORANGE", "#f5f3ff", "#7c3aed"),
        ("Người thuê", "#ecfdf5", "#059669"),
    ]
    for idx, (title, fill, stroke) in enumerate(headers):
        x1, x2 = lane_x[idx], lane_x[idx + 1]
        draw.rounded_rectangle((x1, top, x2, bottom), radius=18, fill=fill, outline=stroke, width=3)
        draw.rectangle((x1, top, x2, top + 62), fill=stroke)
        center_text(draw, (x1, top + 12, x2, top + 55), title, FONT_HEAD, "#ffffff")

    start = (350, 310)
    choose_month = (145, 355, 555, 445)
    load_contracts = (725, 355, 1115, 445)
    input_meter = (145, 545, 555, 635)
    d_meter = (350, 745)
    request_missing = (145, 860, 555, 950)
    calc_total = (725, 710, 1115, 800)
    check_prepaid = (725, 865, 1115, 955)
    d_prepaid = (930, 1065)
    adjust_total = (725, 1160, 1115, 1250)
    save_invoice = (725, 1320, 1115, 1410)
    notify_tenant = (1365, 1320, 1705, 1410)
    tenant_pay = (1365, 1080, 1705, 1170)
    record_payment = (725, 1020, 1115, 1110)
    d_paid = (930, 900)
    partial_status = (145, 1010, 555, 1100)
    paid_status = (145, 1210, 555, 1300)
    finish = (930, 1490)

    draw.ellipse((start[0] - 18, start[1] - 18, start[0] + 18, start[1] + 18), fill="#172033")
    action(draw, choose_month, "Chọn tháng cần lập hóa đơn", outline="#2563eb")
    action(draw, load_contracts, "Lấy danh sách hợp đồng đang hiệu lực", outline="#7c3aed")
    action(draw, input_meter, "Nhập hoặc lấy chỉ số điện nước, phí dịch vụ và khoản phát sinh", outline="#2563eb")
    decision(draw, d_meter[0], d_meter[1], 270, 135, "Đủ dữ liệu chỉ số?")
    action(draw, request_missing, "Bổ sung chỉ số hoặc khoản phát sinh còn thiếu", outline="#2563eb")
    action(draw, calc_total, "Tính tổng tiền thuê, điện nước, dịch vụ và phát sinh", outline="#7c3aed")
    action(draw, check_prepaid, "Kiểm tra các khoản đã thanh toán trước", outline="#7c3aed")
    decision(draw, d_prepaid[0], d_prepaid[1], 270, 135, "Có khoản trả trước?")
    action(draw, adjust_total, "Khấu trừ hoặc điều chỉnh tổng phải thu", outline="#7c3aed")
    action(draw, save_invoice, "Lưu hóa đơn và hiển thị công nợ trên dashboard", outline="#7c3aed")
    action(draw, notify_tenant, "Nhận thông báo hóa đơn tháng", outline="#059669")
    action(draw, tenant_pay, "Thanh toán hóa đơn", outline="#059669")
    action(draw, record_payment, "Ghi nhận thanh toán và tạo lịch sử giao dịch", outline="#7c3aed")
    decision(draw, d_paid[0], d_paid[1], 270, 135, "Thanh toán đủ?")
    action(draw, partial_status, "Cập nhật trạng thái: thanh toán một phần / còn nợ", outline="#2563eb")
    action(draw, paid_status, "Cập nhật trạng thái: đã thanh toán", outline="#2563eb")
    final_node(draw, *finish)

    # Main invoice creation flow
    arrow(draw, (350, 328), (350, 355))
    poly_arrow(draw, [(555, 400), (725, 400)])
    poly_arrow(draw, [(930, 445), (930, 500), (350, 500), (350, 545)])
    arrow(draw, (350, 635), (350, 678))
    poly_arrow(draw, [(485, 745), (620, 745), (620, 755), (725, 755)], "Đủ", (595, 720))
    arrow(draw, (350, 812), (350, 860), "Thiếu", (220, 832))
    poly_arrow(draw, [(350, 950), (350, 1000), (110, 1000), (110, 590), (145, 590)])
    arrow(draw, (930, 800), (930, 865))
    arrow(draw, (930, 955), (930, 998))
    poly_arrow(draw, [(795, 1065), (650, 1065), (650, 1205), (725, 1205)], "Có", (676, 1090))
    arrow(draw, (930, 1132), (930, 1160))
    poly_arrow(draw, [(1065, 1065), (1170, 1065), (1170, 1365), (1115, 1365)], "Không", (1165, 1090))
    arrow(draw, (930, 1250), (930, 1320))
    poly_arrow(draw, [(1115, 1365), (1365, 1365)])

    # Payment flow
    arrow(draw, (1535, 1320), (1535, 1170))
    poly_arrow(draw, [(1365, 1125), (1115, 1065)])
    arrow(draw, (930, 1020), (930, 968))
    poly_arrow(draw, [(795, 900), (555, 1055)], "Không", (666, 955))
    poly_arrow(draw, [(795, 930), (555, 1255)], None)
    label(draw, "Có", 674, 1115)
    poly_arrow(draw, [(350, 1100), (350, 1160), (930, 1160), (930, 1468)], None)
    poly_arrow(draw, [(350, 1300), (350, 1490), (908, 1490)], None)

    draw.rounded_rectangle((118, 260, 580, 296), radius=14, fill="#ffffff", outline="#cbd5e1")
    center_text(draw, (118, 266, 580, 294), "Bắt đầu khi đến kỳ lập hóa đơn tháng", FONT_SMALL, "#475569")
    draw.rounded_rectangle((1245, 1242, 1780, 1295), radius=14, fill="#ffffff", outline="#cbd5e1")
    center_text(draw, (1245, 1252, 1780, 1285), "Người thuê xem hóa đơn và thực hiện thanh toán", FONT_SMALL, "#475569")

    center_text(
        draw,
        (90, height - 58, width - 90, height - 32),
        "Tương ứng báo cáo: Quy trình lập hóa đơn tháng; Mô-đun hóa đơn và thanh toán; Ghi nhận thanh toán.",
        FONT_SMALL,
        "#64748b",
    )

    img.save(OUT, "PNG")
    return OUT


def build():
    width, height = 1900, 2020
    img = Image.new("RGB", (width, height), "#eef3f8")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle((45, 40, width - 45, height - 45), radius=24, fill="#ffffff", outline="#ccd6e5", width=2)
    center_text(draw, (90, 70, width - 90, 135), "UML Activity Diagram - Quy trình lập hóa đơn tháng", FONT_TITLE, "#1d4ed8")
    center_text(draw, (90, 130, width - 90, 170), "ORANGE - Hệ thống quản lý phòng trọ tích hợp AI gợi ý giá thuê", FONT_SMALL, "#64748b")

    top = 210
    bottom = 1900
    lane_x = [80, 620, 1240, 1820]
    headers = [
        ("Nhân viên / Chủ trọ", "#eff6ff", "#2563eb"),
        ("Hệ thống ORANGE", "#f5f3ff", "#7c3aed"),
        ("Người thuê", "#ecfdf5", "#059669"),
    ]
    for idx, (title, fill, stroke) in enumerate(headers):
        x1, x2 = lane_x[idx], lane_x[idx + 1]
        draw.rounded_rectangle((x1, top, x2, bottom), radius=18, fill=fill, outline=stroke, width=3)
        draw.rectangle((x1, top, x2, top + 62), fill=stroke)
        center_text(draw, (x1, top + 12, x2, top + 55), title, FONT_HEAD, "#ffffff")

    start = (350, 310)
    choose_month = (145, 355, 555, 445)
    load_contracts = (725, 355, 1115, 445)
    input_meter = (145, 535, 555, 625)
    d_meter = (350, 755)
    supplement = (145, 865, 555, 955)
    calc_total = (725, 700, 1115, 790)
    check_prepaid = (725, 850, 1115, 940)
    d_prepaid = (930, 1060)
    adjust_total = (725, 1170, 1115, 1260)
    save_invoice = (725, 1340, 1115, 1430)
    notify_tenant = (1365, 1340, 1705, 1430)
    tenant_pay = (1365, 1505, 1705, 1595)
    record_payment = (725, 1505, 1115, 1595)
    d_paid = (930, 1705)
    partial_status = (145, 1645, 555, 1735)
    paid_status = (725, 1810, 1115, 1880)
    partial_finish = (350, 1825)
    finish = (930, 1930)

    draw.ellipse((start[0] - 18, start[1] - 18, start[0] + 18, start[1] + 18), fill="#172033")
    action(draw, choose_month, "Chọn tháng cần lập hóa đơn", outline="#2563eb")
    action(draw, load_contracts, "Lấy danh sách hợp đồng đang hiệu lực", outline="#7c3aed")
    action(draw, input_meter, "Nhập hoặc lấy chỉ số điện nước, phí dịch vụ và khoản phát sinh", outline="#2563eb")
    decision(draw, d_meter[0], d_meter[1], 270, 135, "Đủ dữ liệu chỉ số?")
    action(draw, supplement, "Bổ sung chỉ số hoặc khoản phát sinh còn thiếu", outline="#2563eb")
    action(draw, calc_total, "Tính tổng tiền thuê, điện nước, dịch vụ và phát sinh", outline="#7c3aed")
    action(draw, check_prepaid, "Kiểm tra các khoản đã thanh toán trước", outline="#7c3aed")
    decision(draw, d_prepaid[0], d_prepaid[1], 270, 135, "Có khoản trả trước?")
    action(draw, adjust_total, "Khấu trừ hoặc điều chỉnh tổng phải thu", outline="#7c3aed")
    action(draw, save_invoice, "Lưu hóa đơn và hiển thị công nợ trên dashboard", outline="#7c3aed")
    action(draw, notify_tenant, "Nhận thông báo hóa đơn tháng", outline="#059669")
    action(draw, tenant_pay, "Thanh toán hóa đơn", outline="#059669")
    action(draw, record_payment, "Ghi nhận thanh toán và tạo lịch sử giao dịch", outline="#7c3aed")
    decision(draw, d_paid[0], d_paid[1], 270, 135, "Thanh toán đủ?")
    action(draw, partial_status, "Cập nhật trạng thái: thanh toán một phần / còn nợ", outline="#2563eb")
    action(draw, paid_status, "Cập nhật trạng thái: đã thanh toán", outline="#7c3aed")
    final_node(draw, *partial_finish)
    final_node(draw, *finish)

    arrow(draw, (350, 328), (350, 355))
    poly_arrow(draw, [(555, 400), (725, 400)])
    poly_arrow(draw, [(930, 445), (930, 490), (350, 490), (350, 535)])
    arrow(draw, (350, 625), (350, 688))
    poly_arrow(draw, [(485, 755), (620, 755), (620, 745), (725, 745)], "Đủ", (590, 728))
    arrow(draw, (350, 822), (350, 865), "Thiếu", (220, 842))
    poly_arrow(draw, [(350, 955), (350, 1005), (105, 1005), (105, 580), (145, 580)])
    arrow(draw, (930, 790), (930, 850))
    arrow(draw, (930, 940), (930, 992))
    arrow(draw, (930, 1128), (930, 1170), "Có", (982, 1146))
    poly_arrow(draw, [(1065, 1060), (1180, 1060), (1180, 1385), (1115, 1385)], "Không", (1174, 1090))
    arrow(draw, (930, 1260), (930, 1340))
    poly_arrow(draw, [(1115, 1385), (1365, 1385)])
    arrow(draw, (1535, 1430), (1535, 1505))
    poly_arrow(draw, [(1365, 1550), (1115, 1550)])
    arrow(draw, (930, 1595), (930, 1638))
    poly_arrow(draw, [(795, 1705), (555, 1690)], "Không", (650, 1668))
    arrow(draw, (350, 1735), (350, 1803))
    arrow(draw, (930, 1772), (930, 1810), "Có", (982, 1785))
    arrow(draw, (930, 1880), (930, 1908))

    draw.rounded_rectangle((118, 260, 580, 296), radius=14, fill="#ffffff", outline="#cbd5e1")
    center_text(draw, (118, 266, 580, 294), "Bắt đầu khi đến kỳ lập hóa đơn tháng", FONT_SMALL, "#475569")
    draw.rounded_rectangle((1245, 1242, 1780, 1295), radius=14, fill="#ffffff", outline="#cbd5e1")
    center_text(draw, (1245, 1252, 1780, 1285), "Người thuê xem hóa đơn và thực hiện thanh toán", FONT_SMALL, "#475569")

    center_text(
        draw,
        (90, height - 58, width - 90, height - 32),
        "Tương ứng báo cáo: Quy trình lập hóa đơn tháng; Mô-đun hóa đơn và thanh toán; Ghi nhận thanh toán.",
        FONT_SMALL,
        "#64748b",
    )

    img.save(OUT, "PNG")
    return OUT


if __name__ == "__main__":
    print(build())
