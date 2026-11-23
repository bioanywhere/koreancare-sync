#!/usr/bin/env python3
"""Routine review (read-only): classify every product into the five-step routine and propose changes.

Input:  a catalog snapshot (JSON list of products read with the Shopify connector: id, handle, title, tags,
        status, createdAt, descriptionHtml, metafields beauty.ingredient_list (i), custom.ingredients (ci),
        custom.how_to_use (hu)).
Output: routine_products.csv, personalisation_matrix.csv, new_routine_candidates.csv, compatibility.csv,
        summary.json in this folder. Nothing is written to Shopify.

    python3 build_routine_review.py /path/to/products_all.json
"""
import csv, json, re, sys, collections, html
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent
ROUTINE_CUTOFF = "2026-11-18T18:20:17Z"   # first step collection (sun-care) created; cleansing 18:20:18, toners 18:26:14

# ---------------------------------------------------------------- current rules (copied from the live theme)
def current_step(tags):
    """Exact copy of blocks/bp-routine-step.liquid: tags are walked in alphabetical order;
    cleansing and suncare always overwrite, the others only fill an empty step."""
    step = 0
    for t in sorted(tags):
        if t == "cleansing":
            step = 1
        elif t in ("toner", "pad", "mist"):
            step = step or 2
        elif t in ("serum", "ampoule", "eyecare", "spotcare", "maskpack"):
            step = step or 3
        elif t in ("cream", "lotion", "faceoil", "lipcare"):
            step = step or 4
        elif t == "suncare":
            step = 5
    return step

STEP_COLLECTION_TAG = {1: "cleansing", 2: "toner", 3: "serum", 4: "cream", 5: "suncare"}  # what each step links to
STEP_NAME = {0: "none", 1: "Cleanse", 2: "Tone", 3: "Treat", 4: "Moisturise", 5: "Protect"}

# step groups the pill uses (for "two steps at once")
PILL_GROUPS = {1: {"cleansing"}, 2: {"toner", "pad", "mist"}, 3: {"serum", "ampoule", "eyecare", "spotcare", "maskpack"},
               4: {"cream", "lotion", "faceoil", "lipcare"}, 5: {"suncare"}}

NON_SKIN_TAGS = {"makeup": "Makeup", "colorlens": "Contact lenses", "kpopgoods": "K-pop goods",
                 "innerbeauty": "Supplements", "nail": "Nails", "haircare": "Hair", "bodycare": "Body",
                 "handfoot": "Body", "fragrance": "Fragrance", "oralcare": "Oral care", "beautytools": "Tools",
                 "etc": "Other"}

# ---------------------------------------------------------------- what the product is, from its title
def rx(p):
    return re.compile(p, re.I)

R = {
    "set": rx(r"\bset\b|\bkit\b|\btrio\b|\[bundle\]|\bline\b.*\+|gift set|special (edition|package)|\d ?(ml|g) ?\+ ?\d"),
    "multipack": rx(r"(x|\*) ?\d+ ?(ea|pcs)\b|\b\d+ ?ea ?(x|\*)|\b2 ?ea\b|\bx ?2\b|\bduo\b|refill set"),
    "device": rx(r"device|\bprime max\b|booster pro|massager|\bled\b|galvanic|\bage-?r\b|ultra tune|pimple extractor|hanji .*fan|bracelet|hairband|case only|(?<!-)\bpuff\b|brush|spatula|tissue case"),
    "sun": rx(r"\bsun\b|\bsuns|\bsuncream|\bsunstick|\bspf\b|\bspf ?\d|\buv\b|sunscreen|sunblock|\bpa\+|\b50\+ ?pa"),
    "remover": rx(r"remover|micellar|cleansing (oil|balm|water|milk|pad|tissue|jelly)|makeup[- ]melting|\bbalm\b.*cleans|cleansing.*\bbalm\b|cleansing.*\boil\b"),
    "cleanser": rx(r"cleans|\bfoam\b|\bwash\b|\bcleanser\b|scalp scaler|\bfoaming\b"),
    "exfoliate": rx(r"peel(?!-? ?off)|exfoliat|scrub|gommage|whitehead|\bbha\b.*pad|pore ?eraser|blemish pore clear pad|clarifying treatment toner|\b(aha|bha|pha)\b"),
    "sleeping": rx(r"sleeping|overnight|night (wrapping )?mask|wrapping mask|sleep(ing)? pack"),
    "washoff": rx(r"clay|\bmud\b|wash[- ]?off|bubble mask|modeling|modelling|rubber|film\b|splash mask|pore mask|peel[- ]?off|\bpack\b(?! ?\d)"),
    "sheet": rx(r"sheet|hydrogel|hydromask|\bmasks?\b|face pack|gelfting"),
    "patch": rx(r"patch|patches"),
    "eye": rx(r"\beye\b|\beyes\b|under[- ]eye"),
    "lip": rx(r"\blip\b|\blips\b"),
    "spot": rx(r"(?<!dark )\bspot\b(?! ?(correct|go away|toning|brightening|care cream|care serum|pad|serum mask))|pimple|trouble spot|acne patch|drying (powder|lotion)|speedy spot"),
    "pad": rx(r"\bpads?\b|spot pack \d+ml/\d+ea"),
}
NOUNS = [  # the last product noun in the title decides
    ("toner pad", rx(r"\bpads?\b")),
    ("mist", rx(r"\bmist\b|\bspray\b")),
    ("toner", rx(r"toner|\bskin\b(?=\s*[\d-]|\s*$)|softener|softner|balancer|\btonic\b|refiner|\bwater (ex|essence)\b|\bextract\b(?=\s*\d)|\bwater\b(?=\s*\d)")),
    ("essence", rx(r"essence|essener")),
    ("serum/ampoule", rx(r"ampoule|ampule|ampuole|serum|\bserm\b|concentrate\b|booster\b|\bdrops?\b|effector|reedle shot(?! (cream|mask|lip))|\bshot\b|\bsource\b|\bliquid\b|\bprogram\b|\bcomplex\b(?=\s*\d)|\btreatment\b|\bsolution\b(?=\s*\d)")),
    ("lotion/emulsion", rx(r"emulsion|emlusion|emusion|lotion|\bmilk\b|\bfluid\b|all[- ]in[- ]one|moisturi[sz]er")),
    ("face oil", rx(r"\boil\b|facial oil")),
    ("cream/gel/balm", rx(r"cream|crème|creme|\bgel\b|\bbalm\b|jelly|ointment|butter|multi stick|\bbomb\b")),
    ("sheet mask", rx(r"sheet|hydrogel|hydromask|\bmasks?\b|face pack")),
]
MAKEUP_WORD = rx(r"cushion|foundation|\bbb\b|\bcc\b|concealer|primer|tint\b|lipstick|rouge|\bgloss\b|mascara|liner|palette|blush|shadow|\bbrow|contour|highlighter|heartlighter|aegyo|overlip|\bpowder\b(?! wash)|tone[- ]up base|layering fit base|\bcheek\b|glitter|lip pencil|melting balm - \d|glow gel|lip stain|color correcting|lip plumper|multi stick \d+g|\bmulti eyes\b")

def strip_brand(t):
    return re.sub(r"^\s*\[[^\]]*\]\s*", "", t)

def last_noun(t):
    best, pos = None, -1
    for name, r_ in NOUNS:
        for m in r_.finditer(t):
            if m.end() > pos: best, pos = name, m.end()
    return best

def detect_type(title, tags):
    """Return (type, group, extra_flags). group: skincare | makeup | body-hair | set | other."""
    tg = set(tags)
    t = strip_brand(title)
    # "apple peel" is an ingredient (e.g. SUNGBOON EDITOR Apple Peel Glow Skin toner/cream/pad), not an exfoliating peel
    t = re.sub(r"\bapple peel\b", "apple", t, flags=re.I)
    # "Toner Skin Booster" (Abib) is a toner: the trailing "booster" must not make it a serum
    t = re.sub(r"\btoner skin booster\b", "toner", t, flags=re.I)
    ex = []
    if "colorlens" in tg: return "contact lens", "other", ex
    if "kpopgoods" in tg: return "k-pop album/goods", "other", ex
    if "innerbeauty" in tg: return "supplement", "other", ex
    if "nail" in tg: return "nail", "other", ex
    if "fragrance" in tg or "perfume" in tg: return "fragrance", "other", ex
    if "oralcare" in tg: return "oral care", "other", ex
    if R["device"].search(title) or "beautytools" in tg or "etc" in tg: return "tool/accessory", "other", ex
    has_mask = bool(re.search(r"mask|(?<!triple )(?<!twin )pack\b|patch", t, re.I))
    if R["set"].search(title) and not has_mask:
        return "set/kit", "set", ex
    if tg & {"skincareset", "set", "bundle"}:
        ex.append("tagged-as-set")
        if not has_mask: return "set/kit", "set", ex
    if R["set"].search(title) and has_mask: ex.append("mask-set")
    if "haircare" in tg or (re.search(r"\bhair\b|scalp|shampoo", t, re.I) and not R["eye"].search(t)): return "hair", "body-hair", ex
    if "bodycare" in tg or "handfoot" in tg or re.search(r"\bbody\b|hand ?cream|handcream|\bfoot\b|stretch mark", t, re.I): return "body/hand", "body-hair", ex
    strong_makeup = re.search(r"cushion|foundation|concealer|primer|\btint\b|lipstick|rouge|\bgloss\b|mascara|liner|palette|blush|shadow|\bbrow|contour|highlighter|heartlighter|aegyo|overlip|lip pencil|lip stain|fixer|pact\b|shading", t, re.I)
    skin_noun = re.search(r"mask|\bpack\b|serum|ampoule|toner|cleans|essence|cream\b|\bwash\b|drying|multi stick|spot", t, re.I)
    if MAKEUP_WORD.search(t) and (strong_makeup or not skin_noun):
        if R["sun"].search(t) and re.search(r"cushion|foundation|\bbb\b|\bcc\b|primer|base", t, re.I) and not re.search(r"sun cushion|sun base|tone[- ]up sun", t, re.I):
            return "makeup with SPF", "makeup", ex
        if not re.search(r"sun cushion|sun base|tone[- ]up sun|lip balm|lip mask|lip oil|lip serum|lip plumper|eye serum", t, re.I):
            return "makeup", "makeup", ex
    if "makeup" in tg:
        if re.search(r"pressed serum|lip plumper|eye serum|lip (balm|mask|oil|serum)|ampoule|\bserum\b|eye cream|velvet cream", t, re.I) \
                and not re.search(r"cushion|foundation|tint|blemish balm", t, re.I):
            ex.append("skincare-tagged-as-makeup")
        else:
            return "makeup", "makeup", ex
    cleans = bool(re.search(r"cleans|remover|micellar|\bwash\b|\bfoam(ing)?\b|cleanser", t, re.I))
    if "suncare" in tg and not re.search(r"cleans", t, re.I):
        cleans = False
    if cleans and not (tg & {"washoff"} and re.search(r"pack|mask", t, re.I)):
        if re.search(r"peel|exfoliat|scrub|enzyme|powder wash", t, re.I): return "exfoliator/peel", "skincare", ex
        if R["remover"].search(t): return "oil/balm/water cleanser", "skincare", ex
        return "foam/gel cleanser", "skincare", ex
    if R["sun"].search(t) or "suncare" in tg:
        if re.search(r"stick", t, re.I): return "sun stick", "skincare", ex
        if re.search(r"cushion", t, re.I): return "sun cushion", "skincare", ex
        if re.search(r"serum|essence|fluid|lotion|milk|base", t, re.I): return "sun serum/fluid", "skincare", ex
        if not R["sun"].search(t): ex.append("sun-tag-but-no-sun-word")
        return "sun cream", "skincare", ex
    if R["lip"].search(t): return "lip care", "skincare", ex
    if R["sleeping"].search(t): return "sleeping/overnight mask", "skincare", ex
    if R["patch"].search(t):
        if R["eye"].search(t): return "eye patch", "skincare", ex
        if re.search(r"blemish|acne|pimple|clear fit|master patch|trouble|spot", t, re.I): return "spot patch", "skincare", ex
        return "patch", "skincare", ex
    if R["eye"].search(t) and not re.search(r"mask", t, re.I): return "eye care", "skincare", ex
    if R["spot"].search(t): return "spot care", "skincare", ex
    if R["exfoliate"].search(t) and not re.search(r"mask|pack\b", t, re.I):
        ex.append("exfoliating")
        n = last_noun(t)
        if re.search(r"peel|scrub|gommage", t, re.I): return "exfoliator/peel", "skincare", ex
        if n in ("toner pad", "toner", "essence", "mist"): return "exfoliating toner/pad", "skincare", ex
        if n in ("serum/ampoule",) or n is None: return "exfoliating serum", "skincare", ex
        return n, "skincare", ex
    if R["pad"].search(t): return "toner pad", "skincare", ex
    if (R["washoff"].search(t) and re.search(r"mask|pack", t, re.I)) or "washoff" in tg:
        if re.search(r"mask|pack|clay|mud", t, re.I): return "wash-off mask", "skincare", ex
    n = last_noun(t)
    if n: return n, "skincare", ex
    for tag, ty in (("cleansing", "foam/gel cleanser"), ("toner", "toner"), ("pad", "toner pad"), ("mist", "mist"),
                    ("serum", "serum/ampoule"), ("eyecare", "eye care"), ("spotcare", "spot care"),
                    ("sheetmask", "sheet mask"), ("washoff", "wash-off mask"), ("sleepingmask", "sleeping/overnight mask"),
                    ("patch", "patch"), ("maskpack", "sheet mask"), ("cream", "cream/gel/balm"), ("lotion", "lotion/emulsion"),
                    ("faceoil", "face oil"), ("lipcare", "lip care"), ("powder", "spot care")):
        if tag in tg: return ty, "skincare", ex
    if "skincare" in tg: return "skincare (unclear)", "skincare", ex
    return "unknown", "other", ex

# proposed placement: (step number in the 5-step routine or 0, slot name)
PROPOSED = {
    "oil/balm/water cleanser": (1, "1a First cleanse (oil, balm, water, milk)"),
    "foam/gel cleanser": (1, "1b Second cleanse (foam, gel, powder)"),
    "exfoliator/peel": (0, "Weekly care: exfoliate"),
    "exfoliating toner/pad": (2, "2 Tone (exfoliating toners and pads)"),
    "exfoliating serum": (3, "3 Treat (exfoliating serums)"),
    "toner": (2, "2 Tone"),
    "toner pad": (2, "2 Tone (pads)"),
    "mist": (2, "2 Tone (mists)"),
    "essence": (2, "2b Essence"),
    "serum/ampoule": (3, "3 Treat (serums, ampoules)"),
    "spot care": (3, "3 Treat (spot care)"),
    "spot patch": (3, "3 Treat (spot care)"),
    "eye care": (3, "3 Treat (eye care)"),
    "eye patch": (0, "Weekly care: masks and patches"),
    "patch": (0, "Weekly care: masks and patches"),
    "sheet mask": (0, "Weekly care: masks and patches"),
    "wash-off mask": (0, "Weekly care: masks and patches"),
    "sleeping/overnight mask": (4, "4 Moisturise (night: sleeping masks)"),
    "lotion/emulsion": (4, "4 Moisturise (lotions, emulsions)"),
    "cream/gel/balm": (4, "4 Moisturise (creams, gels, balms)"),
    "face oil": (4, "4 Moisturise (face oils)"),
    "lip care": (4, "4 Moisturise (lip care)"),
    "sun cream": (5, "5 Protect (sun cream)"),
    "sun serum/fluid": (5, "5 Protect (sun serum, fluid)"),
    "sun stick": (5, "5 Protect (sun stick, top-up)"),
    "sun cushion": (5, "5 Protect (sun cushion, top-up)"),
    "makeup with SPF": (0, "Makeup (has SPF; not a sunscreen step)"),
    "set/kit": (0, "Sets and starter kits"),
    "body/hand": (0, "Body and hair routine"),
    "hair": (0, "Body and hair routine"),
    "skincare (unclear)": (0, "Needs a look"),
}

# ---------------------------------------------------------------- ingredients
ACTIVES = {
    "retinoid": {"retinol", "retinal", "retinyl-palmitate", "retinyl-linoleate", "retinyl-retinoate", "hydroxypinacolone-retinoate"},
    "aha": {"glycolic-acid", "lactic-acid", "mandelic-acid", "pyruvic-acid"},
    "bha": {"salicylic-acid", "betaine-salicylate", "capryloyl-salicylic-acid"},
    "pha": {"gluconolactone", "lactobionic-acid"},
    "vitamin_c_pure": {"ascorbic-acid"},
    "vitamin_c_other": {"3-o-ethyl-ascorbic-acid", "sodium-ascorbyl-phosphate", "magnesium-ascorbyl-phosphate", "ascorbyl-glucoside",
                        "ascorbyl-tetraisopalmitate", "tetrahexyldecyl-ascorbate", "ascorbyl-palmitate", "sodium-ascorbate"},
    "bakuchiol": {"bakuchiol"},
    "azelaic": {"azelaic-acid"},
}
TEXT_ACTIVES = {   # fallback when a product has no linked ingredients: supplier ingredient text
    "retinoid": rx(r"\bretinol\b|\bretinal\b|retinyl|hydroxypinacolone retinoate"),
    "aha": rx(r"glycolic acid|lactic acid|mandelic acid"),
    "bha": rx(r"salicylic acid|betaine salicylate"),
    "pha": rx(r"gluconolactone|lactobionic"),
    "vitamin_c_pure": rx(r"(?<![\w-])ascorbic acid"),
    "vitamin_c_other": rx(r"ethyl ascorbic|ascorbyl|sodium ascorbate"),
    "bakuchiol": rx(r"bakuchiol"),
    "azelaic": rx(r"azelaic acid"),
}
TOP_N = 15   # "early in the list": position 1..15; acids further down are usually there to adjust pH

def load_gid_map():
    m = {}
    with open(AUDIT / "normalized/load/shopify_ids.tsv") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            m[row["id"]] = row["handle"]
    p = AUDIT / "sync/new_ingredients.tsv"
    if p.exists():
        with open(p) as f:
            for row in csv.DictReader(f, delimiter="\t"):
                m[row["id"]] = row["handle"]
    return m

def main(snapshot):
    prods = json.load(open(snapshot))
    gid = load_gid_map()
    local = {}
    for line in open(AUDIT / "normalized/load/product_ingredients_final.jsonl"):
        r = json.loads(line); local[r["id"]] = r.get("verified_handles") or []
    rows, unresolved = [], 0
    for p in prods:
        tags = p.get("tags") or []
        cat = [t for t in tags if not t.startswith(("concern-", "skin-")) and t not in ("regulated",) and not t.startswith("regulated-")]
        concerns = [t[8:] for t in tags if t.startswith("concern-")]
        skins = [t[5:] for t in tags if t.startswith("skin-") and t != "skincare" and t != "skincareset"]
        cs = current_step(tags)
        pill_groups = sorted(s for s, g in PILL_GROUPS.items() if g & set(tags))
        in_step_cols = [s for s, t in STEP_COLLECTION_TAG.items() if t in tags]
        ty, group, extra = detect_type(p["title"], tags)
        ps, slot = PROPOSED.get(ty, (0, {"makeup": "Makeup (not in the routine)", "other": "Not skincare"}.get(group, "Not skincare")))
        if group == "makeup" and ty == "makeup": slot = "Makeup (not in the routine)"
        # ingredients
        ing = []
        iv = (p.get("i") or {}).get("value")
        if iv:
            for g in json.loads(iv):
                h = gid.get(g)
                if h: ing.append(h)
                else: unresolved += 1
        if not ing: ing = local.get(p["id"], [])
        acts, acts_top = set(), set()
        for k, hs in ACTIVES.items():
            for pos, h in enumerate(ing):
                if h in hs:
                    acts.add(k)
                    if pos < TOP_N: acts_top.add(k)
        src = "linked" if ing else "none"
        if not ing:
            txt = (p.get("ci") or {}).get("value") or ""
            for k, r_ in TEXT_ACTIVES.items():
                if r_.search(txt): acts.add(k)
            if txt: src = "supplier text"
        title_acts = set()
        T = p["title"]
        if rx(r"retin").search(T): title_acts.add("retinoid")
        if rx(r"\baha\b|glycolic|lactic").search(T): title_acts.add("aha")
        if rx(r"\bbha\b|salicyl").search(T): title_acts.add("bha")
        if rx(r"\bpha\b").search(T): title_acts.add("pha")
        if rx(r"vitamin c|vita c|vita-c|\bvc\b|ascorb|radian-c|c-niacin|\bc 2\d|vitamin drop").search(T): title_acts.add("vitamin_c")
        if rx(r"bakuchiol").search(T): title_acts.add("bakuchiol")
        how = html.unescape(re.sub("<[^>]+>", " ", ((p.get("hu") or {}).get("value") or "") + " " + (p.get("descriptionHtml") or ""))).lower()
        night = bool(re.search(r"\b(at night|night ?time|before bed|before going to bed|evening|pm routine|overnight|night care)\b", how))
        morning = bool(re.search(r"\b(morning|daytime|am routine|day time)\b", how))
        flags = []
        if len(pill_groups) > 1: flags.append("two-steps:" + "+".join(map(str, pill_groups)))
        if group == "skincare" and cs == 0: flags.append("skincare-no-step")
        if group in ("makeup", "other", "body-hair") and cs > 0: flags.append("non-skincare-in-step")
        if group == "set": flags.append("set/kit")
        if R["multipack"].search(T) and group != "set": flags.append("multipack")
        if ty == "makeup with SPF": flags.append("makeup-with-spf")
        if not cat: flags.append("no-category-tag")
        flags += extra
        if ps and cs and ps != cs: flags.append("wrong-step")
        if group == "skincare" and cs and not ps: flags.append("move-to-extras")
        if group == "skincare" and cs == 0 and ps: flags.append("missing-from-routine")
        if ty == "essence": flags.append("essence")
        if re.search(r"\bfor men\b|\bmen\b|\bhomme\b|\bmen's\b", T, re.I): flags.append("men")
        if re.search(r"\bkids?\b|\bbaby\b|\bmom\b|\bmommy\b|\bmommycare\b|\bformalbee", T, re.I): flags.append("baby/kids/mum")
        if acts & {"retinoid"} or "retinoid" in title_acts: flags.append("retinoid")
        if acts_top & {"aha", "bha"} or title_acts & {"aha", "bha"}: flags.append("aha/bha")
        if p["status"] != "ACTIVE": flags.append("status:" + p["status"])
        rows.append(dict(
            product_id=p["id"], handle=p["handle"], title=T, tags=" ".join(tags), created_at=p["createdAt"],
            added_after_routine=p["createdAt"] >= ROUTINE_CUTOFF, status=p["status"], category_tags=" ".join(cat),
            current_step=cs, current_step_name=STEP_NAME[cs], in_step_collections=" ".join(map(str, in_step_cols)),
            detected_type=ty, group=group, proposed_step=ps, proposed_slot=slot,
            concerns=" ".join(concerns), skin_types=" ".join(skins),
            actives=" ".join(sorted(acts)), actives_early=" ".join(sorted(acts_top)), actives_in_title=" ".join(sorted(title_acts)),
            ingredient_source=src, use_note=("night" if night and not morning else "morning" if morning and not night else "both" if night else ""),
            flags=" ".join(flags)))
    rows.sort(key=lambda r: r["created_at"])
    with open(HERE / "routine_products.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    summary = analyse(rows)
    summary["unresolved_ingredient_ids"] = unresolved
    json.dump(summary, open(HERE / "summary.json", "w"), indent=1)
    return rows

# collections the routine menu (header + phone sheet) links to, by tag
MENU_STEP_TAGS = {"cleansing", "cleansingfoam", "cleansingoil", "cleansingwater", "exfoliator", "toner", "pad", "mist", "serum",
                  "ampoule", "eyecare", "spotcare", "maskpack", "cream", "lotion", "faceoil", "lipcare", "suncare", "suncream",
                  "sunstick", "suncushion"}
CORE_SLOTS = ["1 Cleanse", "2 Tone", "3 Treat", "4 Moisturise", "5 Protect", "Weekly care", "Night extra"]
CONCERNS = ["dryness", "redness-and-sensitivity", "dullness-and-uneven-tone", "fine-lines-and-loss-of-firmness",
            "excess-oil-and-visible-pores", "weakened-skin-barrier", "blemish-prone-skin", "rough-texture", "dark-spots"]
SKINS = ["sensitive", "dry", "oily", "combination", "normal"]

def core_slot(r):
    s = r["proposed_slot"]
    if s.startswith("Weekly"): return "Weekly care"
    if "sleeping" in s: return "Night extra"
    if s[:1] in "12345": return {"1": "1 Cleanse", "2": "2 Tone", "3": "3 Treat", "4": "4 Moisturise", "5": "5 Protect"}[s[0]]
    return None

def analyse(rows):
    C = collections.Counter
    out = {"products": len(rows)}
    sk = [r for r in rows if r["group"] in ("skincare", "set")]
    after = [r for r in rows if r["added_after_routine"]]
    out["after_cutoff"] = {"total": len(after), "by_group": C(r["group"] for r in after),
                           "by_current_step": C(r["current_step"] for r in after),
                           "skincare_no_step": sum(1 for r in after if r["group"] == "skincare" and r["current_step"] == 0),
                           "by_day": C(r["created_at"][:10] for r in after)}
    out["by_group"] = C(r["group"] for r in rows)
    out["current_step_all"] = C(r["current_step"] for r in rows)
    out["current_step_skincare"] = C(r["current_step"] for r in sk)
    out["in_any_step_collection_skincare"] = sum(1 for r in sk if r["in_step_collections"])
    out["in_menu_step_list_skincare"] = sum(1 for r in sk if set(r["tags"].split()) & MENU_STEP_TAGS)
    # pill says step N but the step's link (collection) does not contain it
    out["pill_but_not_in_linked_collection"] = C(r["current_step"] for r in rows
                                                 if r["current_step"] and str(r["current_step"]) not in r["in_step_collections"].split())
    out["types"] = {}
    for ty, n in C(r["detected_type"] for r in rows).most_common():
        xs = [r for r in rows if r["detected_type"] == ty]
        out["types"][ty] = {"n": n, "after_cutoff": sum(r["added_after_routine"] for r in xs),
                            "current_step": dict(C(r["current_step"] for r in xs)),
                            "in_step_collection": sum(1 for r in xs if r["in_step_collections"]),
                            "proposed": xs[0]["proposed_slot"]}
    out["flags"] = C(f for r in rows for f in r["flags"].split())
    out["flags_after_cutoff"] = C(f for r in after for f in r["flags"].split())
    out["proposed_slots"] = C(r["proposed_slot"] for r in rows)
    # personalisation matrix
    mat = []
    for slot in CORE_SLOTS:
        xs = [r for r in rows if core_slot(r) == slot]
        row = {"slot": slot, "products": len(xs), "no_label": sum(1 for r in xs if not r["concerns"] and not r["skin_types"])}
        for c in CONCERNS: row["concern:" + c] = sum(1 for r in xs if c in r["concerns"].split())
        for s in SKINS: row["skin:" + s] = sum(1 for r in xs if s in r["skin_types"].split())
        mat.append(row)
    with open(HERE / "personalisation_matrix.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(mat[0].keys())); w.writeheader(); w.writerows(mat)
    out["matrix"] = mat
    # compatibility
    def has(r, k): return k in r["actives"].split()
    def early(r, k): return k in r["actives_early"].split()
    def titled(r, k): return k in r["actives_in_title"].split()
    retin = [r for r in sk if has(r, "retinoid") or titled(r, "retinoid")]
    acid = [r for r in sk if early(r, "aha") or early(r, "bha") or titled(r, "aha") or titled(r, "bha")]
    pha = [r for r in sk if early(r, "pha") or titled(r, "pha")]
    vitc = [r for r in sk if early(r, "vitamin_c_pure") or early(r, "vitamin_c_other") or titled(r, "vitamin_c")]
    vitc_pure = [r for r in sk if early(r, "vitamin_c_pure")]
    out["compat_any_position"] = {"vitamin_c_pure_anywhere": sum(1 for r in sk if has(r, "vitamin_c_pure")),
                                  "aha_anywhere": sum(1 for r in sk if has(r, "aha")), "bha_anywhere": sum(1 for r in sk if has(r, "bha"))}
    leave_on = lambda r: core_slot(r) in ("2 Tone", "3 Treat", "4 Moisturise", "Night extra")
    out["compat"] = {
        "retinoid_any": len(retin), "retinoid_named_in_title": sum(1 for r in sk if titled(r, "retinoid")),
        "retinoid_leave_on": sum(1 for r in retin if leave_on(r)),
        "aha_bha_early_or_title": len(acid), "aha_bha_leave_on": sum(1 for r in acid if leave_on(r)),
        "pha_early_or_title": len(pha),
        "vitamin_c_any": len(vitc), "vitamin_c_pure_ascorbic": len(vitc_pure),
        "retinoid_and_aha_bha_same_product": len([r for r in retin if r in acid]),
        "vitc_pure_and_aha_bha_same_product": len([r for r in vitc_pure if r in acid]),
        "needs_spf_reminder": len({r["product_id"] for r in retin + acid}),
        "retinoid_by_slot": C(core_slot(r) or r["proposed_slot"] for r in retin),
        "acid_by_slot": C(core_slot(r) or r["proposed_slot"] for r in acid),
        "vitc_by_slot": C(core_slot(r) or r["proposed_slot"] for r in vitc),
        "linked_ingredients": C(r["ingredient_source"] for r in sk),
    }
    with open(HERE / "compatibility.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["product_id", "handle", "title", "slot", "retinoid", "aha_bha", "pha", "vitamin_c", "ingredient_source", "note"])
        for r in sk:
            a = [r in retin, r in acid, r in pha, r in vitc]
            if any(a):
                note = []
                if a[0] and a[1]: note.append("retinoid and AHA/BHA in one product")
                if r in vitc_pure and a[1]: note.append("pure vitamin C and AHA/BHA in one product")
                if a[0] or a[1]: note.append("show sunscreen reminder")
                w.writerow([r["product_id"], r["handle"], r["title"], core_slot(r) or r["proposed_slot"], *map(int, a), r["ingredient_source"], "; ".join(note)])
    # candidate routines
    cand = []
    def add(routine, slot, xs):
        for r in xs: cand.append({"routine": routine, "slot": slot, "product_id": r["product_id"], "handle": r["handle"], "title": r["title"]})
    T = lambda *ts: [r for r in rows if r["detected_type"] in ts]
    add("Double cleanse", "1 Oil, balm, water or milk", T("oil/balm/water cleanser"))
    add("Double cleanse", "2 Foam, gel or powder", T("foam/gel cleanser"))
    add("Essence step", "Essence", T("essence"))
    add("Weekly care", "Exfoliate (peels, scrubs, peeling pads)", T("exfoliator/peel"))
    add("Weekly care", "Wash-off masks", T("wash-off mask"))
    add("Weekly care", "Sheet and gel masks", T("sheet mask"))
    add("Weekly care", "Patches", T("patch", "eye patch"))
    add("Night", "Sleeping masks", T("sleeping/overnight mask"))
    add("Night", "Retinoid products (leave-on)", [r for r in retin if leave_on(r)])
    add("Eye and lip", "Eye care", T("eye care", "eye patch"))
    add("Eye and lip", "Lip care", T("lip care"))
    add("Body and hair", "Body and hand", T("body/hand"))
    add("Body and hair", "Hair", T("hair"))
    add("Men", "All steps", [r for r in rows if "men" in r["flags"].split()])
    add("Baby, kids and mum", "All steps", [r for r in rows if "baby/kids/mum" in r["flags"].split() and r["group"] in ("skincare", "body-hair", "set")])
    add("Starter sets", "Sets and kits", T("set/kit"))
    for slot in CORE_SLOTS[:5]:
        add("Sensitive skin", slot, [r for r in rows if core_slot(r) == slot and ("sensitive" in r["skin_types"].split() or "redness-and-sensitivity" in r["concerns"].split())])
    with open(HERE / "new_routine_candidates.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cand[0].keys())); w.writeheader(); w.writerows(cand)
    # near-duplicate listings (same product in another size, pack or "_Brand" copy)
    def norm(t):
        t = strip_brand(t).lower()
        t = re.sub(r"_brand|_mx|\[miniature\]|\(refill\)|\[refill\]|refill", " ", t)
        t = re.sub(r"\d+(\.\d+)?\s*(ml|g|ea|pcs?|pads?|sheets?|patches|pc|size|types?|colors?|shades?)\b", " ", t)
        t = re.sub(r"\b(x|\*)\s*\d+\b|\b\d+\s*(x|\*)\b|\b\d+\b", " ", t)
        return re.sub(r"[^a-z]+", " ", t).strip()
    groups = collections.defaultdict(list)
    for r in sk: groups[norm(r["title"])].append(r)
    dup = {k: v for k, v in groups.items() if len(v) > 1 and k}
    out["near_duplicate_groups"] = len(dup)
    out["near_duplicate_products"] = sum(len(v) for v in dup.values())
    with open(HERE / "near_duplicates.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["group", "product_id", "handle", "title", "proposed_slot"])
        for k, v in sorted(dup.items(), key=lambda kv: -len(kv[1])):
            for r in v: w.writerow([k, r["product_id"], r["handle"], r["title"], r["proposed_slot"]])
    out["in_two_or_more_step_collections"] = sum(1 for r in rows if len(r["in_step_collections"].split()) > 1)
    out["use_note_by_slot"] = {s: dict(C(r["use_note"] or "-" for r in rows if core_slot(r) == s)) for s in CORE_SLOTS}
    out["after_cutoff_types"] = dict(C(r["detected_type"] for r in after).most_common())
    out["candidates"] = C((c["routine"], c["slot"]) for c in cand)
    out["candidates"] = {f"{a} | {b}": n for (a, b), n in out["candidates"].items()}
    return out

if __name__ == "__main__":
    main(sys.argv[1])
