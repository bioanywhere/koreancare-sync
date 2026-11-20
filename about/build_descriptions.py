"""Merge research/chunk*.json into brand_descriptions.json (order = brands.json) and research/conflicts.json."""
import json,glob
EX={'bts','blackpink','stray-kids','ive','enhypen','tomorrow-x-together'}
brands=json.load(open('brands.json'))
order=[(b['handle'],b['brand']) for b in brands if b['products']>0 and b['handle'] not in EX]
if 'abib' not in [h for h,_ in order]: order.append(('abib','Abib'))
rec={}
for f in sorted(glob.glob('research/chunk*.json')):
    for x in json.load(open(f)): rec[x['handle']]=x
out=[];notes=[]
for h,name in order:
    x=rec[h]
    out.append({"handle":h,"brand":name,"founded":x["founded"],"parent":x["parent"],"country":x.get("country","Korea"),
                "specialization":x["specialization"],"tagline":x["tagline"],"description":x["description"],
                "sources":x["sources"],"confidence":x["confidence"]})
    if x.get("conflict") or x.get("note"):
        notes.append({"handle":h,"brand":name,"conflict":x.get("conflict",""),"note":x.get("note","")})
json.dump(out,open('brand_descriptions.json','w'),indent=1,ensure_ascii=False)
json.dump(notes,open('research/conflicts.json','w'),indent=1,ensure_ascii=False)
# checks
from collections import Counter
print(len(out),Counter(o['confidence'] for o in out))
for o in out:
    n=len(o['tagline'].split())
    if len(o['description'])>205 or not 2<=n<=4: print("CHECK",o['handle'],len(o['description']),o['tagline'])
print("conflicts:",sum(1 for n in notes if n['conflict']))
