"""개별 상품 분리 감사 (읽기 전용) → data/split_review.json
  · 이름에 '전 N종/랜덤/아소트/블라인드'가 있는데 캐릭터·디자인별 상품으로 나뉘지 않은 것
  · 캐릭터가 여러 명인데 한 상품으로 묶인 것 (2캐릭터가 한 디자인인 '리버시블 파우치' 같은 건 제외: 이름에 '~가 된' 등)
  자동으로 쪼개지 않는 이유: 공식 개별 이미지가 없으면 단체컷에서 직접 크롭해야 하고(크롭은 사람이 좌표 확인), 구성명을 공식이 안 밝힌 랜덤은 임의로 만들면 안 되기 때문.
"""
import json,os,re,collections,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=lambda f:os.path.join(ROOT,"data",f)
s=open(D("bundle.js"),encoding="utf-8").read();B=json.loads(s[len("window.DOGAM_DATA="):s.rindex(";")])
items=B["catalog"]["items"]+B["extra"];ids={i["id"] for i in items}
split_js=open(D("split.js"),encoding="utf-8").read()
kids=collections.Counter(i["id"].split("~")[0] for i in items if "~" in i["id"])
rx=re.compile(r"(전|총)\s*\d+\s*종|全\s*\d+\s*種|\d+\s*종\s*랜덤|ランダム|アソート|ブラインド|랜덤|블라인드")
out={"setLike":[],"multiChar":[]}
for i in items:
    t=(i["name"] or "")+(i.get("nameJa") or "")
    if "~" in i["id"] or i["id"] in kids or i["id"] in split_js:continue
    if rx.search(t):
        out["setLike"].append({"id":i["id"],"name":i["name"],"price":i.get("price"),"shop":i.get("shop"),"img":bool(i.get("img")),"note":"랜덤/세트 표기 — 구성(디자인 목록)을 공식에서 확인해 분리 필요" if not re.search(r"세트|set",t,re.I) else "세트 구성 확인 필요"})
    elif len(i.get("chars") or [])>1 and not re.search(r"가 된|&|와 |과 |그리고|·|모두",i["name"]) and i.get("character") not in("모두 함께",):
        out["multiChar"].append({"id":i["id"],"name":i["name"],"chars":i["chars"]})
out["counts"]={k:len(v) for k,v in out.items() if isinstance(v,list)}
json.dump(out,open(D("split_review.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(out["counts"])
