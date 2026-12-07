"""전체 상품 중복 탐지·병합.
  python scripts/dedup_audit.py            # 보고서만 (data/ 는 건드리지 않음) → data/dup_report.json
  python scripts/dedup_audit.py --apply    # 확실한 중복만 병합: dup.json·hidden.json·merge_meta.json 갱신, 원본 목록에서 제거
  python scripts/dedup_audit.py --images   # 재판 후보는 상품 사진 지각해시(dHash)도 비교 (공식몰 사진 다운로드)
규칙 (자동 병합 = 사실상 같은 실물):
  R1 예약판 쌍둥이: <id>-0N(~suffix) 와 <id>(~suffix) — 이름·캐릭터·가격·발매일이 모두 같음 (같은 JAN, 예약 로트만 다름)
  R2 같은 사진 파일(JAN_번호.jpg)·같은 캐릭터인데 출처(토벌수첩↔공식몰)만 다름
  R3 이름·캐릭터·가격이 같고 공식몰 상품 ↔ 베이커리·모구모구·9090 등 다른 판매처 (판매처 정보로 합침)
  R4 토벌수첩 계열(tb·tbx·tbs) 끼리 이름·캐릭터·판매처가 같고 가격·발매일이 충돌하지 않으며 사진이 같거나 한쪽에 없음
  R6 단어 구성·캐릭터·가격이 같고 출처만 다른 정확히 2개 (예: '치이카와 주먹밥 마스코트' ↔ '주먹밥 마스코트 (치이카와)')
  R5 재판: 일본어 공식명·캐릭터가 같고 JAN 만 다름 + (사진 해시가 매우 비슷할 때만) → 하나로 합치고 발매 이력에 추가
자동 병합하지 않는 것(검수 목록): 이름만 같고 일본어명·사진·가격이 충돌, 같은 세트 안 형제(디자인만 다름), 티몰 SKU 쌍 등.
디자인·색상·크기·버전이 실제로 다르면 합치지 않음 (일본어 공식명이 다르면 다른 상품: 예 'マスコット付きハンドクリーム' ≠ 'Lovisia マスコットハンドクリーム').
"""
import json,os,re,sys,io,collections,itertools,urllib.request
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=lambda f:os.path.join(ROOT,"data",f)
def load(f,default):
    try:return json.load(open(D(f),encoding="utf-8"))
    except Exception:return default
def save(f,o):
    with open(D(f)+".tmp","w",encoding="utf-8") as fh:json.dump(o,fh,ensure_ascii=False,separators=(",",":"))
    os.replace(D(f)+".tmp",D(f))
def nz(s):return re.sub(r"[\s　【】\[\]()（）・/／!！?？~～ー\-·,.，。'\"]+","",s or "").lower()
def nja(s):return nz(re.sub(r"【[^】]*】","",s or ""))
def fam(i):return i["id"].split("-")[0]
def jan_root(iid):
    m=re.match(r"^([a-z]+-\d{13})",iid);return m.group(1) if m else None
def ikey(u):
    if not u:return None
    u=u.split("?")[0]
    return None if u.startswith("img/") else u.rsplit("/",1)[-1].lower()
def prio(i):   # 대표(canonical)로 남길 우선순위: 낮을수록 먼저
    f=fam(i);p={"jp":0,"ng":1,"pk":1,"ex":2,"mg":3,"yh":6,"tm":5,"bk":4,"kr":4}.get(f,7)
    return (p,1 if re.search(r"-0\d(~|$)",i["id"]) else 0,i.get("released") or "9")
def compat(a,b):
    pa,pb=a.get("price"),b.get("price")
    ok_p=(not pa) or (not pb) or (pa==pb and a.get("currency")==b.get("currency"))
    ra,rb=a.get("released"),b.get("released")
    ok_r=(not ra) or (not rb) or ra[:7]==rb[:7]
    return ok_p,ok_r
def dhash(img,n=16):
    g=img.convert("L").resize((n+1,n))
    px=list(g.getdata());bits=0
    for y in range(n):
        for x in range(n):bits=(bits<<1)|(px[y*(n+1)+x]>px[y*(n+1)+x+1])
    return bits
def fetch_hash(it):
    from PIL import Image
    u=it.get("img") or ""
    try:
        if u.startswith("img/"):data=open(os.path.join(ROOT,u),"rb").read()
        elif u.startswith("http"):
            u=re.sub(r"\?.*$","",u)+("?width=480" if "cdn.shopify" in u else "")
            data=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=25).read()
        else:return None
        return dhash(Image.open(io.BytesIO(data)))
    except Exception:return None
def ham(a,b):return bin(a^b).count("1")

def run(apply=False,images=False):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    import update as U
    U.bundle()   # 최신 화면용 목록(bundle.js) 기준으로 검사
    s=open(D("bundle.js"),encoding="utf-8").read();B=json.loads(s[len("window.DOGAM_DATA="):s.rindex(";")])
    items=B["catalog"]["items"]+B["extra"];by={i["id"]:i for i in items}
    rep={"before":len(items),"auto":[],"review":[],"kept_distinct":[]}
    parent=lambda x:x            # union-find
    uf={}
    def find(x):
        while uf.get(x,x)!=x:uf[x]=uf.get(uf[x],uf[x]);x=uf[x]
        return x
    pairs=[]   # (a,b,rule,detail)
    def add(a,b,rule,**kw):pairs.append((a["id"],b["id"],rule,kw))
    # R1 예약판 쌍둥이
    for i in items:
        m=re.match(r"^(.*?)-0\d((?:~\w+)?)$",i["id"])
        if m and (m.group(1)+m.group(2)) in by:
            b=by[m.group(1)+m.group(2)];ok_p,ok_r=compat(i,b)
            if nz(i["name"])==nz(b["name"]) and i.get("character")==b.get("character") and ok_p and ok_r:add(i,b,"R1")
    # R2 같은 사진 파일 + 같은 캐릭터, 출처 다름
    byk=collections.defaultdict(list)
    for i in items:
        k=ikey(i.get("img"))
        if k and re.match(r"^\d{13}_\d+\.\w+$",k):byk[(k,i.get("character"))].append(i)
    for (k,c),v in byk.items():
        if len(v)==2 and fam(v[0])!=fam(v[1]) and jan_root(v[0]["id"]) and jan_root(v[0]["id"])!=jan_root(v[1]["id"]) or (len(v)==2 and {fam(x) for x in v}=={"tbx","jp"}):
            a,b=sorted(v,key=prio)
            ok_p,ok_r=compat(a,b)
            if ok_p:add(b,a,"R2",img=k)
    # R3 이름·캐릭터·가격 동일, 공식몰 ↔ 다른 판매처
    byn=collections.defaultdict(list)
    for i in items:byn[(nz(i["name"]),i.get("character"))].append(i)
    for k,v in byn.items():
        if len(v)<2:continue
        for a,b in itertools.combinations(v,2):
            fa,fb=fam(a),fam(b)
            if {fa,fb}&{"jp"} and ({fa,fb}-{"jp"})&{"bk","mg","ex","kr"} and a.get("price")==b.get("price") and a.get("price"):
                x,y=sorted((a,b),key=prio);add(y,x,"R3")
            elif fa in("tb","tbx","tbs") and fb in("tb","tbx","tbs") and a.get("shop")==b.get("shop"):
                same_set=re.match(r"tbx-u-(\w+)-\d+$",a["id"]) and re.match(r"tbx-u-(\w+)-\d+$",b["id"]) and re.match(r"tbx-u-(\w+)-",a["id"]).group(1)==re.match(r"tbx-u-(\w+)-",b["id"]).group(1)
                ok_p,ok_r=compat(a,b);ka,kb=ikey(a.get("img")),ikey(b.get("img"))
                same_img=(not ka) or (not kb) or ka==kb
                (add(*sorted((a,b),key=prio)[::-1],"R4") if (not same_set and ok_p and ok_r and same_img and a.get("price")!=b.get("price") or (not same_set and ok_p and ok_r and same_img and ka and ka==kb)) else None)
    # R6 단어 구성·캐릭터·가격이 같은 두 상품 (순서·괄호 표기만 다름) — 출처가 다른 정확히 2개일 때만
    CHN=["치이카와","하치와레","우사기","모몽가","쿠리만쥬","랏코","시사","카니","모두 함께"]
    def toks(i):
        t=i["name"]
        for c in CHN:t=t.replace(c," ")
        return frozenset(x for x in re.sub(r"[()（）·・,/]+"," ",t).split() if x)
    byt=collections.defaultdict(list)
    for i in items:
        t=toks(i)
        if len(t)>=2 and i.get("price"):byt[(t,i.get("character"),i.get("price"))].append(i)
    for v in byt.values():
        if len(v)==2 and fam(v[0])!=fam(v[1]) and not all(x["id"].startswith("jp-") for x in v):
            x,y=sorted(v,key=prio);add(y,x,"R6")
    # R5 재판 후보: 일본어 공식명·캐릭터 같고 JAN 다름
    byj=collections.defaultdict(list)
    for i in items:
        if i.get("nameJa") and re.search(r"[ぁ-ヿ]",i["nameJa"]) and fam(i) in ("jp","ng","pk") and "~" not in i["id"] and not re.search(r"-0\d$",i["id"]):byj[(nja(i["nameJa"]),i.get("character"))].append(i)
    reissue=[v for v in byj.values() if len(v)>1 and len({jan_root(x["id"]) or x["id"] for x in v})>1]
    for v in reissue:
        v.sort(key=lambda x:(x.get("released") or "9",x["id"]))
        first=v[0];hs={}
        if images:
            for x in v:hs[x["id"]]=fetch_hash(x)
        for x in v[1:]:
            d=None
            if images and hs.get(first["id"]) is not None and hs.get(x["id"]) is not None:d=ham(hs[first["id"]],hs[x["id"]])
            if d is not None and d<=24:add(x,first,"R5",dist=d)
            else:rep["review"].append({"type":"재판 후보","ids":[first["id"],x["id"]],"names":[first["name"],x["name"]],"ja":first.get("nameJa"),"price":[first.get("price"),x.get("price")],"released":[first.get("released"),x.get("released")],"imgDist":d,"why":"일본어 공식명·캐릭터 같음, JAN 다름 — "+("사진 해시 거리 %s (>24: 디자인이 다를 수 있음)"%d if d is not None else "사진 비교 못 함")})
    # 합치기 (같은 대표로 모으기)
    to=collections.OrderedDict()
    for old,new,rule,kw in pairs:
        if old==new:continue
        to.setdefault(old,(new,rule,kw))
    def final(x,seen=()):
        while x in to and x not in seen:seen=seen+(x,);x=to[x][0]
        return x
    merges={o:final(o) for o in to if final(o)!=o}
    rep["auto"]=[{"old":o,"new":n,"rule":to[o][1],"oldName":by[o]["name"],"newName":by[n]["name"],**to[o][2]} for o,n in merges.items()]
    # 검수 목록: 이름만 같은 나머지
    mergedset=set(merges)|set(merges.values())
    for (k,c),v in byn.items():
        v=[x for x in v if x["id"] not in mergedset]
        if len(v)<2:continue
        prices={(x.get("price"),x.get("currency")) for x in v}
        if len(v)>=3 and len(prices)>=3:rep["kept_distinct"].append({"why":"이름만 같고 가격·판매처가 제각각 (일반명) — 별개 상품으로 유지","ids":[x["id"] for x in v][:12],"name":v[0]["name"]});continue
        sibs=len({jan_root(x["id"]) or x["id"].rsplit("-",1)[0] for x in v})==1
        rep["review"].append({"type":"같은 세트 안 같은 이름" if sibs else "이름·캐릭터 동일","ids":[x["id"] for x in v],"names":[x["name"] for x in v],"price":[x.get("price") for x in v],"released":[x.get("released") for x in v],"imgs":[(x.get("img") or "")[-40:] for x in v],"why":"디자인만 다른 형제일 수 있어 자동 병합 안 함" if sibs else "가격·발매일·사진이 달라 같은 실물인지 확정 못 함"})
    rep["review"]=[r for r in rep["review"] if not (r["type"]=="재판 후보" and any(i in mergedset for i in r["ids"][1:]))]
    rep["merges"]=len(merges);rep["canonical"]=len(set(merges.values()))
    json.dump(rep,open(D("dup_report.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print("전체",len(items),"| 자동 병합",len(merges),"(대표 상품 %d개)"%len(set(merges.values())),"| 검수 목록",len(rep["review"]),"| 일반명 유지",len(rep["kept_distinct"]))
    print(collections.Counter(to[o][1] for o in merges))
    if not apply:return rep
    # ---- 적용 ----
    dup=load("dup.json",{});hidden=load("hidden.json",[]);meta=load("merge_meta.json",{})
    cat=load("catalog.json",{"items":[]});added=load("added.json",[]);extra=load("extra.json",[])
    rm=set(merges)
    for old,new in merges.items():
        o,n=by[old],by[new];rule=to[old][1]
        dup[old]=new
        if old not in hidden:hidden.append(old)
        m=meta.setdefault(new,{"releases":[],"sales":[]})
        if not m["releases"]:m["releases"].append({"id":new,"kind":"초판","date":n.get("released") or "","price":n.get("price"),"currency":n.get("currency"),"shop":n.get("shop"),"link":n.get("link") or ""})
        kind={"R1":"예약","R2":"같은 상품(출처 중복)","R3":"추가 판매처","R4":"같은 상품(출처 중복)","R5":"재판","R6":"같은 상품(출처 중복)"}[rule]
        e={"id":old,"kind":kind,"date":o.get("released") or "","price":o.get("price"),"currency":o.get("currency"),"shop":o.get("shop"),"link":o.get("link") or ""}
        if not any(r["id"]==old for r in m["releases"]):m["releases"].append(e)
        if rule in("R3","R1") and o.get("link"):
            s={"shop":o.get("shop"),"link":o.get("link"),"price":o.get("price"),"currency":o.get("currency")}
            if s not in m["sales"]:m["sales"].append(s)
    cat["items"]=[i for i in cat["items"] if i["id"] not in rm];added=[i for i in added if i["id"] not in rm];extra=[i for i in extra if i["id"] not in rm]
    save("catalog.json",cat);save("added.json",added);save("extra.json",extra);save("dup.json",dup);save("hidden.json",hidden);save("merge_meta.json",meta)
    print("적용 완료: 제거",len(rm))
    return rep
if __name__=="__main__":
    run("--apply" in sys.argv,"--images" in sys.argv)
