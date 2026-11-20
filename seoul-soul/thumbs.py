"""Polite thumbnail fetcher with on-disk cache (sequential, backoff on 429)."""
import os, re, io, time, hashlib, urllib.request
from PIL import Image
UA = "SeoulSoulPhotoResearch/1.0 (editorial photo licensing check; python-urllib)"
CACHE = os.environ.get("THUMB_CACHE", "/tmp/claude-0/-home-user-hammockpreneur/da787683-0735-5d00-8366-1a256f103343/scratchpad/thumbcache")
os.makedirs(CACHE, exist_ok=True)
def thumb_url(u, w=500):
    m = re.match(r"https://upload\.wikimedia\.org/wikipedia/commons/(\w)/(\w\w)/(.+)$", u)
    if m:
        name = m.group(3); t = f"https://upload.wikimedia.org/wikipedia/commons/thumb/{m.group(1)}/{m.group(2)}/{name}/{w}px-{name}"
        if name.lower().endswith((".tif", ".tiff")): t += ".jpg"
        return t
    return u
def fetch(u, tries=4, delay=1.2):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60) as r:
                b = r.read(); time.sleep(delay); return b, r.headers.get("Content-Type"), r.status, r.geturl()
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(8 * (k + 1)); continue
            return None, None, e.code, u
        except Exception:
            time.sleep(3)
    return None, None, 429, u
def get_thumb(item, w=500):
    key = os.path.join(CACHE, hashlib.md5((item["url"] + str(w)).encode()).hexdigest() + ".jpg")
    if os.path.exists(key):
        return Image.open(key).convert("RGB")
    b, ct, st, _ = fetch(thumb_url(item["url"], w))
    if not b:
        b, ct, st, _ = fetch(f"https://api.openverse.org/v1/images/{item['id']}/thumb/")
    if not b: return None
    im = Image.open(io.BytesIO(b)); im.draft("RGB", (w, w)); im = im.convert("RGB"); im.thumbnail((w, w)); im.save(key, quality=85)
    return im
