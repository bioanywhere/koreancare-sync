"""Resolve chosen Openverse images, verify direct URLs download as images, write photos.json + contact sheet.
Usage: python3 -I build_photos.py"""
import json, os, sys, time, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thumbs import get_thumb, UA
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PICKS = [  # slot, openverse id prefix, title, alt
 ("hero", "d66ed4da", "Seoul skyline at dusk", "Seoul at dusk seen from above, city lights reflected in the Han River beneath a deep blue sky"),
 ("bukchon", "fbd2c5c5", "Bukchon Hanok Village lane", "A sloping lane of tiled hanok houses in Bukchon Hanok Village, with N Seoul Tower on the skyline"),
 ("gyeongbokgung_hanbok", "460bf57a", "Hanbok at Gyeongbokgung", "Visitors in colourful hanbok crossing the stone courtyard in front of Geunjeongjeon Hall at Gyeongbokgung Palace"),
 ("seongsu_seoul_forest", "beca3c72", "Spring afternoon in Seoul Forest", "People picnicking on the lawn of Seoul Forest beside Seongsu-dong, with high-rise towers behind"),
 ("jeju", "de09ea9c", "Seongsan Ilchulbong, Jeju", "Aerial view of Seongsan Ilchulbong, a green volcanic crater rising from the blue sea off Jeju Island"),
 ("busan_gamcheon", "43121290", "Gamcheon Culture Village, Busan", "Pastel-coloured houses stacked up a hillside in Gamcheon Culture Village, with Busan's harbour in the distance"),
 ("gyeongju", "105a59c6", "Donggung Palace and Wolji Pond, Gyeongju", "Pavilions of Donggung Palace lit up at blue hour and reflected in the still water of Wolji Pond, Gyeongju"),
 ("han_river", "a7e82ebc", "Evening by the Han River", "People gathered on the Han River bank under Banpo Bridge at dusk, with the city lights across the water"),
 ("jjimjilbang", "e8f07805", "Jjimjilbang lounge", "The warm wooden-floored communal lounge of a Korean jjimjilbang, with low tables and massage chairs"),
 ("food_banchan", "24117948", "A Korean table of banchan", "A traditional Korean table set with rice, soups and many small side dishes (banchan)"),
 ("kimchi", "d032218b", "White kimchi", "A bowl of baek-kimchi (white kimchi) with napa cabbage and fine strips of red pepper"),
 ("temple", "0362a36b", "Haeinsa Temple", "Wooden halls and courtyard of Haeinsa Temple set against forested mountains"),
 ("cherry_blossom", "c6085025", "Cherry blossoms in Yeouido", "Branches heavy with pale pink cherry blossoms in Yeouido Park, Seoul, in spring"),
 ("autumn", "d16cb3ea", "Autumn at Naejangsan", "A small pavilion on a pond framed by bright red and orange maple leaves at Naejangsan in autumn"),
 ("street_myeongdong", "b09abd46", "Myeongdong shopping street", "A pedestrian shopping street in Myeongdong, Seoul, lined with shops and digital billboards"),
 ("tea_house", "1e3ba60c", "Tea in a Korean tea house", "Traditional tea served in ceramic cups with rice cakes on a wooden tray in a Korean tea house"),
 ("insadong", "157c55cb", "Hanji paper in Insadong", "Stacks of colourful hanji, traditional Korean mulberry paper, for sale in Insadong"),
]

def curl(args):
    return subprocess.run(["curl", "-s", "-A", UA] + args, capture_output=True, text=True).stdout

def verify(url):
    """Range-GET the original; return (status, content_type, final_url)."""
    for k in range(5):
        with tempfile.NamedTemporaryFile(delete=False) as tf: p = tf.name
        out = curl(["-L", "--max-time", "90", "-r", "0-65535", "-o", p, "-w", "%{http_code}|%{content_type}|%{url_effective}", url]).split("|")
        size = os.path.getsize(p); head = open(p, "rb").read(12); os.unlink(p)
        code = int(out[0]) if out[0].isdigit() else 0
        if code in (200, 206):
            magic = head.startswith(b"\xff\xd8") or head.startswith(b"\x89PNG") or head[8:12] == b"WEBP"
            return code, out[1], out[2], magic, size
        time.sleep(6 * (k + 1))
    return code, None, url, False, 0

def main():
    merged = json.load(open(os.path.join(HERE, "candidates_merged.json")))
    allc = {i["id"]: i for v in merged.values() for i in v}
    rows = []
    for slot, pid, title, alt in PICKS:
        cid = next(k for k in allc if k.startswith(pid))
        det = json.loads(curl(["--max-time", "40", f"https://api.openverse.org/v1/images/{cid}/"]))
        assert det["license"] in ("cc0", "pdm", "by", "by-sa"), (slot, det["license"])
        code, ctype, final, magic, size = verify(det["url"])
        print(slot, det["license"], det["width"], det["height"], code, ctype, magic, file=sys.stderr)
        rows.append({
            "slot": slot, "title": title, "url": final,
            "width": det["width"], "height": det["height"],
            "creator": det.get("creator"), "creator_url": det.get("creator_url"),
            "license": det["license"], "license_version": det.get("license_version"),
            "license_url": det.get("license_url"),
            "source_page": det.get("foreign_landing_url"),
            "provider": det.get("provider") or det.get("source"),
            "original_title": det.get("title"),
            "alt": alt,
            "verified": {"http_status": code, "content_type": ctype, "image_magic_ok": magic, "checked_on": time.strftime("%Y-%m-%d")},
            "openverse_id": cid,
        })
        time.sleep(1.5)
    json.dump(rows, open(os.path.join(HERE, "photos.json"), "w"), ensure_ascii=False, indent=2)
    # contact sheet
    W, H, cols = 420, 330, 4
    n = len(rows); r = (n + cols - 1) // cols
    sheet = Image.new("RGB", (W * cols, H * r), (250, 248, 245)); d = ImageDraw.Draw(sheet)
    for k, row in enumerate(rows):
        im = get_thumb({"url": row["url"], "id": row["openverse_id"]})
        x, y = (k % cols) * W, (k // cols) * H
        if im:
            im.thumbnail((W - 12, H - 50)); sheet.paste(im, (x + 6 + (W - 12 - im.width) // 2, y + 6))
        d.text((x + 8, y + H - 40), f"{k+1}. {row['slot']}  {row['width']}x{row['height']}", fill="black")
        d.text((x + 8, y + H - 24), f"{row['license'].upper()} {row['license_version'] or ''} - {(row['creator'] or '')[:34]}", fill=(80, 80, 80))
    sheet.save(os.path.join(HERE, "photos_sheet.jpg"), quality=86)

if __name__ == "__main__":
    main()
