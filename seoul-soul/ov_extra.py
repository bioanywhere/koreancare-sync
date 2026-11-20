"""Extra targeted Openverse searches (wikimedia/rawpixel preferred). Usage: ov_extra.py out.json"""
import json, sys, time, urllib.parse, urllib.request
Q = {
 "hero": ["Lotte World Tower night", "Seoul skyline", "N Seoul Tower night", "Seoul cityscape"],
 "seongsu": ["Seongsu", "Seongsu-dong", "Seoul Forest", "Seoul cafe", "Seoul coffee shop"],
 "bukchon": ["Bukchon", "hanok roof Seoul"],
 "gyeongbokgung": ["Gyeongbokgung", "Geunjeongjeon", "Gwanghwamun hanbok"],
 "jeju": ["Seongsan Ilchulbong", "Jeju coast", "Jeju island"],
 "busan_gamcheon": ["Gamcheon", "Haeundae"],
 "jjimjilbang": ["찜질방", "Korean spa"],
 "food": ["kimchi", "Korean side dishes", "Korean table setting", "kimjang"],
 "temple": ["Bulguksa", "Korean Buddhist temple", "Jogyesa lanterns", "Beomeosa"],
 "autumn": ["Seoul autumn", "Korea autumn foliage", "Gyeongbokgung autumn", "Seoraksan autumn"],
 "street": ["Myeongdong night", "Seoul street", "Hongdae street"],
 "tea_house": ["Korean tea", "hanok cafe", "Korean teahouse"],
}
out = {}
for slot, qs in Q.items():
    seen, items = set(), []
    for q in qs:
        url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "license_type": "commercial,modification", "license": "cc0,pdm,by,by-sa", "page_size": 20, "source": "wikimedia,rawpixel"})
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "editorial-photo-research/1.0"}), timeout=40) as r:
                res = json.load(r).get("results", [])
        except Exception as e:
            print("err", q, e, file=sys.stderr); res = []
        for it in res:
            if it["id"] in seen: continue
            seen.add(it["id"])
            items.append({k: it.get(k) for k in ("id","title","url","thumbnail","width","height","creator","creator_url","license","license_version","foreign_landing_url","source")})
            items[-1]["q"] = q
        time.sleep(1)
    out[slot] = items
    print(slot, len(items), file=sys.stderr)
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
