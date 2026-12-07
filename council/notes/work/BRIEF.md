# 정독 공통 지침 (2026-12-07 논의)

목적: 최근 1개월(2026-11-07~12-07) 시장을 판별하고, 앞으로 시장을 움직일 동인별로 각 리포트의 의견·근거가 합당한지 판정한다.
과거 적중도 평가는 부차적이다. 모든 내용은 한국어. 숫자는 원문 그대로(단위·기준일). 지어내지 않는다.

## 동인 후보 (C 외신 진단 기준, driver_id)
- D1 AI 투자 사이클 신뢰 훼손 — 엔비디아 내부통제 결함·10-Q 지연(12/05), 젠슨 황 사임(11/12)·복귀(11/24), OpenAI 매출 목표 미달. 한국 반도체로 직접 전이(SK하이닉스 매출 약 1/5이 엔비디아).
- D2 연준 긴축 재개·美 장기금리 5% — Fed 상단 4.00%, 12/9 FOMC 25bp 인상 유력, 11월 CPI 12/10. 美 2Y 4.86%, 10Y 5.08%.
- D3 달러 재강세·엔 160엔 vs 원화 강세 괴리 — DXY 105(1M +2.6%), 원/달러 1314(1M -3.1%, 6M -14.3%), BOJ 12/17–18.
- D4 AI 자금조달 부담 — Anthropic IPO 등 주식 공급, 크레딧 경고.
- D5 미·중 기술통제 확대·휴전 불안 (MATCH Act 등)
- D6 중동·유가 — WTI 84(1M -7%), 공급 과잉 vs 호르무즈
- D7 美 고용 둔화·스태그플레이션 논쟁 — 11월 비농업 -6천명, 실업률 4.0%
- D8 한국 고유 요인 — 한은 기준금리 3.25%(11/26 인상), 주주가치 제고(밸류업), 외국인 수급, 반도체 이익 정점 논쟁
리포트가 이 밖의 동인을 말하면 새 id(D9~)를 제안하고 이름을 적는다.

## 시장 팩트 (12/04~12/07 기준)
S&P500 7297(1M -5.1%, 11/20 저점 6910), 나스닥 1M -6.0%, VIX 21.7(11/20 35.9), KOSPI 5224(1M +3.2%, 3M -25.3%, 6M -36%), KOSDAQ 706(1M +9.6%),
대만 1M -2.1%, 닛케이 1M +3.8%, 美 2Y 4.86%, 10Y 5.08%, 국고 3Y 3.74%, 10Y 3.93%, 회사채 AA- 3Y 4.40%, 한은 3.25%, DXY 105.0, 원/달러 1314, 엔/달러 160.8, WTI 84.4, 금 3780(1M -7%), 구리 1M -10%.
일별 가격: /home/user/Stock-screening-by-prices/market_deck/output/prices.csv. 다른 자산은 `cd /home/user/Stock-screening-by-prices/council && python3 chart_rows.py <자산> <시작일>` (자산 이름은 council/assets.py 키).

## 출력 형식
1) 노트 md: 리포트별(날짜·증권사·애널리스트·제목) 핵심 주장과 근거 → 동인별 정리(이 증권사는 각 동인을 어떻게 보나) → 뷰의 변화(기간 중 바뀐 것) → 데이터로 확인한 점.
2) claims CSV 헤더(정확히):
claim_id,date,persona,broker,analyst,report_title,source_key,driver_id,claim,stated_evidence,data_check,news_check,verdict,verdict_reason,counter_evidence,still_valid_if,chart_hint
 - source_key = report_index.csv 의 key. driver_id = D1~D8(또는 새 id). news_check: 위 동인 설명(외신)과 일치/상충 한 줄.
 - verdict: 합당 / 부분 합당 / 근거 약함 / 반박됨. still_valid_if: 무효 조건. chart_hint: 근거 차트 제안(자산·기간·표시할 날짜/밴드).
 - 중요한 주장만(리포트당 0–5개). 같은 주장이 반복되면 최신 리포트 하나로 대표하고 notes에 반복을 적는다.
3) predictions CSV 헤더(정확히):
pred_id,persona,broker,analyst,report_date,report_title,source_key,point,point_check,asset,direction,benchmark,target,horizon_end,rationale,point_status,point_evidence,price_start,price_now,price_change,excess_vs_benchmark,price_status,evaluated_on,notes
 - 검증 가능한 전망만. asset 은 council/assets.py 키 또는 공란. direction up/down/outperform/underperform. price_*·point_status 공란.
CSV는 Python csv 모듈, utf-8-sig.

애널리스트 이름은 본문 첫 페이지에서 찾는다(없으면 공란). 본문 파일 경로는 report_index.csv 의 text_path(council/ 기준 상대경로).
