"""My Beauty Profile: the single source of truth for personalisation.

Builds ONE data set used by every page (profile page, product page, listings, search, routine planner, cart):
  - taxonomy: skin types, skin concerns (same metaobjects as the storefront filters), sensitivity groups,
    brands, product types, routine steps, key ingredients, planner "need" keys
  - per product: brand, type, step, price, ingredient status, concerns, skin types, key ingredients, INCI list
and stores it in shop metafields bp_profile.tax / bp_profile.p1..pN (json), served to the storefront by
templates/page.bp-match-data.liquid. Nothing here is personal data; the visitor's profile never leaves the browser.

Sensitivity groups are derived from INCI names only (no claims): see GROUPS.
Run: python3 profile/build_index.py [--write]
"""
import json, os, re, sys, time, hashlib
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "about"))
from brands_list import gql
sys.path.insert(0, os.path.join(H, "..", "filters"))
import choices
WRITE = "--write" in sys.argv

def paged(q, path, var=None):
    a = None
    while True:
        r = gql(q, dict(var or {}, a=a))
        if "errors" in r: raise SystemExit(json.dumps(r["errors"])[:500])
        d = r["data"]
        for k in path: d = d[k]
        yield from d["nodes"]
        if not d["pageInfo"]["hasNextPage"]: return
        a = d["pageInfo"]["endCursor"]

ING = {n["id"]: n["displayName"] for n in paged('query($a:String){metaobjects(type:"ingredient",first:250,after:$a){pageInfo{hasNextPage endCursor} nodes{id displayName}}}', ["metaobjects"])}
CON = list(paged('query($a:String){metaobjects(type:"skin_concern",first:50,after:$a){pageInfo{hasNextPage endCursor} nodes{id handle displayName}}}', ["metaobjects"]))
SKT = list(paged('query($a:String){metaobjects(type:"skin_type",first:50,after:$a){pageInfo{hasNextPage endCursor} nodes{id handle displayName}}}', ["metaobjects"]))
PQ = '''query($a:String){products(first:200,after:$a,query:"status:active"){pageInfo{hasNextPage endCursor} nodes{handle title tags
 priceRangeV2{minVariantPrice{amount}} metafields(first:30,namespace:"beauty"){nodes{key value}}}}}'''
P = []
for n in paged(PQ, ["products"]):
    n["mf"] = {m["key"]: m["value"] for m in n.pop("metafields")["nodes"]}; P.append(n)

# ---- sensitivity groups: (key, label, kind, note, regex on INCI name) ----
# kind: "sens" = possible sensitivity (ingredient group the visitor says they react to / prefer to avoid)
#       "cross" = potential cross-reaction (source-related; needs checking by the visitor)
EO_GENUS = r"lavandula|citrus|mentha|eucalyptus|melaleuca|rosmarinus|pelargonium|cananga|cymbopogon|litsea|boswellia|pogostemon|vetiveria|salvia|thymus|origanum|zingiber|cinnamomum|illicium|jasminum|anthemis|chamomilla|pinus|abies|juniperus|cedrus|santalum|chamaecyparis|thuja|rosa damascena|aniba|citronella|geranium|bergamot|ylang|patchouli|peppermint|spearmint|lemongrass|tea tree"
GROUPS = [
 ("fragrance", "Fragrance (parfum)", "sens", "Added fragrance or flavour.", r"^(fragrance|parfum|aroma|flavor|flavour|perfume)\b"),
 ("fragrance_allergens", "Fragrance allergens (limonene, linalool…)", "sens", "Fragrance components that must be declared in the EU, such as limonene, linalool, citronellol and geraniol.",
  r"^(d-)?limonene$|^linalool$|^citronellol$|^geraniol$|^citral$|^eugenol$|^isoeugenol$|^coumarin$|^farnesol$|^benzyl (benzoate|salicylate|cinnamate)$|^hexyl cinnamal$|^amyl cinnamal$|^cinnamal$|^cinnamyl alcohol$|^alpha-isomethyl ionone$|^hydroxycitronellal$|^butylphenyl methylpropional$|^anise alcohol$|^evernia "),
 ("essential_oils", "Essential oils", "sens", "Aromatic plant oils such as lavender, citrus peel, tea tree or peppermint oil.",
  r"^(?!.*\b(seed|kernel|nut|germ|bran)\b).*(" + EO_GENUS + r").*\boil$|^(?!.*\b(seed|kernel|nut|germ|bran)\b).*\b(peel|flower|leaf|herb|bark|wood|needle|flower/leaf/stem)\b.*\boil$"),
 ("drying_alcohol", "Drying alcohol (alcohol denat.)", "sens", "Ethanol-type alcohols. Fatty alcohols such as cetyl alcohol are not included.", r"^(alcohol|alcohol denat\.?|denatured alcohol|sd alcohol.*|ethanol|isopropyl alcohol)$"),
 ("parabens", "Parabens", "sens", "Preservatives ending in -paraben.", r"paraben$"),
 ("phenoxyethanol", "Phenoxyethanol", "sens", "A widely used preservative.", r"^phenoxyethanol$"),
 ("isothiazolinones", "MI / MCI preservatives", "sens", "Methylisothiazolinone and methylchloroisothiazolinone.", r"isothiazolinone"),
 ("formaldehyde_releasers", "Formaldehyde releasers", "sens", "Preservatives such as DMDM hydantoin or imidazolidinyl urea.", r"dmdm hydantoin|imidazolidinyl urea|diazolidinyl urea|quaternium-15|bronopol|2-bromo-2-nitropropane"),
 ("sulfates", "Sulfates (SLS / SLES)", "sens", "Lauryl and laureth sulfate cleansers.", r"^(sodium|ammonium) (lauryl|laureth) sulfate$"),
 ("silicones", "Silicones", "sens", "Dimethicone and related silicones.", r"dimethicone|siloxane|methicone$|dimethiconol"),
 ("mineral_oil", "Mineral oil & petrolatum", "sens", "Mineral oil, paraffinum liquidum and petrolatum.", r"^mineral oil$|paraffinum liquidum|^petrolatum$"),
 ("chemical_uv", "Chemical UV filters", "sens", "Organic sunscreen filters such as octocrylene, homosalate or avobenzone.", r"octocrylene|homosalate|butyl methoxydibenzoylmethane|benzophenone-[34]|ethylhexyl methoxycinnamate|ethylhexyl salicylate|octinoxate|avobenzone|oxybenzone"),
 ("colourants", "Colourants (CI numbers)", "sens", "Added dyes and pigments listed as CI numbers.", r"^ci \d{5}"),
 ("lanolin", "Lanolin", "cross", "Wool-derived lanolin and its derivatives.", r"lanolin"),
 ("bee", "Bee products (propolis, honey, beeswax)", "cross", "Propolis, honey, beeswax, royal jelly and bee venom.", r"propolis|\bhoney\b|\bmel\b|beeswax|cera alba|royal jelly|bee venom"),
 ("snail", "Snail mucin", "cross", "Snail secretion filtrate.", r"snail"),
 ("nut_oils", "Tree-nut derived ingredients", "cross", "Ingredients from almond, macadamia, hazelnut or walnut. Refined cosmetic oils often contain little protein; check with your doctor.", r"prunus amygdalus|macadamia|corylus|juglans|sweet almond"),
 ("soy", "Soy-derived ingredients", "cross", "Ingredients from soybean (Glycine soja / Glycine max).", r"glycine (soja|max)|\bsoy(bean)?\b"),
 ("wheat", "Wheat / gluten-derived ingredients", "cross", "Ingredients from wheat, barley or rye.", r"triticum|hordeum|secale|\bwheat\b|\bbarley\b"),
 ("retinoids", "Retinol & retinoids", "sens", "Retinol, retinal and retinyl esters.", r"^retin(ol|al)$|retinyl|retinoate"),
 ("exfoliating_acids", "Exfoliating acids (AHA / BHA)", "sens", "Glycolic, lactic, mandelic and salicylic acid.", r"^(glycolic|mandelic|lactic|salicylic) acid$|betaine salicylate"),
]

names = sorted({ING[g] for p in P for g in json.loads(p["mf"].get("ingredient_list") or "[]") if g in ING})
nidx = {n: i for i, n in enumerate(names)}
groups = []
for k, label, kind, note, rx in GROUPS:
    r = re.compile(rx, re.I)
    ids = [i for i, n in enumerate(names) if r.search(n)]
    if ids: groups.append({"k": k, "label": label, "kind": kind, "note": note, "ids": ids})
    print(f"{k:24} {len(ids):4}", [names[i] for i in ids[:6]])

brands = sorted({p["mf"]["brand"] for p in P if p["mf"].get("brand")}, key=str.lower)
types = sorted({p["mf"]["product_type"] for p in P if p["mf"].get("product_type")})
steps = sorted({p["mf"]["routine_step"] for p in P if p["mf"].get("routine_step")})
keys = sorted({k for p in P for k in json.loads(p["mf"].get("key_ingredients") or "[]")})
cid = {c["id"]: i for i, c in enumerate(CON)}; sid = {s["id"]: i for i, s in enumerate(SKT)}
bi = {b: i for i, b in enumerate(brands)}; ti = {t: i for i, t in enumerate(types)}; si = {s: i for i, s in enumerate(steps)}; ki = {k: i for i, k in enumerate(keys)}
ST = {"complete": 0, "partial": 1, "missing": 2}
SKIN_TYPES = {"Sheet mask", "Wash-off mask", "Sleeping mask", "Patches", "Exfoliator & peel", "Lip care"} | {t for t in types if any(p["mf"].get("product_type") == t and p["mf"].get("routine_step") for p in P)}
NON_COSMETIC = {"K-pop album", "Beauty tools", "Colour lenses"}

# ---- makeup / hair / body preference attributes (profile sections beyond skin) ----
# Options live in the profile's "types" list next to favourite categories (value "attr:<group>:<key>").
# base_shade / makeup_finish / care_focus come from the beauty.* metafields (filters/build_filters.py, also storefront
# filters); undertone, formats and SPF are read from the product name / tags here.
PREFS = [
 {"k": "makeup", "title": "Makeup", "hint": "Used for cushions, foundations, tints and more. We only match what a product name states, so products without a stated shade or finish are never ruled out.", "groups": [
   {"k": "shade", "label": "Base shade range", "strict": True, "mf": "base_shade", "options": ["Fair (13–17)", "Light (19–21)", "Medium (22–23)", "Tan (25–27)", "Deep (29+)"]},
   {"k": "tone", "label": "Undertone", "strict": True, "options": ["Cool", "Neutral", "Warm"]},
   {"k": "finish", "label": "Finish you like", "mf": "makeup_finish", "options": ["Matte & velvet", "Glow & dewy"]},
   {"k": "base", "label": "Base format", "options": ["Cushion", "Foundation", "BB & CC cream", "Powder & pact"]},
   {"k": "lip", "label": "Lip format", "options": ["Tint", "Gloss", "Lipstick & stick"]},
   {"k": "spf", "label": "Sun protection", "options": ["Base makeup with SPF"]}]},
 {"k": "hair", "title": "Hair", "hint": "What you look for in hair care.", "groups": [
   {"k": "hair", "label": "Hair goals", "mf": "care_focus", "options": ["Scalp care", "Hair loss & thinning", "Damage repair", "Volume & curl"]}]},
 {"k": "body", "title": "Body", "hint": "What you look for in body care.", "groups": [
   {"k": "body", "label": "Body care", "mf": "care_focus", "options": ["Hand care", "Body moisturisers", "Body wash & scrub"]}]},
]
CHOICE = choices.load(gql)   # fixed IDs of the values that are storefront filters
ATTR = []
for sec in PREFS:
    for g in sec["groups"]:
        g["options"] = [{"v": "attr:%s:%s" % (g["k"], o), "label": o, "i": (ATTR.append((g, o)) or len(ATTR) - 1),
                         **({"id": CHOICE[g["mf"]][o], "h": choices.VALUES[g["mf"]][o], "f": "filter.p.m.beauty." + choices.FIELDS[g["mf"]]} if g.get("mf") else {})} for o in g["options"]]
AIDX = {(g["k"], o): i for i, (g, o) in enumerate(ATTR)}
def attrs(p, title, tags):
    m, typ, out = p["mf"], p["mf"].get("product_type", ""), []
    for g, o in ATTR:
        if g.get("mf") and o in json.loads(m.get(g["mf"]) or "[]"): out.append(AIDX[(g["k"], o)])
    def add(k, o): out.append(AIDX[(k, o)])
    if typ in ("Base makeup", "Concealer & setting"):
        for n, c in re.findall(r"(?<![\d.])(\d{2})(?:\.5)?\s?([NCWP])\d?\b", title):
            add("tone", {"C": "Cool", "P": "Cool", "N": "Neutral", "W": "Warm"}[c])
        if re.search(r"cushion", title, re.I): add("base", "Cushion")
        elif re.search(r"foundation", title, re.I): add("base", "Foundation")
        elif re.search(r"\b(bb|cc)\b|blemish balm", title, re.I): add("base", "BB & CC cream")
        elif re.search(r"powder|pact", title, re.I): add("base", "Powder & pact")
        if "bp-type-spf-makeup" in tags: add("spf", "Base makeup with SPF")
    if typ == "Lip makeup":
        if re.search(r"tint", title, re.I): add("lip", "Tint")
        elif re.search(r"gloss", title, re.I): add("lip", "Gloss")
        elif re.search(r"lipstick|rouge|stick|bar\b", title, re.I): add("lip", "Lipstick & stick")
    return sorted(set(out))

prods = {}
for p in P:
    m = p["mf"]
    prods[p["handle"]] = [bi.get(m.get("brand"), -1), ti.get(m.get("product_type"), -1), si.get(m.get("routine_step"), -1),
                          round(float(p["priceRangeV2"]["minVariantPrice"]["amount"]), 2), ST.get(m.get("ingredient_status"), 2),
                          sorted(cid[g] for g in json.loads(m.get("concerns") or "[]") if g in cid),
                          sorted(sid[g] for g in json.loads(m.get("skin_types") or "[]") if g in sid),
                          sorted(ki[k] for k in json.loads(m.get("key_ingredients") or "[]")),
                          [nidx[ING[g]] for g in json.loads(m.get("ingredient_list") or "[]") if g in ING],
                          attrs(p, p["title"], p["tags"])]
NEED = {"dry": "dryness", "sens": "redness-and-sensitivity", "dull": "dullness-and-uneven-tone", "lines": "fine-lines-and-loss-of-firmness",
        "oily": "excess-oil-and-visible-pores", "blem": "blemish-prone-skin"}
GOAL = {"dryness": "Hydration", "dullness-and-uneven-tone": "Brightening & glow", "dark-spots": "Fade dark spots", "fine-lines-and-loss-of-firmness": "Firming & anti-ageing care",
        "blemish-prone-skin": "Blemish care", "excess-oil-and-visible-pores": "Oil & pore control", "redness-and-sensitivity": "Soothing sensitive skin",
        "rough-texture": "Smoother texture", "weakened-skin-barrier": "Barrier support"}
tax = {"concerns": [{"id": c["id"], "h": c["handle"], "label": c["displayName"], "goal": GOAL.get(c["handle"], c["displayName"])} for c in CON],
       "skin_types": [{"id": s["id"], "h": s["handle"], "label": s["displayName"]} for s in SKT],
       "groups": groups, "brands": brands, "types": types, "steps": steps, "keys": keys, "ing": names,
       "skincare_types": sorted(ti[t] for t in SKIN_TYPES if t in ti), "non_cosmetic": sorted(ti[t] for t in NON_COSMETIC if t in ti),
       "prefs": [{"k": x["k"], "title": x["title"], "hint": x["hint"], "groups": [{"k": g["k"], "label": g["label"], "strict": bool(g.get("strict")), "options": g["options"]} for g in x["groups"]]} for x in PREFS], "need": NEED, "filters": {"concerns": "filter.p.m.beauty.concerns", "skin_types": "filter.p.m.beauty.skin_types", "brand": "filter.p.m.beauty.brand",
                                  "type": "filter.p.m.beauty.product_type", "price_max": "filter.v.price.lte"}}
hs = sorted(prods); N = 4; parts = [dict((h, prods[h]) for h in hs[i::N]) for i in range(N)]
blob = [json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in [tax] + parts]
ver = hashlib.sha1("".join(blob).encode()).hexdigest()[:10]
print("products", len(prods), "ingredients", len(names), "sizes", [len(b) for b in blob], "version", ver)
open(os.path.join(H, "data_full.json"), "w").write('{"v":"%s","tax":%s,"p":[%s]}' % (ver, blob[0], ",".join(blob[1:])))
json.dump({"tax": tax, "sample": dict(list(prods.items())[:3])}, open(os.path.join(H, "index_preview.json"), "w"), ensure_ascii=False, indent=0)
if WRITE:
    shop = gql("{shop{id}}")["data"]["shop"]["id"]
    mfs = [{"ownerId": shop, "namespace": "bp_profile", "key": k, "type": "json", "value": v} for k, v in zip(["tax"] + [f"p{i+1}" for i in range(N)], blob)]
    mfs.append({"ownerId": shop, "namespace": "bp_profile", "key": "version", "type": "single_line_text_field", "value": ver})
    for m in mfs:
        r = gql("mutation($m:[MetafieldsSetInput!]!){metafieldsSet(metafields:$m){metafields{key} userErrors{field message}}}", {"m": [m]})
        print(m["key"], json.dumps(r.get("data") or r)[:200]); time.sleep(.5)
