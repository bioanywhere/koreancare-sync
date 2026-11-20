"""Fetch Wikipedia lead extracts for each target brand (search 'brand cosmetics'). Writes research/wiki.json."""
import re,json,urllib.request,urllib.parse,concurrent.futures as cf
EX={'bts','blackpink','stray-kids','ive','enhypen','tomorrow-x-together'}
import time
def get(url):
    for i in range(6):
        try:
            r=urllib.request.Request(url,headers={"User-Agent":"brand-research-script/1.0 (research)"})
            return json.load(urllib.request.urlopen(r,timeout=30))
        except urllib.error.HTTPError as e:
            if e.code!=429: raise
            time.sleep(3*(i+1))
    raise RuntimeError(url)
def one(b):
    q=urllib.parse.quote(f'{b["brand"]} Korean cosmetics brand')
    s=get(f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&format=json&srlimit=3")["query"]["search"]
    return b["handle"],[{"title":h["title"],"url":"https://en.wikipedia.org/wiki/"+h["title"].replace(" ","_"),"snippet":re.sub("<[^>]+>","",h["snippet"])} for h in s[:3]]
d=json.load(open("brands.json"))
L=[b for b in d if b["products"]>0 and b["handle"] not in EX]+[{"brand":"Abib","handle":"abib","products":0}]
res={}
with cf.ThreadPoolExecutor(2) as ex:
    for h,o in ex.map(one,L): res[h]=o
json.dump(res,open("research/wiki.json","w"),indent=1,ensure_ascii=False)
json.dump(L,open("research/targets.json","w"),indent=1,ensure_ascii=False)
print(len(res))
