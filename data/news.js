/* 소식 탭 보조 데이터: 공식 계정 · 만화(단행본·잡지) 소식
   (공식몰·가챠 신상, 애니 영상, 일번쿠지는 자동으로 들어와요)
   c: manga 만화·책 / collab 콜라보·이벤트 (공식 계정 발표만)
   d: 소식이 나온 날   when: 발매·진행 날짜 (있으면)   src: 출처   link: 원문    만화(c:"manga"): link 일본어 원본 트윗 · ko 한국어 번역 트윗 · kosrc 번역한 곳 · img 만화 이미지
*/
window.DOGAM_NEWS={updated:"2026-12-01",
accounts:[
 {g:"치이카와 핵심",list:[["치이카와 원작 공식","ngnchiikawa","원작 만화"],["나가노 작가","ngntrtr","작가 공식 · 만화 연재"],["치이카와 굿즈 공식","chiikawa_kouhou","신상품·콜라보·이벤트"],["치이카와 마켓","chiikawa_market","공식 온라인 판매 · 쿠지 공지"],["치이카와 마켓 한국어","chiikawa_m_kr","한국어 신상품 공지"],["치이카와 코믹 공식","chiikawa_comic","단행본 소식"],["애니메이션 치이카와","anime_chiikawa","애니 소식"],["나가노 굿즈 공식","ngngoods_kouhou","나가노 캐릭터 굿즈"]]},
 {g:"만화",list:[["ちいかわ 연재 (나가노)","ngnchiikawa","만화 원본이 제일 먼저 올라옴"],["신책방","lwlwlwchj","한국어 팬 번역 (비공식)"]]},
 {g:"한국",list:[["치이카와 한국 공식","ChiikawaKr","한국 콜라보·이벤트"],["치이카와샵 한국","chiikawashop_kr","용산점·한국 한정"]]},
 {g:"쿠지·가챠·반다이",list:[["이치방쿠지","ichibanKUJI","일번쿠지·온라인 쿠지"],["반다이 가샤폰","Gashapon_Bandai","가챠·가샤폰 온라인"],["키탄클럽","kitan_club","가챠"],["반다이 캔디","candytoy_c","식완·젤리·피규어"],["반다이 스피리츠","BANDAI_SPIRITS","피규어"],["반프레스토","BANPRE_PZ","경품"],["프리미엄 반다이","p_bandai","한정 예약 상품"],["타카라토미아츠","tartsPR","가챠·잡화"]]},
 {g:"인형뽑기·게임센터 경품",list:[["남코 프라이즈","namco_prize","반다이남코 경품"],["타이토","Taito_Toys","경품"],["후류","FURYU_prize","경품"],["세가 프라이즈","seganewsnavi","경품"],["에이코","EikohM","경품"],["GiGO","GENDA_GiGO","게임센터"],["모리 판타지","mollyfantasy_of","게임센터"]]},
 {g:"라이선스 굿즈 제조사",list:[["엔스카이","ensky_ZAKKA","잡화·문구"],["마리모크래프트","marimo_craft","잡화"],["마리모크래프트 이벤트","marimocraft_eve","이벤트 한정"],["선스타 문구","sunstar_now","문구"],["카미오 재팬","kamiojapan","문구"],["티즈팩토리","tsfactory","잡화"],["그루만디즈","gourmandise_tw","폰케이스·잡화"],["쇼비도","shobido_jp","코스메·잡화"],["리멘트","rement_official","미니 피규어"]]},
 {g:"매장·지역 한정",list:[["치이카와 랜드","chiikawa_land","공식 매장"],["마지카루 치이카와","magi_chiikawa","매지컬 치이카와 스토어"],["지역 한정 치이카와","gtchiikawa","지역 한정 굿즈"],["모구모구 혼포","chiikawamgmg","교토·가와고에"],["치이카와 베이커리","chiikawabakery","베이커리"],["치이카와 레스토랑","THEGUESTcafe","레스토랑"],["치이카와 라멘 부타","chiikawaramennp","라멘 부타"],["치이카와 포켓","chiikawa_pt_jp","게임·포켓 굿즈"]]}
],
items:[
{d:"2026-11-30",c:"collab",img:"img/news/caribbean.jpg",title:"캐리비안 베이 × 먼작귀 '윈터 스파'",sum:"12/3부터 내년 3/1까지. 원작 온천 분위기를 살린 스파, 캐릭터 조형물, 사우나, 밤만쥬 테마 포차가 운영돼. 한정 굿즈(온천 가습기·사우나 핸드타월·헤어핀·랜덤 키링)와 감옥 테마 네컷사진도 있고, 캐비 방문 당일 에버랜드 무료 투파크 이벤트도 해.",when:"2026-12-03",w:"오픈",src:"삼성물산 공식 뉴스룸",link:"https://news.samsungcnt.com/ko/%ec%a0%84%ec%b2%b4%ea%b8%b0%ec%82%ac/%eb%a6%ac%ec%a1%b0%ed%8a%b8%eb%b6%80%eb%ac%b8/2026-11-%ec%b9%98%ec%9d%b4%ec%b9%b4%ec%99%80%ec%99%80-%ed%95%a8%ea%bb%98%ed%95%98%eb%8a%94-%ea%b2%a8%ec%9a%b8-%ec%8a%a4%ed%8c%8c-%ec%97%ac%ed%96%89-%ec%ba%90%eb%a6%ac%eb%b9%84%ec%95%88-%eb%b2%a0%ec%9d%b4/"},
{d:"2026-11-26",c:"collab",title:"치이카와 크리스마스 마켓 굿즈 수주판매 (일반 고객)",sum:"수량 한정 예약판매에서 주문량만큼 만드는 수주판매로 바뀌었어. 행사 티켓 소지자는 12/4 12:00~12/25 23:59, 일반 고객은 12/26~1/10에 치이카와 포켓 굿즈 스토어에서 살 수 있어. 일반 판매 대상 상품은 추가 공지 확인.",when:"2026-12-26",w:"일반 수주판매",src:"치이카와 크리스마스 마켓 공식 공지",link:"https://chiikawa-pocket-goods-store.com/"},
{d:"2026-11-26",c:"collab",title:"치이카와 크리스마스 마켓 수주판매 (티켓 소지자)",sum:"행사 티켓 소지자 대상 수주판매가 12/4 12시에 시작해서 12/25 23:59까지 이어져.",when:"2026-12-04",w:"티켓 소지자 수주판매",src:"치이카와 크리스마스 마켓 공식 공지",link:"https://chiikawa-pocket-goods-store.com/"},
{d:"2026-11-28",c:"kuji",title:"2026 겨울 에니마이쿠지 치이카와",sum:"코타츠 디오라마 피규어, 코끼리 가습기, 연결형 마스코트 등 겨울 집콕 콘셉트 굿즈. 일본 세븐일레븐·이토요카도에서 판매.",when:"2026-12-12",w:"발매",src:"에니마이쿠지 공식",link:"https://x.com/enymaikuji"},
{d:"2026-11-27",c:"maker",title:"치이카와 만마루야키 초콜릿맛",sum:"반다이 캔디 식완 신상. 12/1 출시.",when:"2026-12-01",w:"출시",src:"반다이 캔디 공식",link:"https://candy.bandai.co.jp/"},
{d:"2026-11-27",c:"maker",title:"치이카와 휘핑 데코 거울",sum:"반다이 신상 · 1,100엔.",when:"2026-12-21",w:"발매",src:"반다이 공식",link:"https://candy.bandai.co.jp/"},
{d:"2026-11-27",c:"maker",title:"치이카와 북마크 컬렉션 Vol.6",sum:"책갈피 컬렉션 6탄.",when:"2026-12-21",w:"발매",src:"반다이 공식",link:"https://candy.bandai.co.jp/"},
{d:"2026-11-27",c:"prize",title:"랏코 · 헌책방 돔 쿠션",sum:"일본 게임센터 크레인게임 경품.",when:"2026-12-18",w:"등장",src:"일본 크레인게임 경품",link:"https://x.com/chiikawa_kouhou"},
{d:"2026-11-20",c:"collab",title:"치이카와 파크 크리스마스 한정 테마",sum:"11/20~12/25 크리스마스 한정 테마로 운영돼.",when:"2026-12-25",w:"까지",src:"치이카와 파크 공식",link:"https://chiikawapark-tokyo.jp/"},
{d:"2026-11-24",c:"collab",title:"치이카와 포켓 크리스마스 리스 카드 특전",sum:"11/24~12/25 치이카와 포켓 굿즈 스토어 크리스마스 리스 카드 특전.",when:"2026-12-25",w:"까지",src:"치이카와 포켓 공식",link:"https://chiikawa-pocket-goods-store.com/"},
{d:"2026-11-11",c:"collab",title:"포토그레이 × 치이카와 '제초자격증' 프레임",sum:"11/11~내년 3/16 포토그레이에서 제초자격증 포토프레임을 찍을 수 있어.",when:"2027-03-16",w:"까지",src:"포토그레이",link:"https://x.com/ChiikawaKr"},
{d:"2026-11-25",c:"collab",img:"img/news/everland.jpg",title:"에버랜드 × 먼작귀 '홀리데이 위시'",sum:"국내 테마파크 첫 먼작귀 공식 협업이야. 12/19부터 내년 3/24까지 열리고, 포토존·체험 콘텐츠·한정 굿즈를 준비한대. 세부 프로그램은 에버랜드 홈페이지·SNS에 순서대로 공개돼. 에버랜드·캐리비안 베이 한정 콜라보 굿즈는 12월 중순부터 순차 출시.",when:"2026-12-19",w:"오픈",src:"삼성물산(에버랜드 운영사) 공식 뉴스룸",link:"https://news.samsungcnt.com/ko/%EC%A0%84%EC%B2%B4%EA%B8%B0%EC%82%AC/%EB%A6%AC%EC%A1%B0%ED%8A%B8%EB%B6%80%EB%AC%B8/2026-11-%EC%98%AC%EA%B2%A8%EC%9A%B8-%EC%97%90%EB%B2%84%EB%9E%9C%EB%93%9C%C2%B7%EC%BA%90%EB%A6%AC%EB%B9%84%EC%95%88-%EB%B2%A0%EC%9D%B4%EC%97%90-%EB%A8%BC%EC%9E%91%EA%B7%80-%EB%9C%AC%EB%8B%A4/"},
{d:"2026-11-18",c:"collab",img:"img/ev/sendai.jpg",title:"더현대 서울 '치이카와 클리닉' 팝업 2차 예약",sum:"11/27~1/10 100% 사전예약제 팝업이야. 2차 예약(12/11~1/10 입장)은 12/7 14시에 열려.",when:"2026-12-07",w:"예약 오픈",src:"대원미디어 · 팝콘D플레이 공식 예약",link:"https://www.popcondplay.com/reserve/view/121"}
]};
