#!/usr/bin/env python3
"""Build the menuUpdate payload for the routine Shop menu, and verify the result. No network.

menuUpdate needs the FULL item tree. This script never types an id: it takes the current menu exactly as read
from Shopify (JSON of `menu { id handle title items { id title type url resourceId tags items {...} } }`), keeps
every top-level item other than Shop byte for byte (id, title, type, url/resourceId, tags, children), keeps the
Shop item itself (same id, title, type, url), replaces only Shop's children with the routine structure, and adds a
top-level "Routine" item right after Shop. Collection and page ids come from a second read
(`collectionByIdentifier(identifier:{handle})` per handle and `pages`).

    python3 build_routine_menu.py payload <menu_before.json> <ids.json> > menu_payload.json
    python3 build_routine_menu.py verify  <menu_before.json> <menu_after.json> <menu_payload.json>
"""
import json, sys

ROUTINE_PAGE = "routine"

# (title, link, children). link: "c:<collection handle>" | "p:<page handle>" | "u:<url>" | "k:collections"
SHOP = [
    ("Start here", "p:routine", [
        ("Morning routine", "u:/pages/routine?time=am", []),
        ("Evening routine", "u:/pages/routine?time=pm", []),
        ("Double cleanse", "c:routine-first-cleanse", []),
        ("Sensitive skin routine", "u:/pages/routine?need=sensitive", []),
        ("Starter sets", "c:routine-starter-sets", []),
    ]),
    ("1. Cleanse", "c:routine-cleanse", [
        ("First cleanse", "c:routine-first-cleanse", []),
        ("Second cleanse", "c:routine-second-cleanse", []),
        ("Shop all Cleanse", "c:routine-cleanse", []),
    ]),
    ("2. Tone", "c:routine-tone", [
        ("Toners", "c:routine-toners", []),
        ("Toner pads", "c:routine-toner-pads", []),
        ("Mists", "c:mists", []),
        ("Essences", "c:routine-essence", []),
        ("Shop all Tone", "c:routine-tone", []),
    ]),
    ("3. Treat", "c:routine-treat", [
        ("Serums & ampoules", "c:routine-serums", []),
        ("Eye care", "c:routine-eye-care", []),
        ("Spot care", "c:routine-spot-care", []),
        ("Shop all Treat", "c:routine-treat", []),
    ]),
    ("4. Moisturise", "c:routine-moisturise", [
        ("Creams", "c:routine-creams", []),
        ("Lotions & emulsions", "c:routine-lotions", []),
        ("Lip care", "c:routine-lip-care", []),
        ("Sleeping masks (night)", "c:routine-sleeping-masks", []),
        ("Shop all Moisturise", "c:routine-moisturise", []),
    ]),
    ("5. Protect", "c:routine-protect", [
        ("Sun cream", "c:routine-sun-cream", []),
        ("Sun sticks", "c:routine-sun-sticks", []),
        ("Sun cushions", "c:sun-cushion", []),
        ("Makeup with SPF", "c:makeup-with-spf", []),
        ("Shop all Protect", "c:routine-protect", []),
    ]),
    ("+ Weekly care", "c:weekly-care", [
        ("Sheet masks", "c:weekly-sheet-masks", []),
        ("Wash-off masks", "c:weekly-wash-off-masks", []),
        ("Peels & scrubs", "c:weekly-peels-scrubs", []),
        ("Patches", "c:weekly-patches", []),
        ("Shop all Weekly care", "c:weekly-care", []),
    ]),
    ("Makeup: face", "c:makeup-all", [
        ("Primers", "c:makeup-prep", []),
        ("Cushions & foundations", "c:makeup-base", []),
        ("Concealers & powders", "c:makeup-conceal-set", []),
    ]),
    ("Makeup: colour", "c:makeup-all", [
        ("Cheeks", "c:makeup-cheeks", []),
        ("Eyes & brows", "c:makeup-eyes-brows", []),
        ("Lips", "c:makeup-lips", []),
        ("Shop all Makeup", "c:makeup-all", []),
    ]),
    ("Hair & body", "c:hair-body", [
        ("Hair care & styling", "c:hair-body-hair", []),
        ("Body & hands", "c:hair-body-body-hands", []),
        ("Fragrance", "c:fragrance", []),
        ("Nails", "c:nails", []),
    ]),
    ("Also", "k:collections", [
        ("Oral care", "c:oral-care", []),
        ("Tools & accessories", "c:also-tools", []),
        ("Inner beauty", "c:inner-beauty", []),
        ("Colour lenses", "c:color-lenses", []),
    ]),
]


def load_ids(path):
    d = json.load(open(path))["data"]
    cols, pages = {}, {}
    for k, v in d.items():
        if k.startswith("c") and v:
            cols[v["handle"]] = v["id"]
    for n in d.get("pg", {}).get("nodes", []):
        pages[n["handle"]] = n["id"]
    return cols, pages


def link(spec, cols, pages):
    kind, val = spec.split(":", 1)
    if kind == "c":
        return {"type": "COLLECTION", "resourceId": cols[val]}
    if kind == "p":
        return {"type": "PAGE", "resourceId": pages[val]}
    if kind == "k":
        return {"type": "COLLECTIONS", "url": "/collections"}
    return {"type": "HTTP", "url": val}


def keep(item):
    """An existing item exactly as read: id, title, type, url or resourceId, tags, children."""
    o = {"id": item["id"], "title": item["title"], "type": item["type"], "tags": item.get("tags") or []}
    if item.get("resourceId"):
        o["resourceId"] = item["resourceId"]
    else:
        o["url"] = item["url"]
    o["items"] = [keep(c) for c in (item.get("items") or [])]
    return o


def build(menu, cols, pages):
    out = []
    for top in menu["items"]:
        if top["title"] == "Routine":
            continue  # re-running: the Routine item is rebuilt below
        if top["title"] == "Shop":
            shop = keep(top)
            shop["items"] = [dict(title=t, **link(l, cols, pages), items=[dict(title=ct, **link(cl, cols, pages), items=[]) for ct, cl, _ in ch])
                             for t, l, ch in SHOP]
            out.append(shop)
            out.append(dict(title="Routine", **link("p:" + ROUTINE_PAGE, cols, pages), items=[]))
        else:
            out.append(keep(top))
    return {"id": menu["id"], "title": menu["title"], "handle": menu["handle"], "items": out}


def flat(items, path=()):
    for i in items:
        p = path + (i["title"],)
        yield p, i
        yield from flat(i.get("items") or [], p)


def verify(before, after, payload):
    errs = []
    b_tops = {t["title"]: t for t in before["items"]}
    a_tops = {t["title"]: t for t in after["items"]}
    want_order = [t["title"] for t in payload["items"]]
    if [t["title"] for t in after["items"]] != want_order:
        errs.append(("top-level order", [t["title"] for t in after["items"]], want_order))
    # 1. every item outside Shop / Routine: same id, title, type, url, resourceId, tags, children, in order
    for title, bt in b_tops.items():
        if title in ("Shop", "Routine"):
            continue
        at = a_tops.get(title)
        if at is None:
            errs.append(("missing top-level", title)); continue
        bf = [(p, i["id"], i["type"], i.get("url"), i.get("resourceId"), tuple(i.get("tags") or [])) for p, i in flat([bt])]
        af = [(p, i["id"], i["type"], i.get("url"), i.get("resourceId"), tuple(i.get("tags") or [])) for p, i in flat([at])]
        if bf != af:
            errs.append(("changed outside Shop", title, [x for x in bf if x not in af][:3], [x for x in af if x not in bf][:3]))
    # 2. Shop item itself unchanged, children as planned
    bs, as_ = b_tops["Shop"], a_tops.get("Shop")
    for k in ("id", "type", "url", "resourceId"):
        if bs.get(k) != as_.get(k):
            errs.append(("Shop item changed", k, bs.get(k), as_.get(k)))
    ps = [t for t in payload["items"] if t["title"] == "Shop"][0]
    got = [(p, i["type"], i.get("resourceId"), i.get("url") if i["type"] in ("HTTP", "COLLECTIONS") else None) for p, i in flat(as_["items"])]
    exp = [(p, i["type"], i.get("resourceId"), i.get("url")) for p, i in flat(ps["items"])]
    if got != exp:
        errs.append(("Shop children differ", [x for x in exp if x not in got][:5], [x for x in got if x not in exp][:5]))
    r = a_tops.get("Routine")
    pr = [t for t in payload["items"] if t["title"] == "Routine"][0]
    if not r or r["type"] != "PAGE" or r.get("resourceId") != pr["resourceId"]:
        errs.append(("Routine item", r))
    n_b = sum(1 for _ in flat(before["items"]))
    n_a = sum(1 for _ in flat(after["items"]))
    print("items before:", n_b, "after:", n_a, "| top-level after:", [t["title"] for t in after["items"]])
    print("checked unchanged:", sum(1 for t in b_tops if t not in ("Shop", "Routine")), "top-level items with",
          sum(1 for t, bt in b_tops.items() if t not in ("Shop", "Routine") for _ in flat([bt])), "items")
    print("errors:", len(errs))
    for e in errs:
        print("  ", e)
    return not errs


def menu_of(path):
    d = json.load(open(path))
    return d["data"]["menu"] if "data" in d else d


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "payload":
        cols, pages = load_ids(sys.argv[3])
        print(json.dumps(build(menu_of(sys.argv[2]), cols, pages), ensure_ascii=False, indent=1))
    elif mode == "verify":
        sys.exit(0 if verify(menu_of(sys.argv[2]), menu_of(sys.argv[3]), json.load(open(sys.argv[4]))) else 1)
