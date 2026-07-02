from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(r"D:\ORANGE\UML_ACTIVITY_QUY_TRINH_CHO_THUE_PHONG.png")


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


def arrow(draw, start, end, label=None, label_offset=(0, 0), color="#334155"):
    x1, y1 = start
    x2, y2 = end
    draw.line((x1, y1, x2, y2), fill=color, width=4)
    # Arrow head
    if abs(x2 - x1) > abs(y2 - y1):
        direction = 1 if x2 > x1 else -1
        head = [(x2, y2), (x2 - direction * 18, y2 - 10), (x2 - direction * 18, y2 + 10)]
    else:
        direction = 1 if y2 > y1 else -1
        head = [(x2, y2), (x2 - 10, y2 - direction * 18), (x2 + 10, y2 - direction * 18)]
    draw.polygon(head, fill=color)
    if label:
        lx = (x1 + x2) / 2 + label_offset[0]
        ly = (y1 + y2) / 2 + label_offset[1]
        draw.rounded_rectangle((lx - 42, ly - 15, lx + 42, ly + 15), radius=12, fill="#ffffff", outline="#cbd5e1")
        bbox = draw.textbbox((0, 0), label, font=FONT_SMALL)
        draw.text((lx - (bbox[2] - bbox[0]) / 2, ly - 10), label, font=FONT_SMALL, fill="#475569")


def poly_arrow(draw, points, label=None, label_pos=None, color="#334155"):
    for i in range(len(points) - 1):
        draw.line((*points[i], *points[i + 1]), fill=color, width=4)
    x1, y1 = points[-2]
    x2, y2 = points[-1]
    if abs(x2 - x1) > abs(y2 - y1):
        direction = 1 if x2 > x1 else -1
        head = [(x2, y2), (x2 - direction * 18, y2 - 10), (x2 - direction * 18, y2 + 10)]
    else:
        direction = 1 if y2 > y1 else -1
        head = [(x2, y2), (x2 - 10, y2 - direction * 18), (x2 + 10, y2 - direction * 18)]
    draw.polygon(head, fill=color)
    if label and label_pos:
        lx, ly = label_pos
        draw.rounded_rectangle((lx - 42, ly - 15, lx + 42, ly + 15), radius=12, fill="#ffffff", outline="#cbd5e1")
        bbox = draw.textbbox((0, 0), label, font=FONT_SMALL)
        draw.text((lx - (bbox[2] - bbox[0]) / 2, ly - 10), label, font=FONT_SMALL, fill="#475569")


def build():
    width, height = 1900, 1580
    img = Image.new("RGB", (width, height), "#eef3f8")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle((45, 40, width - 45, height - 45), radius=24, fill="#ffffff", outline="#ccd6e5", width=2)
    center_text(draw, (90, 70, width - 90, 135), "UML Activity Diagram - Quy trình cho thuê phòng", FONT_TITLE, "#1d4ed8")
    center_text(draw, (90, 130, width - 90, 170), "ORANGE - Hệ thống quản lý phòng trọ tích hợp AI gợi ý giá thuê", FONT_SMALL, "#64748b")

    top = 210
    bottom = 1485
    lane_x = [80, 620, 1240, 1820]
    headers = [
        ("Nhân viên / Chủ trọ", "#eff6ff", "#2563eb"),
        ("Hệ thống ORANGE", "#f5f3ff", "#7c3aed"),
        ("Khách thuê", "#ecfdf5", "#059669"),
    ]

    for idx, (title, fill, stroke) in enumerate(headers):
        x1, x2 = lane_x[idx], lane_x[idx + 1]
        draw.rounded_rectangle((x1, top, x2, bottom), radius=18, fill=fill, outline=stroke, width=3)
        draw.rectangle((x1, top, x2, top + 62), fill=stroke)
        center_text(draw, (x1, top + 12, x2, top + 55), title, FONT_HEAD, "#ffffff")

    # Coordinates
    start = (350, 310)
    check_room = (160, 360, 540, 440)
    d_room = (350, 530)
    no_room = (160, 640, 540, 720)
    no_room_finish = (350, 820)
    receive = (1375, 610, 1685, 690)
    verify = (1375, 760, 1685, 840)
    d_docs = (1515, 950)
    create_contract = (745, 1020, 1115, 1110)
    update_room = (745, 1180, 1115, 1270)
    monitor = (160, 1220, 540, 1320)
    d_end = (350, 1420)
    finish = (930, 1420)

    # Start node
    draw.ellipse((start[0] - 18, start[1] - 18, start[0] + 18, start[1] + 18), fill="#172033")

    action(draw, check_room, "Kiểm tra danh sách phòng trống và giá hiện tại", fill="#ffffff", outline="#2563eb")
    decision(draw, d_room[0], d_room[1], 250, 130, "Còn phòng trống?")
    action(draw, no_room, "Thông báo hết phòng hoặc hẹn lịch xem phòng khác", fill="#ffffff", outline="#2563eb")
    draw.ellipse((no_room_finish[0] - 20, no_room_finish[1] - 20, no_room_finish[0] + 20, no_room_finish[1] + 20), fill="#ffffff", outline="#172033", width=5)
    draw.ellipse((no_room_finish[0] - 11, no_room_finish[1] - 11, no_room_finish[0] + 11, no_room_finish[1] + 11), fill="#172033")
    action(draw, receive, "Tiếp nhận thông tin khách thuê", fill="#ffffff", outline="#059669")
    action(draw, verify, "Xác minh giấy tờ cần thiết", fill="#ffffff", outline="#059669")
    decision(draw, d_docs[0], d_docs[1], 260, 130, "Giấy tờ hợp lệ?")
    action(draw, create_contract, "Tạo hợp đồng: tiền cọc, ngày nhận phòng, kỳ thanh toán", fill="#ffffff", outline="#7c3aed")
    action(draw, update_room, "Cập nhật phòng đang thuê và tạo lịch hóa đơn đầu tiên", fill="#ffffff", outline="#7c3aed")
    action(draw, monitor, "Theo dõi thanh toán định kỳ và xử lý hợp đồng", fill="#ffffff", outline="#2563eb")
    decision(draw, d_end[0], d_end[1], 260, 130, "Gia hạn hoặc kết thúc?")
    draw.ellipse((finish[0] - 22, finish[1] - 22, finish[0] + 22, finish[1] + 22), fill="#ffffff", outline="#172033", width=5)
    draw.ellipse((finish[0] - 12, finish[1] - 12, finish[0] + 12, finish[1] + 12), fill="#172033")

    # Arrows
    arrow(draw, (350, 328), (350, 360))
    arrow(draw, (350, 440), (350, 465))
    poly_arrow(draw, [(475, 530), (640, 530), (640, 650), (1375, 650)], label="Có", label_pos=(590, 520))
    arrow(draw, (350, 595), (350, 640), label="Không", label_offset=(-150, 0))
    arrow(draw, (350, 720), (350, 800))
    arrow(draw, (1515, 690), (1515, 760))
    arrow(draw, (1515, 840), (1515, 875))
    poly_arrow(draw, [(1515, 1005), (1515, 1060), (1115, 1060)], label="Hợp lệ", label_pos=(1370, 1045))
    poly_arrow(draw, [(1385, 950), (1275, 950), (1275, 790), (1375, 790)], label="Không", label_pos=(1280, 930))
    arrow(draw, (930, 1110), (930, 1180))
    poly_arrow(draw, [(745, 1225), (540, 1270)], label=None)
    arrow(draw, (350, 1320), (350, 1355))
    poly_arrow(draw, [(480, 1420), (908, 1420)], label="Kết thúc", label_pos=(668, 1398))
    poly_arrow(draw, [(350, 1355), (350, 1135), (745, 1065)], label="Gia hạn", label_pos=(445, 1150))

    # Annotations
    draw.rounded_rectangle((126, 255, 560, 292), radius=14, fill="#ffffff", outline="#cbd5e1")
    center_text(draw, (126, 261, 560, 290), "Bắt đầu khi có khách muốn thuê phòng", FONT_SMALL, "#475569")
    draw.rounded_rectangle((1245, 1100, 1775, 1155), radius=14, fill="#ffffff", outline="#cbd5e1")
    center_text(draw, (1245, 1110, 1775, 1145), "Khách thuê cung cấp thông tin và xác nhận điều khoản", FONT_SMALL, "#475569")

    center_text(
        draw,
        (90, height - 58, width - 90, height - 32),
        "Tương ứng báo cáo: Quy trình cho thuê phòng; Phân tích nghiệp vụ hợp đồng; Mô-đun tạo hợp đồng và lập hóa đơn.",
        FONT_SMALL,
        "#64748b",
    )

    img.save(OUT, "PNG")
    return OUT


if __name__ == "__main__":
    print(build())
