#!/usr/bin/env python3
"""Download Wikimedia Commons photos into photos/ and record their credits in index.html.

Run from the repo root (needs network access to commons.wikimedia.org and
upload.wikimedia.org, and Pillow):

    python3 tools/fetch-commons.py preview tools/photo-plan.json   # candidates -> /tmp/commons-preview/
    python3 tools/fetch-commons.py apply   tools/photo-plan.json   # chosen ones -> photos/ + index.html

The plan is a JSON object:
    {"slots": {"tatev-3": ["File:A.jpg", "File:B.jpg"], ...},
     "choose": {"tatev-3": "File:A.jpg", ...}}

preview downloads every candidate of every slot at 800px with a contact sheet,
so a person (or Claude) can look and pick. apply downloads each "choose" entry
at 1600px to photos/<slot>.jpg and sets that photo's credit and link in the
PH block of index.html. A slot "<place>-<n>" with n one past the place's
current count adds a new photo. Then run tools/make-webp.py.
Only files under a free license (CC BY, CC BY-SA, CC0, public domain) are
accepted; anything else is reported and skipped.
"""
import html
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

API = "https://commons.wikimedia.org/w/api.php"
UA = "tour-site-photo-tool/1.0 (static site maintenance)"
FREE = re.compile(r"^(CC[ -]BY(-SA)?[ -]\d|CC0|Public domain|PD)", re.I)


def get(url):
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # network hiccup or 429: back off and retry
            code = getattr(e, "code", None)
            if attempt == 5 or code in (403, 404):
                raise
            wait = 2 ** attempt * 2
            if code == 429:  # Wikimedia rate limit: honour Retry-After, else wait longer
                wait = max(wait, int(e.headers.get("Retry-After") or 0), 15 * (attempt + 1))
            time.sleep(wait)


def info(title, width):
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "titles": title, "prop": "imageinfo",
        "iiprop": "url|size|extmetadata", "iiurlwidth": width})
    pages = json.loads(get(API + "?" + q))["query"]["pages"]
    page = next(iter(pages.values()))
    if "imageinfo" not in page:
        raise LookupError("not found: " + title)
    ii = page["imageinfo"][0]
    meta = ii.get("extmetadata", {})
    artist = re.sub(r"<[^>]+>", "", html.unescape(meta.get("Artist", {}).get("value", ""))).strip()
    artist = re.sub(r"\s+", " ", artist) or "Unknown"
    lic = meta.get("LicenseShortName", {}).get("value", "").strip()
    return {"thumb": ii.get("thumburl") or ii["url"], "w": ii["width"], "h": ii["height"],
            "artist": artist, "license": lic, "page": ii["descriptionurl"]}


def load_data(path):
    lines = Path(path).read_text().split("\n")
    i = next(n for n, l in enumerate(lines) if l.startswith("const DATA = "))
    body = lines[i][len("const DATA = "):].rstrip().rstrip(";")
    return lines, i, json.loads(body)


def save_data(path, lines, i, data):
    lines[i] = "const DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";"
    Path(path).write_text("\n".join(lines))


def preview(plan):
    out = Path("/tmp/commons-preview")
    out.mkdir(exist_ok=True)
    for slot, cands in plan["slots"].items():
        tiles = []
        for k, title in enumerate(cands):
            try:
                m = info(title, 800)
                im = Image.open(io.BytesIO(get(m["thumb"]))).convert("RGB")
            except Exception as e:
                print(f"{slot} [{k}] {title}: {e}")
                continue
            ok = "free" if FREE.match(m["license"]) else "NOT FREE"
            print(f"{slot} [{k}] {m['w']}x{m['h']} {m['license']} ({ok}) · {m['artist']} · {title}")
            im.thumbnail((400, 300))
            tiles.append((f"[{k}] {m['w']}x{m['h']} {m['license']}", im))
        if not tiles:
            continue
        sheet = Image.new("RGB", (400 * len(tiles), 320), "white")
        d = ImageDraw.Draw(sheet)
        for k, (label, im) in enumerate(tiles):
            sheet.paste(im, (400 * k, 18))
            d.text((400 * k + 4, 2), label, fill="black")
        sheet.save(out / f"{slot}.jpg", quality=80)
    print("contact sheets in", out)


def apply(plan, index="index.html"):
    lines, i, data = load_data(index)
    for slot, title in plan["choose"].items():
        place, n = slot.rsplit("-", 1)
        n = int(n)
        ph = data["PH"].setdefault(place, [])
        if n > len(ph) + 1:
            sys.exit(f"{slot}: {place} has {len(ph)} photos, so the next new one is {place}-{len(ph) + 1}")
        m = info(title, 1920)  # a standard thumbnail size: Wikimedia rate-limits odd sizes
        if not FREE.match(m["license"]):
            print(f"SKIP {slot}: {title} is '{m['license']}', not a free license")
            continue
        im = Image.open(io.BytesIO(get(m["thumb"]))).convert("RGB")
        if im.width > 1600:
            im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
        dst = Path("photos") / f"{slot}.jpg"
        im.save(dst, "JPEG", quality=82, optimize=True, progressive=True)
        entry = {"src": f"photos/{slot}.jpg", "credit": f"{m['artist']} · {m['license']}", "link": m["page"]}
        if n <= len(ph):
            ph[n - 1] = entry
        else:
            ph.append(entry)
        print(f"{slot} <- {title} ({im.width}x{im.height}, {entry['credit']})")
        save_data(index, lines, i, data)  # keep progress if a later download fails
        time.sleep(15)
    save_data(index, lines, i, data)
    print("index.html updated; now run: python3 tools/make-webp.py")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("preview", "apply"):
        sys.exit(__doc__)
    plan = json.loads(Path(sys.argv[2]).read_text())
    preview(plan) if sys.argv[1] == "preview" else apply(plan)
