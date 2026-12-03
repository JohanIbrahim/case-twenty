"""Draw the Case Twenty icon (a neon magnifying glass with "20") and save PNG + ICO versions.

    python installer/make_icons.py
Outputs: installer/assets/icon.png, icon-256.png, icon.ico, and frontend/public/icon.png
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SIZE = 512
NEON, PLASMA, INK = (34, 228, 255), (168, 85, 247), (5, 6, 15)


def font(size):
    for name in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw() -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((16, 16, SIZE - 16, SIZE - 16), radius=110, fill=(18, 21, 45, 255), outline=(48, 54, 106, 255), width=6)
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((100, 86, 352, 338), outline=NEON + (255,), width=34)
    g.line((326, 312, 428, 414), fill=PLASMA + (255,), width=52)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
    img.alpha_composite(glow)
    text = "20"
    f = font(118)
    box = d.textbbox((0, 0), text, font=f)
    d.text((226 - (box[2] - box[0]) / 2 - box[0], 212 - (box[3] - box[1]) / 2 - box[1]), text, font=f, fill=(232, 235, 255, 255))
    return img


if __name__ == "__main__":
    icon = draw()
    out = ROOT / "installer" / "assets"
    out.mkdir(parents=True, exist_ok=True)
    icon.save(out / "icon.png")
    icon.resize((256, 256), Image.LANCZOS).save(out / "icon-256.png")
    icon.save(out / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    (ROOT / "frontend" / "public").mkdir(exist_ok=True)
    icon.resize((192, 192), Image.LANCZOS).save(ROOT / "frontend" / "public" / "icon.png")
    print("icons written")
