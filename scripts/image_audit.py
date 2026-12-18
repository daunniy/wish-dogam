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

def variant_link_audit(items):
    """Flag exact repeated photos on different-character variants and mismatching official product IDs.
    These are review candidates, not proof of a semantic error (shared photos/links may be legitimate).
    """
    import re
    from collections import defaultdict
    seen = set()
    photos = defaultdict(list)
    sku_mismatches = []
    for i in items:
        iid = i.get("id", "")
        if iid in seen:
            continue
        seen.add(iid)
        m = re.match(r"^jp-(\d{13})(?:~[^/]+)?$", iid)
        if not m:
            continue
        sku = m.group(1)
        link = urlparse(i.get("link") or "")
        lm = re.search(r"/products/(\d{13})(?:/|$)", link.path)
        if lm and link.netloc.endswith("chiikawamarket.jp") and lm.group(1) != sku:
            sku_mismatches.append({"id": iid, "name": i.get("name"), "link": i.get("link"), "expectedSku": sku, "linkSku": lm.group(1)})
        if "~" not in iid or i.get("imageCrop"):
            continue
        chars = tuple(sorted(i.get("chars") or [i.get("character") or ""]))
        if not chars or any(x in ("", "모두 함께", "다른 친구들") for x in chars):
            continue
        u = i.get("img") or i.get("imageUrl") or ""
        if not u:
            continue
        url = urlparse(u)
        photos[(sku, url.netloc+url.path)].append({"id": iid, "name": i.get("name"), "chars": chars, "img": u, "link": i.get("link")})
    shared = [rows for rows in photos.values() if len(rows)>1 and len({tuple(r["chars"]) for r in rows})>1]
    return {"officialSkuMismatch": sku_mismatches, "crossCharacterSamePhoto": shared}

def audit_and_recover(items,dup,fix):
    report=[];recovered=0;fallbacks=0;hosts=Counter();seen=set()
    for i in items:
        iid=i["id"]
        if iid in dup or iid in seen:continue
        seen.add(iid)
        before=i.get("img") or ""
        # Independent official variant photos must not fall back to the wrong older photo.
        if i.get("verifiedImage") and valid(before):
            i["imgFallback"]=before
            if remote(before):hosts[urlparse(before).netloc]+=1
            continue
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
    mismatch=variant_link_audit([i for i in items if i["id"] not in dup])
    print("VARIANT_LINK_AUDIT", json.dumps({k:len(v) for k,v in mismatch.items()},ensure_ascii=False))
    result={"variantReview":mismatch,"total":len(seen),"recovered":recovered,"fallbacks":fallbacks,"missing":len(report),
            "remoteHosts":dict(hosts),"unresolved":report,
            "scope":"missing source fields and missing repository files; remote URL health requires separate verification"}
    print("IMAGE_AUDIT",json.dumps({k:v for k,v in result.items() if k not in ("unresolved","variantReview")},ensure_ascii=False))
    for row in report:print("IMAGE_MISSING",json.dumps(row,ensure_ascii=False,separators=(",",":")))
    return result
