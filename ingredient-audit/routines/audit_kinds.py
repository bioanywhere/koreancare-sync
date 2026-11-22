#!/usr/bin/env python3
"""Second, independent check of the routine planner classification (Makeup and Hair & body cards).

    python3 audit_kinds.py LIVE_JSON DATA_FULL_JSON  [--out audit_kinds.csv]

LIVE_JSON: list of {id, handle, title, tags, status} (storefront /products.json export, current tags).
DATA_FULL_JSON: profile/data_full.json (product type metafield + profile attributes, from profile/build_index.py).

It does NOT reuse apply_routine_tags.py's rules. It reads every keyword a title contains (not the first match) and
reports, per product:
  missing-group    makeup / hair / body / nail / fragrance by type metafield, but no planner group tag
  type-vs-group    the type metafield says another step (e.g. "Lip makeup" tagged bp-makeup-cheeks)
  missing-kind     in a makeup step with pills, but no bp-kind-* tag
  kind-conflict    the title names another kind more clearly than the assigned one
  weak-kind        a kind tag that came from a hint (glow, jelly, stick, ...): the title names no kind; read by hand
  profile-differs  the profile engine's own format attribute (attr:base / attr:lip) disagrees with the kind tag
  hb-unsorted      hair / body product in no pill (no shampoo/hairessence/... tag)
  focus-vs-pill    care_focus metafield (Hand care, Body wash & scrub, ...) disagrees with the pill tags
"""
import argparse, collections, csv, json, re

GROUP_BY_TYPE = {"Primer": "prep", "Base makeup": "base", "Concealer & setting": "conceal-set", "Blush & cheek": "cheeks",
                 "Eye & brow makeup": "eyes-brows", "Lip makeup": "lips"}
HB_BY_TYPE = {"Hair care": "bp-hb-hair", "Body care": "bp-hb-body", "Nails": "bp-hb-nails", "Fragrance": "bp-hb-fragrance"}
KINDS_IN = {"base": ["cushion", "foundation"], "conceal-set": ["concealer", "powder", "setting-spray"],
            "cheeks": ["blush", "highlighter", "contour"], "eyes-brows": ["eyeshadow", "eyeliner", "mascara", "brow"],
            "lips": ["lip-tint", "lip-gloss", "lipstick"]}
# Independent vocabulary: every kind a title names (word-bounded, several spellings).
SIGNS = {
    "cushion": r"\bcushions?\b", "foundation": r"\bfoundations?\b|\bskin ?tint\b|\b[bc]c ?(cream|balm)?\b|\bblemish balm\b",
    "concealer": r"\bconceal(er|ing)?\b|\bcorrect(or|ing)\b", "powder": r"\bpowders?\b|\bpact\b|\bcompact\b",
    "setting-spray": r"\bfix(er|ing)\b|\bsetting\b|\bmake ?up (fix|mist)\b",
    "blush": r"\bblush(er)?\b|\bcheeks?\b", "highlighter": r"\bhighlight(er|ing)?\b|\bheartlighter\b|\billuminat",
    "contour": r"\bcontour(ing)?\b|\bshading\b|\bbronz",
    "eyeshadow": r"\b(eye ?)?shadows?\b|\bpalettes?\b|\bglitter\b", "eyeliner": r"\b(eye ?)?liners?\b|\bpen liner\b",
    "mascara": r"\bmascara\b|\b(micro|maxi)cara\b|\blash", "brow": r"\b(eye)?brows?\b",
    "lip-tint": r"\btints?\b|\bstain\b|\blacquer\b", "lip-gloss": r"\bgloss(y)?\b|\bplump", "lipstick": r"\blipsticks?\b|\brouge\b|\blip ?(stick|pencil|crayon)\b",
}
HB_PILLS = {"bp-hb-hair": ["shampoo", "hairessence", "hairtreatment", "hairstyling"], "bp-hb-body": ["bodywash", "bodylotion", "handfoot"]}
FOCUS_PILL = {"Hand care": "handfoot", "Body wash & scrub": "bodywash", "Body moisturisers": "bodylotion"}
PROFILE_KIND = {("base", "Cushion"): "cushion", ("base", "Foundation"): "foundation", ("base", "BB & CC cream"): "foundation",
                ("base", "Powder & pact"): "powder", ("lip", "Tint"): "lip-tint", ("lip", "Gloss"): "lip-gloss",
                ("lip", "Lipstick & stick"): "lipstick"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("live"); ap.add_argument("data_full"); ap.add_argument("--out", default="audit_kinds.csv")
    a = ap.parse_args()
    live = json.load(open(a.live))
    d = json.load(open(a.data_full)); tax = d["tax"]
    rec = {h: r for part in d["p"] for h, r in part.items()}
    attr = [(g["k"], o["label"]) for sec in tax["prefs"] for g in sec["groups"] for o in g["options"]]
    issues = []
    for p in live:
        tags = set(p["tags"]); r = rec.get(p["handle"]); title = re.sub(r"^\s*\[[^\]]*\]\s*", "", p["title"])
        typ = tax["types"][r[1]] if r and r[1] >= 0 else ""
        attrs = [attr[i] for i in r[9]] if r else []
        grp = next((t[10:] for t in tags if t.startswith("bp-makeup-")), None)
        kind = next((t[8:] for t in tags if t.startswith("bp-kind-")), None)
        def add(code, note): issues.append(dict(code=code, handle=p["handle"], title=p["title"], type=typ, group=grp or "", kind=kind or "", note=note))
        # groups
        if typ in GROUP_BY_TYPE and not grp: add("missing-group", "makeup type but no bp-makeup-* tag")
        if typ in GROUP_BY_TYPE and grp and GROUP_BY_TYPE[typ] != grp: add("type-vs-group", "type says " + GROUP_BY_TYPE[typ])
        if typ in HB_BY_TYPE and HB_BY_TYPE[typ] not in tags: add("missing-group", "type %s but no %s" % (typ, HB_BY_TYPE[typ]))
        # makeup kinds
        if grp in KINDS_IN:
            named = [k for k in KINDS_IN[grp] if re.search(SIGNS[k], title, re.I)]
            if not kind: add("missing-kind", "title names: " + (", ".join(named) or "nothing"))
            elif named and kind not in named: add("kind-conflict", "tagged %s, title names %s" % (kind, ", ".join(named)))
            elif not named: add("weak-kind", "tagged %s from a hint; the title names no kind" % kind)
            for (g, o) in attrs:
                pk = PROFILE_KIND.get((g, o))
                if pk and pk in KINDS_IN[grp] and kind and pk != kind: add("profile-differs", "profile engine says %s, tag says %s" % (pk, kind))
        # hair & body
        for hb, pills in HB_PILLS.items():
            if hb in tags:
                have = [x for x in pills if x in tags]
                if not have: add("hb-unsorted", "%s with no pill tag (supplier tags: %s)" % (hb, " ".join(sorted(t for t in tags if not t.startswith(("bp-", "concern-", "skin-"))))))
                for g, o in attrs:
                    want = FOCUS_PILL.get(o) if g == "body" else None
                    if want and want not in tags: add("focus-vs-pill", "care focus %s but not in %s pill" % (o, want))
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["code", "handle", "title", "type", "group", "kind", "note"]); w.writeheader(); w.writerows(issues)
    print("products:", len(live), "| issues:", dict(collections.Counter(i["code"] for i in issues)))
    for code in ["missing-group", "type-vs-group", "missing-kind", "kind-conflict", "weak-kind", "profile-differs", "hb-unsorted", "focus-vs-pill"]:
        xs = [i for i in issues if i["code"] == code]
        if xs: print("\n## %s (%d)" % (code, len(xs)))
        for i in xs[:120]: print("  [%s/%s] %s — %s" % (i["group"] or i["type"], i["kind"], i["title"][:80], i["note"]))


if __name__ == "__main__":
    main()
