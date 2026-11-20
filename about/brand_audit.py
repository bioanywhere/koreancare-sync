"""Audit: every [Brand] prefix on ACTIVE products vs. brand collections (rules TITLE STARTS_WITH "[...]")."""
import json, re, collections
from brands_list import gql
pref = collections.Counter(); after = None
while True:
    d = gql('query($a:String){products(first:250,after:$a,query:"status:active"){pageInfo{hasNextPage endCursor} nodes{title}}}', {"a": after})["data"]["products"]
    for n in d["nodes"]:
        m = re.match(r"\s*(\[[^\]]+\])", n["title"]); pref[m.group(1) if m else "(no prefix)"] += 1
    if not d["pageInfo"]["hasNextPage"]: break
    after = d["pageInfo"]["endCursor"]
cols = []; after = None
while True:
    d = gql('query($a:String){collections(first:100,after:$a){pageInfo{hasNextPage endCursor} nodes{handle title productsCount{count} ruleSet{rules{column relation condition}}}}}', {"a": after})["data"]["collections"]
    cols += d["nodes"]
    if not d["pageInfo"]["hasNextPage"]: break
    after = d["pageInfo"]["endCursor"]
covered = {}
for c in cols:
    for r in ((c["ruleSet"] or {}).get("rules") or []):
        if r["column"] == "TITLE" and r["relation"] == "STARTS_WITH" and r["condition"].startswith("["):
            covered[r["condition"].lower()] = c["handle"]
missing = [(p, n) for p, n in pref.most_common() if p.lower() not in covered]
json.dump({"prefixes": pref, "missing": missing}, open("brand_audit.json", "w"), indent=1, ensure_ascii=False)
print("active products:", sum(pref.values()), "prefixes:", len(pref), "brand collections:", len(set(covered.values())))
print("prefixes with no brand collection:", len(missing), "products:", sum(n for _, n in missing))
for p, n in missing: print(" ", n, p)
