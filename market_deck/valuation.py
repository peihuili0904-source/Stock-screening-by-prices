"""12M 선행 EPS·PER 입력 템플릿 생성과 읽기.

inputs/valuation_us.xlsx  : 블룸버그 BDH 수식이 들어있는 템플릿 (열 2개씩: 날짜, 값)
inputs/valuation_kr.xlsx  : 퀀티와이즈 결과 붙여넣기용 (A열 날짜, B열부터 지수별 값)
두 형식 모두 같은 함수(read_sheet)로 읽는다.
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

US = [("S&P500", "SPX Index"), ("나스닥100", "NDX Index"), ("다우", "INDU Index"),
      ("Stoxx600", "SXXP Index"), ("닛케이225", "NKY Index"), ("MSCI EM", "MXEF Index")]
KR = ["KOSPI", "KOSPI200", "KOSDAQ"]
HIST = "-3Y"   # 밴드(평균±1σ) 계산용으로 3년치. 그래프는 최근 1년만 그림.


def make_templates():
    bold, fill = Font(bold=True), PatternFill("solid", fgColor="FFF2CC")
    wb = Workbook()
    wb.remove(wb.active)
    for field, sheet in [("BEST_EPS", "EPS"), ("BEST_PE_RATIO", "PER")]:
        ws = wb.create_sheet(sheet)
        for i, (name, tkr) in enumerate(US):
            c = 1 + i * 2
            ws.cell(1, c, name).font = bold
            ws.cell(2, c, tkr)
            ws.cell(3, c, f'=BDH("{tkr}","{field}","{HIST}","","BEST_FPERIOD_OVERRIDE","BF",'
                          f'"Per","D","Days","W","Fill","P")').fill = fill
    ws = wb.create_sheet("설명")
    for r, t in enumerate([
        "블룸버그 엑셀 애드인이 켜진 PC에서 열고 [Refresh]만 누른 뒤 저장하세요.",
        "1행 = 지수 이름(그래프 제목), 2행 = 티커, 3행부터 BDH 결과(날짜, 값).",
        "지수를 추가하려면 오른쪽 빈 열 2개에 같은 형식으로 추가하면 됩니다.",
        "BEST_FPERIOD_OVERRIDE=BF : 블렌디드 12개월 선행 컨센서스.",
        "※ 값 대신 #N/A가 나오면 수식은 그대로 두고 블룸버그 연결 상태를 확인하세요.",
    ], 1):
        ws.cell(r, 1, t)
    wb.save("inputs/valuation_us.xlsx")

    wb = Workbook()
    wb.remove(wb.active)
    for sheet in ["EPS", "PER"]:
        ws = wb.create_sheet(sheet)
        ws.cell(1, 1, "날짜").font = bold
        for i, n in enumerate(KR):
            ws.cell(1, 2 + i, n).font = bold
    ws = wb.create_sheet("설명")
    for r, t in enumerate([
        "퀀티와이즈에서 지수별 '12M Fwd EPS' / '12M Fwd PER' 일별(또는 주별) 시계열을 최근 3년치 조회해 붙여넣으세요.",
        "EPS 시트, PER 시트 각각: A열 날짜, B열부터 지수별 값. 1행은 지수 이름(그래프 제목).",
        "퀀티와이즈 헤더(Symbol, Item 등 여러 줄)는 지우고 지수 이름 한 줄만 남겨 주세요.",
        "지수를 추가하려면 오른쪽 열에 이름과 값을 추가하면 됩니다.",
    ], 1):
        ws.cell(r, 1, t)
    wb.save("inputs/valuation_kr.xlsx")


def read_sheet(path, sheet):
    """{지수이름: Series} 반환. 블룸버그 쌍열 형식, 퀀티와이즈 와이드 형식 모두 처리."""
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    names = raw.iloc[0]
    body = raw.iloc[1:]
    is_date = body.apply(lambda c: pd.to_datetime(c, errors="coerce").notna().sum() > len(c) * 0.5
                         and pd.to_numeric(c, errors="coerce").notna().sum() < len(c) * 0.5)
    date_cols = [c for c in raw.columns if is_date[c]]
    out = {}
    for j, dc in enumerate(date_cols):
        nxt = date_cols[j + 1] if j + 1 < len(date_cols) else raw.columns[-1] + 1
        for vc in [c for c in raw.columns if dc < c < nxt]:
            name = names[vc] if pd.notna(names[vc]) else names[dc]
            if pd.isna(name):
                continue
            s = pd.Series(pd.to_numeric(body[vc], errors="coerce").values,
                          index=pd.to_datetime(body[dc], errors="coerce"))
            s = s[s.index.notna()].dropna().sort_index()
            s = s[~s.index.duplicated(keep="last")]
            if len(s) > 5:
                out[str(name).strip()] = s
    return out


def load(path):
    try:
        eps, per = read_sheet(path, "EPS"), read_sheet(path, "PER")
    except Exception:
        return {}
    return {n: (eps.get(n), per.get(n)) for n in dict.fromkeys(list(eps) + list(per))}
