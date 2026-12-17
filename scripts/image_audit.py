"""Audit published goods images; recover only same-record source assets, not fuzzy photo matches."""
from pathlib import Path
from urllib.parse import urlparse
from collections import Counter
import json
ROOT=Path(__file__).resolve().parents[1]

def local_exists(v):
    if not isinstance(v,str) or not v:return False
    try:
        p=(ROOT/v.split("?")[0]).resolve()
        return p.is_relative_to(ROOT) and p.is_file() and p.stat().st_size>0
    except (ValueError,OSError):return False

def remote(v):
    return isinstance(v,str) and v.startswith(("https://","http://")) and bool(urlparse(v).netloc)
def valid(v):return remote(v) or local_exists(v) or isinstance(v,str) and v.startswith("data:image/")
def sprite(i):
    s=i.get("spr")
    return isinstance(s,list) and len(s)==2 and local_exists("sp/m%s.jpg"%s[0])

def audit_and_recover(items,dup,fix):
    report=[];recovered=0;fallbacks=0;hosts=Counter();seen=set()
    for i in items:
        iid=i["id"]
        if iid in dup or iid in seen:continue
        seen.add(iid)
        before=i.get("img") or ""
        # Independent, human-verified corrections take priority.
        manual=fix.get(iid)
        same=[manual, i.get("imageUrl"), before if manual else None, i.get("photo") if manual else None, "photos/"+iid+".jpg", "photos/"+iid+".webp", "photos/"+iid+".png"]
        candidates=[v for v in same if valid(v)]
        if manual and valid(manual):
            i["img"]=manual
            i.pop("photo",None)
        if not valid(i.get("img")):
            if candidates:i["img"]=candidates[0]
            else:i.pop("img",None)
        after=i.get("img") or ""
        if after!=before and after:recovered+=1
        alt=next((v for v in candidates if v!=after),None)
        if alt and after:i["imgFallback"]=alt;fallbacks+=1
        if remote(after):hosts[urlparse(after).netloc]+=1
        if not (valid(after) or valid(i.get("photo")) or sprite(i)):
            report.append({"id":iid,"name":i.get("name"),"nameJa":i.get("nameJa"),"released":i.get("released"),
                           "shop":i.get("shop"),"link":i.get("link"),"oldImg":before,"imageUrl":i.get("imageUrl")})
    result={"total":len(seen),"recovered":recovered,"fallbacks":fallbacks,"missing":len(report),
            "remoteHosts":dict(hosts),"unresolved":report,
            "scope":"missing source fields and missing repository files; remote URL health requires separate verification"}
    print("IMAGE_AUDIT",json.dumps({k:v for k,v in result.items() if k!="unresolved"},ensure_ascii=False))
    for row in report:print("IMAGE_MISSING",json.dumps(row,ensure_ascii=False,separators=(",",":")))
    return result
