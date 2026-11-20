"""Write the About page brand carousel data to the shop metafield bp_about.brands (type json).

Each entry: h = collection handle, n = brand name, t = tagline, d = description, i = cell in the logo sprite
(Shopify file bp-brand-logos.png, built by build_sprite.py) or -1 for a name tile. Ordered by products in store.
Run: python3 about/build_brand_data.py [--write]
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brands_list import gql
HERE = os.path.dirname(os.path.abspath(__file__))
desc = json.load(open(os.path.join(HERE, "brand_descriptions.json")))
brands = {b["handle"]: b["products"] for b in json.load(open(os.path.join(HERE, "brands.json")))}
brands.update({"abib": 33, "haruharu-wonder": 48, "mamonde": 11})
sp = json.load(open(os.path.join(HERE, "sprite", "sprite_index.json")))
desc.sort(key=lambda d: -brands.get(d["handle"], 0))
data = {"cols": sp["cols"], "rows": (sp["count"] + sp["cols"] - 1) // sp["cols"],
        "brands": [{"h": d["handle"], "n": d["brand"], "t": d.get("tagline", ""), "d": d.get("description", ""),
                    "i": sp["index"].get(d["handle"], -1)} for d in desc]}
s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
print(len(data["brands"]), "brands,", sum(1 for b in data["brands"] if b["i"] >= 0), "with logo,", len(s), "chars")
if "--write" in sys.argv:
    shop = gql("{shop{id}}")["data"]["shop"]["id"]
    r = gql("mutation($m:[MetafieldsSetInput!]!){metafieldsSet(metafields:$m){metafields{id key} userErrors{field message}}}",
            {"m": [{"ownerId": shop, "namespace": "bp_about", "key": "brands", "type": "json", "value": s}]})
    print(json.dumps(r.get("data") or r))
