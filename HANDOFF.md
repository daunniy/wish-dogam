# HANDOFF (2026-12-07)

## 진행 상태 (2026-12-07 세션 2 후반)
- 메루카리 수집은 계속 중단(`SKIP_MERCARI=1`). 이후 시세는 사용자가 메루카리 SOLD·야후 옥션 낙찰가를 직접 확인해 등록하는 방식으로 진행 예정(미착수). 3·5·6번(정가-실거래가 비교·시세 이력·목표가 알림)은 그 방식 확정 후.
- 완료·배포: 해외 구매 비용 계산기(`#fCalc`, 기본값은 `DOGAM_PROFILE.set({calc})`), TOP 버튼(`#toTop`), 반다이 캔디 신상 10종(`bd-`), 순위 미집계 상태.
- **일정 검수(이번 작업)**
  - 원인: 일본 공식몰 상품의 `released`가 Shopify `published_at`(등록일)이었고, `upcoming`이 발매 뒤에도 안 꺼졌음(315개 중 219개가 이미 발매일 지남).
  - `scripts/update.py` `release_map()`/`apply_release()`: 공식몰 컬렉션 `YYYYMMDD`(발매)·`preYYYYMMDD`(예약)로 발매일 확정(`relSrc:"market"`, 예약은 `preorder:true`). 컬렉션에 없는 판매 예정 상품은 `released:""`(출시일 미정)로 두고 등록일은 `regAt`에 보관. 발매일이 지난(KST) 판매 예정은 자동 해제. `to_item`도 같은 규칙.
  - 데이터 적용 결과: 판매 예정 201개(날짜 확정 88, 미정 110, 월만 공개 3), stale 0.
  - `data/events.js`: 가마쿠라점 입장 추첨 신청·마감·발표 3회분(공식 보도자료), 클리닉 2탄 일반 발매 12/11 11:00·랜드 추첨 마감/발표, 12/18 마켓·치이프라 선행 예약 11:00, 클리닉 2탄 예약 상품(발송은 2027년 4월 중순 이후 — 예약 시작과 발송 구분), 베이커리 mini 12/18 오픈(장소·시간은 공식 페이지 확인 전이라 비워 둠). bk에 `k`(open/close/result) 추가, 일부 항목은 `src` 링크 배열.
  - 화면(일정 탭): KST 기준 D-DAY, 날짜 오름차순, 필터(전체·신상품·예약판매·재입고·이벤트·쿠지), POP UP STORE 3곳 이상 묶음 펼치기, 신청 시작/마감/발표 구분 배지, 공식 출처 링크. 내 굿즈 태그: "판매 예정 · D-n / 출시일 미정", "발매 완료 · 품절"(발매와 재고 별개). `relD`는 날짜까지 확정된 값만 사용(월·기간만 공개된 건 날짜로 변환 안 함).
  - 검수 스크립트 `scripts/check_schedule.py`(읽기 전용): 지난 발매일의 판매 예정, 중복·역전 일정, 공식몰 발매일과 events.js 불일치 확인. 현재 "문제 없음".
  - 이 환경에서 못 읽은 곳: chiikawabakery.jp, chiikawamogumogu.jp(차단) — 해당 상세는 사용자가 확인한 날짜만 반영. 12/11 11:00·12/18 11:00 시각은 사용자 제공 공식 일정 기준(컬렉션 페이지에는 날짜만 있음).

## 완료
1. **미니소 중국 크리스마스 2026** — `data/added.json`, 36개 (main 배포됨)
   - 선물 기연(礼物奇遇)·블루 화이트(蓝白物语): 캐릭터별 등록, CNY 공식 정가, 발매일 2026.11.06
   - 느긋한 블루톤(松弛蓝调) 블라인드 파우치 8종: 59위안, `priceEst:true, estKind:"online"` (온라인가, 공식 정가 미확정), 발매일 2026.11.20
   - 이미지: unayaha 홍보컷(여러 캐릭터) URL, 메모에 "여러 캐릭터가 함께 나온 홍보컷"
   - ID: `ms-xmas26-*`, `ms-wxmas26-*`, `ms-bluetone26-*`
   - `index.html` priceHtml: `estKind:"online"` → "온라인가" 표시
2. **메루카리 주간 순위 재작성** (커밋만, main 미배포)
   - `scripts/update.py`
     - `mkt_job`: 구매대행·가품 매물 제외(`AGENT_MK`), 관측 기록(`_obs`, `_cap`) 반환
     - `rank_obs_load/add`, `rank_table`, `build_rank`: 월~일 KST 주 단위 누적 → `data/rank_obs.json`, 지난주 확정 순위 → `data/rank_hist.json`
     - 같은 매물이 여러 상품에 걸리면 제외, 3건 미만 보류, 출시 전 제외
     - 지난주 기록이 없으면 변동은 null, 신규 출품·급상승은 "미집계"
     - `bundle()`이 `rank7` 결과를 bundle.js에 넣음
   - `index.html`
     - 홈 "이번 주 순위"가 `RANK7`을 사용 (기존 `recent*7/30` 가짜 추정 제거)
     - `volOf`(인기순 정렬)도 같은 데이터 사용
     - 순위 상세 시트 `#rOverlay`/`renderRank7()` 추가: 순위·변동·관측 건수·중앙값·범위·정가·프리미엄·표본·신뢰도·링크, 출시 예정은 시리즈별로 묶음

## 기존 순위의 오류 (수정 이유)
- 검색 결과를 최대 120건만 가져와서 건수가 상한값에 걸렸어 (rec7≈recent).
- 같은 매물이 여러 상품에 중복으로 집계됐어 (모몽가 E상 7종이 모두 72건).
- 2,666개 상품은 30일 건수 × 7/30을 거래량처럼 표시하고 있었어.
- 상품마다 조회일이 달라 집계 주가 섞여 있었어.
- 시각은 매물 `updated`(마지막 수정 시각)라서 판매완료 시각이 아니야 → 지금은 "관측 기반 추정"으로 표시해.

## Git / 배포
- 작업 브랜치 `claude/vigilant-albattani-ul12e1`: 순위 작업 커밋 + push
- main(`6e8e494`)에는 미니소 작업까지만 들어가 있어. 순위 작업은 아직 main에 안 올렸어.
- main에 push하면 `.github/workflows/update.yml`이 자동 배포해. `data/bundle.js`는 gitignore라 배포할 때 생성돼.
- `data/added.json`은 한 줄짜리 JSON이라 merge 충돌이 나. main 최신본을 기준으로 바뀐 항목만 다시 끼워 넣어서 해결했어.

## 테스트
- 순위 로직 단위 테스트 ALL OK: 임시 폴더 사본에서 실행했고 실제 data는 건드리지 않았어. 확인한 항목: 대행·세트 제외, 지난주 제외, 매물 중복 제거, 모호 매물 제외, 보류, 출시 전 제외, 중앙값·프리미엄, 주 바뀔 때 hist 기록과 변동 계산. 스크립트는 `/tmp/claude-0/s/442589817610/scratchpad/test_rank.py`인데 세션 임시 폴더라 사라질 수 있어.
- `node --check`로 inline 스크립트 2개 통과
- Playwright 모바일(iPhone 13) 확인: 홈 순위 섹션 정상, 상세 시트 정상, 콘솔 에러 0
  - 데이터 0건이라 지금은 "순위 보류"가 정상 상태야.
  - 카드 레이아웃은 브라우저 안에서만 가짜 값을 넣어 확인했고, 파일에는 저장하지 않았어.
- 실제 메루카리 수집 테스트는 안 됐어. 이 환경에서 접근이 차단돼 있어서, 실제 데이터는 GitHub Actions가 다음에 돌 때 처음 쌓여.

## 접근 제한 (이 작업 환경의 네트워크 정책)
- 차단: jp.mercari.com, api.mercari.jp, help.jp.mercari.com, sej.co.jp, chiikawamogumogu.jp, chiikawabakery.jp, x.com, unayaha.com, sina.cn, daunniy.github.io
- 접근 가능: chiikawamarket.jp, bandai.co.jp, anymy.jp, segaplaza.jp, prtimes.jp, parade-inc.net, tobeol.com

## 미완료
- 사용자 요청 2~8번 중 순위 말고는 착수하지 않았어.
  - 일본 신상품·이벤트 등록: 웨하스, 세븐일레븐, 에니마이쿠지, 12/18 마켓·SEGA·베이커리, 모구모구 가마쿠라, 크리스마스 마켓 수주, 인형뽑기 경품
  - 클리닉 2탄은 자동 업데이트로 이미 73개(`jp-`, released 2026.12.11)가 들어와 있어. 개별 검증은 안 했어.
  - 이미지 점검(깨짐·중복), 소식 수집처 확대(`data/sources.json`, `scripts/collect.py`), 예약 자동 종료 처리
- 미니소와 토벌수첩 중복 통합은 못 했어. 이미지를 비교할 수 없어서야.
  - 후보: `tbx-u-p64abd43427-*`, `tbx-u-p40b5b420d9-*`, `tbx-u-p93353ec08a-*`, `tbx-u-pce55a7175c-*`, `tbx-u-p7e796894a3-*`
  - 통합할 때는 `data/dup.json`에 `{기존ID: 새ID}`를 추가하고 added.json에서 기존 항목을 빼. 화면의 `merge()`가 사용자 기록(status·paid 등)을 새 ID로 옮겨줘.
- **사용자 결정 필요**: `scripts/mercari.py`가 웹 클라이언트 서명(DPoP)을 흉내 내서 비공개 API를 호출하고 있어. 사용자가 요구한 "이용약관 준수"와 충돌할 수 있어서 계속 쓸지 확인이 필요해. 끄려면 `SKIP_MERCARI` 환경변수를 써.

## 주의
- 사용자 기록은 item id로 저장돼. ID를 바꾸지 말고, 통합은 dup.json으로 해.
- bundle 단계에서 메모 중 `사진|출처|이미지|토벌수첩` 같은 단어가 든 부분은 지워져.
- `series`는 일본 공식 시리즈만 남아. 미니소 시리즈명은 메모에 적어뒀어.
- 환율: 실시간 조회(open.er-api), 실패하면 캐시값, 캐시도 없으면 `RATES={JPY:9.4,CNY:190}`. 코드는 바꾸지 않았어.
- data 파일을 저장할 때는 `ensure_ascii=False, separators=(",",":")` 형식을 유지해. diff를 최소로 하려는 거야.
