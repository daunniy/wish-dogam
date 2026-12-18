"""메루카리 판매완료 매물 자동 수집 → data/price_inbox.json (price_pipeline.py 가 이어서 처리)

흐름: (매일 Actions) update.py → 이 스크립트 → price_pipeline.py --daily → update.py --bundle-only
  · 상품마다 메루카리 웹과 같은 검색 호출로 '판매완료' 매물을 최근 것부터 가져와서,
    이름이 확실히 맞는 매물만 골라 inbox 에 넣음. 제외 규칙·중복 제거·통계는 price_pipeline.py 가 함.
  · 판매일(soldAt) = 매물의 마지막 수정 시각(updated)의 한국·일본 날짜. 판매완료 시각을 따로 주지 않아서 '추정'.
  · 서버 부담을 줄이려고 하루 MERCARI_LIMIT 개(기본 800)만, 한 번에 하나씩, 요청 사이 MERCARI_DELAY 초(기본 1.2) 쉼.
    거래가 많은 상품은 매일, 보통은 3일, 나머지는 14일마다 돌아가며 조회 (data/mercari_state.json).
  · 끄기: 환경변수 SKIP_MERCARI=1 (Actions 에선 저장소 Variables 에 SKIP_MERCARI=1).
  · 계속 실패하면(차단 등) 아무것도 바꾸지 않고 끝남 → 이전 데이터 그대로.
사용: python scripts/mercari_collect.py [--dry]   (--dry: 저장 안 하고 조회 대상만 출력, 메루카리에 접속 안 함)
"""
import json,os,sys,time,uuid,base64,urllib.request,unicodedata,datetime
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import update as U

LIMIT=int(os.environ.get("MERCARI_LIMIT","800"))
DELAY=float(os.environ.get("MERCARI_DELAY","1.2"))
MAX_MIN=float(os.environ.get("MERCARI_MAX_MIN","25"))   # 이 시간(분)이 지나면 남은 건 다음 날로 넘기고 지금까지 모은 것만 저장
KEEP=35          # 이보다 오래전에 팔린 매물은 넣지 않음 (일일 순위·30일 시세에 충분 · 데이터 크기 줄이려고)
PAGE=120
KST=datetime.timezone(datetime.timedelta(hours=9))

# ---------- 메루카리 검색 (웹 클라이언트와 같은 방식: 매번 새로 만든 키로 DPoP 서명) ----------
def _client():
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    key=ec.generate_private_key(ec.SECP256R1());pub=key.public_key().public_numbers()
    b64=lambda b:base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    jwk={"crv":"P-256","kty":"EC","x":b64(pub.x.to_bytes(32,"big")),"y":b64(pub.y.to_bytes(32,"big"))}
    def dpop(url,method="POST"):
        h={"typ":"dpop+jwt","alg":"ES256","jwk":jwk}
        p={"iat":int(time.time()),"jti":str(uuid.uuid4()),"htu":url,"htm":method,"uuid":str(uuid.uuid4())}
        si=b64(json.dumps(h,separators=(",",":")).encode())+"."+b64(json.dumps(p,separators=(",",":")).encode())
        r,s=decode_dss_signature(key.sign(si.encode(),ec.ECDSA(hashes.SHA256())))
        return si+"."+b64(r.to_bytes(32,"big")+s.to_bytes(32,"big"))
    def search(kw,n=PAGE):
        url="https://api.mercari.jp/v2/entities:search"
        body={"userId":"","pageSize":n,"pageToken":"","searchSessionId":uuid.uuid4().hex,"indexRouting":"INDEX_ROUTING_UNSPECIFIED","thumbnailTypes":[],
          "searchCondition":{"keyword":kw,"excludeKeyword":"","sort":"SORT_CREATED_TIME","order":"ORDER_DESC","status":["STATUS_SOLD_OUT"],"sizeId":[],"categoryId":[],"brandId":[],"sellerId":[],"priceMin":0,"priceMax":0,"itemConditionId":[],"shippingPayerId":[],"shippingFromArea":[],"shippingMethod":[],"colorId":[],"hasCoupon":False,"attributes":[],"itemTypes":[],"skuIds":[]},
          "defaultDatasets":["DATASET_TYPE_MERCARI","DATASET_TYPE_BEYOND"],"serviceFrom":"suruga","withItemBrand":False,"withItemSize":False,"withItemPromotions":False,"withItemSizes":False,"withShopname":False}
        req=urllib.request.Request(url,data=json.dumps(body).encode(),method="POST",headers={"DPoP":dpop(url),"X-Platform":"web","Content-Type":"application/json","Accept":"application/json","User-Agent":"Mozilla/5.0"})
        return json.load(urllib.request.urlopen(req,timeout=30))
    return search

# ---------- 매물 고르기 (update.py 의 예전 시세 규칙과 같음) ----------
def pick(it,P,raw,now):
    low=lambda x:U.norm(unicodedata.normalize("NFKC",x)).lower()
    want=P["want"];others=[c for c in U.CHJ if c!="ちいかわ" and c not in P["ctx"] and c not in want]
    retail=float(it.get("price") or 0) if it.get("currency")=="JPY" else 0
    cut=now-KEEP*86400;out=[]
    for x in raw:
        nm=x.get("name","");n=low(nm)
        if U.SETW.search(nm) or U.JUNK_MK.search(nm) or U.AGENT_MK.search(nm): continue
        if sum(1 for alts in P["must"] if not any(low(t) in n for t in alts))>P["miss"]: continue
        if want and not all(c in nm for c in want): continue
        if P["paren"] and low(P["paren"])[:6] not in n: continue
        if any(c in nm for c in others): continue
        if P["src"] in ("collab","kuji") and want==["ちいかわ"] and nm.count("ちいかわ")<2 and "ちいかわギャル" not in nm: continue
        if P["src"]=="collab" and U.re.search(r"109|まとめ|セット",nm): continue
        try: p=int(x["price"])
        except Exception: continue
        if retail and P["src"]!="collab" and p<retail*U.MKT_FLOOR: continue
        t=int(x.get("updated") or x.get("created") or 0)
        t=t if t<1e12 else t//1000
        if not t or t<cut: continue
        lid=str(x.get("id") or "")
        if not lid: continue
        out.append({"lid":lid,"title":nm[:60],"price":p,"status":"sold","soldAt":datetime.datetime.fromtimestamp(t,KST).strftime("%Y-%m-%d"),"soldAtTs":t})
    return out

# ---------- 조회 대상 · 순서 ----------
def prioritize_stale(pool,last,today,limit):
    now=datetime.date.fromisoformat(today)
    stale=[]
    for x in pool:
        s=last.get(x[2]["id"],{}).get("date")
        try: days=(now-datetime.date.fromisoformat(s)).days
        except (TypeError,ValueError):continue
        if days>=30:stale.append((days,x))
    # Oldest last sale first; usual popularity/overdue weight breaks ties.
    stale.sort(key=lambda t:(-t[0],-t[1][0],-t[1][1],t[1][2]["id"]))
    chosen=[x for _,x in stale[:limit//4]]
    ids={x[2]["id"] for x in chosen}
    return chosen+[x for x in pool if x[2]["id"] not in ids][:max(0,limit-len(chosen))]

def targets(today):
    catalog=U.load("catalog.json",{"items":[]});added=U.load("added.json",[]);extra=U.load("extra.json",[])
    items=[dict(i) for i in catalog["items"]+added+extra]
    FY=U.load("fix_yaha.json",{});FM=U.load("fix_manual.json",{})
    for i in items:
        for F in (FY,FM):
            if F.get(i["id"],{}).get("nameJa"): i["nameJa"]=F[i["id"]]["nameJa"]
    try: U.auto_series(items)
    except Exception as e: print("자동 시리즈 실패",e)
    hidden=set(U.load("hidden.json",[]));dup=U.load("dup.json",{})
    old=U.load("market.json",{});S=U.load("mercari_state.json",{})
    rel=lambda i:(i.get("released") or "")[:10].replace(".","-")
    pool=[]
    for i in items:
        if i["id"] in hidden or i["id"] in dup or i.get("upcoming"): continue
        r=rel(i)
        if r and r>today: continue
        P=U.mk_plan(i)
        if not P: continue
        s=S.get(i["id"]) or {}
        vol=s["n30"] if "n30" in s else (old.get(i["id"]) or {}).get("recent",0)   # 처음엔 예전 시세 수집 때 본 30일 거래량
        every=1 if vol>=15 else 3 if vol>=4 else 14
        try: age=(datetime.date.fromisoformat(today)-datetime.date.fromisoformat(s["at"])).days
        except Exception: age=999
        if age<every: continue
        pool.append((age/every,vol,i,P))
    # 검색어가 같은 상품(같은 상품이 여러 출처로 들어온 것)은 한 번만 조회하고 한 상품에만 붙임
    #  · 둘 다 붙이면 같은 매물이 두 상품에 걸려 순위에서 양쪽 다 빠짐 · 공식몰 상품 우선
    best={}
    for x in pool:
        k=U.norm(x[3]["kw"]);b=best.get(k)
        if b is None or (U.OFF_PREFIX.match(x[2]["id"]) and not U.OFF_PREFIX.match(b[2]["id"])): best[k]=x
    pool=list(best.values())
    pool.sort(key=lambda x:(-min(x[0],50),-x[1]))
    # Reserve a share of the existing daily budget for stale dated prices (no increase in calls).
    from latest_sales import latest_sales
    last=latest_sales(U.load("price_listings.json",{}),market=old)
    return prioritize_stale(pool,last,today,LIMIT),len(pool),S


def main():
    if os.environ.get("SKIP_MERCARI"): print("메루카리 수집 꺼짐 (SKIP_MERCARI)");return
    today=datetime.datetime.now(KST).strftime("%Y-%m-%d")
    todo,due,S=targets(today)
    print(f"메루카리 수집 {today}: 조회 예정 {len(todo)}개 / 오늘 차례인 상품 {due}개")
    if "--dry" in sys.argv:
        for _,v,i,P in todo[:20]: print(" ",i["id"],v,P["kw"])
        return
    search=_client();now=time.time()
    inbox=U.load("price_inbox.json",[]);ok=fail=got=0;streak=0
    t0=time.time()
    for _,_,it,P in todo:
        if time.time()-t0>MAX_MIN*60: print(f"  {MAX_MIN:g}분이 지나서 여기까지만 (남은 건 다음 실행 때)");break
        d=None
        for a in range(2):
            try: d=search(P["kw"][:80]);break
            except Exception as e:
                err=e;time.sleep(3+a*5)
        if d is None:
            fail+=1;streak+=1
            if streak==1 or streak%10==0: print("  실패",it["id"],str(err)[:120])
            if streak>=15 and ok==0: print("※ 처음부터 계속 실패해서 멈춤 (차단됐을 수 있음) — 기존 데이터 그대로");break
            time.sleep(DELAY);continue
        streak=0;ok+=1
        L=pick(it,P,d.get("items",[]),now)
        n30=sum(1 for l in L if (now-datetime.datetime.fromisoformat(l["soldAt"]).replace(tzinfo=KST).timestamp())<30*86400)
        S[it["id"]]={"at":today,"n30":n30}
        if L: inbox.append({"id":it["id"],"checkedAt":today,"auto":1,"listings":L});got+=len(L)
        time.sleep(DELAY)
    print(f"메루카리 수집 결과: 성공 {ok} · 실패 {fail} · 판매완료 매물 {got}건 → price_inbox.json")
    if ok:
        U.save("price_inbox.json",inbox);U.save("mercari_state.json",S)

if __name__=="__main__": main()
