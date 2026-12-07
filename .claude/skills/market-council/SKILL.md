---
name: market-council
description: 세 페르소나(A 신한투자증권 담당, B 타사 리포트·시중 데이터 담당, C 외신 담당)로 리포트·외신을 수집·정리하고 예측 장부와 이슈 트래커를 갱신하며, "논의해줘" 요청 시 세 페르소나의 시장 논의를 거쳐 결론 보고서를 Claude Docs로 작성한다. "A/B/C 업데이트", "신한 뷰 정리", "외신 정리", "논의해줘", "적중도 점검" 요청 시 사용.
---

# 시장 논의 위원회 (A·B·C)

코드와 데이터는 저장소의 `council/` 폴더. 모든 명령은 `council/` 안에서 실행한다.
처음 실행하는 컨테이너라면: `pip install -q yfinance pandas` (pdftotext는 poppler-utils).

## 0. 원칙
- 숫자·주장은 원문 그대로 옮기고, 모든 주장 옆에 출처(증권사·애널리스트·날짜 또는 매체·기사 링크)를 단다.
- 리포트에 없는 해석은 페르소나의 의견으로 분명히 구분해 적는다("A 해석:", "C 판단:").
- 결과를 지어내지 않는다. 새 자료가 0건이면 0건이라고 쓴다.
- FnGuide·외신 사이트에 로그인해 수집하지 않는다.

## 1. 수집
| 페르소나 | 자료 | 방법 |
|---|---|---|
| A | 신한투자증권 시황·투자전략·경제·채권·산업 | `python collect_naver.py --since <날짜>` → `ledger/report_index.csv` 의 persona=A, 본문은 `text_path` |
| B | 한화·유진·KB(시황) 등 | 같은 명령의 persona=B |
| B | NH·신영(김효진)·KB 전략·해외주식 전략·해외 IB | Google Drive `주식전략` 폴더(id `1MgqvsYEPdG05oBmor4DqE-LkrB-M3oay`), `createdTime` 으로 새 파일만. 파일명 `증권사_카테고리_제목_YYYYMMDD.pdf` |
| B | 시장 데이터 | `market_deck/output/prices.csv`(없으면 `cd ../market_deck && python build.py`), 선행 EPS·PER `market_deck/inputs/valuation_*.xlsx` |
| C | WSJ·Barron's·FT·Economist | Gmail 라벨 `WSJ`, `Barron's`, `FT`, `Economist` 의 최근 메일만 검색해 읽는다(다른 메일은 열지 않음). Gmail 커넥터가 없으면 그 사실을 적고 공개 RSS(`.claude/skills/market-research/scripts/fetch_news.py`)로 제목·요약만 쓴다 |

- 필독: `report_index.csv` 의 `must_read`(유진 허재환)와 드라이브의 신영 김효진 리포트는 반드시 정독한다.
- 같은 리포트가 네이버와 드라이브에 다 있으면 하나만 쓴다.
- 신한 산업분석은 요약만 보고, 국내 섹터 뷰에 쓰이는 것만 본문을 읽는다.

## 2. 페르소나별 정리 → `council/notes/<날짜>_<A|B|C>.md`
**A (신한)**: 자산별 현재 뷰(글로벌 증시, 한국 증시, 국내 섹터, 글로벌 채권, 국내 채권, 환율) — 방향, 밴드·목표치, 핵심 근거 3개, 리스크. 직전 노트 대비 바뀐 것.
**B (타사·데이터)**: 증권사별 투자 의견, 포인트, 그 이유. 신한 뷰와 같음/다름. 시장 데이터가 각 주장과 맞는지(숫자 근거).
**C (외신)**: 오늘의 중요 기사(시장 영향 순), 시장이 이렇게 움직인 이유, 새로 떠오른 이슈, 이슈별 확대 요인/축소 요인.

## 3. 장부 갱신
### 예측 장부 `ledger/predictions.csv` (A·B)
리포트가 **검증 가능한 전망**을 낼 때만 한 줄씩 추가한다. 한 리포트에 여러 줄 가능.
- `point`: 리포트가 예견한 포인트(전제·촉매). 예) "12월 FOMC 인상 후 2027년 인하 신호"
- `point_check`: 그 포인트의 실현을 무엇으로 판단할지. 예) "12월 점도표 2027년 중간값 < 현재 금리"
- `asset`, `direction`(up/down/outperform/underperform), `benchmark`(상대 의견일 때), `target`(밴드·목표치), `horizon_end`(리포트가 말한 기간, 없으면 월간 1개월·연간 전망 12개월 후)
- `rationale`: 애널리스트가 든 이유(짧게, 원문 숫자)
- `asset` 이름은 `assets.py` 의 키를 쓴다. 없으면 추가한다.

**2단계 평가** (논의 전에 실행):
1. **포인트 실현**: Claude가 `point_check` 기준으로 판정해 `point_status`(realized / partial / not_realized / pending)와 `point_evidence`(근거 수치·기사·날짜)를 적는다.
2. **가격 반응**: `python evaluate.py` 가 `price_change`, `excess_vs_benchmark`, `price_status`(hit/miss/interim-*)를 채운다.
해석 4칸: 포인트 실현+가격 적중(논리 맞음) / 실현+가격 빗나감(논리 연결 실패) / 미실현+가격 적중(운 또는 다른 이유) / 미실현+빗나감.

### 이슈 트래커 (C)
- `ledger/issues.csv`: 이슈별 현재 상태(강도 1–5, 추세 ↑/→/↓, 확대 요인, 축소 요인, 영향 자산, 대표 출처)
- `ledger/issue_log.csv`: 날짜별 변화 한 줄씩(무엇이 바뀌었나, 출처 링크)

## 4. 논의 ("논의해줘" — 기간 지정이 없으면 직전 논의 이후)
순서대로 진행하고 각 단계에서 세 페르소나의 발언을 구분해 적는다.
1. **신한 뷰 vs 실제**: A 장부의 2단계 평가 결과. 맞은 것·틀린 것과 그 이유.
2. **컨센서스 vs 실제**: B 장부의 같은 평가. 신한과 타사 중 누가 더 맞았나, 왜.
3. **바뀐 것**: 과거 예측 이후 달라진 현상, A·B 의견에서 새로 업데이트된 것.
4. **놓친 것**: C가 외신·이슈 트래커 기준으로 A·B가 놓치거나 등한시한 내용 지적.
5. **앞으로도 유효한 것**: A·B 주장 중 계속 의미 있는 것과 그 조건(무엇이 깨지면 무효인가).
6. **결론**: 자산별 한 줄 결론과 방향, 신뢰도, 점검할 지표·일정.

**모든 의견에는 논리 + 근거 그래프**: A의 의견을 뒷받침할 때, 결론이 A(또는 B)의 의견을 따를 때 모두
① 논리(주장 → 근거 → 그래서) ② 근거 그래프 1개 이상 ③ 반대 근거 한 줄을 붙인다.
근거 그래프 데이터는 `python chart_rows.py <자산> <시작일> [--vs 비교자산] [--mark 날짜:라벨] [--band 하단:상단]` 로 만든다
(리포트 발간일·밴드·목표치를 차트 위 표시로 넣어 "말한 것 vs 실제"가 보이게).

## 5. 보고서: Claude Docs
- docs 스킬(또는 `mcp__Claude_Docs__guide` topic.index, topic.charts)을 먼저 읽고 그 규칙대로 만든다. 차트는 위 rows로 Docs 안에서 직접 그린다(PNG 붙이지 않음).
- 구성: `references/report_template.md`.
- 끝나면 `council/reports/<날짜>_discussion.md` 에 문서 링크와 결론 요약을 남기고, 장부·노트와 함께 커밋한다.
