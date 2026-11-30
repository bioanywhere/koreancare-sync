#!/usr/bin/env python3
"""Routine tags: turn the routine classifier into our own `bp-` product tags, and keep them up to date.

The classifier is `build_routine_review.py` (detect_type). This script adds the rest of the approved routine
scheme on top of it (sub-steps, product kinds, makeup groups, hair & body, "also", starter sets) and writes
ONLY tags that start with `bp-`. Supplier (Hypercape) tags are never added, removed or renamed.

    # dry run from the classifier output (no network): plan, counts, connector batches
    python3 apply_routine_tags.py plan [--csv routine_products.csv] [--batches DIR]

    # live: read every product through the Admin API, classify, and apply the bp- tag changes
    python3 apply_routine_tags.py apply            # dry run: prints what would change
    python3 apply_routine_tags.py apply --write    # really writes tagsAdd / tagsRemove (bp- tags only)
    python3 apply_routine_tags.py counts --write   # refresh the shop metafields bp_routine.counts (chip counts) and
                                                   # bp_routine.kind_counts (Makeup / Hair & body pill counts)

`apply` and `counts` use ../normalized/load/shopify_api.py (the direct Admin API token). While that token is
broken (401), run `plan --batches DIR` and send the generated mutation files through the Shopify connector.

Re-runnable: a product that already has the right bp- tags gets no change. A bp- tag that is no longer right
for a product (for example after a supplier title change) is removed. Only ACTIVE products are tagged;
drafts are left alone until they are activated (the next run picks them up).
"""
import argparse, collections, csv, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_routine_review import detect_type  # noqa: E402  (the classifier; read-only)

PREFIX = "bp-"
# bp- tags that other nightly jobs own and this script must never add or remove:
# bp-refill (refill/tag_eligible.py) and bp-subscribe (subscriptions/tag_subscribable.py).
OTHER_OWNERS = {"bp-refill", "bp-subscribe"}

# ------------------------------------------------------------------ skin care: kind -> tags
SKIN = {
    "oil/balm/water cleanser": ["bp-step-1", "bp-sub-first-cleanse"],
    "foam/gel cleanser": ["bp-step-1", "bp-sub-second-cleanse"],
    "toner": ["bp-step-2", "bp-type-toner"],
    "toner pad": ["bp-step-2", "bp-type-toner-pad"],
    "mist": ["bp-step-2", "bp-type-mist"],
    "essence": ["bp-step-2", "bp-sub-essence", "bp-type-essence"],
    "serum/ampoule": ["bp-step-3", "bp-type-serum"],
    "exfoliating serum": ["bp-step-3", "bp-type-serum"],
    "eye care": ["bp-step-3", "bp-type-eye"],
    "spot care": ["bp-step-3", "bp-type-spot"],
    "spot patch": ["bp-step-3", "bp-type-spot"],
    "cream/gel/balm": ["bp-step-4", "bp-type-cream"],
    "lotion/emulsion": ["bp-step-4", "bp-type-lotion"],
    "face oil": ["bp-step-4", "bp-type-face-oil"],
    "lip care": ["bp-step-4", "bp-type-lip-care"],
    "sleeping/overnight mask": ["bp-step-4", "bp-sub-sleeping-mask", "bp-type-sleeping-mask"],
    "sun cream": ["bp-step-5", "bp-type-sun-cream"],
    "sun serum/fluid": ["bp-step-5", "bp-type-sun-cream"],
    "sun stick": ["bp-step-5", "bp-type-sun-stick"],
    "sun cushion": ["bp-step-5", "bp-type-sun-cushion"],
    "sheet mask": ["bp-weekly", "bp-type-sheet-mask"],
    "wash-off mask": ["bp-weekly", "bp-type-wash-off-mask"],
    "exfoliator/peel": ["bp-weekly", "bp-type-peel"],
    "patch": ["bp-weekly", "bp-type-patch"],
    "eye patch": ["bp-weekly", "bp-type-patch"],
}
OTHER = {
    "hair": ["bp-hb-hair"], "body/hand": ["bp-hb-body"], "fragrance": ["bp-hb-fragrance"], "nail": ["bp-hb-nails"],
    "oral care": ["bp-also-oral-care"], "tool/accessory": ["bp-also-tools"], "supplement": ["bp-also-inner-beauty"],
    "contact lens": ["bp-also-colour-lenses"],
}

def _rx(p):
    return re.compile(p, re.I)

# ------------------------------------------------------------------ makeup groups (application order)
MK_CHEEK = _rx(r"blush|cheek|highlight|heartlighter|contour|shading|bronz|aegyo|glow gel")
MK_LIP = _rx(r"\blips?\b|tint\b|rouge|gloss|lipstick|lip ?stain|glow stick|lacquer|melting balm")
MK_EYE = _rx(r"\beyes?\b|shadow|palette|liner|mascara|\bbrows?\b|eyebrow|lash|glitter")
MK_PREP = _rx(r"primer|tone[- ]?up|make ?up base|makeup base|layering fit base|color correct|\bbase(\b|_)|face blur")
MK_SET = _rx(r"concealer|powder|\bpact\b|setting|fixer|fixing|finish|sealer")
MK_BASE = _rx(r"cushion|foundation|skin tint|\bbb\b|\bcc\b")

def makeup_group(title, tags):
    t = re.sub(r"^\s*\[[^\]]*\]\s*", "", title)
    tg = set(tags)
    if re.search(r"\beye ?(palette|shadow)|aegyo", t, re.I): return "eyes-brows"  # "Eye Palette - Nude Blush", under-eye makers
    if "lip" in tg and not MK_BASE.search(t): return "lips"
    if "cheek" in tg: return "cheeks"
    if ("eye" in tg or "brow" in tg) and not MK_CHEEK.search(t): return "eyes-brows"
    if "eye" in tg: return "cheeks"
    # base-tagged or untagged makeup: decide by the title
    if re.search(r"lip ?& ?cheek|blush|cheek|highlight|heartlighter|glow gel|shading|contour", t, re.I): return "cheeks"
    if MK_LIP.search(t) and not MK_BASE.search(t): return "lips"
    if MK_EYE.search(t) and not MK_BASE.search(t): return "eyes-brows"
    if MK_BASE.search(t): return "base"
    if MK_SET.search(t) and not re.search(r"primer", t, re.I): return "conceal-set"
    if MK_PREP.search(t): return "prep"
    return "base"

# ------------------------------------------------------------------ makeup kinds (the routine planner's pills)
# Per makeup group, the first matching kind wins; a product that matches none gets no kind tag (it still shows
# under "Shop this step"). Tags: bp-kind-<kind>, used as tag paths: /collections/makeup-<group>/bp-kind-<kind>.
MK_KINDS = {
    "base": [("cushion", r"cushion"), ("foundation", r"foundation|skin tint|\bbb\b|\bcc\b|stick|fluid|balm|cover")],
    "conceal-set": [("concealer", r"concealer|corrector"), ("powder", r"powder|\bpact\b"),
                    ("setting-spray", r"fixer|fixing|setting (spray|mist)|\bmist\b")],
    "cheeks": [("highlighter", r"highlight|heartlighter|glow|shimmer"), ("contour", r"contour|shading|bronz"),
               ("blush", r"blush|cheek|blusher|multi stick|face palette")],
    "eyes-brows": [("mascara", r"mascara|microcara|maxicara|\blash"), ("brow", r"\bbrows?\b|eyebrow"), ("eyeliner", r"liner|\bline\b"),
                   ("eyeshadow", r"shadow|palette|glitter|pigment|eye")],
    "lips": [("lip-gloss", r"\bgloss\b|plump|glow lip"), ("lip-tint", r"tint|stain|lacquer|jelly(?! stick)|water"),
             ("lipstick", r"lipstick|rouge|\bstick\b|matte|velvet|balm|pencil|overlip|mood lip")],
}

# Body & hands pill "Body lotions & creams": the supplier tag bodylotion is not on every body cream, so also read
# the title (creams, butters, body oils and balms that are not hand / foot care or washes).
def body_moisturiser(title, sup):
    t = re.sub(r"^\s*\[[^\]]*\]\s*", "", title)
    if re.search(r"glove|clean|wash|scrub|soap", t, re.I): return False
    if "bodylotion" in sup: return True
    if "handfoot" in sup or "bodywash" in sup: return False
    return bool(re.search(r"lotion|cream|butter|body oil|balm|moistur", t, re.I)) and not re.search(r"hand|foot|wash|scrub|highlight", t, re.I)

def makeup_kind(group, title):
    t = re.sub(r"^\s*\[[^\]]*\]\s*", "", title)
    for k, rx in MK_KINDS.get(group, []):
        if re.search(rx, t, re.I):
            return k
    return None

# ------------------------------------------------------------------ starter sets (multi-step kits)
STARTER = _rx(r"line gift set|travel kit|trial kit|skincare set of|soothing set|k-pharmacy set|correcting clinic|"
              r"protect & reverse|sunscreen & ampoule|blemish duo")
NOT_STARTER = _rx(r"hair|body|kids|baby")

def bp_tags(title, tags):
    """The complete set of bp- tags a product should carry (may be empty). Supplier tags in, bp- tags out."""
    sup = [t for t in tags if not t.startswith(PREFIX)]
    ty, group, _ = detect_type(title, sup)
    out = []
    if ty == "exfoliating toner/pad":  # acid toners and pads stay in Tone, split by form
        out = ["bp-step-2", "bp-type-toner-pad" if re.search(r"\bpads?\b", title, re.I) else "bp-type-toner"]
    elif ty in SKIN:
        out = list(SKIN[ty])
    elif ty in OTHER:
        out = list(OTHER[ty])
        if "bp-hb-body" in out and body_moisturiser(title, sup):
            out.append("bp-kind-body-moisturiser")
    elif group == "makeup":
        g = makeup_group(title, sup)
        out = ["bp-makeup-" + g]
        k = makeup_kind(g, title)
        if k:
            out.append("bp-kind-" + k)
        if ty == "makeup with SPF":
            out.append("bp-type-spf-makeup")
    elif ty == "set/kit" and STARTER.search(title) and not NOT_STARTER.search(title):
        out = ["bp-starter-set"]
    return ty, group, sorted(set(out))

# ------------------------------------------------------------------ the collections built on these tags
# (handle, title, tags (ANY), description). Sorted best-selling, published to the Online Store.
COLLECTIONS = [
    ("routine-cleanse", "Cleanse", ["bp-step-1"], "Step 1 of your routine: cleansing oils, balms and waters for the first cleanse, then foams and gels for the second."),
    ("routine-first-cleanse", "First cleanse", ["bp-sub-first-cleanse"], "Step 1a, in the evening: cleansing oils, balms, waters and milks that lift sunscreen and makeup."),
    ("routine-second-cleanse", "Second cleanse", ["bp-sub-second-cleanse"], "Step 1b: foam and gel cleansers that wash away what is left. The only cleanse most people need in the morning."),
    ("routine-tone", "Tone", ["bp-step-2"], "Step 2 of your routine: toners, toner pads, mists and essences that prep and balance the skin."),
    ("routine-toners", "Toners", ["bp-type-toner"], "Liquid toners for step 2 of your routine."),
    ("routine-toner-pads", "Toner pads", ["bp-type-toner-pad"], "Pre-soaked toner pads for step 2 of your routine."),
    ("mists", "Mists", ["bp-type-mist"], "Face mists for step 2, and for a refresh during the day."),
    ("routine-essence", "Essences", ["bp-sub-essence"], "Step 2b, optional: light, watery essences that prep the skin for the next step."),
    ("routine-treat", "Treat", ["bp-step-3"], "Step 3 of your routine: serums and ampoules, eye care and spot care for what your skin needs most."),
    ("routine-serums", "Serums & ampoules", ["bp-type-serum"], "Serums and ampoules for step 3 of your routine."),
    ("routine-eye-care", "Eye care", ["bp-type-eye"], "Eye creams and eye serums for step 3 of your routine."),
    ("routine-spot-care", "Spot care", ["bp-type-spot"], "Spot creams, gels and spot patches for step 3 of your routine."),
    ("routine-moisturise", "Moisturise", ["bp-step-4"], "Step 4 of your routine: creams, lotions and emulsions, face oils and lip care, plus sleeping masks for the evening."),
    ("routine-creams", "Creams", ["bp-type-cream"], "Creams, gel creams and balms for step 4 of your routine."),
    ("routine-lotions", "Lotions & emulsions", ["bp-type-lotion"], "Lighter lotions and emulsions for step 4 of your routine."),
    ("routine-face-oils", "Face oils", ["bp-type-face-oil"], "Face oils for step 4 of your routine."),
    ("routine-lip-care", "Lip care", ["bp-type-lip-care"], "Lip balms, lip masks and lip oils for step 4 of your routine."),
    ("routine-sleeping-masks", "Sleeping masks", ["bp-sub-sleeping-mask"], "Step 4b, evening and optional: a final overnight layer, a few nights a week."),
    ("routine-protect", "Protect", ["bp-step-5"], "Step 5 of your routine, every morning: sun creams, sun sticks and sun cushions."),
    ("routine-sun-cream", "Sun cream", ["bp-type-sun-cream"], "Sun creams, sun serums and fluids for step 5 of your morning routine."),
    ("routine-sun-sticks", "Sun sticks", ["bp-type-sun-stick"], "Sun sticks for step 5 and for top-ups during the day."),
    ("sun-cushion", "Sun cushions", ["bp-type-sun-cushion"], "Sun cushions for step 5 and for top-ups during the day."),
    ("makeup-with-spf", "Makeup with SPF", ["bp-type-spf-makeup"], "Cushions, foundations and bases that also have SPF. Handy for touch-ups; keep your sunscreen as step 5."),
    ("weekly-care", "Weekly care", ["bp-weekly"], "Extra care one to three times a week: sheet masks, wash-off masks, peels and scrubs, and patches."),
    ("weekly-sheet-masks", "Sheet masks", ["bp-type-sheet-mask"], "Sheet and gel masks for your weekly care."),
    ("weekly-wash-off-masks", "Wash-off masks", ["bp-type-wash-off-mask"], "Clay, mud and wash-off masks for your weekly care."),
    ("weekly-peels-scrubs", "Peels & scrubs", ["bp-type-peel"], "Peeling gels, scrubs and exfoliating pads for your weekly care."),
    ("weekly-patches", "Patches", ["bp-type-patch"], "Eye patches and other patches for your weekly care."),
    ("routine-starter-sets", "Starter sets", ["bp-starter-set"], "Kits with several steps of a routine in one box: an easy way to start."),
    ("makeup-all", "All makeup", ["bp-makeup-prep", "bp-makeup-base", "bp-makeup-conceal-set", "bp-makeup-cheeks", "bp-makeup-eyes-brows", "bp-makeup-lips"], "All makeup, after your skincare: prep, base, conceal and set, cheeks, eyes and brows, lips."),
    ("makeup-prep", "Makeup prep", ["bp-makeup-prep"], "Primers and tone-up bases that smooth the skin and help makeup last."),
    ("makeup-base", "Cushions & foundations", ["bp-makeup-base"], "Cushions, foundations and skin tints."),
    ("makeup-conceal-set", "Conceal & set", ["bp-makeup-conceal-set"], "Concealers, powders and setting sprays."),
    ("makeup-cheeks", "Cheeks", ["bp-makeup-cheeks"], "Blush, highlighter and contour."),
    ("makeup-eyes-brows", "Eyes & brows", ["bp-makeup-eyes-brows"], "Eyeshadows, liners, mascaras and brow products."),
    ("makeup-lips", "Lips", ["bp-makeup-lips"], "Lip tints, lipsticks and glosses."),
    ("hair-body", "Hair & body", ["bp-hb-hair", "bp-hb-body", "bp-hb-fragrance", "bp-hb-nails"], "Hair care, body and hand care, fragrance and nails."),
    ("hair-body-hair", "Hair care & styling", ["bp-hb-hair"], "Shampoos, scalp care, hair treatments and styling."),
    ("hair-body-body-hands", "Body & hands", ["bp-hb-body"], "Body washes, body lotions and hand creams."),
    ("fragrance", "Fragrance", ["bp-hb-fragrance"], "Perfumes and fragrance."),
    ("nails", "Nails", ["bp-hb-nails"], "Nail colour and nail care."),
    ("oral-care", "Oral care", ["bp-also-oral-care"], "Toothpastes and oral care."),
    ("also-tools", "Tools & accessories", ["bp-also-tools"], "Beauty tools, devices and accessories."),
    ("inner-beauty", "Inner beauty", ["bp-also-inner-beauty"], "Beauty supplements."),
    ("color-lenses", "Colour lenses", ["bp-also-colour-lenses"], "Coloured contact lenses."),
]
# Existing collections reused because their supplier-tag rule gives exactly the same products today
# (checked 2026-11-20). They are not edited; if a new import ever makes them differ, create the bp- version.
REUSED = {"mists": "mist", "sun-cushion": "suncushion", "fragrance": "fragrance", "nails": "nail",
          "oral-care": "oralcare", "inner-beauty": "innerbeauty", "color-lenses": "colorlens"}

# "For my skin" chips -> existing concern tags (the counts below power the "few options yet" / "none yet" notes)
CHIPS = {"dry": "concern-dryness", "sens": "concern-redness-and-sensitivity", "dull": "concern-dullness-and-uneven-tone",
         "lines": "concern-fine-lines-and-loss-of-firmness", "oily": "concern-excess-oil-and-visible-pores",
         "blem": "concern-blemish-prone-skin"}
CHIP_COLLECTIONS = [h for h, *_ in COLLECTIONS if (h.startswith(("routine-", "weekly-")) and h != "routine-starter-sets")
                    or h in ("mists", "sun-cushion", "makeup-with-spf")]

# ------------------------------------------------------------------ plan
def plan(products):
    """products: dicts with id, handle, title, tags (list), status. Returns rows with the bp- diff."""
    rows = []
    for p in products:
        tags = list(p["tags"])
        have = sorted(t for t in tags if t.startswith(PREFIX) and t not in OTHER_OWNERS)
        ty, group, want = bp_tags(p["title"], tags)
        if p["status"] != "ACTIVE":
            want = have  # leave drafts / archived products exactly as they are
        add = sorted(set(want) - set(have))
        remove = sorted(set(have) - set(want))
        rows.append(dict(product_id=p["id"], handle=p["handle"], title=p["title"], status=p["status"],
                         detected_type=ty, group=group, bp_tags=" ".join(want), add=" ".join(add), remove=" ".join(remove),
                         supplier_tags=" ".join(t for t in tags if not t.startswith(PREFIX))))
    return rows

def counts(rows):
    """Per collection: products, and products per chip concern (ACTIVE only, as the storefront shows them)."""
    out = {}
    for h, _, ctags, _ in COLLECTIONS:
        xs = [r for r in rows if r["status"] == "ACTIVE" and set(r["bp_tags"].split()) & set(ctags)]
        d = {"all": len(xs)}
        if h in CHIP_COLLECTIONS:
            for k, tag in CHIPS.items():
                d[k] = sum(1 for r in xs if tag in r["supplier_tags"].split())
        out[h] = d
    return out

# Routine planner pills that are tag views of a step collection: (collection handle, tag). Their counts go to the
# shop metafield bp_routine.kind_counts as {"<handle>/<tag>": n} (first paint; the planner re-counts live).
KIND_PILLS = [(h, t) for h, ts in [
    ("makeup-base", ["bp-kind-cushion", "bp-kind-foundation", "bp-type-spf-makeup"]),
    ("makeup-conceal-set", ["bp-kind-concealer", "bp-kind-powder", "bp-kind-setting-spray"]),
    ("makeup-cheeks", ["bp-kind-blush", "bp-kind-highlighter", "bp-kind-contour"]),
    ("makeup-eyes-brows", ["bp-kind-eyeshadow", "bp-kind-eyeliner", "bp-kind-mascara", "bp-kind-brow"]),
    ("makeup-lips", ["bp-kind-lip-tint", "bp-kind-lip-gloss", "bp-kind-lipstick"]),
    ("hair-body-hair", ["shampoo", "hairessence", "hairtreatment", "hairstyling"]),
    ("hair-body-body-hands", ["bodywash", "bp-kind-body-moisturiser", "handfoot"])] for t in ts]

def kind_counts(rows):
    ctags = {h: set(t) for h, _, t, _ in COLLECTIONS}
    out = {}
    for h, tag in KIND_PILLS:
        out[h + "/" + tag] = sum(1 for r in rows if r["status"] == "ACTIVE" and set(r["bp_tags"].split()) & ctags[h]
                                 and tag in (r["bp_tags"].split() + r["supplier_tags"].split()))
    return out

def check(rows):
    """Invariants: no product in two main steps (or a step and weekly care); every skin-care kind is placed."""
    bad = []
    for r in rows:
        main = [t for t in r["bp_tags"].split() if t.startswith("bp-step-") or t == "bp-weekly"]
        if len(main) > 1: bad.append(("two-main-steps", r["handle"], main))
        if r["status"] == "ACTIVE" and r["group"] == "skincare" and not main: bad.append(("skincare-unplaced", r["handle"], r["detected_type"]))
    return bad

# ------------------------------------------------------------------ GraphQL documents
TAGS_ADD = 'a{i}: tagsAdd(id: "{id}", tags: {tags}) {{ node {{ id }} userErrors {{ field message }} }}'
TAGS_REMOVE = 'r{i}: tagsRemove(id: "{id}", tags: {tags}) {{ node {{ id }} userErrors {{ field message }} }}'

def mutation_docs(rows, per_call=45):
    ops = []
    for r in rows:
        if r["add"]: ops.append(TAGS_ADD.format(i="{i}", id=r["product_id"], tags=json.dumps(r["add"].split())))
        if r["remove"]:
            assert all(t.startswith(PREFIX) for t in r["remove"].split())
            ops.append(TAGS_REMOVE.format(i="{i}", id=r["product_id"], tags=json.dumps(r["remove"].split())))
    docs = []
    for k in range(0, len(ops), per_call):
        body = "\n".join(o.replace("{i}", str(n)) for n, o in enumerate(ops[k:k + per_call]))
        docs.append("mutation {\n" + body + "\n}")
    return docs

# ------------------------------------------------------------------ sources
def from_csv(path):
    out = []
    with open(path) as f:
        for r in csv.DictReader(f):
            out.append(dict(id=r["product_id"], handle=r["handle"], title=r["title"], tags=r["tags"].split(), status=r["status"]))
    return out

def from_api():
    sys.path.insert(0, str(HERE.parent / "normalized/load"))
    from shopify_api import paginate
    q = 'query($cursor:String){ products(first:250, after:$cursor){ nodes{ id handle title tags status } pageInfo{hasNextPage endCursor} } }'
    return list(paginate(q, ["products"]))

def write_plan(rows):
    with open(HERE / "routine_tag_plan.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    json.dump(counts(rows), open(HERE / "routine_counts.json", "w"), indent=1, sort_keys=True)
    json.dump(kind_counts(rows), open(HERE / "routine_kind_counts.json", "w"), indent=1, sort_keys=True)

def summary(rows):
    C = collections.Counter
    print("products:", len(rows), "| with bp- tags planned:", sum(1 for r in rows if r["bp_tags"]))
    print("changes: add on", sum(1 for r in rows if r["add"]), "products (", sum(len(r["add"].split()) for r in rows), "tags ),",
          "remove on", sum(1 for r in rows if r["remove"]), "products")
    print("tag totals:", dict(sorted(C(t for r in rows for t in r["bp_tags"].split()).items())))
    bad = check(rows)
    print("invariant problems:", len(bad))
    for b in bad[:20]: print("  ", b)
    return bad

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["plan", "apply", "counts"])
    ap.add_argument("--csv", default=str(HERE / "routine_products.csv"))
    ap.add_argument("--json", help="plan: read products from a JSON list of {id, handle, title, tags, status} "
                    "(for example the storefront /products.json export) instead of --csv")
    ap.add_argument("--batches",help="plan: write connector-ready mutation files into this folder")
    ap.add_argument("--write", action="store_true", help="apply/counts: really write to Shopify")
    a = ap.parse_args()
    if a.mode == "plan":
        src = json.load(open(a.json)) if a.json else from_csv(a.csv)
        rows = plan(src); write_plan(rows); summary(rows)
        if a.batches:
            d = Path(a.batches); d.mkdir(parents=True, exist_ok=True)
            for n, doc in enumerate(mutation_docs(rows)):
                (d / ("tags_%03d.graphql" % n)).write_text(doc)
            print("batches written:", len(mutation_docs(rows)), "->", d)
        return
    sys.path.insert(0, str(HERE.parent / "normalized/load"))
    from shopify_api import gql
    rows = plan(from_api()); write_plan(rows)
    if a.mode == "apply":
        bad = summary(rows)
        if bad: sys.exit("refusing to write: invariant problems")
        if not a.write: print("dry run: nothing written (add --write)"); return
        errs = 0
        for doc in mutation_docs(rows, per_call=25):
            d = gql(doc)
            for k, v in d.items():
                if v["userErrors"]: errs += 1; print(k, v["userErrors"])
        print("done, userErrors:", errs)
    elif a.mode == "counts":
        c = counts(rows)
        print(json.dumps(c)[:400], "...")
        if not a.write: print("dry run: nothing written (add --write)"); return
        shop = gql("{ shop { id } }")["shop"]["id"]
        d = gql('mutation($m:[MetafieldsSetInput!]!){ metafieldsSet(metafields:$m){ userErrors{field message} } }',
                {"m": [{"ownerId": shop, "namespace": "bp_routine", "key": "counts", "type": "json", "value": json.dumps(c, sort_keys=True)},
                       {"ownerId": shop, "namespace": "bp_routine", "key": "kind_counts", "type": "json", "value": json.dumps(kind_counts(rows), sort_keys=True)}]})
        print("userErrors:", d["metafieldsSet"]["userErrors"])

if __name__ == "__main__":
    main()
