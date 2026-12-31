"""Collect the site's Chinese characters and download tiny OFL webfont subsets.

The site is fully self-hosted: no Google Fonts request happens at runtime.
"""
from __future__ import annotations

import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "assets" / "fonts"
FONT_DIR.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url: str, timeout: int = 40) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


def get_css(family: str, weights: str, text: str | None = None) -> str:
    url = f"https://fonts.googleapis.com/css2?family={family}:wght@{weights}"
    if text is not None:
        url += "&text=" + urllib.parse.quote(text, safe="")
    return fetch(url).decode("utf-8")


def parse_blocks(css: str) -> list[dict]:
    blocks = []
    for block in re.findall(r"@font-face\s*\{(.*?)\}", css, flags=re.S):
        info = {}
        for key in ("font-family", "font-style", "font-weight", "src"):
            m = re.search(rf"{key}:\s*([^;]+);", block)
            if m:
                info[key] = m.group(1).strip()
        url_match = re.search(r"url\(([^)]+)\)", info.get("src", ""))
        if url_match:
            info["url"] = url_match.group(1).strip("'\"")
            blocks.append(info)
    return blocks


def download_face(css: str, expected_weight: str, expected_style: str, dest: Path) -> int:
    blocks = parse_blocks(css)
    for block in blocks:
        if block.get("font-weight") == expected_weight and block.get("font-style") == expected_style:
            data = fetch(block["url"])
            dest.write_bytes(data)
            return len(data)
    raise RuntimeError(f"No matching face for {dest.name}: {blocks}")


def main() -> int:
    # Read every visible character from the generated site, plus dynamic UI text.
    text_parts = []
    for path in [ROOT / "index.html", ROOT / "assets" / "js" / "app.js", ROOT / "data" / "photos.js"]:
        if path.exists():
            text_parts.append(path.read_text(encoding="utf-8"))
    visible_text = "\n".join(text_parts)
    cjk = set(re.findall(r"[^\x00-\x7f]", visible_text))
    # Characters used in CSS content / dynamic labels and basic punctuation.
    cjk.update("旅途影像集摄影作品版权所有未经许可不得转载显示全部帧城市个篇章当前第页关闭")
    cjk.update("0123456789，。、；：！？“”‘’（）《》〈〉【】—…·「」『』／")
    text = "".join(sorted(cjk))
    print(f"Chinese subset characters: {len(text)}")

    # Noto Serif SC — body and display Chinese.
    for weight in ("400", "600"):
        css = get_css("Noto+Serif+SC", weight, text)
        dest = FONT_DIR / f"noto-serif-sc-{weight}.ttf"
        size = download_face(css, weight, "normal", dest)
        print(f"{dest.name}: {size / 1024:.1f} KB")

    # Latin display serif + italic.
    latin = "".join(chr(i) for i in range(32, 127))
    latin += "—–·…•↗↑→←×©"
    faces = [
        ("Cormorant+Garamond", "300", "normal", "cormorant-garamond-300.ttf", latin),
        ("Cormorant+Garamond", "400", "normal", "cormorant-garamond-400.ttf", latin),
        ("Cormorant+Garamond", "500", "normal", "cormorant-garamond-500.ttf", latin),
        ("Cormorant+Garamond", "400", "italic", "cormorant-garamond-400-italic.ttf", latin),
        ("Manrope", "400", "normal", "manrope-400.ttf", latin),
        ("Manrope", "500", "normal", "manrope-500.ttf", latin),
        ("Manrope", "600", "normal", "manrope-600.ttf", latin),
    ]
    for family, weight, style, filename, subset in faces:
        if style == "italic":
            url = f"https://fonts.googleapis.com/css2?family={family}:ital,wght@1,{weight}&text=" + urllib.parse.quote(subset, safe="")
            css = fetch(url).decode("utf-8")
        else:
            css = get_css(family, weight, subset)
        dest = FONT_DIR / filename
        size = download_face(css, weight, style, dest)
        print(f"{dest.name}: {size / 1024:.1f} KB")

    # Include the fonts' OFL licenses alongside the font files.
    licence_dir = FONT_DIR / "licenses"
    licence_dir.mkdir(exist_ok=True)
    licences = {
        "CormorantGaramond-OFL.txt": "https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/OFL.txt",
        "Manrope-OFL.txt": "https://raw.githubusercontent.com/google/fonts/main/ofl/manrope/OFL.txt",
        "NotoSerifSC-OFL.txt": "https://raw.githubusercontent.com/google/fonts/main/ofl/notoserifsc/OFL.txt",
    }
    for name, url in licences.items():
        try:
            data = fetch(url, timeout=25)
            (licence_dir / name).write_bytes(data)
            print(f"licence {name}: {len(data)} bytes")
        except Exception as exc:  # pragma: no cover - optional documentation
            print(f"licence fetch skipped for {name}: {exc}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
