"""Fetch all products (id, title, vendor, productType, tags, beauty metafields) -> filters/products.json"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "about"))
from brands_list import gql
out=[]; a=None
Q='''query($a:String){products(first:250,after:$a){pageInfo{hasNextPage endCursor} nodes{id title vendor productType status tags
 metafields(first:30,namespace:"beauty"){nodes{key type value}}}}}'''
while True:
    r=gql(Q,{"a":a})
    if "errors" in r: print(r); break
    d=r["data"]["products"]
    for n in d["nodes"]:
        n["mf"]={m["key"]:m["value"] for m in n.pop("metafields")["nodes"]}; out.append(n)
    if not d["pageInfo"]["hasNextPage"]: break
    a=d["pageInfo"]["endCursor"]
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"products.json"),"w"),ensure_ascii=False)
print(len(out))
