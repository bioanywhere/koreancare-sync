"""Probe candidate URLs with curl (better TLS compat than requests). Usage: python3 -I probe_curl.py cand.json out.json"""
import json,sys,re,subprocess,concurrent.futures as cf
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
def probe(u):
    try:
        p=subprocess.run(["curl","-s","-L","--max-time","25","-A",UA,"-H","Accept-Language: en-US,en;q=0.9,ko;q=0.8","-w","\n@@%{http_code} %{url_effective}",u],capture_output=True,timeout=40)
        out=p.stdout; i=out.rfind(b"\n@@"); body=out[:i]; code,final=out[i+3:].decode().split(" ",1)
        t=body[:300000].decode("utf-8","replace")
        if "�" in t[:3000]:
            try: t=body[:300000].decode("euc-kr","replace")
            except: pass
        m=re.search(r'<title[^>]*>(.*?)</title>',t,re.S|re.I)
        return {"url":u,"final":final,"status":int(code),"title":(re.sub(r'\s+',' ',m.group(1)).strip()[:70] if m else ""),"len":len(body)}
    except Exception as e: return {"url":u,"err":str(e)[:60]}
c=json.load(open(sys.argv[1])); jobs=[(h,u) for h,us in c.items() for u in us]
res={}
with cf.ThreadPoolExecutor(24) as ex:
    for (h,u),r in zip(jobs,ex.map(lambda j:probe(j[1]),jobs)): res.setdefault(h,[]).append(r)
json.dump(res,open(sys.argv[2],"w"),indent=1,ensure_ascii=False)
for h,rs in res.items():
    for r in rs:
        bad = r.get("status")!=200 or any(x in r.get("final","") for x in ("hugedomains","sedo","dynadot","spaceship","atom.com","unstoppable"))
        print(("X " if bad else "  ")+h,"|",r["url"].replace("https://",""),"->",r.get("final","").replace("https://",""),r.get("status",r.get("err")),r.get("len",""),"|",r.get("title",""))
