"""메루카리 시세 파이프라인.
(2026-12-16~) 자동 수집은 scripts/mercari_collect.py 가 같은 inbox 형식으로 넣어 줌 ("auto":1 표시). 아래는 원래 설명.
메루카리는 시세 조회용 공식 API를 공개하지 않고(확인 못 함), 이용약관상 자동 수집 허용 여부도 확인되지 않았어. 그래서 이 스크립트는
메루카리에 접속하지 않고, 사람이 직접 확인해 적어 둔 매물만 처리해: data/price_inbox.json → 필터·통계 → price.json / price_history.json.
공식 허용 수단이 생기면 같은 inbox 형식으로 넣기만 하면 돼.

입력(data/price_inbox.json): [{"id":"jp-4571...","checkedAt":"2026-12-07","listings":[
   {"lid":"m123","url":"https://jp.mercari.com/item/m123","title":"…","price":1500,"status":"sold"|"active","soldAt":"2026-12-01"|null}]}]
처리 후 inbox 는 비움(처리한 항목은 price_listings.json 에 매물 ID 기준으로 누적, 같은 lid 는 한 번만).
  python scripts/price_pipeline.py --daily       # 매일: inbox 반영 + 오늘 스냅샷 + 오래된 표본 정리
  python scripts/price_pipeline.py --selftest
"""
import json,os,re,sys,statistics,datetime,collections
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=lambda f:os.path.join(ROOT,"data",f)
MIN_SOLD=3                       # 판매 완료 표본이 이보다 적으면 '시세 데이터 부족'
KEEP_DAYS=120                    # 표본 보관 기간
KEEP_AUTO=40                     # 자동 수집(mercari_collect.py) 표본은 짧게 보관 (데이터 크기 때문)
def load(f,default):
    try:return json.load(open(D(f),encoding="utf-8"))
    except Exception:return default
def save(f,o):
    with open(D(f)+".tmp","w",encoding="utf-8") as fh:json.dump(o,fh,ensure_ascii=False,separators=(",",":"))
    os.replace(D(f)+".tmp",D(f))
def today():return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")
def pdate(s):
    try:return datetime.date.fromisoformat(s)
    except Exception:return None
# ---- 제외·분류 규칙 (제목 기준) ----
RULES=[
 ("fake",r"偽物|コピー品|レプリカ|海賊版|非公式|ノーブランド|中華|韓国製|ファンメイド|ハンドメイド|自作|模造|bootleg|パチモン"),
 ("bundle",r"まとめ売り|まとめて|セット売り|大量|\d+\s*点|\d+\s*個セット|\d+\s*種セット|全\d+種|コンプ|フルコンプ|一括|詰め合わせ|バラ売り不可"),
 ("damaged",r"ジャンク|傷あり|汚れ|破れ|難あり|欠品|壊れ|破損|シミ|変色|黄ばみ|カビ|匂い|ほつれ|目立つ"),
 ("preorder",r"予約|受注|取り寄せ|発売前|入荷前|抽選"),
 ("packaging",r"のみ|袋のみ|箱のみ|空箱|空き箱|タグのみ|ショッパー|ショップ袋|紙袋|台紙のみ|ケースのみ|パッケージのみ"),
]
def classify(title,item=None):
    """→ (분류, 이유). 분류: ok / excluded / review"""
    t=title or ""
    for code,rx in RULES:
        if re.search(rx,t,re.I):return "excluded",code
    if item:
        # 다른 캐릭터·다른 버전: 상품의 일본어 캐릭터명이 제목에 없고 다른 캐릭터명이 있으면 제외
        CH=["ちいかわ","ハチワレ","うさぎ","モモンガ","くりまんじゅう","ラッコ","シーサー","古本屋","カニ","あのこ","ヨロイさん","鎧さん","シマジロウ","セイレーン"]
        want=item.get("charJa") or []
        others=[c for c in CH if c in t and c not in want and c!="ちいかわ"]
        if want and others and not any(w in t for w in want):return "excluded","other_char"
        must=[m for m in (item.get("must") or []) if m]
        if must and sum(1 for m in must if m in t)<max(1,(len(must)+1)//2):return "review","weak_match"
    return "ok",""
def med(a):return int(round(statistics.median(a))) if a else None
def stats(listings,now):
    """listings: {lid:{...,cls}} → 통계 dict (ok 분류만 사용)"""
    ok=[l for l in listings.values() if l.get("cls")=="ok"]
    act=[l["price"] for l in ok if l["status"]=="active"]
    sold=[l for l in ok if l["status"]=="sold" and pdate(l.get("soldAt") or "")]
    undated=sum(1 for l in ok if l["status"]=="sold" and not pdate(l.get("soldAt") or ""))
    def win(a,b):   # a~b 일 전 사이에 팔린 가격들
        return [l["price"] for l in sold if a<=(now-pdate(l["soldAt"])).days<b]
    s30=win(0,30)
    out={"lo":min(act) if act else None,"medA":med(act),"nA":len(act),"med30":med(s30) if len(s30)>=MIN_SOLD else None,"n30":len(s30),"nUndated":undated,
         "excluded":dict(collections.Counter(l["why"] for l in listings.values() if l.get("cls")=="excluded")),"review":sum(1 for l in listings.values() if l.get("cls")=="review")}
    for n in(7,30,90):   # 최근 n일 중앙값 vs 그 앞 n일 중앙값 — 양쪽 표본이 2건 이상일 때만
        cur,prev=win(0,n),win(n,2*n)
        out["chg%d"%n]=round((med(cur)-med(prev))/med(prev)*100,1) if len(cur)>=2 and len(prev)>=2 and med(prev) else None
    out["status"]="ok" if out["med30"] is not None else "insufficient"   # insufficient → 화면에 '시세 데이터 부족'
    return out
def monthly_sales(L,now):
    """Calendar month, JST/KST. Automated dates are estimates, never confirmed sale timestamps.
    A listing matched to multiple products is excluded from all monthly totals.
    """
    owners=collections.defaultdict(set)
    for iid,bag in L.items():
        for lid,l in bag.items():
            if l.get("status")=="sold" and l.get("cls")=="ok":
                owners[lid].add(iid)
    month=now.strftime("%Y-%m")
    out={}
    for iid,bag in L.items():
        rows=[];ambiguous=undated=0
        for lid,l in bag.items():
            if l.get("status")!="sold" or l.get("cls")!="ok":continue
            d=pdate(l.get("soldAt") or "")
            if not d:
                undated+=1;continue
            if d.strftime("%Y-%m")!=month or d>now:continue
            if len(owners[lid])!=1:
                ambiguous+=1;continue
            if not isinstance(l.get("price"),int) or l["price"]<=0:continue
            rows.append({"lid":lid,"date":d.isoformat(),"dateBasis":"estimated" if l.get("auto") else "reported",
                         "price":l["price"],"url":l.get("url") or "https://jp.mercari.com/item/"+lid})
        rows.sort(key=lambda r:(r["date"],r["lid"]),reverse=True)
        n=len(rows);prices=[r["price"] for r in rows]
        estimated=sum(r["dateBasis"]=="estimated" for r in rows)
        if n or ambiguous or undated:
            out[iid]={"month":month,"n":n,"nEstimated":estimated,"nReported":n-estimated,
                      "median":med(prices) if n>=MIN_SOLD else None,"min":min(prices) if n else None,
                      "max":max(prices) if n else None,"ambiguous":ambiguous,"undated":undated,
                      "listings":rows}
    return {"month":month,"asOf":now.isoformat(),"coverage":"observed_samples_only",
            "items":out}

def ingest(inbox,L,items,now):
    """inbox 항목을 L(price_listings) 에 반영. 반환: 바뀐 상품 id 집합, 보고"""
    touched=set();rep={"added":0,"dup":0,"invalid":0}
    for e in inbox:
        iid=e.get("id");it=items.get(iid)
        if not it:rep["invalid"]+=1;continue
        bag=L.setdefault(iid,{})
        for l in e.get("listings",[]):
            lid=str(l.get("lid") or "").strip()
            try:price=int(l.get("price"))
            except Exception:price=0
            if not lid or price<=0 or l.get("status") not in("sold","active"):rep["invalid"]+=1;continue
            cls,why=classify(l.get("title"),it)
            rec={"lid":lid,"url":l.get("url") or "https://jp.mercari.com/item/"+lid,"title":(l.get("title") or "")[:120],"price":price,"status":l["status"],
                 "soldAt":l.get("soldAt") if pdate(l.get("soldAt") or "") else None,"seenAt":e.get("checkedAt") or now.isoformat(),"cls":cls,"why":why}
            if e.get("auto"):   # 자동 수집분은 작게: 주소는 매물 ID로 만들 수 있어서 안 적고 표시만
                rec["auto"]=1
                if not l.get("url"):del rec["url"]
            if lid in bag:
                old=bag[lid]
                if ((old.get("status")=="active" or (old.get("manualSeed") and rec.get("soldAt"))) and rec["status"]=="sold"):bag[lid]=rec;touched.add(iid)   # 판매 중 → 판매 완료로 바뀐 건 갱신
                else:rep["dup"]+=1
                continue
            bag[lid]=rec;rep["added"]+=1;touched.add(iid)
    return touched,rep
def daily(items,dry=False):
    now=pdate(today());t=today()
    inbox=load("price_inbox.json",[]);L=load("price_listings.json",{});P=load("price.json",{});H=load("price_history.json",{})
    touched,rep=ingest(inbox,L,items,now)
    # Public sold pages manually observed: date unknown; never use as dated sales.
    # Keep observations separate from the rolling/monthly ranking and legacy market fields.
    seed=load("price_manual_seed.json",{}).get("items",{})
    for iid,entry in seed.items():
        if iid not in items:continue
        bag=L.setdefault(iid,{})
        for row in entry.get("listings",[]):
            lid=row.get("lid");price=row.get("price")
            if not lid or not isinstance(price,int) or price<=0 or lid in bag:continue
            bag[lid]={"lid":lid,"url":row["url"],"title":row["title"],"price":price,
                      "status":"sold","soldAt":None,"seenAt":row["seenAt"],
                      "cls":"ok","why":"","manualSeed":1}
            touched.add(iid)
    # 오래된 표본 정리(판매 완료 + 날짜 있는 것만. 날짜 없는 건 그대로)
    for iid,bag in L.items():
        for lid in [k for k,l in bag.items() if l.get("soldAt") and (now-pdate(l["soldAt"])).days>(KEEP_AUTO if l.get("auto") else KEEP_DAYS)]:del bag[lid]
    monthly=monthly_sales(L,now)
    # Rolling windows change with the calendar even if no new listings arrive.
    for iid in L:
        try:
            st=stats(L[iid],now);st["at"]=t;st["link"]={"sold":"https://jp.mercari.com/search?status=sold_out&keyword=","active":"https://jp.mercari.com/search?status=on_sale&keyword="}
            # Additive fields: keep the legacy 30-day API for existing UI.
            monthly_item=monthly["items"].get(iid)
            st["month"]=({k:v for k,v in monthly_item.items() if k!="listings"} if monthly_item else
                         {"month":monthly["month"],"n":0,"nEstimated":0,"nReported":0,"median":None,
                          "min":None,"max":None,"ambiguous":0,"undated":0})
            # Sale-date-unknown reference prices, not a monthly or rolling estimate.
            ref=[l for l in L[iid].values() if l.get("manualSeed") and l.get("cls")=="ok"
                 and l.get("status")=="sold" and not l.get("soldAt")]
            rp=[l["price"] for l in ref]
            st["undatedReference"]={"n":len(rp),"median":med(rp) if len(rp)>=MIN_SOLD else None,
                                    "min":min(rp) if rp else None,"max":max(rp) if rp else None,
                                    "checkedAt":max((l.get("seenAt","") for l in ref),default=None),
                                    "dateBasis":"unknown"}
            P[iid]=st   # 새로 계산 성공했을 때만 덮어씀 (실패하면 마지막 정상 값 유지)
            h=H.setdefault(iid,[]);snap={"d":t,"lo":st["lo"],"medA":st["medA"],"med30":st["med30"],"n30":st["n30"],"nA":st["nA"]}
            if h and h[-1]["d"]==t:h[-1]=snap
            else:h.append(snap)
        except Exception as ex:print("시세 계산 실패(이전 값 유지)",iid,ex)
    if not dry:
        save("price_listings.json",L);save("price.json",P);save("price_history.json",H)
        save("price_monthly.json",monthly)
        if inbox:save("price_inbox.json",[])
    print(f"시세 갱신 {t}: 처리 {len(inbox)}건, 새 매물 {rep['added']}, 중복 {rep['dup']}, 형식 오류 {rep['invalid']}, 바뀐 상품 {len(touched)}, 전체 시세 보유 {len(P)}")
    return P,H,rep
def item_index():
    s=open(D("bundle.js"),encoding="utf-8").read();B=json.loads(s[len("window.DOGAM_DATA="):s.rindex(";")])
    out={}
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    try:import update as U
    except Exception:U=None
    for i in B["catalog"]["items"]+B["extra"]:
        i=dict(i)
        try:
            P=U.mk_plan(i) if U else None   # 정확한 일본어 공식명·캐릭터명 기준 (한국어 이름으로는 매칭 안 함)
            if P:i["charJa"]=list(P.get("want") or []);i["must"]=[t[0] for t in P.get("must") or [] if t]
        except Exception:pass
        out[i["id"]]=i
    return out
def selftest():
    now=pdate("2026-12-07");it={"id":"x","charJa":["ハチワレ"],"must":["マスコット"]}
    T=[("ちいかわ ハチワレ マスコット","ok"),("ちいかわ ハチワレ マスコット 偽物","excluded"),("ちいかわ マスコット まとめ売り 5点","excluded"),("ちいかわ ハチワレ マスコット ジャンク","excluded"),
       ("ちいかわ ハチワレ マスコット 予約","excluded"),("ちいかわ ハチワレ 袋のみ マスコット","excluded"),("ちいかわ ウサギ うさぎ マスコット","excluded"),("ちいかわ ぬいぐるみ ハチワレ","review")]
    for t,exp in T:
        got=classify(t,it)[0];assert got==exp,(t,got,exp)
    L={};inbox=[{"id":"x","checkedAt":"2026-12-07","listings":[
        {"lid":"a","price":1000,"status":"sold","soldAt":"2026-12-01","title":"ハチワレ マスコット"},{"lid":"b","price":1200,"status":"sold","soldAt":"2026-11-20","title":"ハチワレ マスコット"},
        {"lid":"c","price":1100,"status":"sold","soldAt":"2026-11-10","title":"ハチワレ マスコット"},{"lid":"a","price":1000,"status":"sold","soldAt":"2026-12-01","title":"ハチワレ マスコット"},
        {"lid":"d","price":900,"status":"sold","soldAt":None,"title":"ハチワレ マスコット"},{"lid":"e","price":1500,"status":"active","title":"ハチワレ マスコット"},
        {"lid":"f","price":300,"status":"active","title":"ハチワレ マスコット 偽物"},{"lid":"g","price":0,"status":"sold","title":"ハチワレ マスコット"}]}]
    tc,rep=ingest(inbox,L,{"x":it},now);assert rep=={"added":6,"dup":1,"invalid":1},rep
    s=stats(L["x"],now);assert s["med30"]==1100 and s["n30"]==3 and s["nUndated"]==1 and s["lo"]==1500 and s["nA"]==1 and s["excluded"]=={"fake":1},s
    assert s["status"]=="ok" and s["chg7"] is None   # 표본 부족이면 변동 없음(임의 생성 금지)
    L2={};ingest([{"id":"x","listings":inbox[0]["listings"][:2]}],L2,{"x":it},now);assert stats(L2["x"],now)["status"]=="insufficient"
    # 판매 중 → 판매 완료 갱신
    ingest([{"id":"x","listings":[{"lid":"e","price":1400,"status":"sold","soldAt":"2026-12-05","title":"ハチワレ マスコット"}]}],L,{"x":it},now);assert L["x"]["e"]["status"]=="sold"
    # 변동 계산: 최근7일 [1500,1600] vs 앞7일 [1000,1000]
    L3={"y":{str(k):{"lid":str(k),"price":p,"status":"sold","soldAt":d,"cls":"ok","why":""} for k,(p,d) in enumerate([(1500,"2026-12-05"),(1600,"2026-12-03"),(1000,"2026-11-28"),(1000,"2026-11-26")])}}
    assert stats(L3["y"],now)["chg7"]==55.0
    # Month boundaries, estimated dates, single sample, cross-product collisions.
    def listing(lid,d,price,auto=False):
        return {"lid":lid,"soldAt":d,"price":price,"cls":"ok","status":"sold","auto":auto}
    LM={"a":{"one":listing("one","2026-12-01",1000,True),
             "two":listing("two","2026-12-05",1500),
             "old":listing("old","2026-11-30",200),
             "future":listing("future","2026-12-08",100),
             "unknown":listing("unknown",None,100),
             "dup":listing("dup","2026-12-05",500)},
        "b":{"dup":listing("dup","2026-12-05",500)},
        "c":{"only":listing("only","2026-12-03",2000)}}
    ms=monthly_sales(LM,now)["items"]
    assert ms["a"]["n"]==2 and ms["a"]["nEstimated"]==1 and ms["a"]["nReported"]==1
    assert ms["a"]["min"]==1000 and ms["a"]["max"]==1500 and ms["a"]["median"] is None
    assert ms["a"]["ambiguous"]==1 and ms["a"]["undated"]==1 and ms["b"]["n"]==0
    assert ms["c"]["n"]==1 and ms["c"]["listings"][0]["price"]==2000
    assert monthly_sales(LM,pdate("2027-01-01"))["items"]["a"]["n"]==0
    print("selftest OK")
if __name__=="__main__":
    if "--selftest" in sys.argv:selftest()
    else:daily(item_index() if os.path.exists(D("bundle.js")) else {})
