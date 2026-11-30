"""Read-only: fetch product titles of given collection handles from the store Admin API. Usage: python3 store_titles.py h1 h2 ..."""
import json,sys,urllib.request
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "ingredient-audit", "normalized", "load"))
import shopify_api as _sa   # fresh 24-hour token from the app's client credentials (KC_SHOPIFY_CLIENT_SECRET)
def _hdr():
    _sa._fresh_token()
    return {"Content-Type": "application/json", "X-Shopify-Access-Token": _sa.HEADERS["X-Shopify-Access-Token"]}
def gql(q):
    r=urllib.request.Request("https://vhy00t-a5.myshopify.com/admin/api/2025-10/graphql.json",data=json.dumps({"query":q}).encode(),headers=_hdr())
    return json.load(urllib.request.urlopen(r,timeout=60))
for h in sys.argv[1:]:
    d=gql('{collectionByHandle(handle:"%s"){products(first:15){nodes{title productType}}}}'%h)
    c=d["data"]["collectionByHandle"]
    print("==",h); [print("  ",n["title"],"|",n["productType"]) for n in (c["products"]["nodes"] if c else [])]
