from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

root = Path('D:/ORANGE')
build = root / 'build'
frontend_icons = root / 'rental_ai_frontend' / 'icons'
build.mkdir(exist_ok=True)
frontend_icons.mkdir(exist_ok=True)

sizes = [16, 24, 32, 48, 64, 128, 256, 512]
images = []
for size in sizes:
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    scale = size / 512
    def xy(box):
        return tuple(int(v * scale) for v in box)

    # soft rounded dark background for Windows contrast
    draw.rounded_rectangle(xy((18, 18, 494, 494)), radius=int(92 * scale), fill=(23, 32, 51, 255))

    # orange shadow
    shadow = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse(xy((104, 126, 420, 442)), fill=(0, 0, 0, 92))
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(1, int(14 * scale))))
    img.alpha_composite(shadow)
    draw = ImageDraw.Draw(img)

    # fruit body
    draw.ellipse(xy((94, 116, 418, 440)), fill=(249, 115, 22, 255), outline=(255, 191, 90, 255), width=max(1, int(10 * scale)))
    draw.ellipse(xy((132, 144, 360, 368)), fill=(255, 145, 34, 210))
    draw.arc(xy((150, 170, 360, 390)), 220, 324, fill=(221, 76, 8, 190), width=max(1, int(12 * scale)))
    draw.arc(xy((122, 136, 390, 414)), 35, 148, fill=(255, 205, 112, 180), width=max(1, int(12 * scale)))

    # orange segments
    center = (int(256 * scale), int(278 * scale))
    for angle in [20, 65, 110, 155, 200, 245, 290, 335]:
        import math
        rad = math.radians(angle)
        x2 = center[0] + int(math.cos(rad) * 114 * scale)
        y2 = center[1] + int(math.sin(rad) * 114 * scale)
        draw.line((center[0], center[1], x2, y2), fill=(255, 203, 103, 145), width=max(1, int(5 * scale)))
    draw.ellipse(xy((238, 260, 274, 296)), fill=(255, 208, 92, 220))

    # stem and leaf
    draw.rounded_rectangle(xy((244, 74, 274, 140)), radius=max(2, int(11 * scale)), fill=(98, 61, 23, 255))
    draw.ellipse(xy((270, 54, 402, 144)), fill=(31, 132, 84, 255), outline=(134, 239, 172, 255), width=max(1, int(6 * scale)))
    draw.arc(xy((280, 72, 394, 134)), 180, 348, fill=(198, 255, 209, 180), width=max(1, int(5 * scale)))

    # highlight
    draw.ellipse(xy((152, 164, 216, 226)), fill=(255, 226, 158, 128))

    images.append(img)

images[-1].save(build / 'orange-icon.png')
images[0].save(build / 'orange.ico', sizes=[(s, s) for s in sizes], append_images=images[1:])
images[-1].save(frontend_icons / 'orange-icon.png')
print(build / 'orange.ico')
print(build / 'orange-icon.png')
