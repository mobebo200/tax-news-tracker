# -*- coding: utf-8 -*-
"""يرسم أيقونة البرنامج (desktop/icon.ico) بنفس ألوان التطبيق."""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "icon.ico"


def draw(size):
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = max(2, int(s * 0.19))
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=r, fill=(11, 61, 92, 255))
    m = int(s * 0.22)
    d.rounded_rectangle([m, int(s * 0.18), s - m, s - int(s * 0.18)], radius=int(s * 0.06), fill=(255, 255, 255, 255))
    pad = int(s * 0.30)
    y = int(s * 0.30)
    d.rounded_rectangle([pad, y, s - pad, y + int(s * 0.05)], radius=int(s * 0.025), fill=(11, 95, 165, 255))
    y = int(s * 0.42)
    d.rounded_rectangle([pad, y, s - pad - int(s * 0.12), y + int(s * 0.035)], radius=int(s * 0.017), fill=(185, 201, 214, 255))
    y = int(s * 0.51)
    d.rounded_rectangle([pad, y, s - pad, y + int(s * 0.035)], radius=int(s * 0.017), fill=(185, 201, 214, 255))
    y = int(s * 0.64)
    d.rounded_rectangle([pad, y, s - pad, y + int(s * 0.09)], radius=int(s * 0.03), fill=(18, 128, 92, 255))
    return img


def main():
    base = draw(256)
    base.save(OUT, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("icon:", OUT)


if __name__ == "__main__":
    main()
