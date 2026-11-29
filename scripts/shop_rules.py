import re
RULES=[
 ("미니소",r"미니소|MINISO|名創"),
 ("중국 한정",r"상하이|베이징|중추절|중국|광저우|청두|선전|항저우|上海|北京|中国|中秋|미니소|MINISO|티몰"),
 ("홍콩 한정",r"홍콩|香港"),("대만 한정",r"대만|타이베이|타이완|台湾|台北"),
 ("한국 한정",r"한국|서울|부산|한복|韓国|ソウル|먼작귀"),
 ("특전",r"특전|입장 ?특전|비매품|노벨티|ノベルティ|特典"),
 ("경품(프라이즈)",r"경품|프라이즈|プライズ|크레인|타이토|세가|후류|FuRyu|SEGA"),
 ("이치방쿠지·쿠지",r"쿠지|くじ|이치방"),
 ("가챠",r"가챠|ガチャ|캡슐|カプセル|가샤폰|ガシャ"),
 ("반다이 식완",r"식완|食玩|웨하스|ウエハース|캔디토이"),
 ("기타 콜라보·이벤트",r"콜라보|ANA|EDWIN|산리오|サンリオ|JR|로손|ローソン|패밀리마트|세븐|유니클로|UNIQLO|GU |쿠라스시|くら寿司|맥도날드|미스터도넛|팝업|POP ?UP|ポップアップ|카페|カフェ|전시|展|이벤트|박람회|극장판|영화관|映画"),
]
def classify(i,T=None):
    if i.get("kind") in ("지역 플레이트","지역 한정") or re.search(r"지역 한정|ご当地|지역 플레이트",i.get("name","")):return "일본 지역 한정"
    L=i.get("link") or ""
    if "nagano-market" in L:return "나가노 마켓"
    txt=" ".join([i.get("name",""),i.get("mkq",""),i.get("series","") or ""])
    for s,rx in RULES:
        if re.search(rx,txt,re.I):return s
    if i.get("kind")=="경품":return "경품(프라이즈)"
    r=T.get(i["id"][4:]) if T else None
    src=(r or {}).get("src") or ""
    if "chiikawamarket" in L or "chiikawamarket" in src or (r and r.get("m")):return "일본 공식몰"
    if "parade-inc" in src:return "일본 공식몰"
    if "nagano" in src:return "나가노 마켓"
    return "일본 공식몰" if i.get("currency")=="JPY" else "기타 콜라보·이벤트"
