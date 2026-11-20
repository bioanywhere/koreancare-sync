"""Probe candidate official domains: final URL, HTTP status, <title>. Usage: python3 -I probe_sites.py candidates.json out.json"""
import json,sys,re,concurrent.futures as cf,requests
UA={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36","Accept-Language":"en-US,en;q=0.9,ko;q=0.8"}
def probe(u):
    try:
        r=requests.get(u,headers=UA,timeout=20,allow_redirects=True)
        t=r.content[:200000].decode(r.encoding or 'utf-8','replace') if r.encoding else r.content[:200000].decode('utf-8','replace')
        m=re.search(r'<title[^>]*>(.*?)</title>',t,re.S|re.I)
        return {"url":u,"final":r.url,"status":r.status_code,"title":(m.group(1).strip()[:80] if m else "")}
    except Exception as e: return {"url":u,"err":str(e)[:80]}
c=json.load(open(sys.argv[1])); jobs=[(h,u) for h,us in c.items() for u in us]
res={}
with cf.ThreadPoolExecutor(24) as ex:
    for (h,u),r in zip(jobs,ex.map(lambda j:probe(j[1]),jobs)): res.setdefault(h,[]).append(r)
json.dump(res,open(sys.argv[2],"w"),indent=1,ensure_ascii=False)
for h,rs in res.items():
    for r in rs: print(h,"|",r.get("url"),"->",r.get("final",""),r.get("status",r.get("err")),"|",r.get("title",""))
