#!/usr/bin/env python3
"""Process one saved page of the Shopify products query for the ingredient audit.

Usage:
  process_page.py PAGE.json [--override ID_SUFFIX=status ...]   append page, update state, git commit
  process_page.py --fix ID_SUFFIX=status [...]                   re-status lines already written

PAGE.json is the raw tool output ({"data": {"products": {"nodes": [...], "pageInfo": {...}}}}).
Ingredient text is copied mechanically from that file; nothing is retyped.
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(HERE, "parsed", "products.jsonl")
STATE = os.path.join(HERE, "state.json")

HEADER = re.compile(r"^\s*full\s+ingredients\s*:?\s*", re.I)
PROSE_WORDS = re.compile(
    r"\b(helps?|skin|provides?|your|that|with|which|moistur\w*|benefits?|features?|gently|"
    r"soothing|hydrat\w*|protects?|formula|is|are|for|the|and|to)\b", re.I)


def split_list(text):
    """Split on commas outside parentheses/brackets and not between digits; also on line breaks."""
    items, buf, depth = [], [], 0
    n = len(text)
    for i, ch in enumerate(text):
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch in "\r\n":
            items.append("".join(buf)); buf = []; depth = 0
            continue
        if ch == "," and depth == 0:
            prev = text[i - 1] if i > 0 else ""
            nxt = text[i + 1] if i + 1 < n else ""
            if not (prev.isdigit() and nxt.isdigit()):
                items.append("".join(buf)); buf = []
                continue
        buf.append(ch)
    items.append("".join(buf))
    return [s.strip() for s in items if s.strip()]


def resplit_unbalanced(items):
    """An unclosed '(' can swallow the rest of a line; re-split such runaway items on commas."""
    out = []
    for it in items:
        if len(it) > 120 and "," in it and it.count("(") + it.count("[") > it.count(")") + it.count("]"):
            for part in re.split(r"(?<!\d),|,(?!\d)", it):
                if part.strip():
                    out.append(part.strip())
        else:
            out.append(it)
    return out


def is_prose(item):
    words = item.split()
    if len(item) > 100 or len(words) > 8:
        return True
    return len(words) >= 5 and len(PROSE_WORDS.findall(item)) >= 2


def parse(raw):
    if raw is None or not raw.strip():
        return "missing", []
    body = HEADER.sub("", raw, count=1)
    if not body.strip():
        return "missing", []
    items = resplit_unbalanced(split_list(body))
    if not items:
        return "unparseable", []
    prose = sum(1 for it in items if is_prose(it))
    key_header = re.match(r"^\s*key\s+ingredients", raw, re.I) is not None
    if key_header or len(items) < 3 or prose / len(items) > 0.3:
        return "unparseable", []
    return "ok", items


def brand_of(title):
    m = re.match(r"\s*\[([^\]]*)\]", title or "")
    return m.group(1).strip() if m else ""


def load_lines():
    if not os.path.exists(OUT):
        return []
    with open(OUT, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write_lines(rows):
    with open(OUT, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def apply_overrides(rows, overrides):
    hit = 0
    for r in rows:
        suffix = r["id"].rsplit("/", 1)[-1]
        if suffix in overrides:
            st = overrides[suffix]
            r["status"] = st
            if st == "ok":
                body = HEADER.sub("", r["raw"], count=1)
                r["ingredients"] = resplit_unbalanced(split_list(body))
            else:
                r["ingredients"] = []
            hit += 1
    return hit


def git(*a):
    subprocess.run(["git", "-C", REPO, *a], check=True)


def main():
    args = sys.argv[1:]
    overrides = {}
    files = []
    fix = False
    i = 0
    while i < len(args):
        if args[i] == "--fix":
            fix = True
        elif args[i] == "--override":
            pass
        elif "=" in args[i] and not os.path.exists(args[i]):
            k, v = args[i].split("=", 1)
            assert v in ("ok", "missing", "unparseable"), v
            overrides[k] = v
        else:
            files.append(args[i])
        i += 1

    if fix:
        rows = load_lines()
        n = apply_overrides(rows, overrides)
        assert n == len(overrides), f"only {n} of {len(overrides)} ids found"
        write_lines(rows)
        git("add", OUT)
        git("commit", "-q", "-m", f"Ingredient audit: re-status {n} product(s) after review")
        print(f"fixed {n}")
        return

    (path,) = files
    with open(path, encoding="utf-8") as f:
        page = json.load(f)["data"]["products"]
    state = {"cursor": None, "products_done": 0, "finished": False}
    if os.path.exists(STATE):
        with open(STATE) as f:
            state = json.load(f)
    assert not state["finished"], "audit already finished"

    existing = load_lines()
    seen = {r["id"] for r in existing}
    new = []
    for n in page["nodes"]:
        assert n["id"] not in seen, f"duplicate product {n['id']} - page already processed?"
        seen.add(n["id"])
        raw = n["ingredients"]["value"] if n.get("ingredients") else None
        status, items = parse(raw)
        new.append({"id": n["id"], "handle": n["handle"], "brand": brand_of(n["title"]),
                    "tags": n["tags"], "status": status, "raw": raw, "ingredients": items})
    apply_overrides(new, overrides)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "a", encoding="utf-8") as f:
        for r in new:
            line = json.dumps(r, ensure_ascii=False)
            json.loads(line)
            f.write(line + "\n")
    # validate whole file
    total = len(load_lines())

    state["cursor"] = page["pageInfo"]["endCursor"]
    state["products_done"] = total
    if not page["pageInfo"]["hasNextPage"]:
        state["page_exhausted"] = True
    with open(STATE, "w") as f:
        json.dump(state, f)
        f.write("\n")
    git("add", OUT, STATE)
    git("commit", "-q", "-m", f"Ingredient audit: products {total - len(new) + 1}-{total}")

    # review table: anything that is not a clean, ordinary list
    for r in new:
        its = r["ingredients"]
        longest = max((len(x) for x in its), default=0)
        raw = r["raw"] or ""
        noheader = bool(raw) and not HEADER.match(raw)
        if r["status"] != "ok" or longest > 80 or len(its) < 6 or noheader and False:
            snippet = HEADER.sub("", raw, count=1)[:150].replace("\n", "\\n")
            print(f"{r['id'].rsplit('/',1)[-1]}\t{r['status']}\tn={len(its)}\tmax={longest}\t{snippet}")
    from collections import Counter
    print("page:", dict(Counter(r["status"] for r in new)), "total:", total,
          "hasNextPage:", page["pageInfo"]["hasNextPage"])
    print("cursor:", state["cursor"])


if __name__ == "__main__":
    main()
