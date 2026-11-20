"""gid -> ingredient name map -> filters/ingredients.json"""
import json, os, sys
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H,"..","about"))
from brands_list import gql
m={}; a=None
while True:
    d=gql('query($a:String){metaobjects(type:"ingredient",first:250,after:$a){pageInfo{hasNextPage endCursor} nodes{id displayName}}}',{"a":a})["data"]["metaobjects"]
    m.update({n["id"]:n["displayName"] for n in d["nodes"]})
    if not d["pageInfo"]["hasNextPage"]: break
    a=d["pageInfo"]["endCursor"]
json.dump(m,open(os.path.join(H,"ingredients.json"),"w"),ensure_ascii=False); print(len(m))
