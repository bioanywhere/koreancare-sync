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
import subprocess, tempfile
def fetch(u, tries=4, delay=1.0):
    """Download with curl (honours the session proxy/CA); returns (bytes, content_type, status, final_url)."""
    for k in range(tries):
        with tempfile.NamedTemporaryFile(delete=False) as tf: path = tf.name
        out = subprocess.run(["curl", "-sL", "--max-time", "90", "-A", UA, "-o", path, "-w", "%{http_code} %{content_type} %{url_effective}", u], capture_output=True, text=True).stdout.split(" ", 2)
        code = int(out[0]) if out and out[0].isdigit() else 0
        data = open(path, "rb").read(); os.unlink(path)
        if code == 200:
            time.sleep(delay); return data, out[1] if len(out) > 1 else None, code, out[2] if len(out) > 2 else u
        if code == 429: time.sleep(6 * (k + 1)); continue
        if code in (404, 403, 410): return None, None, code, u
        time.sleep(2)
    return None, None, code, u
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
