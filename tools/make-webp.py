#!/usr/bin/env python3
"""Make WebP copies of every photo in photos/ at the widths the page asks for.

Run from the repo root after adding or replacing a photo:
    python3 tools/make-webp.py
Writes photos/webp/<name>-<width>.webp. Needs Pillow (pip install pillow).
The widths must match WIDTHS in index.html.
"""
from pathlib import Path
from PIL import Image

WIDTHS = (200, 400, 800, 1200, 1600)
SRC = Path("photos")
OUT = SRC / "webp"
OUT.mkdir(exist_ok=True)

for jpg in sorted(SRC.glob("*.jpg")):
    with Image.open(jpg) as im:
        im = im.convert("RGB")
        for w in WIDTHS:
            dst = OUT / f"{jpg.stem}-{w}.webp"
            if dst.exists() and dst.stat().st_mtime >= jpg.stat().st_mtime:
                continue
            h = round(im.height * w / im.width)
            out = im if w >= im.width else im.resize((w, h), Image.LANCZOS)
            out.save(dst, "WEBP", quality=72 if w > 400 else 75, method=6)
    print(jpg.name)
