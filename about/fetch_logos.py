"""Pick, download and normalise the header logo for each brand from the candidates
collected by extract_logos.js.  Downloaded files are untrusted data: they are only
parsed (lxml / Pillow), never executed.  Run with python3 -I.

Usage:
  python3 -I fetch_logos.py CAND_DIR WORK_DIR [handle ...]      -> WORK_DIR/<handle>/c<N>.(svg|png) + picks.json
Overrides (manual choices after reviewing the contact sheet) live in overrides.json:
  {"handle": {"src": "<url>", "page": "<page url>", "note": "...", "status": "..."}}
"""
import json, os, re, sys, io, base64, hashlib, subprocess, urllib.parse
from lxml import etree
from PIL import Image

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
BAD_WORDS = re.compile(r"cart|search|menu|hamburger|close|arrow|user|account|login|mypage|icon[-_ ]|ico[-_]|btn|bag|wish|heart|flag|lang|banner|slide|swiper|popup|instagram|facebook|youtube|kakao|naver|tiktok|footer|payment|chevron|caret|play|prev|next|badge", re.I)

def norm(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())

def curl(url, referer=None, maxtime=40):
    cmd = ["curl", "-s", "-L", "--max-time", str(maxtime), "-A", UA, "-w", "\n@@%{http_code}"]
    if referer: cmd += ["-e", referer]
    for _ in range(3):  # the egress proxy occasionally drops tunnels; retry
        p = subprocess.run(cmd + [url], capture_output=True)
        out = p.stdout; i = out.rfind(b"\n@@")
        if i >= 0 and int(out[i + 3:] or 0):
            return int(out[i + 3:]), out[:i]
    return 0, b""

def score(c, brand, handle):
    ctx = (c.get("ctx") or "") + " " + (c.get("src") or "")
    low = ctx.lower()
    s = 0.0
    if "logo" in low: s += 6
    if "logo" in (c.get("src") or "").lower(): s += 3
    nb = norm(brand)[:6]; nh = norm(handle)[:6]
    if nb and nb in norm(ctx): s += 3
    elif nh and nh in norm(ctx): s += 2
    if c.get("header"): s += 2
    if c.get("home"): s += 3
    if c.get("visible"): s += 3
    else: s -= 3
    y = c.get("y", 999); w = c.get("w", 0); h = c.get("h", 0)
    if y < 160: s += 3
    elif y < 320: s += 1
    else: s -= 4
    if w < 35 or h < 8: s -= 5
    if w > 700 or h > 220: s -= 5
    if w and h and w / max(h, 1) < 1.2: s -= 1.5  # square-ish -> probably an icon
    m = BAD_WORDS.search(re.sub(r"logo\S*", "", low))
    if m: s -= 4
    if "footer" in low: s -= 6
    src = (c.get("src") or "").lower()
    if c["kind"] == "svg" or ".svg" in src: s += 1
    if c["kind"] == "svg" and "logo" not in low: s -= 2
    if src.startswith("data:image/gif") or "spacer" in src or "blank" in src: s -= 10
    return s

def best_src(c):
    src = c.get("src") or ""
    ss = c.get("srcset") or ""
    best, bw = src, 0
    for part in ss.split(","):
        bits = part.strip().split()
        if not bits: continue
        u = bits[0]; d = bits[1] if len(bits) > 1 else "1x"
        try: v = float(d[:-1]) * (1 if d.endswith("w") else 1000)
        except Exception: v = 0
        if v > bw: best, bw = u, v
    # Shopify CDN: ask for a larger rendition
    if "cdn.shopify.com" in best or "/cdn/shop/" in best:
        best = re.sub(r"([?&])width=\d+", r"\1width=1200", best)
        best = re.sub(r"_(\d+)x(\d*)\.(png|jpg|webp)", r".\3", best)
    return best

SVGNS = "http://www.w3.org/2000/svg"; XLINK = "http://www.w3.org/1999/xlink"

def clean_svg(data):
    parser = etree.XMLParser(remove_comments=True, resolve_entities=False, no_network=True, huge_tree=True, recover=True)
    root = etree.fromstring(data if isinstance(data, bytes) else data.encode("utf-8"), parser)
    if root is None: raise ValueError("unparseable svg")
    if etree.QName(root).localname != "svg":
        f = root.find(".//{%s}svg" % SVGNS)
        if f is None: raise ValueError("no svg root")
        root = f
    for el in list(root.iter()):
        if not isinstance(el.tag, str): continue
        ln = etree.QName(el).localname
        if ln in ("script", "foreignObject", "iframe", "a") and el.getparent() is not None:
            if ln == "a":  # keep children, drop link
                p = el.getparent(); i = p.index(el)
                for ch in list(el): p.insert(i, ch); i += 1
                p.remove(el)
            else:
                el.getparent().remove(el)
            continue
        for k in list(el.attrib):
            kl = etree.QName(k).localname.lower() if k.startswith("{") else k.lower()
            v = el.attrib[k]
            if kl.startswith("on"): del el.attrib[k]; continue
            if kl == "href" and not (v.startswith("#") or v.startswith("data:image/")): del el.attrib[k]; continue
            if kl in ("style",) and re.search(r"url\((?!['\"]?#)", v): el.attrib[k] = re.sub(r"url\((?!['\"]?#)[^)]*\)", "none", v)
            if kl in ("class",): del el.attrib[k]
    # style elements: drop @import / external url()
    for st in root.iter("{%s}style" % SVGNS):
        if st.text: st.text = re.sub(r"@import[^;]+;", "", re.sub(r"url\((?!['\"]?#)[^)]*\)", "none", st.text))
    w = root.get("width"); h = root.get("height")
    if not root.get("viewBox"):
        try:
            fw = float(re.sub(r"[a-z%]+$", "", w)); fh = float(re.sub(r"[a-z%]+$", "", h))
            root.set("viewBox", f"0 0 {fw:g} {fh:g}")
        except Exception: pass
    for a in ("width", "height", "style", "x", "y", "aria-hidden", "focusable", "role", "preserveAspectRatio"):
        if a in root.attrib: del root.attrib[a]
    root.set("xmlns", SVGNS) if root.get("xmlns") is None and root.nsmap.get(None) != SVGNS else None
    return etree.tostring(root, encoding="unicode")

def svg_colors(svg):
    cols = set()
    for m in re.finditer(r'(?:fill|stroke|stop-color)\s*[:=]\s*"?\s*([^";)\s]+(?:\([^)]*\))?)', svg):
        v = m.group(1).strip().lower()
        if v in ("none", "transparent", "inherit") or v.startswith("url"): continue
        if v.startswith("rgba(") and re.search(r",\s*0\)$", v): continue
        cols.add(v)
    return cols

WHITE = {"#fff", "#ffffff", "white", "rgb(255,255,255)", "rgb(255, 255, 255)", "#fefefe", "rgba(255,255,255,1)", "rgba(255, 255, 255, 1)"}

def is_white_only_svg(svg):
    cols = svg_colors(svg)
    return bool(cols) and all(c.replace(" ", "") in {x.replace(" ", "") for x in WHITE} for c in cols)

def recolour(svg, to="#0E1A2B"):
    for wcol in sorted(WHITE, key=len, reverse=True):
        svg = re.sub(r'((?:fill|stroke)\s*[:=]\s*"?\s*)' + re.escape(wcol), r"\g<1>" + to, svg, flags=re.I)
    return svg

def norm_raster(data):
    im = Image.open(io.BytesIO(data))
    try: im.seek(0)
    except Exception: pass
    im = im.convert("RGBA")
    px = im.load(); W, H = im.size
    a = im.getchannel("A")
    note = []
    if a.getextrema()[0] == 255:  # opaque: make a solid border colour transparent
        corners = [px[0, 0], px[W - 1, 0], px[0, H - 1], px[W - 1, H - 1]]
        c0 = corners[0]
        if all(max(abs(c[i] - c0[i]) for i in range(3)) < 12 for c in corners):
            bg = c0[:3]
            # flood-fill-ish: make pixels close to bg transparent with soft edge
            import numpy as np
            arr = np.array(im).astype(int)
            d = np.abs(arr[..., :3] - np.array(bg)).max(axis=2)
            alpha = np.clip((d - 8) * 255 / 40, 0, 255)
            if sum(bg) > 600:  # white bg -> unmultiply towards white to keep anti-aliasing clean
                arr[..., 3] = np.minimum(arr[..., 3], alpha).astype(int)
            else:
                arr[..., 3] = np.minimum(arr[..., 3], alpha).astype(int)
            im = Image.fromarray(arr.astype("uint8"), "RGBA")
            note.append("bg %s made transparent" % ("#%02x%02x%02x" % tuple(bg)))
    bbox = im.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    if not bbox: raise ValueError("empty image")
    im = im.crop(bbox)
    if im.width > 600:
        im = im.resize((600, max(1, round(im.height * 600 / im.width))), Image.LANCZOS)
    return im, note

def raster_stats(im):
    import numpy as np
    arr = np.array(im.convert("RGBA")).astype(float)
    a = arr[..., 3] / 255
    cov = a.sum()
    if cov < 1: return {"empty": True}
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])
    mean_l = float((lum * a).sum() / cov)
    light = float(((lum > 225) * a).sum() / cov)
    return {"empty": False, "mean_lum": round(mean_l, 1), "light_frac": round(light, 3), "w": im.width, "h": im.height, "cov": round(float(cov / a.size), 3)}

def save_candidate(c, page_url, outbase):
    """Returns dict with file path, format, source url, notes; raises on failure."""
    notes = []
    if c["kind"] == "svg":
        svg = clean_svg(c["svg"])
        path = outbase + ".svg"; open(path, "w").write(svg)
        return {"file": path, "format": "svg", "source": page_url + " (inline <svg> in header)", "notes": notes}
    src = best_src(c)
    if src.startswith("data:"):
        m = re.match(r"data:([^;,]+)(;base64)?,(.*)", src, re.S)
        raw = base64.b64decode(m.group(3)) if m.group(2) else urllib.parse.unquote(m.group(3)).encode()
        mime = m.group(1); srcdesc = page_url + " (inline data: URI in header)"
    else:
        url = urllib.parse.urljoin(page_url, src)
        code, raw = curl(url, referer=page_url)
        if code >= 400 or not raw: raise ValueError(f"download {code} {url}")
        mime = ""; srcdesc = url
    head = raw[:600].lstrip()
    if b"<svg" in raw[:4000].lower() or mime == "image/svg+xml":
        svg = clean_svg(raw)
        path = outbase + ".svg"; open(path, "w").write(svg)
        return {"file": path, "format": "svg", "source": srcdesc, "notes": notes}
    im, n2 = norm_raster(raw)
    path = outbase + ".png"; im.save(path, optimize=True)
    return {"file": path, "format": "png", "source": srcdesc, "notes": notes + n2}

def main():
    cand_dir, work = sys.argv[1], sys.argv[2]
    only = sys.argv[3:]
    os.makedirs(work, exist_ok=True)
    picks = {}
    pj = os.path.join(work, "picks.json")
    if os.path.exists(pj): picks = json.load(open(pj))
    for fn in sorted(os.listdir(cand_dir)):
        if not fn.endswith(".json"): continue
        d = json.load(open(os.path.join(cand_dir, fn)))
        h = d["handle"]
        if only and h not in only: continue
        r = d.get("result")
        entry = {"handle": h, "brand": d["brand"], "attempts": d["attempts"], "cands": []}
        if not r:
            picks[h] = entry; print(h, "NO PAGE"); continue
        entry["page"] = r["url"]; entry["title"] = r.get("title"); entry["og"] = r.get("og")
        cs = r["cands"]
        for c in cs: c["score"] = score(c, d["brand"], h)
        cs = sorted([c for c in cs if c["score"] > 2], key=lambda c: -c["score"])
        seen = set(); k = 0
        hd = os.path.join(work, h); os.makedirs(hd, exist_ok=True)
        for c in cs:
            key = c.get("src") or hashlib.md5(c.get("svg", "").encode()).hexdigest()
            if key in seen: continue
            seen.add(key)
            try:
                res = save_candidate(c, r["url"], os.path.join(hd, f"c{k}"))
                res.update({"score": c["score"], "kind": c["kind"], "ctx": c["ctx"][:160], "box": [round(c.get("x", 0)), round(c.get("y", 0)), round(c.get("w", 0)), round(c.get("h", 0))]})
                if res["format"] == "png":
                    res["stats"] = raster_stats(Image.open(res["file"]))
                else:
                    svg = open(res["file"]).read()
                    res["white_only"] = is_white_only_svg(svg); res["colors"] = sorted(svg_colors(svg))[:8]
                entry["cands"].append(res); k += 1
            except Exception as e:
                entry.setdefault("errors", []).append(f"{c['kind']} {str(e)[:120]}")
            if k >= 5: break
        picks[h] = entry
        print(h, len(entry["cands"]), [(round(x["score"], 1), x["format"], x["source"][-50:]) for x in entry["cands"][:3]])
    json.dump(picks, open(pj, "w"), indent=1, ensure_ascii=False)

if __name__ == "__main__":
    main()
