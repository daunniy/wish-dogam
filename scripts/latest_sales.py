"""Latest completed Mercari sale; never manufacture an ordering for date-only observations."""
from datetime import date, datetime, timezone, timedelta
KST=timezone(timedelta(hours=9))

def latest_sales(listings, today=None, market=None):
    today=today or datetime.now(KST).date()
    owner={}
    for iid,bag in listings.items():
        for lid,l in bag.items():
            if l.get("cls")=="ok" and l.get("status")=="sold" and l.get("soldAt"):
                owner.setdefault(lid,set()).add(iid)
    out={}
    for iid,bag in listings.items():
        eligible=[]
        for lid,l in bag.items():
            if owner.get(lid)!={iid}:continue
            try:
                d=date.fromisoformat(l["soldAt"]); p=int(l["price"])
                if p<=0 or d>today:continue
            except (KeyError,ValueError,TypeError):continue
            t=l.get("soldAtTs")
            if not isinstance(t,(int,float)) or t<=0:t=None
            eligible.append((d,p,t,lid,bool(l.get("auto"))))
        if not eligible:continue
        d=max(x[0] for x in eligible)
        day=[x for x in eligible if x[0]==d]
        # A timestamp is the marketplace's last-updated time, not a guaranteed sale instant.
        # If any same-day sale lacks a time, retain the observed range rather than guess.
        if all(x[2] is not None for x in day):
            ts=max(x[2] for x in day);chosen=[x for x in day if x[2]==ts]
        else:chosen=day
        lo=min(x[1] for x in chosen);hi=max(x[1] for x in chosen)
        out[iid]={"date":d.isoformat(),"low":lo,"high":hi,"price":lo if lo==hi else None,
                  "count":len(day),"ambiguous":lo!=hi,"estimated":any(x[4] for x in chosen)}
        if len(chosen)==1:out[iid]["url"]="https://jp.mercari.com/item/"+chosen[0][3]
    # Earlier official-name collector already retained the very first (time-sorted)
    # sale and its date. Reuse that observation, never its three-sale median.
    for iid,m in (market or {}).items():
        try:
            if m.get("chk"):continue
            p=int(m["last"][0]);d=date.fromisoformat(m["last"][1].replace(".","-"))
            if p<=0 or d>today or iid in out and out[iid]["date"]>=d.isoformat():continue
        except (KeyError,ValueError,TypeError,IndexError):continue
        x={"date":d.isoformat(),"low":p,"high":p,"price":p,"count":1,"ambiguous":False,"estimated":True,"legacy":True}
        rows=m.get("m") or []
        if rows and len(rows[0])>=4 and rows[0][2]==p and rows[0][3].replace(".","-")==d.isoformat():
            x["url"]="https://jp.mercari.com/item/"+str(rows[0][0])
        out[iid]=x
    return out

def selftest():
    a=lambda p,d,t=None:{"price":p,"soldAt":d,"soldAtTs":t,"cls":"ok","status":"sold"}
    L={"a":{"1":a(900,"2026-12-01"),"2":a(1500,"2026-12-15"),"3":a(2100,"2026-12-15")},
       "b":{"4":a(1800,"2026-12-15",100),"5":a(1000,"2026-12-15",200)},
       "c":{"6":a(900,"2026-12-16")},"d":{"6":a(900,"2026-12-16")}}
    s=latest_sales(L,date(2026,12,17))
    assert s["a"]["price"] is None and s["a"]["low"]==1500 and s["a"]["high"]==2100
    assert s["b"]["price"]==1000 and s["b"]["date"]=="2026-12-15"
    assert "c" not in s and "d" not in s
    print("latest sale selftest OK")
if __name__=="__main__":selftest()
