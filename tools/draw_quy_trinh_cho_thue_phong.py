from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(r"D:\ORANGE\QUY_TRINH_CHO_THUE_PHONG.png")


def load_font(name, size):
    font_path = Path(r"C:\Windows\Fonts") / name
    if font_path.exists():
        return ImageFont.truetype(str(font_path), size)
    return ImageFont.load_default()


FONT_TITLE = load_font("arialbd.ttf", 54)
FONT_BOX_TITLE = load_font("arialbd.ttf", 30)
FONT_BODY = load_font("arial.ttf", 27)
FONT_SMALL = load_font("arial.ttf", 22)
FONT_FOOTER = load_font("arial.ttf", 20)


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textbbox((0, 0), trial, font=font)[2] <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_centered_text(draw, xy, text, font, fill):
    x, y = xy
    box = draw.textbbox((0, 0), text, font=font)
    draw.text((x - (box[2] - box[0]) / 2, y), text, font=font, fill=fill)


def draw_arrow(draw, x, y1, y2, color):
    draw.line((x, y1, x, y2 - 18), fill=color, width=5)
    draw.polygon([(x, y2), (x - 14, y2 - 22), (x + 14, y2 - 22)], fill=color)


def draw_step(draw, index, title, body, x, y, w, h, accent):
    shadow = (0, 0, 0, 28)
    # PIL RGBA shadow pass is simulated with a soft gray offset.
    draw.rounded_rectangle((x + 8, y + 8, x + w + 8, y + h + 8), radius=22, fill="#dbe4ef")
    draw.rounded_rectangle((x, y, x + w, y + h), radius=22, fill="#ffffff", outline="#cbd5e1", width=2)
    draw.rounded_rectangle((x, y, x + 18, y + h), radius=22, fill=accent)
    draw.ellipse((x + 34, y + 32, x + 98, y + 96), fill=accent)
    draw_centered_text(draw, (x + 66, y + 48), str(index), FONT_BOX_TITLE, "#ffffff")

    draw.text((x + 125, y + 30), title, font=FONT_BOX_TITLE, fill="#172033")
    lines = wrap_text(draw, body, FONT_BODY, w - 170)
    text_y = y + 74
    for line in lines[:2]:
        draw.text((x + 125, text_y), line, font=FONT_BODY, fill="#334155")
        text_y += 34


def build():
    width, height = 1700, 1180
    image = Image.new("RGB", (width, height), "#f3f7fb")
    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle((55, 45, width - 55, height - 45), radius=28, fill="#ffffff", outline="#d7e0ec", width=2)
    draw_centered_text(draw, (width / 2, 80), "Quy trình cho thuê phòng", FONT_TITLE, "#1d4ed8")
    draw_centered_text(
        draw,
        (width / 2, 146),
        "Hệ thống quản lý phòng trọ tích hợp AI gợi ý giá thuê",
        FONT_SMALL,
        "#64748b",
    )

    steps = [
        (
            "Kiểm tra phòng trống",
            "Kiểm tra danh sách phòng trống và thông tin giá hiện tại.",
            "#2563eb",
        ),
        (
            "Tiếp nhận khách thuê",
            "Tiếp nhận thông tin khách thuê và xác minh giấy tờ cần thiết.",
            "#0891b2",
        ),
        (
            "Tạo hợp đồng thuê",
            "Tạo hợp đồng với thông tin tiền cọc, ngày nhận phòng và kỳ thanh toán.",
            "#7c3aed",
        ),
        (
            "Cập nhật phòng và hóa đơn",
            "Cập nhật trạng thái phòng sang đang thuê và tạo lịch hóa đơn đầu tiên.",
            "#059669",
        ),
        (
            "Theo dõi thanh toán",
            "Theo dõi thanh toán định kỳ và xử lý gia hạn hoặc kết thúc hợp đồng.",
            "#d97706",
        ),
    ]

    x, y = 160, 220
    w, h = 1380, 132
    gap = 52
    center_x = x + w / 2
    for idx, (title, body, color) in enumerate(steps, start=1):
        current_y = y + (idx - 1) * (h + gap)
        draw_step(draw, idx, title, body, x, current_y, w, h, color)
        if idx < len(steps):
            draw_arrow(draw, center_x, current_y + h + 10, current_y + h + gap - 10, "#94a3b8")

    footer = "Báo cáo đồ án - Hệ thống quản lý phòng trọ tích hợp AI gợi ý giá thuê"
    draw_centered_text(draw, (width / 2, height - 92), footer, FONT_FOOTER, "#94a3b8")

    image.save(OUT, "PNG")
    return OUT


if __name__ == "__main__":
    print(build())
