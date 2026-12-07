"""가격 지표 정의. 항목을 더하거나 빼려면 이 파일만 고치면 된다.

kind: "pct" = 등락률(%) 표시, "bp" = 금리처럼 bp 차이 표시
src : "yf" = Yahoo Finance 티커, "fred" = FRED 시리즈 ID, "ecos" = 한국은행 ECOS (API 키 필요)
"""

GROUPS = {
    "글로벌 증시": [
        ("S&P500", "yf", "^GSPC", "pct"),
        ("나스닥", "yf", "^IXIC", "pct"),
        ("다우", "yf", "^DJI", "pct"),
        ("Stoxx600", "yf", "^STOXX", "pct"),
        ("DAX", "yf", "^GDAXI", "pct"),
        ("닛케이225", "yf", "^N225", "pct"),
        ("상해종합", "yf", "000001.SS", "pct"),
        ("항셍", "yf", "^HSI", "pct"),
        ("대만가권", "yf", "^TWII", "pct"),
        ("KOSPI", "yf", "^KS11", "pct"),
        ("KOSDAQ", "yf", "^KQ11", "pct"),
        ("VIX", "yf", "^VIX", "pct"),
    ],
    "금리": [
        ("美 2Y", "fred", "DGS2", "bp"),
        ("美 10Y", "fred", "DGS10", "bp"),
        ("Fed 기준금리(상단)", "fred", "DFEDTARU", "bp"),
        ("ECB 예금금리", "fred", "ECBDFR", "bp"),
        # ECOS 키가 있을 때만 수집 (환경변수 ECOS_API_KEY)
        ("국고 3Y", "ecos", "817Y002/D/010200000", "bp"),
        ("국고 10Y", "ecos", "817Y002/D/010210000", "bp"),
        ("회사채 AA- 3Y", "ecos", "817Y002/D/010300000", "bp"),
        ("한국은행 기준금리", "ecos", "722Y001/D/0101000", "bp"),
    ],
    "환율": [
        ("달러인덱스", "yf", "DX-Y.NYB", "pct"),
        ("원/달러", "yf", "KRW=X", "pct"),
        ("원/100엔", "yf", "JPYKRW=X", "pct"),   # 100 곱해서 표시
        ("원/유로", "yf", "EURKRW=X", "pct"),
        ("원/위안", "yf", "KRWCNY=X", "pct"),     # 역수로 변환
        ("엔/달러", "yf", "JPY=X", "pct"),
        ("위안/달러(CNY)", "yf", "CNY=X", "pct"),   # 야후의 CNH 시계열이 비어 있어 역내 CNY 사용
        ("달러/유로", "yf", "EURUSD=X", "pct"),
    ],
    "원자재": [
        ("WTI", "yf", "CL=F", "pct"),
        ("브렌트", "yf", "BZ=F", "pct"),
        ("금", "yf", "GC=F", "pct"),
        ("구리", "yf", "HG=F", "pct"),
        ("천연가스", "yf", "NG=F", "pct"),
    ],
}

SCALE = {"원/100엔": 100}          # 표시 배율
INVERT = {"원/위안"}                # 역수로 표시할 항목
PERIODS = ["1W", "1M", "3M", "6M", "YTD", "1Y"]
