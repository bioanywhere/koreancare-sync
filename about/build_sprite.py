"""Build one logo sprite (about/sprite/bp-brand-logos.webp) from the per-brand logos.

Source: logos/ via logos.csv (status ok or recoloured). SVGs are rasterised with Chromium (render_svg_sprite.js).
Every logo is fitted (contain) into a 360x96 cell with 18/15 px padding, centred, on transparency.
Writes sprite/sprite_index.json: {handle: index}, cols, cell size. The About page shows cell i with CSS
background-position, at half size (240x64) (1.5x density).
"""
import csv, json, os, subprocess
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
CW, CH, PX, PY, COLS = 360, 96, 18, 15, 8
rows = [r for r in csv.DictReader(open(os.path.join(HERE, "logos.csv"))) if r["status"] in ("ok", "recoloured") and r["file"]]
os.makedirs(os.path.join(HERE, "sprite", "raster"), exist_ok=True)
svgs = []
for r in rows:
    p = r["file"] if os.path.isabs(r["file"]) else os.path.join(HERE, r["file"])
    if not os.path.exists(p): p = os.path.join(HERE, "logos", os.path.basename(r["file"]))
    r["_path"] = p
    if p.lower().endswith(".svg"): svgs.append(p)
if svgs:
    subprocess.run(["node", os.path.join(HERE, "render_svg_sprite.js"), os.path.join(HERE, "sprite", "raster")] + svgs, check=True)
n = len(rows); rowsN = (n + COLS - 1) // COLS
sheet = Image.new("RGBA", (COLS * CW, rowsN * CH), (0, 0, 0, 0))
index = {}
for i, r in enumerate(rows):
    p = r["_path"]
    if p.lower().endswith(".svg"):
        p = os.path.join(HERE, "sprite", "raster", os.path.splitext(os.path.basename(p))[0] + ".png")
    im = Image.open(p).convert("RGBA")
    bbox = im.getbbox()
    if bbox: im = im.crop(bbox)
    s = min((CW - 2 * PX) / im.width, (CH - 2 * PY) / im.height)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    x = (i % COLS) * CW + (CW - im.width) // 2
    y = (i // COLS) * CH + (CH - im.height) // 2
    sheet.alpha_composite(im, (x, y))
    index[r["handle"]] = i
sheet.save(os.path.join(HERE, "sprite", "bp-brand-logos.webp"), "WEBP", quality=78, alpha_quality=80, method=6)
json.dump({"cols": COLS, "cell": [CW, CH], "count": n, "index": index}, open(os.path.join(HERE, "sprite", "sprite_index.json"), "w"), indent=1)
print(n, "logos", sheet.size, os.path.getsize(os.path.join(HERE, "sprite", "bp-brand-logos.webp")), "bytes")
