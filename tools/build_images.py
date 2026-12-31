"""Build web-ready image derivatives for 《途中》.

Usage:
    python tools/build_images.py

Reads the original photographs from SOURCE_DIR and the curated order from
tools/curation.json. Outputs trimmed WebP files to assets/images and writes
tools/image_manifest.json for the page builder.
"""
from __future__ import annotations

import json
import os
import shutil
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
ASSETS = ROOT / "assets" / "images"
SOURCE_DIR = Path(os.environ.get("PHOTOBOOK_SOURCE", str(Path.home() / "Desktop" / "画册 1")))

THUMB_EDGE = 1200
FULL_EDGE = 2200
THUMB_QUALITY = 76
FULL_QUALITY = 81
HERO_EDGES = (900, 1400, 2600)


def hex_color(im: Image.Image) -> str:
    small = im.convert("RGB").resize((32, 32), Image.Resampling.BOX)
    pixels = list(small.getdata())
    # Use a trimmed mean so a tiny bright/dark corner does not dominate.
    channels = []
    for i in range(3):
        values = sorted(p[i] for p in pixels)
        lo, hi = int(len(values) * 0.15), int(len(values) * 0.85)
        channels.append(sum(values[lo:hi]) // max(1, hi - lo))
    return "#%02x%02x%02x" % tuple(channels)


def fit_long_edge(im: Image.Image, edge: int) -> Image.Image:
    ratio = edge / max(im.size)
    if ratio >= 1:
        return im.copy()
    size = (max(1, round(im.width * ratio)), max(1, round(im.height * ratio)))
    return im.resize(size, Image.Resampling.LANCZOS)


def process_photo(job: dict) -> dict:
    src = Path(job["source"])
    fid = job["id"]
    thumb_path = ASSETS / "thumb" / f"{fid}.webp"
    full_path = ASSETS / "full" / f"{fid}.webp"
    with Image.open(src) as raw:
        im = ImageOps.exif_transpose(raw)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (243, 238, 230, 255))
            im = Image.alpha_composite(bg, im).convert("RGB")
        else:
            im = im.convert("RGB")

        color = hex_color(im)
        ori_w, ori_h = im.size

        thumb = fit_long_edge(im, THUMB_EDGE)
        thumb.save(thumb_path, "WEBP", quality=THUMB_QUALITY, method=5)

        full = fit_long_edge(im, FULL_EDGE)
        full.save(full_path, "WEBP", quality=FULL_QUALITY, method=5)

    return {
        "id": fid,
        "source_id": job["source_id"],
        "thumb": {"w": thumb.width, "h": thumb.height},
        "full": {"w": full.width, "h": full.height},
        "original": {"w": ori_w, "h": ori_h},
        "color": color,
    }


def process_hero(source: Path) -> dict:
    hero_dir = ASSETS / "hero"
    with Image.open(source) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
        result = {}
        for edge in HERO_EDGES:
            out = fit_long_edge(im, edge)
            path = hero_dir / f"cover-{edge}.webp"
            out.save(path, "WEBP", quality=82 if edge == 2600 else 78, method=5)
            result[str(edge)] = {"w": out.width, "h": out.height}
        # Social sharing card (1200 x 630): crop toward the tower, shade the left.
        og = ImageOps.fit(im, (1200, 630), Image.Resampling.LANCZOS, centering=(0.5, 0.38))
        # Soft left-to-right dark gradient for legible type.
        overlay = Image.new("RGBA", og.size, (0, 0, 0, 0))
        px = overlay.load()
        for x in range(og.width):
            t = max(0.0, 1.0 - x / (og.width * 0.68))
            a = int(190 * (t ** 1.35))
            for y in range(og.height):
                px[x, y] = (12, 10, 9, a)
        og = Image.alpha_composite(og.convert("RGBA"), overlay).convert("RGB")
        try:
            from PIL import ImageDraw, ImageFont
            draw = ImageDraw.Draw(og)
            cn_path = next((p for p in [r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\msyh.ttc"] if Path(p).exists()), None)
            en_path = next((p for p in [r"C:\Windows\Fonts\georgia.ttf", r"C:\Windows\Fonts\cambria.ttc"] if Path(p).exists()), None)
            if cn_path:
                cn = ImageFont.truetype(cn_path, 176)
                draw.text((78, 118), "途中", font=cn, fill=(245, 238, 226), spacing=6)
                small_cn = ImageFont.truetype(cn_path, 27)
                draw.text((86, 382), "城市 · 山海 · 四季", font=small_cn, fill=(245, 238, 226))
            if en_path:
                en = ImageFont.truetype(en_path, 23)
                draw.text((88, 74), "O N   T H E   W A Y", font=en, fill=(245, 238, 226))
                en_small = ImageFont.truetype(en_path, 20)
                draw.text((88, 505), "PHOTOGRAPHS BY LINKKANE  /  2026", font=en_small, fill=(245, 238, 226))
        except Exception as exc:  # pragma: no cover - visual nicety only
            print("OG text overlay skipped:", exc)
        og.save(ROOT / "assets" / "images" / "og-cover.jpg", "JPEG", quality=88, optimize=True, progressive=True)
    return result


def main() -> int:
    curation = json.loads((TOOLS / "curation.json").read_text(encoding="utf-8"))
    raw = json.loads((TOOLS / "photos_raw.json").read_text(encoding="utf-8"))
    by_source = {int(item["n"]): item for item in raw}

    for sub in ("thumb", "full", "hero"):
        (ASSETS / sub).mkdir(parents=True, exist_ok=True)

    jobs = []
    for index, photo in enumerate(curation["photos"], 1):
        sid = int(photo["source_id"])
        if sid not in by_source:
            raise SystemExit(f"Missing source_id {sid}")
        jobs.append({
            "id": f"{index:03d}",
            "source_id": sid,
            "source": str(SOURCE_DIR / by_source[sid]["file"]),
        })

    # Make sure no stale derivatives from a previous layout linger.
    expected = {f"{i:03d}.webp" for i in range(1, len(jobs) + 1)}
    for sub in ("thumb", "full"):
        for p in (ASSETS / sub).glob("*.webp"):
            if p.name not in expected:
                p.unlink()

    results = {}
    total = len(jobs)
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 2)) as pool:
        futures = {pool.submit(process_photo, job): job for job in jobs}
        for n, future in enumerate(as_completed(futures), 1):
            info = future.result()
            results[info["id"]] = info
            print(f"[{n:03d}/{total}] {info['id']}  {info['thumb']['w']}x{info['thumb']['h']}  {info['color']}", flush=True)

    # Hero uses the source selected for the cover: 东京 (9).jpg (source_id 12).
    hero_source = SOURCE_DIR / by_source[12]["file"]
    hero = process_hero(hero_source)

    manifest = {
        "hero": hero,
        "photos": [results[f"{i:03d}"] for i in range(1, total + 1)],
    }
    (TOOLS / "image_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    size_mb = sum(p.stat().st_size for p in ASSETS.rglob("*") if p.is_file()) / 1024 / 1024
    print(f"Done: {total} photos, assets {size_mb:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
