"""Build the Seoul & Soul page data (shop metafield bp_seoul.content, json) from the researched content.json and
photos.json, adding the shopping links (existing collections only) and page structure.
Run: python3 seoul-soul/build_content.py [--write]
"""
import json, os, sys
from urllib.parse import urlparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "about"))
from brands_list import gql

C = json.load(open(os.path.join(HERE, "content.json")))
PH = {p["slot"]: p for p in json.load(open(os.path.join(HERE, "photos.json"))) if p["slot"] != "street_myeongdong"}
USE2 = ["skin_basics", "sleep_hydration", "balance", "hanbang", "skip_care", "glass_skin", "sun_care", "winter", "seongsu_cafe"]
PH2 = {p["slot"]: p for p in json.load(open(os.path.join(HERE, "photos2.json"))) if p["slot"] in USE2}
def f(slot): return ("ss2-" if slot in PH2 else "ss-") + slot.replace("_", "-") + ".jpg"
def alt(slot): return (PH2.get(slot) or PH[slot])["alt"]
A, K, W, D, I, Q = C["art_of_happiness"], C["kpop"], C["wellness"], C["discover_korea"], C["inspiration"], C["quotes"]

concepts = []
for c in A["cards"]:
    hangul = c.get("hangul") or (c["term"] if c.get("romanisation") else "")
    concepts.append({"hangul": hangul, "roman": c.get("roman") or c.get("romanisation") or "",
                     "title": c["meaning"][:1].upper() + c["meaning"][1:] if c.get("romanisation") else c["term"],
                     "copy": c["copy"] + (" " + c["self_care_link"] if c.get("self_care_link") else "")})

SHORT = {"sohwakhaeng": "Small but certain happiness", "yeoyu": "Room to breathe", "jeong": "Warmth between people", "hilling": "Rest that restores"}
for c in concepts:
    c["title"] = SHORT.get(c["roman"], c["title"])

wl_links = [
    ("skin_basics", "/collections/routine-sun-cream", "Shop daily sunscreen", "피부"),
    ("kimchi", "/collections/inner-beauty", "Inner beauty", "밥상"),
    ("temple", "", "", "템플스테이"),
    ("sleep_hydration", "/collections/routine-sleeping-masks", "Sleeping masks", "잠"),
    ("jjimjilbang", "/collections/hair-body-body-hands", "Body & hands care", "찜질방"),
    ("balance", "/pages/routine", "Build a calm routine", "균형"),
]
wcards = []
for card, (ph, url, label, ko) in zip(W["cards"], wl_links):
    wcards.append({"title": card["title"], "copy": card["copy"], "photo": f(ph) if ph else "", "alt": alt(ph) if ph else "",
                   "url": url, "label": label, "hangul": ko})

place_photo = ["bukchon", "seongsu_cafe", "gyeongbokgung_hanbok", "jeju", "busan_gamcheon", "gyeongju", "han_river", "insadong"]
places = [{"title": p["title"], "area": p.get("area", ""), "hangul": p.get("hangul", ""), "copy": p["copy"], "tags": p.get("tags", []),
           "photo": f(s), "alt": alt(s)} for p, s in zip(D["places"], place_photo)]

insp_cols = ["routine-moisturise", "routine-essence", "ginseng", "makeup-lips", "routine-sun-cream", "routine-creams"]
insp_labels = ["Shop moisturisers", "Shop essences", "Shop ginseng skincare", "Shop lip tints", "Shop sun care", "Shop creams"]
cards = [{"title": c["title"], "copy": c["copy"], "collection": col, "label": lab, "photo": "", "alt": ""}
         for c, col, lab in zip(I["cards"], insp_cols, insp_labels)]
for i, ph in [(0, "skip_care"), (1, "glass_skin"), (2, "hanbang"), (4, "sun_care"), (5, "autumn")]:
    cards[i].update({"photo": f(ph), "alt": alt(ph)})
for r, col, lab, ph in zip(I["rituals"], ["routine-second-cleanse", "weekly-sheet-masks"], ["Shop gentle cleansers", "Shop sheet masks"], ["tea_house", ""]):
    cards.append({"title": r["title"], "copy": r["copy"], "collection": col, "label": lab, "photo": f(ph) if ph else "", "alt": alt(ph) if ph else ""})

seasons = [
    {"name": "Spring", "hangul": "봄", "photo": f("cherry_blossom"), "alt": alt("cherry_blossom"), "title": "Blossom season, lighter layers",
     "copy": "When cherry blossoms fill Yeouido Park, Seoul heads outdoors. Days outside are a good reason to make sunscreen the step you never skip, with a light essence underneath.",
     "collection": "routine-sun-cream", "label": "Shop sun care"},
    {"name": "Summer", "hangul": "여름", "photo": f("han_river"), "alt": alt("han_river"), "title": "Humid nights by the river",
     "copy": "Korean summers are hot and rainy, and evenings move to the Han River parks. Gel textures and a refreshing toner pad feel easier on warm, sticky days.",
     "collection": "routine-toner-pads", "label": "Shop toner pads"},
    {"name": "Autumn", "hangul": "가을", "photo": f("autumn"), "alt": alt("autumn"), "title": "Maple red and the first dry air",
     "copy": "Autumn brings the famous foliage, and with it cooler, drier days. It is a natural moment to add a richer moisturiser and a weekly sheet mask.",
     "collection": "weekly-sheet-masks", "label": "Shop sheet masks"},
    {"name": "Winter", "hangul": "겨울", "photo": f("winter"), "alt": alt("winter"), "title": "Cold, dry and cosy",
     "copy": "Korean winters are cold and dry, a time for warm floors, hot tea and slower evenings. Richer creams and an overnight sleeping mask keep the routine comforting.",
     "collection": "routine-creams", "label": "Shop rich creams"},
]

srcs, seen = [], set()
def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "sources" and isinstance(v, list):
                for u in v:
                    u = u if isinstance(u, str) else u.get("url", "")
                    if u and u not in seen:
                        seen.add(u); srcs.append({"url": u, "name": urlparse(u).netloc.replace("www.", "")})
            else: walk(v)
    elif isinstance(o, list):
        for x in o: walk(x)
walk(C)
LIC = {"by": "CC BY", "by-sa": "CC BY-SA", "cc0": "CC0", "pdm": "Public domain"}
credits = [{"file": f(p["slot"]), "title": p["title"], "creator": p["creator"], "source": p["source_page"],
            "license": (LIC.get(p["license"], p["license"].upper()) + " " + (p.get("license_version") or "")).strip(),
            "license_url": p.get("license_url") or "https://creativecommons.org/publicdomain/zero/1.0/"} for p in list(PH.values()) + list(PH2.values())]
USED = None

data = {
    "hero": {"eyebrow": "Korean Care · Inspired by Korea", "title": "Seoul & Soul", "sub": "Beauty, happiness and Korean culture",
             "message": "K-Beauty is more than how you look. It's how you feel, how you live, and what inspires you.",
             "photo": f("hero"), "alt": alt("hero")},
    "chapters": [{"id": "happiness", "label": "The art of happiness"}, {"id": "kpop", "label": "K-pop & style"},
                 {"id": "wellness", "label": "Wellness"}, {"id": "korea", "label": "Discover Korea"}, {"id": "inspiration", "label": "Inspiration"}],
    "happiness": {"kicker": "Chapter 01", "title": A["heading"], "intro": A["intro"], "concepts": concepts,
                  "ritual": {"title": "Your routine, as a ritual", "copy": A["beauty_journey_line"]["copy"],
                             "note": "Our planner sorts every product into a step, from first cleanse to SPF, so the ritual stays simple.",
                             "photo": f("tea_house"), "alt": alt("tea_house"), "cta_label": "Build your routine", "cta_url": "/pages/routine",
                             "cta2_label": "Explore ingredients", "cta2_url": "/pages/ingredients-a-z",
                             "collection": "routine-essence", "shelf_title": "Slow-down essentials: essences"}},
    "quotes": [{"hangul": q["hangul"], "text": q["translation"], "source": "Korean proverb · " + q["romanisation"]} for q in Q if q.get("hangul")],
    "kpop": {"kicker": "Chapter 02", "title": K["heading"], "intro": K["intro"]["copy"], "collection": "k-pop-goods",
             "filter_label": "Filter albums by artist", "all_label": "All artists",
             "artists": [{"name": n, "prefix": n} for n in ["BTS", "BLACKPINK", "Stray Kids", "IVE", "ENHYPEN", "TOMORROW X TOGETHER"]],
             "stories": [dict(title=s["title"], copy=s["copy"], url=u, label=l) for s, u, l in zip(K["stories"],
                         ["/collections/makeup-lips", "/collections/makeup-all", "/collections/k-pop-goods"],
                         ["Shop lip tints", "Explore makeup", "Shop all albums"])]},
    "wellness": {"kicker": "Chapter 03", "title": W["heading"],
                 "intro": "Korean wellness is less about one secret and more about everyday habits: protecting your skin, eating with the seasons, resting well and making time for others.",
                 "cards": wcards, "disclaimer": W["disclaimer"], "collection": "weekly-sheet-masks", "shelf_title": "A spa night at home: sheet masks"},
    "discover": {"kicker": "Chapter 04", "title": D["heading"],
                 "intro": "From hanok lanes to volcanic coasts, eight places that show Korea's traditional and modern sides. Pick one to explore.",
                 "places": places, "culture_title": "Celebrations & culture",
                 "culture": [{"title": c["title"], "hangul": c.get("hangul", ""), "copy": c["copy"]} for c in D["culture_strip"]],
                 "timeline_title": "How K-beauty grew",
                 "timeline": [{"year": str(t["year"]), "title": t["title"], "copy": t["copy"]} for t in D["kbeauty_timeline"]]},
    "inspiration": {"kicker": "Chapter 05", "title": I["heading"] + " & trends",
                    "intro": "Ideas from Korean beauty to try at your own pace, each linked to the products that fit.",
                    "cards": cards, "seasons_title": "Seasonal stories", "seasons": seasons},
    "closing": {"title": "K-Beauty is more than how you look.",
                "text": "It's how you feel, how you live, and what inspires you. Start with a routine that fits your skin, or wander through 150+ Korean brands.",
                "ctas": [{"label": "Build your routine", "url": "/pages/routine"}, {"label": "Explore all brands", "url": "/pages/brands"},
                         {"label": "Shop K-pop albums", "url": "/collections/k-pop-goods"}]},
    "credits_title": "Sources and photo credits", "sources_label": "Sources", "photos_label": "Photos",
    "sources": srcs, "credits": credits,
    "seo": {"h1": C["seo"]["h1"], "title": C["seo"]["title"], "description": C["seo"]["meta_description"]},
}
used = set()
def collect(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "photo" and v: used.add(v)
            else: collect(v)
    elif isinstance(o, list):
        for x in o: collect(x)
collect({k: v for k, v in data.items() if k != "credits"})
data["credits"] = [c for c in data["credits"] if c["file"] in used]
s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
open(os.path.join(HERE, "page_data.json"), "w").write(json.dumps(data, ensure_ascii=False, indent=1))
print(len(s), "chars;", len(srcs), "sources;", len(credits), "photos")
if "--write" in sys.argv:
    shop = gql("{shop{id}}")["data"]["shop"]["id"]
    r = gql("mutation($m:[MetafieldsSetInput!]!){metafieldsSet(metafields:$m){metafields{id} userErrors{field message}}}",
            {"m": [{"ownerId": shop, "namespace": "bp_seoul", "key": "content", "type": "json", "value": s}]})
    print(json.dumps(r.get("data") or r))
