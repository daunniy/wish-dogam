#!/usr/bin/env python3
"""일정 검수: 상품의 판매 예정 데이터와 data/events.js 일정이 어긋나지 않는지 확인 (읽기만 함, 파일을 바꾸지 않음)
사용: python scripts/check_schedule.py"""
import json,os,re,subprocess,time,collections
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY=time.strftime("%Y.%m.%d",time.gmtime(time.time()+9*3600))   # 한국·일본 시간
J=lambda f:json.load(open(os.path.join(R,"data",f),encoding="utf-8"))
items=J("catalog.json")["items"]+J("added.json")+J("extra.json")
ev=json.loads(subprocess.run(["node","-e","global.window={};eval(require('fs').readFileSync('%s/data/events.js','utf8'));console.log(JSON.stringify(window.DOGAM_EVENTS.items))"%R],capture_output=True,text=True).stdout)
bad=[]
dd=lambda s:s.replace("-",".")[:10]
up=[i for i in items if i.get("upcoming")]
for i in up:
    r=i.get("released") or ""
    if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}",r) and r<=TODAY: bad.append(("판매 예정인데 이미 발매일 지남",i["id"],r))
    if re.fullmatch(r"\d{4}\.\d{2}",r) and r<TODAY[:7]: bad.append(("판매 예정인데 발매 월이 지남",i["id"],r))
for i in items:
    if not i.get("upcoming") and re.fullmatch(r"\d{4}\.\d{2}\.\d{2}",i.get("released") or "") and i["released"]>TODAY: bad.append(("발매일이 미래인데 판매 예정이 아님",i["id"],i["released"]))
print("판매 예정 상품",len(up),"· 출시일 미정",sum(1 for i in up if not i.get("released")),"· 월만 공개",sum(1 for i in up if re.fullmatch(r"\d{4}\.\d{2}",i.get("released") or "")))
seen=collections.defaultdict(list)
for k,e in enumerate(ev):
    if e["e"]<e["s"]: bad.append(("종료일이 시작일보다 빠름",e["title"],e["s"]+"~"+e["e"]))
    for b in e.get("bk",[]):
        if (b.get("k") or "open")=="open" and b["at"][:10]>e["e"]: bad.append(("예약 오픈이 일정 종료 뒤",e["title"],b["at"]))
    seen[(e["s"],re.sub(r"\W","",e["title"]))].append(k)
for key,v in seen.items():
    if len(v)>1: bad.append(("중복 의심 일정",[ev[k]["title"] for k in v],key[0]))
# 발매·예약 일정 ↔ 상품의 발매일 교차 확인
byd=collections.Counter(i["released"] for i in items if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}",i.get("released") or "") and i["released"]>=TODAY and i.get("relSrc")=="market")
evd={dd(e["s"]) for e in ev if e["t"] in("발매","예약")}
for d,n in sorted(byd.items()):
    if d not in evd: bad.append(("공식몰 발매일에 맞는 일정이 events.js에 없음",d,f"{n}개 상품"))
for e in ev:
    if e["t"] in("발매","예약") and e["link"].startswith("https://chiikawamarket.jp/collections/") and dd(e["s"]) not in byd and dd(e["s"])>=TODAY: bad.append(("일정은 있는데 해당 날짜 공식몰 상품이 없음",e["title"],e["s"]))
for b in bad: print("⚠",*b)
print("문제 없음" if not bad else f"{len(bad)}건 확인 필요")
