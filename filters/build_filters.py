"""Storefront filter data for Search & Discovery.

Writes four product metafields (namespace beauty), all storefront-readable so they can be used as filters:
  beauty.brand            single_line_text_field   real brand, from the "[Brand]" title prefix
  beauty.product_type     single_line_text_field   from the bp-type / bp-sub / bp-makeup / bp-hb tags
  beauty.routine_step     single_line_text_field   "Step 1 · Cleanse" ... "Weekly care", from bp-step-* / bp-weekly
  beauty.key_ingredients  list.single_line_text_field  curated hero ingredients (see KEY below)
  beauty.shade_choice / finish_choice / focus_choice  list.metaobject_reference  the same values as base_shade,
                          makeup_finish and care_focus, as shared entries with fixed IDs (see choices.json)
and makes the existing beauty.concerns / beauty.skin_types definitions storefront-readable.

The product vendor and product type fields are NOT touched (Hypercape owns them).
Only changed values are written, so it is safe to run nightly.

Run: python3 filters/build_filters.py            (dry run, writes filters/preview.json)
     python3 filters/build_filters.py --write    (fetches fresh data, then writes to Shopify)
"""
import json, os, re, sys, time, collections, subprocess
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "about"))
from brands_list import gql
import choices

WRITE = "--write" in sys.argv
if WRITE or not os.path.exists(os.path.join(H, "products.json")):
    subprocess.run([sys.executable, os.path.join(H, "fetch.py")], check=True)
    subprocess.run([sys.executable, os.path.join(H, "fetch_ingredients.py")], check=True)
P = json.load(open(os.path.join(H, "products.json")))
ING = json.load(open(os.path.join(H, "ingredients.json")))

# ---------- brand ----------
BRAND = {}
for b in json.load(open(os.path.join(H, "..", "about", "brands.json"))):
    for x in b["prefixes"]:
        BRAND[x.lower()] = b["brand"]
BRAND.update({"[haruharuwonder]": "Haruharu Wonder", "[haruharu wonder]": "Haruharu Wonder", "[abib]": "Abib",
              "[mamonde]": "Mamonde", "[mamond]": "Mamonde", "[momonde]": "Mamonde"})
NO_BRAND = {"[bundle]"}

def brand(p):
    m = re.match(r"\s*(\[[^\]]+\])", p["title"])
    if not m or m.group(1).lower() in NO_BRAND:
        return ""
    return BRAND.get(m.group(1).lower()) or m.group(1)[1:-1].strip()

# ---------- product type (first match wins) ----------
TYPE = [
    ("bp-sub-first-cleanse", "Cleansing oil & balm"), ("bp-sub-second-cleanse", "Cleanser"),
    ("bp-type-toner-pad", "Toner pad"), ("bp-type-toner", "Toner"), ("bp-type-essence", "Essence"),
    ("bp-type-serum", "Serum & ampoule"), ("bp-type-eye", "Eye care"), ("bp-type-spot", "Spot care"),
    ("bp-type-patch", "Patches"), ("bp-type-face-oil", "Face oil"), ("bp-type-mist", "Mist"),
    ("bp-type-lotion", "Lotion & emulsion"), ("bp-type-sleeping-mask", "Sleeping mask"), ("bp-type-cream", "Cream"),
    ("bp-type-sun-stick", "Sun stick"), ("bp-type-sun-cushion", "Sun cushion"), ("bp-type-sun-cream", "Sunscreen"),
    ("bp-type-sheet-mask", "Sheet mask"), ("bp-type-wash-off-mask", "Wash-off mask"), ("bp-type-peel", "Exfoliator & peel"),
    ("bp-type-lip-care", "Lip care"),
    ("bp-makeup-prep", "Primer"), ("bp-makeup-base", "Base makeup"), ("bp-type-spf-makeup", "Base makeup"),
    ("bp-makeup-conceal-set", "Concealer & setting"), ("bp-makeup-lips", "Lip makeup"), ("bp-makeup-cheeks", "Blush & cheek"),
    ("bp-makeup-eyes-brows", "Eye & brow makeup"),
    ("bp-hb-hair", "Hair care"), ("bp-hb-body", "Body care"), ("bp-hb-nails", "Nails"), ("bp-hb-fragrance", "Fragrance"),
    ("bp-also-colour-lenses", "Colour lenses"), ("bp-also-tools", "Beauty tools"),
    ("kpopgoods", "K-pop album"), ("bp-starter-set", "Set & kit"), ("skincareset", "Set & kit"), ("set", "Set & kit"),
    ("bundle", "Set & kit"),
]

def ptype(p):
    tags = set(p["tags"])
    if re.search(r"\b(set|kit|duo|trio)\b", p["title"], re.I) and not tags & {"kpopgoods"}:
        # gift sets and travel kits read better as sets than as their first item's type
        if tags & {"skincareset", "set", "bundle", "bp-starter-set"} or re.search(r"gift set|travel kit|\bkit\b", p["title"], re.I):
            return "Set & kit"
    if tags & {"bp-makeup-cheeks", "bp-makeup-lips"} and re.search(r"eye ?(shadow|palette|liner)|mascara|\bbrows?\b|eyebrow", p["title"], re.I):
        return "Eye & brow makeup"
    for tag, label in TYPE:
        if tag in tags:
            return label
    return ""

# ---------- routine step ----------
STEP = {"bp-step-1": "Step 1 · Cleanse", "bp-step-2": "Step 2 · Tone", "bp-step-3": "Step 3 · Treat",
        "bp-step-4": "Step 4 · Moisturise", "bp-step-5": "Step 5 · Protect", "bp-weekly": "Weekly care"}

def step(p):
    for t, l in STEP.items():
        if t in p["tags"]:
            return l
    return ""

# ---------- key ingredients ----------
# (label, INCI regex, title regex, anywhere?) - "anywhere" = counts at any position in the INCI list (actives that matter
# even at low %). Otherwise it must be in the first TOP ingredients (INCI lists run from highest to lowest concentration)
# or named in the product title.
TOP = 15
KEY = [
    ("Niacinamide", r"^niacinamide$", r"niacinamide", False),
    ("Hyaluronic acid", r"hyaluron", r"hyaluron", False),
    ("Centella (cica)", r"centella|madecass|asiatic", r"centella|\bcica\b|madeca", False),
    ("Ceramides", r"^ceramide", r"ceramide", False),
    ("Snail mucin", r"snail", r"snail|mucin", True),
    ("Retinol & retinoids", r"^retin(ol|al)$|retinyl|retinoate", r"retin", True),
    ("Vitamin C", r"ascorb", r"vitamin c\b|\bvita c\b|\bvit c\b", False),
    ("Propolis", r"propolis", r"propolis", True),
    ("Mugwort", r"artemisia", r"mugwort|artemisia", False),
    ("Rice", r"oryza sativa|rice ferment", r"\brice\b", False),
    ("Heartleaf", r"houttuynia", r"heartleaf|houttuynia", False),
    ("Ginseng", r"panax ginseng", r"ginseng", False),
    ("Tea tree", r"melaleuca", r"tea tree", False),
    ("Green tea", r"camellia sinensis", r"green tea|matcha", False),
    ("BHA (salicylic acid)", r"salicylic|betaine salicylate", r"\bbha\b|salicylic", True),
    ("AHA", r"^(glycolic|mandelic) acid$|^lactic acid$", r"\baha\b|glycolic|mandelic", False),
    ("PHA", r"gluconolactone|lactobionic", r"\bpha\b", False),
    ("Peptides", r"peptide", r"peptide", False),
    ("Collagen", r"collagen", r"collagen", False),
    ("Panthenol", r"^panthenol$", r"panthenol|\bb5\b", False),
    ("Squalane", r"^squalane$", r"squalane", False),
    ("Tranexamic acid", r"tranexamic", r"tranexamic|\btxa\b", True),
    ("Arbutin", r"arbutin", r"arbutin", True),
    ("Bakuchiol", r"bakuchiol", r"bakuchiol", True),
    ("Azelaic acid", r"azelaic|azelamide", r"azelaic|azelamide", True),
    ("PDRN", r"^sodium dna$|polydeoxyribonucleotide", r"pdrn|salmon dna", True),
    ("Probiotics & ferments", r"galactomyces|bifida|lactobacillus|ferment", r"ferment|galactomyces|probiotic", False),
    ("Glutathione", r"glutathione", r"glutathione", False),
]
KEYC = [(l, re.compile(a, re.I), re.compile(b, re.I), any_) for l, a, b, any_ in KEY]

def key_ings(p):
    names = [ING.get(g, "") for g in json.loads(p["mf"].get("ingredient_list") or "[]")]
    out = []
    for label, inci, title, any_ in KEYC:
        pool = names if any_ else names[:TOP]
        if title.search(p["title"]) or any(inci.search(n) for n in pool):
            out.append(label)
    return out

# ---------- makeup / hair / body attributes (title-derived; only what the product name states) ----------
BASE_TYPES = {"Base makeup", "Concealer & setting", "Primer"}
MAKEUP_TYPES = BASE_TYPES | {"Lip makeup", "Blush & cheek", "Eye & brow makeup"}
SHADE_RANGES = [(10, 17, "Fair (13–17)"), (18, 21, "Light (19–21)"), (22, 24, "Medium (22–23)"), (25, 28, "Tan (25–27)"), (29, 40, "Deep (29+)")]
SHADE_RX = re.compile(r"(?<![\d.])(\d{2})(?:\.5)?\s?[NCWP]\d?\b|#\s?(\d{2})\b|\bNo\.?\s?(\d{2})\b|\b(\d{2})[ -]+(?:ivory|linen|ginger|sand|beige|vanilla|porcelain|lingerie|honey|natural|pink|peach|rosy)", re.I)

def base_shades(p, typ):
    if typ not in BASE_TYPES or typ == "Primer" or re.search(r"violet|purple|green|mint|veil base|make ?up base", p["title"], re.I): return []
    out = []
    for m in SHADE_RX.finditer(p["title"]):
        n = int(next(g for g in m.groups() if g))
        for lo, hi, label in SHADE_RANGES:
            if lo <= n <= hi and label not in out: out.append(label)
    return out

def makeup_finish(p, typ):
    if typ not in MAKEUP_TYPES: return []
    t, out = p["title"], []
    if re.search(r"matte|velvet|blur|powder|fixing|no[- ]sebum", t, re.I): out.append("Matte & velvet")
    if re.search(r"glow|dewy|glass|radian|shine|gloss|water|juicy|glasting", t, re.I): out.append("Glow & dewy")
    return out

def care_focus(p, typ):
    t, out = p["title"], []
    if typ == "Hair care":
        if re.search(r"scalp|scaler|tonic|root", t, re.I): out.append("Scalp care")
        if re.search(r"hair loss|anti[- ]hair|thinning|root enhancer|peptide|pdrn|biotin", t, re.I): out.append("Hair loss & thinning")
        if re.search(r"damage|repair|protein|bond|keratin|treatment", t, re.I): out.append("Damage repair")
        if re.search(r"volume|curl|wave", t, re.I): out.append("Volume & curl")
    elif typ == "Body care":
        if re.search(r"hand", t, re.I): out.append("Hand care")
        elif re.search(r"wash|cleanser|shower|scrub|soap", t, re.I): out.append("Body wash & scrub")
        elif re.search(r"lotion|cream|butter|balm|oil|milk", t, re.I): out.append("Body moisturisers")
    return out

# ---------- definitions ----------
DEFS = [("brand", "Brand", "single_line_text_field", "Real brand, from the [Brand] title prefix. Used as a storefront filter."),
        ("product_type", "Product type", "single_line_text_field", "Korean Care product type. Used as a storefront filter."),
        ("routine_step", "Routine step", "single_line_text_field", "Routine step. Used as a storefront filter."),
        ("key_ingredients", "Key ingredients", "list.single_line_text_field",
         "Curated hero ingredients (title or first 15 INCI). Used as a storefront filter."),
        ("base_shade", "Base shade", "list.single_line_text_field", "Shade range of base makeup, from the Korean shade number in the product name. Used as a storefront filter."),
        ("makeup_finish", "Makeup finish", "list.single_line_text_field", "Matte or glow finish, from the product name. Used as a storefront filter."),
        ("care_focus", "Hair & body focus", "list.single_line_text_field", "Hair and body care focus, from the product name. Used as a storefront filter.")]

def ensure_definitions():
    have = {n["key"]: n for n in gql('{metafieldDefinitions(first:50,ownerType:PRODUCT,namespace:"beauty"){nodes{id key access{storefront}}}}')
            ["data"]["metafieldDefinitions"]["nodes"]}
    for key, name, typ, desc in DEFS:
        if key in have:
            continue
        r = gql('mutation($d:MetafieldDefinitionInput!){metafieldDefinitionCreate(definition:$d){createdDefinition{id} userErrors{field message}}}',
                {"d": {"namespace": "beauty", "key": key, "name": name, "type": typ, "ownerType": "PRODUCT", "description": desc,
                       "access": {"storefront": "PUBLIC_READ"}, "capabilities": {"adminFilterable": {"enabled": True}}}})
        print("create", key, json.dumps(r.get("data") or r))
    for key in ["concerns", "skin_types"] + [d[0] for d in DEFS]:
        if key in have and have[key]["access"]["storefront"] != "PUBLIC_READ":
            r = gql('mutation($d:MetafieldDefinitionUpdateInput!){metafieldDefinitionUpdate(definition:$d){updatedDefinition{id} userErrors{field message}}}',
                    {"d": {"namespace": "beauty", "key": key, "ownerType": "PRODUCT", "access": {"storefront": "PUBLIC_READ"}}})
            print("storefront access", key, json.dumps(r.get("data") or r))

# ---------- build ----------
CHOICE = choices.load(gql)
sets, deletes, preview = [], [], []
stats = {k: collections.Counter() for k in ["brand", "product_type", "routine_step", "key_ingredients", "base_shade", "makeup_finish", "care_focus", *choices.FIELDS.values()]}
for p in P:
    _t = ptype(p)
    want = {"brand": brand(p), "product_type": _t, "routine_step": step(p), "key_ingredients": key_ings(p),
            "base_shade": base_shades(p, _t), "makeup_finish": makeup_finish(p, _t), "care_focus": care_focus(p, _t)}
    preview.append({"title": p["title"], **want})
    for k, f in choices.FIELDS.items():
        want[f] = [CHOICE[k][x] for x in want[k]]
    for k, v in want.items():
        for x in (v if isinstance(v, list) else [v]):
            stats[k][x or "(none)"] += 1
        typ = "list.metaobject_reference" if k in choices.FIELDS.values() else "list.single_line_text_field" if isinstance(v, list) else "single_line_text_field"
        val = json.dumps(v, ensure_ascii=False, separators=(",", ":")) if isinstance(v, list) else v
        cur = p["mf"].get(k)
        same = cur is not None and (json.loads(cur) == v if isinstance(v, list) else cur == v)
        if v:
            if not same:
                sets.append({"ownerId": p["id"], "namespace": "beauty", "key": k, "type": typ, "value": val})
        elif cur is not None:
            deletes.append({"ownerId": p["id"], "namespace": "beauty", "key": k})

json.dump(preview, open(os.path.join(H, "preview.json"), "w"), ensure_ascii=False, indent=0)
for k, c in stats.items():
    print(f"\n{k}: {len(c)} values;", ", ".join(f"{a} {b}" for a, b in c.most_common(40)))
print(f"\nto set {len(sets)}, to delete {len(deletes)}")

if WRITE:
    ensure_definitions()
    errs = 0
    for i in range(0, len(sets), 25):
        for attempt in range(5):
            r = gql('mutation($m:[MetafieldsSetInput!]!){metafieldsSet(metafields:$m){userErrors{field message}}}', {"m": sets[i:i + 25]})
            if "errors" in r and "THROTTLED" in json.dumps(r["errors"]):
                time.sleep(2 * (attempt + 1)); continue
            break
        ue = (r.get("data") or {}).get("metafieldsSet", {}).get("userErrors") or r.get("errors")
        if ue:
            errs += 1; print("ERR", i, json.dumps(ue)[:300])
        if r.get("extensions", {}).get("cost", {}).get("throttleStatus", {}).get("currentlyAvailable", 2000) < 300:
            time.sleep(3)
    for i in range(0, len(deletes), 25):
        r = gql('mutation($m:[MetafieldIdentifierInput!]!){metafieldsDelete(metafields:$m){userErrors{field message}}}', {"m": deletes[i:i + 25]})
        ue = (r.get("data") or {}).get("metafieldsDelete", {}).get("userErrors") or r.get("errors")
        if ue:
            errs += 1; print("ERR delete", json.dumps(ue)[:300])
    print("done; batches with errors:", errs)
