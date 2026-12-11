# 퇴직연금 자산배분 툴 (MVP)

고객의 투자기간·목표수익률을 입력하면 **자산군 비중 → 개별 상품 비중**을 산출하고,
몬테카를로로 은퇴 시점 적립금 분포와 목표금액 달성 확률을 보여줍니다.

```bash
pip install -r allocation/requirements.txt
python allocation/run.py allocation/config.example.yaml --out 결과.xlsx
```

## 기대수익률 산출 규칙 (`products[].method`)

| method | 대상 | 기대수익률 |
|---|---|---|
| `ytm_hold` | **만기보유 회사채, 만기매칭형 ETF** | **입력한 `ytm` 그대로** (만기 < 투자기간이면 만기 후 같은 YTM으로 재투자로 가정 → 결과도 YTM. 다른 재투자율은 `reinvest_rate`) |
| `per` | 주식 ETF | 배당 + 자사주 + 실질이익성장 + 물가 + PER 회귀분((목표PER/현재PER)^(1/투자기간)−1). 성장 입력이 없으면 1/PER + 물가 |
| `rate` | 채권형 펀드/ETF | 시중금리(또는 펀드 YTM) + 스프레드 |
| `yield_growth` | 리츠 | 배당수익률 + 성장률 |
| `fixed` | 금 등 | 직접 입력 |

공통 옵션: `fee`(입력 시 차감), `fx_hedged: true`(원화−달러 단기금리차 가산), `fx_drift`.
`ytm_hold` 상품은 만기까지 수익이 고정되므로 변동성은 `defaults.ytm_hold_vol`(기본 1%), 다른 자산과 상관 0으로 처리합니다.
만기가 투자기간보다 길면 중도매도 위험 경고가 표시됩니다.

## 최적화
- `objective: target_return` — 목표수익률을 달성하는 최소분산 포트폴리오 (불가능하면 최대 기대수익률 포트폴리오 제시)
- `objective: max_utility` — E[r] − λ/2·σ² 극대화
- 제약: 위험자산 70% 한도, 자산군별 min/max, 상품별 min/max, 주식 중 위성 비중 상한
- 변동성·상관은 자산군 단위 가정값 사용. `history_csv`(월말 가격, 열=상품 id)를 지정하면 실제 데이터로 대체

## 출력 (엑셀)
요약 · 자산배분 · 상품비중 · 기대수익률_근거 · 효율적투자선 · 공분산
