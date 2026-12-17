"""Source-linked marketplace relative-time evidence, not a confirmed sale date.
Do not add these records to weekly transaction charts or volume counts.
"""
from datetime import date, timedelta
import re

def date_bounds(crawl_at, relative):
    day = date.fromisoformat(crawl_at)
    m = re.fullmatch(r"(\d+)(秒|分|時間|日)前", relative)
    if not m:
        raise ValueError("unsupported relative time")
    n, unit = int(m[1]), m[2]
    seconds = {"秒": 1, "分": 60, "時間": 3600, "日": 86400}[unit]
    # We only know the crawl calendar day, not the exact instant within it.
    # Relative displays round down, so retain the possible calendar-day interval.
    earliest = day - timedelta(days=((n+1)*seconds+86399)//86400)
    latest = day - timedelta(days=n*seconds//86400)
    return earliest, latest

def attach_relative_sales(prices, records, visible_ids, today=None):
    today = today or date.today()
    used = set()
    count = changed = 0
    for iid, rows in records.items():
        if iid not in visible_ids:
            continue
        clean = []
        for r in rows:
            lid, price = r.get("lid"), r.get("price")
            if not (isinstance(lid,str) and re.fullmatch(r"m\d+",lid) and type(price) is int and price>0
                    and r.get("status")=="sold" and r.get("soldAt") is None
                    and r.get("url")=="https://jp.mercari.com/item/"+lid and lid not in used
                    and r.get("source")=="mercari_item_relative_display"):
                continue
            try:
                checked = date.fromisoformat(r["checkedAt"])
                crawl = date.fromisoformat(r["crawlAt"])
                if crawl>checked or checked>today:continue
                start,end = date_bounds(r["crawlAt"],r["relative"])
            except (ValueError,TypeError,KeyError,OverflowError):
                continue
            used.add(lid)
            clean.append({**r,"dateFrom":start.isoformat(),"dateTo":end.isoformat()})
        if not clean:continue
        count += len(clean)
        # Only eliminate a source when another is strictly later than its entire interval.
        start_floor = max(r["dateFrom"] for r in clean)
        latest = [r for r in clean if r["dateTo"] >= start_floor]
        start = min(r["dateFrom"] for r in latest)
        end = max(r["dateTo"] for r in latest)
        lo,hi = min(r["price"] for r in latest),max(r["price"] for r in latest)
        p=prices.setdefault(iid,{"n30":0,"nA":0})
        p["relativeSales"]=sorted(clean,key=lambda r:(r["dateTo"],r["dateFrom"],r["lid"]),reverse=True)
        old=p.get("latest")
        # Avoid replacing a dated price when the two dates overlap, or evidence is older.
        if old and old.get("date") and old["date"].replace(".","-") >= start:
            continue
        p["latest"]={"date":end,"dateFrom":start,"dateTo":end,"low":lo,"high":hi,
                     "price":lo if lo==hi else None,"count":len(latest),"ambiguous":lo!=hi,
                     "estimated":True,"relative":True,"checkedAt":max(r["checkedAt"] for r in latest)}
        if len(latest)==1:p["latest"]["url"]=latest[0]["url"]
        changed+=1
    return count,changed
