"""Fallback for sites Chromium cannot load through the proxy: fetch HTML with curl and
collect header-logo candidates statically (same JSON shape as extract_logos.js).
Usage: python3 -I static_extract.py sites.json brands_all.json CAND_DIR handle [handle ...]
Optional: handle=URL to force a URL.
"""
import json, re, subprocess, sys, os, urllib.parse
from lxml import html as LH, etree

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"

def curl(url):
    p = subprocess.run(["curl", "-s", "-L", "--max-time", "40", "-A", UA, "-H", "Accept-Language: en-US,en;q=0.9,ko;q=0.8", "-w", "\n@@%{http_code} %{url_effective}", url], capture_output=True)
    out = p.stdout; i = out.rfind(b"\n@@")
    if i < 0: return 0, url, b""
    code, final = out[i + 3:].decode().split(" ", 1)
    return int(code), final, out[:i]

def decode(b):
    m = re.search(rb'charset=["\']?([a-zA-Z0-9_-]+)', b[:4000])
    enc = (m.group(1).decode() if m else "utf-8").lower()
    if enc in ("euc-kr", "ks_c_5601-1987", "cp949"): enc = "cp949"
    try: return b.decode(enc, "replace")
    except LookupError: return b.decode("utf-8", "replace")

def attrs(el):
    return " ".join(v for k, v in el.attrib.items() if k in ("id", "class", "alt", "src", "aria-label", "title", "data-src", "href", "ec-data-src"))

def ctx(el):
    s, e = "", el
    for _ in range(5):
        if e is None: break
        s += " " + attrs(e) + " " + str(e.tag).upper(); e = e.getparent()
    return s[:400]

def in_header(el):
    e = el
    while e is not None:
        if isinstance(e.tag, str):
            a = (e.get("class", "") + " " + e.get("id", "")).lower()
            if e.tag in ("header", "nav") or "header" in a or "gnb" in a or "top" in a: return True
            if e.tag == "footer" or "footer" in a: return False
        e = e.getparent()
    return False

def home_link(el, base):
    e = el
    while e is not None and e.tag != "a": e = e.getparent()
    if e is None: return False
    try:
        u = urllib.parse.urlparse(urllib.parse.urljoin(base, e.get("href", "")))
        return len([x for x in u.path.split("/") if x]) <= 1 and u.netloc == urllib.parse.urlparse(base).netloc
    except Exception: return False

def collect(url):
    code, final, body = curl(url)
    if code >= 400 or len(body) < 1500: return None, code
    t = decode(body)
    doc = LH.fromstring(t)
    cands = []
    order = 0
    for el in doc.iter():
        if not isinstance(el.tag, str): continue
        order += 1
        if el.tag == "img":
            src = el.get("src") or el.get("data-src") or el.get("ec-data-src") or ""
            if not src: continue
            c = ctx(el)
            cands.append({"kind": "img", "tag": "img", "src": urllib.parse.urljoin(final, src), "srcset": el.get("srcset", ""),
                          "ctx": c, "header": in_header(el), "home": home_link(el, final), "visible": True,
                          "x": 0, "y": min(order / 4, 600), "w": float(re.sub(r"\D", "", el.get("width", "")) or 150), "h": float(re.sub(r"\D", "", el.get("height", "")) or 40)})
        elif el.tag == "svg" and order < 3000:
            c = ctx(el)
            if "logo" not in c.lower(): continue
            s = etree.tostring(el, encoding="unicode")
            cands.append({"kind": "svg", "tag": "svg", "svg": s, "ctx": c, "header": in_header(el), "home": home_link(el, final), "visible": True,
                          "x": 0, "y": min(order / 4, 600), "w": 150, "h": 40})
    og = doc.xpath('//meta[@property="og:image"]/@content')
    title = (doc.findtext(".//title") or "").strip()
    return {"url": final, "title": title, "og": og[0] if og else "", "cands": cands, "text": doc.text_content()[:3000], "static": True}, code

def norm(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())

if __name__ == "__main__":
    sites = json.load(open(sys.argv[1])); brands = json.load(open(sys.argv[2])); out = sys.argv[3]
    for arg in sys.argv[4:]:
        h, _, forced = arg.partition("=")
        urls = [forced] if forced else sites.get(h, [])
        attempts, best = [], None
        for u in urls:
            r, code = collect(u)
            hit = bool(r) and (norm(brands.get(h, h))[:6] in norm(r["title"] + r["text"] + " ".join(c["ctx"] + c.get("src", "") for c in r["cands"])))
            attempts.append({"url": u, "ok": bool(r), "status": code, "title": r and r["title"], "brand_hit": hit, "static": True})
            if r and r["cands"]:
                best = {"tried": u, **r}
                if hit: break
        json.dump({"handle": h, "brand": brands.get(h, h), "attempts": attempts, "result": best}, open(os.path.join(out, h + ".json"), "w"), indent=1, ensure_ascii=False)
        print(h, attempts)
