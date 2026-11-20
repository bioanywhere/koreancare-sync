"""Download the chosen CC photos (photos.json), crop/resize to <=2000px JPEG for Shopify Files as ss-<slot>.jpg."""
import json, os, io, time, urllib.request, urllib.error
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
P = json.load(open("photos.json")); os.makedirs("web", exist_ok=True)
SKIP = {"street_myeongdong"}          # billboard with a model's face: not used
CROP_RIGHT = {"gyeongbokgung_hanbok": 0.14}  # crop a person at the right edge
out = []
for p in P:
    if p["slot"] in SKIP: continue
    fn = "ss-" + p["slot"].replace("_", "-") + ".jpg"
    if os.path.exists(os.path.join("web", fn)):
        im = Image.open(os.path.join("web", fn)); out.append({**p, "file": fn, "web_size": im.size, "bytes": os.path.getsize(os.path.join("web", fn))}); continue
    data = None
    for attempt in range(8):
        try:
            req = urllib.request.Request(p["url"], headers={"User-Agent": "BeautyPlannerImageFetch/1.0 (one-off, low volume)"})
            data = urllib.request.urlopen(req, timeout=60).read(); break
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(15 * (attempt + 1))
    if data is None: print("FAILED", p["slot"]); continue
    time.sleep(4)
    im = Image.open(io.BytesIO(data)).convert("RGB")
    if p["slot"] in CROP_RIGHT:
        im = im.crop((0, 0, int(im.width * (1 - CROP_RIGHT[p["slot"]])), im.height))
    s = min(1, 2000 / max(im.size)); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    im.save(os.path.join("web", fn), "JPEG", quality=82, optimize=True, progressive=True)
    out.append({**p, "file": fn, "web_size": im.size, "bytes": os.path.getsize(os.path.join("web", fn))})
    print(fn, im.size, out[-1]["bytes"])
json.dump(out, open("photos_web.json", "w"), indent=1, ensure_ascii=False)
