# 시황자료 자동화: 숫자·차트 파트

## 실행
```bash
pip install yfinance matplotlib openpyxl python-pptx pandas requests
cd market_deck
export ECOS_API_KEY=발급받은키     # 국고채·회사채·한은 기준금리 (선택)
python build.py                    # 밸류에이션 엑셀이 비어 있으면 그 장은 건너뜀
python build.py --sample-valuation # 샘플 데이터로 형식만 확인
```
결과: `output/market_deck_YYYY-MM-DD.pptx`, 차트 PNG, `change_table.xlsx`, `prices.csv`

## 주간 업데이트 순서
1. `inputs/valuation_us.xlsx`를 블룸버그 PC에서 열고 Refresh한 뒤 저장
2. `inputs/valuation_kr.xlsx`의 EPS/PER 시트에 퀀티와이즈 12M Fwd EPS/PER 시계열(3년)을 붙여넣기
3. `python build.py`

## 지표 추가·삭제
`config.py`의 GROUPS만 수정하면 됩니다.
