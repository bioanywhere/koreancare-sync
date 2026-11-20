"""Choose the final logo per brand, copy it to logos/<handle>.<ext>, write logos.csv and the
contact-sheet item list.  Run with python3 -I.

Usage: python3 -I build_logos.py WORK_DIR
Reads  WORK_DIR/picks.json (from fetch_logos.py) and overrides.json (manual review decisions):
  "handle": {"cand": N}                     use candidate N instead of the automatic pick
  "handle": {"file": "/abs/path", "source": "url", "site": "url"}   use a separately fetched file
  "handle": {"status": "not_found"|"doubtful"|..., "note": "...", "site": "..."}
"""
import csv, json, os, shutil, sys, re
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_logos import is_white_only_svg, recolour, raster_stats, save_candidate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LOGOS = os.path.join(HERE, "logos")
EXCL = {"bts", "blackpink", "stray-kids", "ive", "enhypen", "tomorrow-x-together"}
EXTRA = [("abib", "Abib"), ("haruharu-wonder", "Haruharu Wonder"), ("mamonde", "Mamonde")]

def whiteish(c):
    if c["format"] == "png":
        st = c.get("stats") or {}
        return st.get("empty") or st.get("light_frac", 0) > 0.8
    rp = c["file"] + ".render.png"
    if os.path.exists(rp):
        st = raster_stats(Image.open(rp))
        c["stats"] = st
        return st.get("empty") or st.get("light_frac", 0) > 0.8
    return c.get("white_only", False)

def main():
    work = sys.argv[1]
    picks = json.load(open(os.path.join(work, "picks.json")))
    ov = json.load(open(os.path.join(HERE, "overrides.json"))) if os.path.exists(os.path.join(HERE, "overrides.json")) else {}
    brands = [(o["handle"], o["brand"]) for o in json.load(open(os.path.join(HERE, "brands.json"))) if o["products"] > 0 and o["handle"] not in EXCL] + EXTRA
    os.makedirs(LOGOS, exist_ok=True)
    rows, sheet = [], []
    for h, brand in brands:
        p = picks.get(h, {}); o = ov.get(h, {})
        site = o.get("site") or p.get("page") or ""
        status, note, src, fmt, dest = "not_found", "", "", "", ""
        for ext in (".svg", ".png"):
            if os.path.exists(os.path.join(LOGOS, h + ext)): os.remove(os.path.join(LOGOS, h + ext))
        chosen = None
        if o.get("status") == "not_found":
            pass
        elif "url" in o:  # logo file located manually on the official site
            ch = save_candidate({"kind": "img", "src": o["url"]}, o.get("site") or o["url"], os.path.join(work, h, "ov"))
            chosen = {**ch, "source": o.get("source", o["url"])}
            if chosen["format"] == "png": chosen["stats"] = raster_stats(Image.open(chosen["file"]))
        elif "file" in o:
            chosen = {"file": o["file"], "format": "svg" if o["file"].endswith(".svg") else "png", "source": o["source"]}
        else:
            cands = p.get("cands", [])
            if "cand" in o:
                chosen = cands[o["cand"]]
            else:
                good = [c for c in cands if not whiteish(c)]
                chosen = good[0] if good else (cands[0] if cands else None)
        if chosen:
            fmt = chosen["format"]; src = chosen["source"]
            dest = os.path.join(LOGOS, h + "." + fmt)
            status = "ok"
            if fmt == "svg":
                svg = open(chosen["file"]).read()
                if is_white_only_svg(svg) or o.get("recolour"):
                    svg = recolour(svg); status = "recoloured"; note = "white-only SVG recoloured to #0E1A2B"
                open(dest, "w").write(svg)
            else:
                if o.get("recolour"):  # single-colour white raster wordmark -> recolour, keep alpha
                    im = Image.open(chosen["file"]).convert("RGBA")
                    solid = Image.new("RGBA", im.size, (0x0E, 0x1A, 0x2B, 255)); solid.putalpha(im.getchannel("A"))
                    solid.save(dest, optimize=True); status = "recoloured"; note = "white-only PNG wordmark recoloured to #0E1A2B (alpha kept)"
                else:
                    shutil.copy(chosen["file"], dest)
                if whiteish(chosen) and not o.get("status") and not o.get("recolour"):
                    status = "doubtful"; note = "logo appears white/very light"
        if o.get("status"): status = o["status"]
        if o.get("note"): note = (note + "; " if note else "") + o["note"]
        if status == "not_found": dest = ""; fmt = ""; src = o.get("source", "")
        rows.append({"handle": h, "brand": brand, "official_site": site, "logo_source_url": src,
                     "file": os.path.relpath(dest, HERE) if dest else "", "format": fmt, "status": status, "note": note})
        sheet.append({"file": dest or None, "label": brand, "sub": f"{h} · {status}"})
    with open(os.path.join(HERE, "logos.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    json.dump(sheet, open(os.path.join(work, "sheet_items.json"), "w"), ensure_ascii=False)
    from collections import Counter
    print(Counter(r["status"] for r in rows))

if __name__ == "__main__":
    main()
