"""Search Openverse for candidate photos per slot; writes candidates.json."""
import json, sys, time, urllib.parse, urllib.request

QUERIES = {
    "hero": ["Seoul skyline night", "Seoul night city", "Namsan tower night"],
    "bukchon": ["Bukchon Hanok Village", "Bukchon hanok"],
    "gyeongbokgung": ["Gyeongbokgung hanbok", "Gyeongbokgung palace"],
    "seongsu": ["Seongsu cafe", "Seongsu-dong", "Seoul cafe interior"],
    "jeju": ["haenyeo Jeju", "Jeju coast", "Jeju island Seongsan"],
    "busan_gamcheon": ["Gamcheon culture village", "Gamcheon Busan"],
    "gyeongju": ["Gyeongju", "Bulguksa", "Donggung Wolji Gyeongju"],
    "han_river": ["Han River park Seoul", "Hangang park", "Banpo bridge"],
    "jjimjilbang": ["jjimjilbang", "Korean sauna", "Korean bathhouse"],
    "food": ["banchan", "kimchi", "Korean food side dishes"],
    "temple": ["Korean temple", "Templestay", "Haeinsa", "Jogyesa"],
    "cherry_blossom": ["cherry blossom Seoul", "cherry blossom Korea", "Yeouido cherry blossom", "Jinhae cherry blossom"],
    "autumn": ["autumn Korea", "Naejangsan autumn", "autumn leaves Seoul palace"],
    "street": ["Myeongdong", "Myeongdong street", "Seoul street shopping"],
    "tea_house": ["Korean tea house", "Insadong tea house", "hanok cafe", "Korean tea"],
    "insadong": ["Insadong", "Ikseon-dong"],
}

def search(q):
    url = ("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(
        {"q": q, "license_type": "commercial,modification", "license": "cc0,pdm,by,by-sa", "page_size": 20}))
    req = urllib.request.Request(url, headers={"User-Agent": "editorial-photo-research/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r).get("results", [])
        except Exception as e:
            print("retry", q, e, file=sys.stderr)
            time.sleep(4)
    return []

out = {}
for slot, qs in QUERIES.items():
    seen, items = set(), []
    for q in qs:
        for it in search(q):
            if it["id"] in seen:
                continue
            seen.add(it["id"])
            if it.get("license") not in ("cc0", "pdm", "by", "by-sa"):
                continue
            items.append({k: it.get(k) for k in ("id", "title", "url", "thumbnail", "width", "height", "creator", "creator_url", "license", "license_version", "foreign_landing_url", "source", "provider", "tags")})
            items[-1]["tags"] = [t.get("name") for t in (it.get("tags") or [])][:12]
            items[-1]["q"] = q
        time.sleep(1)
    out[slot] = items
    print(slot, len(items), file=sys.stderr)

json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
