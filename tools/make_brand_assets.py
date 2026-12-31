"""Small brand assets: grain, favicon, apple touch icon, font collector."""
from __future__ import annotations

import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
IMAGES = ASSETS / "images"

# ---- Grain tile ----------------------------------------------------------
random.seed(20261231)
grain = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
gp = grain.load()
for y in range(180):
    for x in range(180):
        # Neutral grain; alpha varies while colour stays close to warm grey.
        v = random.randint(0, 255)
        a = random.randint(0, 46)
        gp[x, y] = (v, v, v, a)
grain.save(IMAGES / "grain.png", optimize=True)

# ---- Apple touch icon ----------------------------------------------------
icon = Image.new("RGB", (512, 512), (176, 47, 37))
d = ImageDraw.Draw(icon)
d.rectangle((28, 28, 484, 484), outline=(247, 241, 230), width=5)
# thin inner margin, like a printed seal
d.rectangle((50, 50, 462, 462), outline=(247, 241, 230), width=1)
font_path = next((p for p in [r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\msyh.ttc"] if Path(p).exists()), None)
if font_path:
    font = ImageFont.truetype(font_path, 300)
    box = d.textbbox((0, 0), "途", font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.text(((512 - tw) / 2 - box[0], (512 - th) / 2 - box[1] - 4), "途", font=font, fill=(247, 241, 230))
icon.save(ASSETS / "apple-touch-icon.png", optimize=True)

# ---- Favicon -------------------------------------------------------------
favicon = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" fill="#b02f25"/>
<rect x="4" y="4" width="56" height="56" fill="none" stroke="#f7f1e6" stroke-opacity=".35"/>
<text x="32" y="46" text-anchor="middle" font-family="Songti SC, STSong, SimSun, serif" font-weight="600" font-size="39" fill="#f7f1e6">途</text>
</svg>
'''
(ASSETS / "favicon.svg").write_text(favicon, encoding="utf-8")

print("Brand assets written.")
