"""Build per-slot review contact sheets of candidate thumbnails. Usage: review_sheets.py outdir"""
import json, sys, os, io, urllib.request, concurrent.futures as cf
from PIL import Image, ImageDraw
outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True)
a = json.load(open("candidates.json")); b = json.load(open("candidates_extra.json"))
merged = {}
for src in (a, b):
    for s, items in src.items():
        merged.setdefault(s, {})
        for i in items:
            if i["license"] in ("cc0","pdm","by","by-sa") and max(i["width"] or 0, i["height"] or 0) >= 1500:
                merged[s][i["id"]] = i
json.dump({s: list(v.values()) for s, v in merged.items()}, open("candidates_merged.json","w"), ensure_ascii=False, indent=1)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thumbs import get_thumb as thumb
only = sys.argv[2:]
for s, d in merged.items():
    if only and s not in only: continue
    items = sorted(d.values(), key=lambda i: -max(i["width"], i["height"]))[:18]
    ims = [thumb(i) for i in items]
    W, H, cols = 300, 230, 6
    rows = (len(items)+cols-1)//cols
    sheet = Image.new("RGB", (W*cols, H*max(rows,1)), "white"); dr = ImageDraw.Draw(sheet)
    for n,(i,im) in enumerate(zip(items, ims)):
        x, y = (n%cols)*W, (n//cols)*H
        if im: im.thumbnail((W-6, H-36)); sheet.paste(im, (x+3, y+3))
        dr.text((x+3, y+H-32), f"{n} {i['id'][:8]} {i['width']}x{i['height']} {i['license']}", fill="black")
        dr.text((x+3, y+H-18), (i["title"] or "")[:44], fill="black")
    sheet.save(os.path.join(outdir, f"{s}.jpg"), quality=80)
    print(s, len(items))
