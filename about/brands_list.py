"""Brand list = smart collections whose rules are 'title starts with [Brand]'. Writes brands.json."""
import json,urllib.request
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "ingredient-audit", "normalized", "load"))
import shopify_api as _sa   # fresh 24-hour token from the app's client credentials (KC_SHOPIFY_CLIENT_SECRET)
def _hdr():
    _sa._fresh_token()
    return {"Content-Type": "application/json", "X-Shopify-Access-Token": _sa.HEADERS["X-Shopify-Access-Token"]}
def gql(q,v=None):
    r=urllib.request.Request("https://vhy00t-a5.myshopify.com/admin/api/2025-10/graphql.json",data=json.dumps({"query":q,"variables":v or {}}).encode(),headers=_hdr())
    return json.load(urllib.request.urlopen(r))
if __name__=="__main__":
    out=[]; after=None
    while True:
        d=gql('query($a:String){collections(first:100,after:$a){pageInfo{hasNextPage endCursor} nodes{id handle title productsCount{count} ruleSet{rules{column relation condition}}}}}',{"a":after})["data"]["collections"]
        for n in d["nodes"]:
            rs=(n["ruleSet"] or {}).get("rules") or []
            if rs and all(r["column"]=="TITLE" and r["relation"]=="STARTS_WITH" and r["condition"].startswith("[") for r in rs):
                out.append({"brand":n["title"],"handle":n["handle"],"id":n["id"],"products":n["productsCount"]["count"],"prefixes":[r["condition"] for r in rs]})
        if not d["pageInfo"]["hasNextPage"]: break
        after=d["pageInfo"]["endCursor"]
    out.sort(key=lambda o:-o["products"])
    json.dump(out,open("brands.json","w"),indent=1,ensure_ascii=False)
    print(len(out), sum(o["products"] for o in out), sum(1 for o in out if o["products"]==0))
    print(", ".join(f'{o["brand"]}({o["products"]})' for o in out))
