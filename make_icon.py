import os
from PIL import Image, ImageDraw, ImageFilter

APP_DIR = os.path.dirname(os.path.abspath(__file__))
ICO_PATH = os.path.join(APP_DIR, "icon.ico")
PNG_PATH = os.path.join(APP_DIR, "icon.png")

SIZE = 512


def rounded_rect_mask(size, radius):
    mask = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([16, 16, size - 16, size - 16], radius=radius, fill=255)
    return mask


def make_background(size):
    bg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    draw = ImageDraw.Draw(grad)
    for y in range(size):
        t = y / (size - 1)
        r = int(15 + t * 14)
        g = int(23 + t * 28)
        b = int(42 + t * 22)
        draw.line([(0, y), (size, y)], fill=(r, g, b, 255))

    # Subtle emerald glow behind the head
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([96, 86, 416, 406], fill=(34, 197, 94, 95))
    glow = glow.filter(ImageFilter.GaussianBlur(42))
    grad = Image.alpha_composite(grad, glow)

    mask = rounded_rect_mask(size, 108)
    bg.paste(grad, (0, 0), mask)

    # Crisp subtle border
    border = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border)
    bd.rounded_rectangle([18, 18, size - 18, size - 18], radius=106, outline=(134, 239, 172, 90), width=4)
    return Image.alpha_composite(bg, border)


def draw_ogre_ai(img):
    d = ImageDraw.Draw(img)

    ogre_dark = (77, 124, 15, 255)
    ogre_main = (132, 204, 22, 255)
    ogre_light = (190, 242, 100, 255)
    ear_inner = (63, 98, 18, 255)

    # Left & Right trumpet ogre ears
    # Left ear stem + flared cup
    d.polygon([(145, 230), (74, 178), (94, 148), (168, 198)], fill=ogre_dark)
    d.ellipse([54, 134, 108, 188], fill=ogre_main, outline=ogre_light, width=4)
    d.ellipse([66, 146, 96, 176], fill=ear_inner)

    # Right ear stem + flared cup
    d.polygon([(367, 230), (438, 178), (418, 148), (344, 198)], fill=ogre_dark)
    d.ellipse([404, 134, 458, 188], fill=ogre_main, outline=ogre_light, width=4)
    d.ellipse([416, 146, 446, 176], fill=ear_inner)

    # Head base shadow
    d.ellipse([132, 124, 380, 392], fill=ogre_dark)
    # Main head
    d.ellipse([138, 118, 374, 382], fill=ogre_main)
    # Forehead highlight
    highlight = Image.new("RGBA", img.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(highlight)
    hd.ellipse([174, 130, 338, 220], fill=(217, 249, 157, 90))
    highlight = highlight.filter(ImageFilter.GaussianBlur(12))
    img = Image.alpha_composite(img, highlight)
    d = ImageDraw.Draw(img)

    # Sleek AI Visor across eyes
    d.rounded_rectangle([160, 200, 352, 266], radius=28, fill=(15, 23, 42, 245), outline=(56, 189, 248, 220), width=4)

    # Glowing AI eyes inside visor
    eye_glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ed = ImageDraw.Draw(eye_glow)
    ed.ellipse([190, 214, 234, 252], fill=(34, 211, 238, 190))
    ed.ellipse([278, 214, 322, 252], fill=(34, 211, 238, 190))
    eye_glow = eye_glow.filter(ImageFilter.GaussianBlur(8))
    img = Image.alpha_composite(img, eye_glow)
    d = ImageDraw.Draw(img)
    d.ellipse([198, 220, 226, 246], fill=(165, 243, 252, 255))
    d.ellipse([286, 220, 314, 246], fill=(165, 243, 252, 255))

    # Friendly broad ogre nose
    d.ellipse([232, 268, 280, 304], fill=(101, 163, 13, 255))
    d.ellipse([240, 284, 250, 294], fill=ear_inner)
    d.ellipse([262, 284, 272, 294], fill=ear_inner)

    # Warm confident smile
    d.arc([198, 294, 314, 352], start=18, end=162, fill=(30, 41, 59, 240), width=9)

    # Small glowing chat-bubble badge at bottom-right
    d.rounded_rectangle([342, 336, 456, 424], radius=24, fill=(99, 102, 241, 255), outline=(224, 231, 255, 230), width=4)
    d.polygon([(362, 418), (344, 444), (388, 422)], fill=(99, 102, 241, 255))
    # Three chat dots
    for cx in (374, 399, 424):
        d.ellipse([cx - 6, 374, cx + 6, 386], fill=(255, 255, 255, 255))

    return img


def main():
    img = make_background(SIZE)
    img = draw_ogre_ai(img)
    img.save(PNG_PATH, format="PNG")
    img.save(
        ICO_PATH,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )
    print("Saved:", ICO_PATH)


if __name__ == "__main__":
    main()
