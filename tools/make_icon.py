"""Generate assets/icon.ico (same clock face as the tray icon). Run: python tools/make_icon.py"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"


def face(size=256):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = size / 64
    d.ellipse([4 * k, 4 * k, 60 * k, 60 * k], fill="#0b1120", outline="#00e5ff", width=max(1, round(4 * k)))
    d.line([32 * k, 32 * k, 32 * k, 13 * k], fill="#ffffff", width=max(1, round(4 * k)))
    d.line([32 * k, 32 * k, 47 * k, 39 * k], fill="#ff2a85", width=max(1, round(4 * k)))
    return img


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    face().save(OUT, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("wrote", OUT)
