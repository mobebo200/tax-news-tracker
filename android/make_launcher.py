# -*- coding: utf-8 -*-
"""أيقونة تطبيق أندرويد (android/res/drawable/ic_launcher.png)."""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "res" / "drawable" / "ic_launcher.png"
OUT.parent.mkdir(parents=True, exist_ok=True)
s = 192
img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([0, 0, s - 1, s - 1], radius=40, fill=(11, 61, 92, 255))
m = 42
d.rounded_rectangle([m, 34, s - m, s - 34], radius=12, fill=(255, 255, 255, 255))
pad = 62
d.rounded_rectangle([pad, 58, s - pad, 68], radius=5, fill=(11, 95, 165, 255))
d.rounded_rectangle([pad, 82, s - pad - 18, 88], radius=3, fill=(185, 201, 214, 255))
d.rounded_rectangle([pad, 98, s - pad, 104], radius=3, fill=(185, 201, 214, 255))
d.rounded_rectangle([pad, 122, s - pad, 138], radius=7, fill=(18, 128, 92, 255))
img.save(OUT)
print("launcher icon:", OUT)
