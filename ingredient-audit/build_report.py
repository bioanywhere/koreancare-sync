#!/usr/bin/env python3
"""Build ingredient_counts.tsv and REPORT.md from parsed/products.jsonl.

Every number in REPORT.md is computed here. Nothing is normalised: names are only
compared case-insensitively with whitespace collapsed, as the brief asks.
"""
import json, os, re, statistics, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_page as pp  # same splitting / prose rules that produced the data

SRC = os.path.join(HERE, "parsed", "products.jsonl")
TSV = os.path.join(HERE, "ingredient_counts.tsv")
REPORT = os.path.join(HERE, "REPORT.md")


def key(name):
    return re.sub(r"\s+", " ", name).strip().casefold()


def loose(name):
    return re.sub(r"[^0-9a-z]+", "", name.casefold())


def md(s):
    s = re.sub(r"\s+", " ", s).strip()
    return s.replace("|", "\\|").replace("`", "'")


def clip(s, n=140):
    s = md(s)
    return s if len(s) <= n else s[: n - 1] + "…"


rows = [json.loads(l) for l in open(SRC, encoding="utf-8") if l.strip()]
total = len(rows)
assert len({r["id"] for r in rows}) == total, "duplicate product ids"
status = Counter(r["status"] for r in rows)
ok = [r for r in rows if r["status"] == "ok"]

# ---- ingredient counts -------------------------------------------------
prod_count = Counter()          # key -> number of products
spellings = defaultdict(Counter)  # key -> original spellings
for r in ok:
    seen = set()
    for it in r["ingredients"]:
        k = key(it)
        spellings[k][re.sub(r"\s+", " ", it).strip()] += 1
        if k not in seen:
            seen.add(k)
            prod_count[k] += 1
display = {k: c.most_common(1)[0][0] for k, c in spellings.items()}
ranked = sorted(prod_count.items(), key=lambda kv: (-kv[1], kv[0]))
with open(TSV, "w", encoding="utf-8") as f:
    f.write("ingredient\tproducts\n")
    for k, n in ranked:
        f.write(f"{display[k].replace(chr(9), ' ')}\t{n}\n")
distinct = len(ranked)
singletons = sum(1 for _, n in ranked if n == 1)

lengths = [len(r["ingredients"]) for r in ok]
total_entries = sum(lengths)

# ---- why things are unparseable (re-derived from the raw text) -----------
def reasons(raw):
    body = pp.HEADER.sub("", raw, count=1)
    items = pp.resplit_unbalanced(pp.split_list(body))
    out = []
    if re.match(r"^\s*key\s+ingredients", raw, re.I):
        out.append("key")
    if len(items) < 3:
        out.append("few")
    if items and sum(1 for i in items if pp.is_prose(i)) / len(items) > 0.3:
        out.append("prose")
    return out, items, body

unp = [r for r in rows if r["status"] == "unparseable"]
unp_reason = Counter()
unp_nocomma = 0
unp_examples = defaultdict(list)
for r in unp:
    rs, items, body = reasons(r["raw"])
    if "key" in rs:
        label = "starts with a \"Key Ingredients\" header"
    elif "few" in rs and "," not in body:
        label = "no commas at all (fewer than three entries)"
    elif "few" in rs:
        label = "fewer than three entries"
    elif "prose" in rs:
        label = "more than 30% of entries look like prose"
    else:
        label = "set by hand"
    unp_reason[label] += 1
    if "," not in body:
        unp_nocomma += 1
    if len(unp_examples[label]) < 3:
        unp_examples[label].append((r["handle"], body))
# of the no-comma texts, how many look like a real list written with spaces only
nocomma_long = sum(1 for r in unp
                   if "," not in pp.HEADER.sub("", r["raw"], count=1)
                   and len(pp.HEADER.sub("", r["raw"], count=1).split()) >= 15
                   and not pp.PROSE_WORDS.search(pp.HEADER.sub("", r["raw"], count=1)))

manual_ok = [r for r in ok if pp.parse(r["raw"])[0] != "ok"]
manual_other = [r for r in rows if r["status"] != "ok" and pp.parse(r["raw"])[0] != r["status"]]

# ---- noise inside "ok" lists ----------------------------------------------
def entry_flags(it):
    f = set()
    if len(it) > 80:
        f.add("long")
    if pp.is_prose(it):
        f.add("prose")
    if re.search(r"\d", it) and "%" in it:
        f.add("pct")
    return f

prose_products = long_products = 0
prose_entries = long_entries = 0
prose_examples = []
for r in ok:
    p = [i for i in r["ingredients"] if pp.is_prose(i)]
    l = [i for i in r["ingredients"] if len(i) > 80]
    prose_entries += len(p); long_entries += len(l)
    prose_products += bool(p); long_products += bool(l)
    if p and len(prose_examples) < 8:
        prose_examples.append((r["handle"], p[0]))
sales_products = sum(1 for r in ok if any(key(i).startswith("sales restriction") for i in r["ingredients"]))
keyingr_in_ok = sum(1 for r in ok if re.search(r"key\s+ingredients", r["raw"], re.I))
noheader_ok = sum(1 for r in ok if not pp.HEADER.match(r["raw"]))

# line breaks: lines that became a single entry on their own (labels, headings, sentences)
multiline_products = 0
lone_line_entries = 0
lone_line_products = 0
lone_counter = Counter()
for r in ok:
    body = pp.HEADER.sub("", r["raw"], count=1)
    lines = [x.strip() for x in re.split(r"[\r\n]+", body) if x.strip()]
    if len(lines) > 1:
        multiline_products += 1
        lone = [x for x in lines if "," not in x]
        if lone:
            lone_line_products += 1
            lone_line_entries += len(lone)
            for x in lone:
                lone_counter[re.sub(r"\s+", " ", x)] += 1
short_lone = Counter({k: v for k, v in lone_counter.items() if len(k) <= 40})

# repeated names inside one product (several shade/variant lists in one text)
repeat_products = sum(1 for r in ok
                      if len({key(i) for i in r["ingredients"]}) < len(r["ingredients"]))

# ---- duplicates and messy names -------------------------------------------
case_groups = [(k, c) for k, c in spellings.items() if len(c) > 1]
case_groups.sort(key=lambda kc: -prod_count[kc[0]])
loose_groups = defaultdict(list)
for k in prod_count:
    lk = loose(k)
    if lk:
        loose_groups[lk].append(k)
punct_groups = [sorted(v, key=lambda k: -prod_count[k]) for v in loose_groups.values() if len(v) > 1]
punct_groups.sort(key=lambda v: -sum(prod_count[k] for k in v))

water = [(k, n) for k, n in ranked if re.search(r"\b(water|aqua|eau)\b", k)]
plain_water = [(k, n) for k, n in water if not re.search(r"[a-z]", re.sub(r"\b(water|aqua|eau|purified|deionized|distilled)\b", "", k))]
long_names = [(k, n) for k, n in ranked if len(k) > 80]
pct_names = [(k, n) for k, n in ranked if re.search(r"\d", k) and "%" in k]
prose_names = [(k, n) for k, n in ranked if pp.is_prose(display[k])]
colon_names = [(k, n) for k, n in ranked if ":" in k and not re.search(r"ci\s*\d+\s*:\s*\d", k)]


def breakdown(st, field):
    c = Counter()
    for r in rows:
        if r["status"] != st:
            continue
        if field == "tags":
            for t in (r["tags"] or ["(no tag)"]):
                c[t] += 1
        else:
            c[r["brand"] or "(no brand in title)"] += 1
    return c


def totals(field):
    c = Counter()
    for r in rows:
        if field == "tags":
            for t in (r["tags"] or ["(no tag)"]):
                c[t] += 1
        else:
            c[r["brand"] or "(no brand in title)"] += 1
    return c


def table(counter, allc, n=15):
    out = ["| | Products | Out of |", "|---|---:|---:|"]
    for k, v in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:n]:
        out.append(f"| {md(k)} | {v} | {allc[k]} |")
    return "\n".join(out)


def pct(n, d=None):
    d = total if d is None else d
    return f"{100 * n / d:.1f}%" if d else "0%"


tag_tot, brand_tot = totals("tags"), totals("brand")
_bc = defaultdict(set)
for b in brand_tot:
    _bc[b.casefold()].add(b)
brand_case = sorted((v for v in _bc.values() if len(v) > 1), key=lambda v: -sum(brand_tot[b] for b in v))
L = []
A = L.append
A("# Ingredient audit: what the store's ingredient data looks like")
A("")
A("This is a read-only audit. Nothing in the Shopify store was changed. Every number below was "
  "computed by `build_report.py` from `parsed/products.jsonl`.")
A("")
A("## How to read this report")
A("")
A("- The ingredient text of every product was fetched from Shopify and split into names by a "
  "script (`process_page.py`) written and run by an AI assistant. The text was copied by the "
  "script, not retyped, so spelling is the supplier's. The splitting can still be wrong: "
  "the script cuts at commas and line breaks and does not understand the text.")
A("- **No names were normalised.** Nothing was corrected, translated or merged. Two names count "
  "as the same only if they differ in upper/lower case or spacing.")
A("- **\"Usable list\" means the script could split the text, not that the list is clean.** "
  "See \"Limits of the usable lists\" below before relying on the counts.")
A(f"- During the first 400 products the rows the script flagged were reviewed and four were set to usable "
  f"by hand. The other {total - 400} products were classified by the script's rules alone, with no "
  "individual review.")
A("")
A("## Summary")
A("")
A(f"- Products read: **{total}**")
A(f"- Usable ingredient list: **{status['ok']}** ({pct(status['ok'])})")
A(f"- No ingredient text at all (missing): **{status['missing']}** ({pct(status['missing'])})")
A(f"- Text present but not a splittable list (unparseable): **{status['unparseable']}** ({pct(status['unparseable'])})")
A(f"- Distinct ingredient names across usable lists: **{distinct}**")
A(f"- Names that appear in only one product: **{singletons}** ({pct(singletons, distinct)} of all names)")
A(f"- Entries per usable list: min **{min(lengths)}**, median **{statistics.median(lengths):g}**, max **{max(lengths)}** "
  "(the shortest are hand-set exceptions; the longest hold many lists in one text)")
A("")
A("The full name list with counts is in `ingredient_counts.tsv`.")
A("")
A("## Limits of the usable lists")
A("")
A(f"- **Marketing or usage prose is mixed into many usable lists.** {prose_products} usable products "
  f"({pct(prose_products, status['ok'])}) have at least one entry that looks like prose or a run-on rather than a "
  f"single name: over 100 characters, more than 8 words, or several everyday words ({prose_entries} such entries). {long_products} usable products have at least one entry over 80 characters "
  f"({long_entries} entries). {keyingr_in_ok} usable products carry a \"Key Ingredients\" paragraph inside the same text. "
  "These fragments are in the ingredient arrays and are counted as names. The detection is a word-pattern "
  "check: it misses short fragments and also catches some long genuine names, so treat the figures as rough.")
A(f"- **Non-ingredient lines are counted as names.** The heading \"Key Ingredients\" is itself an entry in "
  f"{prod_count.get('key ingredients', 0)} products, and {sales_products} products have a "
  "\"Sales restriction: ...\" line stored as an entry.")
if prose_examples:
    A("")
    A("  Examples of entries stored as \"ingredients\":")
    for h, e in prose_examples[:6]:
        A(f"  - `{md(h)}`: \"{clip(e, 160)}\"")
A(f"- **The script also splits on line breaks, so labels become entries.** {multiline_products} usable products have "
  f"text on more than one line. In {lone_line_products} of them at least one whole line has no comma and so became a "
  f"single entry ({lone_line_entries} such entries): shade names, section headings, sentences, or a real "
  "single ingredient. The script cannot tell these apart.")
if short_lone:
    A("")
    A("  Most frequent short lines that became entries:")
    for k, v in short_lone.most_common(12):
        A(f"  - \"{clip(k, 60)}\" ({v} products)")
A(f"- **Several lists in one text.** {repeat_products} usable products repeat at least one name, usually because the "
  "text holds one list per shade or per item in a set. Counts in this report are per product, so repeats inside one "
  "product count once.")
A(f"- {noheader_ok} usable products do not start with the \"Full Ingredients\" header.")
A("")
A("## How \"unparseable\" was decided")
A("")
A("A text was marked unparseable when it starts with a \"Key Ingredients\" header, when it splits into fewer than "
  "three entries, or when more than 30% of its entries look like prose. Texts without commas fall under the "
  "second rule.")
A("")
A("| Reason | Products |")
A("|---|---:|")
for k, v in unp_reason.most_common():
    A(f"| {k} | {v} |")
A("")
A(f"- {unp_nocomma} unparseable texts contain no comma at all. At least {nocomma_long} of those are long runs of names "
  "separated only by spaces: they are probably real ingredient lists that this audit could not split, so the "
  "unparseable group contains recoverable data.")
A(f"- Lists with fewer than three entries are also in this group, so some short but genuine lists "
  "(one or two ingredients) are counted as unparseable.")
A(f"- Manual exceptions: {len(manual_ok)} products that the rules would have marked unparseable were set to usable "
  "by hand during the first 400 products:")
for r in manual_ok:
    A(f"  - `{md(r['handle'])}` ({len(r['ingredients'])} entries)")
if manual_other:
    A(f"- {len(manual_other)} products carry a non-usable status that differs from what the rules give:")
    for r in manual_other:
        A(f"  - `{md(r['handle'])}`: {r['status']}")
A("")
A("Examples per reason (start of the text):")
for label, ex in unp_examples.items():
    A(f"- {label}:")
    for h, b in ex[:2]:
        A(f"  - `{md(h)}`: \"{clip(b, 150)}\"")
A("")
A(f"Brand names are taken from the square brackets in the product title and are not normalised either: "
  f"{len(brand_case)} brands appear under more than one capitalisation (for example "
  + "; ".join(" / ".join(sorted(v)) for v in brand_case[:3]) + "), and they are listed separately below.")
A("")
A("## Missing ingredient text")
A("")
A(f"{status['missing']} products have no ingredient text. \"Out of\" is the number of products with that tag or brand. "
  "A product can have several tags.")
A("")
A("### By tag (top 15)")
A("")
A(table(breakdown("missing", "tags"), tag_tot))
A("")
A("### By brand (top 15)")
A("")
A(table(breakdown("missing", "brand"), brand_tot))
A("")
A("## Unparseable ingredient text")
A("")
A("### By tag (top 15)")
A("")
A(table(breakdown("unparseable", "tags"), tag_tot))
A("")
A("### By brand (top 15)")
A("")
A(table(breakdown("unparseable", "brand"), brand_tot))
A("")
A("## The 40 most common ingredients")
A("")
A("| # | Name (most frequent spelling) | Products |")
A("|---:|---|---:|")
for i, (k, n) in enumerate(ranked[:40], 1):
    A(f"| {i} | {md(display[k])} | {n} |")
A("")
A("## Likely duplicates and messy names")
A("")
A("All examples below were found mechanically. None were fixed.")
A("")
A(f"### Same name, different capitalisation: {len(case_groups)} names")
A("")
A("These are already counted as one name. Examples:")
A("")
for k, c in case_groups[:12]:
    A("- " + " / ".join(f"\"{md(s)}\" ({n})" for s, n in c.most_common(4)))
A("")
A(f"### Same letters, different punctuation or spacing: {len(punct_groups)} groups covering "
  f"{sum(len(g) for g in punct_groups)} names")
A("")
A("These are counted as separate names. Examples (products in brackets):")
A("")
for g in punct_groups[:20]:
    A("- " + " / ".join(f"\"{md(display[k])}\" ({prod_count[k]})" for k in g[:5]))
A("")
A(f"### Names containing Water, Aqua or Eau: {len(water)} names")
A("")
A(f"{len(plain_water)} of them are plain water under different labels:")
A("")
for k, n in plain_water[:25]:
    A(f"- \"{md(display[k])}\" ({n})")
A("")
A("Other frequent names containing these words (mostly real, separate ingredients such as flower waters):")
A("")
pw = {k for k, _ in plain_water}
for k, n in [x for x in water if x[0] not in pw][:15]:
    A(f"- \"{clip(display[k], 100)}\" ({n})")
A("")
A(f"### Entries over 80 characters: {len(long_names)} names")
A("")
for k, n in long_names[:10]:
    A(f"- \"{clip(display[k], 170)}\" ({n})")
A("")
A(f"### Entries with digits and \"%\": {len(pct_names)} names")
A("")
for k, n in pct_names[:15]:
    A(f"- \"{clip(display[k], 110)}\" ({n})")
A("")
A(f"### Entries that look like marketing text: {len(prose_names)} names")
A("")
A("Found with the same word-pattern check the splitting script uses (long entries, or entries with several "
  "everyday words such as \"helps\", \"skin\", \"for\").")
A("")
for k, n in prose_names[:12]:
    A(f"- \"{clip(display[k], 170)}\" ({n})")
A("")
A(f"### Entries containing a colon (labels, \"name : description\"): {len(colon_names)} names")
A("")
for k, n in colon_names[:12]:
    A(f"- \"{clip(display[k], 130)}\" ({n})")
A("")
A("## What this means for the ingredient database")
A("")
A(f"- {status['missing'] + status['unparseable']} products ({pct(status['missing'] + status['unparseable'])}) need "
  "ingredient text sourced or re-entered before they can be structured.")
A(f"- The {distinct} distinct names overstate the real number of ingredients: {singletons} appear once, and many of "
  "those are misspellings, machine translations, prose fragments or labels.")
A("- A normalisation step (case, punctuation, water synonyms, known misspellings) and a filter for prose and "
  "labels are needed before the names can be used as a reference list.")
A("")

with open(REPORT, "w", encoding="utf-8") as f:
    f.write("\n".join(L))

print(json.dumps({"total": total, "status": dict(status), "distinct": distinct, "singletons": singletons,
                  "len": [min(lengths), statistics.median(lengths), max(lengths)],
                  "prose_products": prose_products, "lone_line_products": lone_line_products,
                  "unp_reason": dict(unp_reason), "manual_ok": len(manual_ok),
                  "manual_other": len(manual_other), "nocomma": unp_nocomma, "nocomma_long": nocomma_long}))
