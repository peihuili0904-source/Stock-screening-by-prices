"""지표 정리 스프레드시트(엑셀) 만들기 → Google 드라이브에 올리면 구글 시트로 변환된다.

사용: python indicator_sheet.py   (output/prices.csv 가 최신이어야 함: 먼저 python -c "from data import fetch; fetch()")
탭: 안내 · 기간별 등락 · 가격(일별 1년) · 매크로 발표 · 매크로 시계열 · 통화정책 · 일정
매크로 발표·통화정책·일정 탭의 컨센서스·원인 설명은 council 노트(리포트·외신)에서 옮긴 것이라 자동 갱신되지 않는다.
"""
import datetime as dt, io, os
import pandas as pd, requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.chart import LineChart, Reference
from openpyxl.chart.axis import DateAxis
from openpyxl.utils import get_column_letter
from data import change_table

TODAY = dt.date.today()
HEAD = PatternFill("solid", fgColor="DCE6F1")
BOLD = Font(bold=True)


def fred(sid, start="2023-01-01"):
    t = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}", timeout=30).text
    d = pd.read_csv(io.StringIO(t), na_values=".")
    d.columns = ["date", "v"]
    return pd.Series(d.v.values, index=pd.to_datetime(d.date)).dropna()


def ecos(stat, item, start="202301"):
    k = os.environ.get("ECOS_API_KEY")
    if not k:
        return pd.Series(dtype=float)
    url = f"https://ecos.bok.or.kr/api/StatisticSearch/{k}/json/kr/1/1000/{stat}/M/{start}/{TODAY:%Y%m}/{item}"
    rows = requests.get(url, timeout=30).json().get("StatisticSearch", {}).get("row", [])
    return pd.Series([float(r["DATA_VALUE"]) for r in rows],
                     index=pd.to_datetime([r["TIME"] + "01" for r in rows]))


def macro_series():
    cpi, core = fred("CPIAUCSL"), fred("CPILFESL")
    pce, cpce = fred("PCEPI"), fred("PCEPILFE")
    nfp, ur = fred("PAYEMS"), fred("UNRATE")
    kx, kcpi = ecos("901Y118", "T002"), ecos("901Y009", "0")
    df = pd.DataFrame({
        "美 CPI YoY(%)": cpi.pct_change(12) * 100,
        "美 CPI MoM(%)": cpi.pct_change() * 100,
        "美 근원 CPI YoY(%)": core.pct_change(12) * 100,
        "美 근원 CPI MoM(%)": core.pct_change() * 100,
        "美 PCE YoY(%)": pce.pct_change(12) * 100,
        "美 근원 PCE YoY(%)": cpce.pct_change(12) * 100,
        "美 근원 PCE MoM(%)": cpce.pct_change() * 100,
        "美 비농가 고용 증감(천명)": nfp.diff(),
        "美 실업률(%)": ur,
        "韓 수출(억달러)": kx / 1e5,
        "韓 수출 YoY(%)": kx.pct_change(12) * 100,
        "韓 CPI YoY(%)": kcpi.pct_change(12) * 100,
    })
    return df[df.index >= "2024-01-01"].round(2).sort_index(ascending=False)


MACRO = [  # 지역, 지표, 기준월, 발표일, 발표치, 컨센서스, 이전치, 결과, 왜 그렇게 나왔나, 출처
    ("미국", "고용(비농가)", "2026-11", "2026-12-04", "-0.6만명", "확인 필요(노트에 수치 없음)", "+14.4만명(10월, 수정치)",
     "하회", "10월 급증의 되돌림이라는 해석(신한)과 이민 감소로 노동공급이 줄었다는 해석(크루그만 칼럼, ICE 단속)이 갈린다. 저채용·저해고 국면으로 노동시장이 느슨해진 것은 아니라는 판단(유진). 직전 2개월 -7.8만명 하향 수정",
     "신한 최예찬·하건형 12/7, 유진 방인성 12/7, 엘 에리안·크루그만 칼럼"),
    ("미국", "실업률", "2026-11", "2026-12-04", "4.0%", "확인 필요", "4.1%", "-",
     "참가율이 61.9%→61.8%로 떨어져 실업률이 내려갔다. 노동공급 축소 효과", "엘 에리안 칼럼(Substack)"),
    ("미국", "평균시간당임금 MoM", "2026-11", "2026-12-04", "+0.2%", "+0.3%", "-", "하회",
     "임금 둔화(연 2.97%, 신한). 서비스 물가 둔화로 이어지면 연준이 동결 쪽으로 기울 근거", "엘 에리안 칼럼, 신한 12/7"),
    ("미국", "CPI MoM", "2026-10", "2026-11-10", "+0.4%", "상회(수치 확인 필요)", "-", "상회",
     "유가발 물가. 전기료 +0.9%, 슈퍼코어 +0.40%로 서비스 물가 둔화가 더디다", "C 노트 12/7(보조출처), 유진 방인성 11/11"),
    ("미국", "근원 CPI MoM", "2026-10", "2026-11-10", "+0.3%", "상회(수치 확인 필요)", "-", "상회",
     "서비스 물가 둔화 지연. 이후 월러 이사가 12월 50bp 검토를 시사", "C 노트 12/7, 유진 방인성 11/11"),
    ("미국", "CPI MoM", "2026-11", "2026-12-10 22:30 KST", "예정", "헤드라인 -0.1%, 근원 +0.2%", "+0.4% / +0.3%", "-",
     "에너지 가격 하락이 헤드라인을 끌어내릴 것으로 예상. 셧다운 기저효과로 근원 YoY가 3.0% 안팎으로 일시적으로 부풀 수 있다(DB)",
     "엘 에리안 칼럼(컨센서스), DB 박성우 12/8"),
    ("미국", "근원 PCE YoY", "2026-09", "-", "3.14%", "-", "-", "-",
     "근원 CPI(2.56%)를 0.58%p 웃돈다. 1990년 이후 9번째로 큰 역전. IT상품·자산운용 수수료가 PCE를 끌어올리고, 자동차보험·건강보험은 CPI만 끌어내린다",
     "DB 박성우 12/8, 한화 채권 11/30"),
    ("미국", "ISM 제조업", "2026-11", "2026-12-01", "55.4", "확인 필요", "-", "견조",
     "AI 인프라 투자가 제조업 수주를 끌어올림. 발표 뒤 美10Y 5.07%로 상승", "신한 Econ Check-up 12/7, 신한 리포트 노트"),
    ("미국", "ISM 서비스업", "2026-11", "2026-12-03", "55.8", "확인 필요", "-", "견조",
     "업황은 견조하지만 서비스 고용지수는 48대로 위축", "신한 Econ Check-up 12/7"),
    ("미국", "S&P Global PMI", "2026-11", "-", "미수집", "-", "-", "-", "이번 회차 자료에 수치 없음. 다음 회차에 원 발표처로 보충", "-"),
    ("중국", "제조업 PMI", "2026-11", "2026-11-30", "소폭 위축(50 미만)", "-", "-", "-", "수치는 기사에 없음", "Barron's 12/7"),
    ("한국", "수출", "2026-11", "2026-12-01", "1,216.4억달러(+100.2% YoY)", "확인 필요", "-", "사상 최대",
     "반도체 630억달러(+264.9%)가 견인. D램 고정가 +2.0%, 낸드 -7.8%로 가격 상승세는 둔화됐지만 물량이 받쳤다. 대중 수출 +154.3%(반도체 +352%)",
     "신한 12/2, 유진 이준영 12/2"),
    ("한국", "CPI YoY", "2026-11", "2026-12-02", "2.7%(근원 2.9%)", "소폭 하회", "-", "하회",
     "4월 이후 최저. 기저효과와 채소 가격 하락 때문이라 기조적 압력 완화로 보기 어렵다(신한)", "신한 12/3, B 노트"),
]

POLICY = [  # 기관, 회의일, 결정, 금리(결정 후), 표결/소수의견, 뉘앙스·전망, 다음 회의, 출처
    ("FOMC", "2026-09-16", "25bp 인상", "3.75→4.00%(상단)", "-", "유가발 물가에 대응한 긴축 재개", "-", "C 노트(보조출처)"),
    ("FOMC", "2026-10-28", "동결", "4.00%", "Cook·Hammack 이견(한화)", "의사록: 추가 인상에 열린 입장", "12/9", "C 노트, 한화 채권 11/30"),
    ("FOMC", "2026-12-09(KST 12/10 04:00)", "예정: 25bp 인상 유력", "4.25% 예상", "-",
     "쟁점은 점도표. 2027 중간값 4.125%→4.375%(1회 추가) 예상(유진 김지나), 신한은 2027년 1~2회. Barron's: 1월 인상은 미정, 인상이 예상보다 일찍 끝날 수 있다. 트럼프는 대폭 인하 요구",
     "2027-01", "유진 12/7, 신한 12/7, Barron's 12/7"),
    ("금통위", "2026-10", "동결", "3.00%", "만장일치", "-", "11/26", "B 노트"),
    ("금통위", "2026-11-26", "25bp 인상", "3.25%", "동결 소수의견 2명",
     "점도표 3.25%(6명)·3.50%(8명)·3.75%(7명), 최빈값 3.50%. 성장률 전망 2026~28년 3.9·4.1·3.0%, 물가 2.7·2.4·2.1%. 시장은 매파로 해석(국고3Y 11/25 3.58%→12/7 3.74%)",
     "2027-02", "신한·유진·한화 금통위 리뷰"),
]

SCHEDULE = [  # 일시(KST), 이벤트, 볼 것, 바뀌는 판단
    ("12/10 04:00", "FOMC·점도표·SEP", "2027 중간값, 근원 PCE 전망", "연준 종착점 4.50% vs 4.75%"),
    ("12/10", "엔비디아 10-Q 제출 기한(미국 12/9)", "제출 여부, 재작성", "반도체 비중"),
    ("12/10 장중", "선물옵션 동시만기", "프로그램 매물", "변동성"),
    ("12/10 22:30", "美 11월 CPI", "컨센서스 헤드라인 -0.1%, 근원 +0.2%", "1월 인상 여부"),
    ("12/11", "韓 12월 1~10일 수출, KRX 정기변경, 美 임시예산 만료", "반도체 단가·물량, 셧다운 여부", "메모리 단가 논쟁, 원화"),
    ("12/17~18", "BOJ 회의", "인상 여부, 엔/달러 160", "기간 프리미엄"),
    ("2027-01-08", "美 12월 고용", "비농가 반등(신한 5만명 안팎 예상)", "노동공급 해석"),
    ("2027-02", "금통위, 美 부채한도 도달", "인상 여부, 특별조치", "한은 최종금리, 재정 리스크"),
]


def write(ws, header, rows, widths=None):
    ws.append(header)
    for c in ws[1]:
        c.fill, c.font = HEAD, BOLD
    for r in rows:
        ws.append(list(r))
    ws.freeze_panes = "B2" if ws.title in ("가격(일별 1년)", "매크로 시계열", "기간별 등락") else "A2"
    for i, w in enumerate(widths or [], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")


CHARTS = [  # 제목, 세로축, [(지표, 색)]  — '가격(일별 1년)' 탭을 그대로 참조하는 엑셀 차트
    ("달러인덱스 (DXY)", "지수", [("달러인덱스", "335999")]),
    ("WTI 원유", "달러/배럴", [("WTI", "BF5919")]),
    ("금", "달러/온스", [("금", "BF9919")]),
    ("천연가스 (Henry Hub)", "달러/MMBtu", [("천연가스", "408C59")]),
    ("美 국채 2Y·10Y와 국고 3Y·10Y", "금리(%)",
     [("美 2Y", "8CB3E6"), ("美 10Y", "1A4DA6"), ("국고 3Y", "F2997F"), ("국고 10Y", "BF261A")]),
]


def add_charts(wb, src="가격(일별 1년)"):
    ws_src = wb[src]
    head = [c.value for c in ws_src[1]]
    n = ws_src.max_row
    ws = wb.create_sheet("달러·원자재·금리 차트", 3)
    ws["A1"] = "달러인덱스·WTI·금·천연가스와 美·韓 금리, 최근 1년 일별 종가"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = f"데이터: '{src}' 탭. 차트를 클릭하면 엑셀에서 색·축·범위를 바로 고칠 수 있다."
    dates = Reference(ws_src, min_col=1, min_row=2, max_row=n)
    for i, (title, ytitle, series) in enumerate(CHARTS):
        ch = LineChart()
        ch.title, ch.y_axis.title = title, ytitle
        ch.x_axis = DateAxis(crossAx=100)
        ch.x_axis.number_format, ch.x_axis.majorTimeUnit = "yy-mm", "months"
        ch.x_axis.title = "날짜"
        ch.y_axis.crossAx = 500
        ch.display_blanks = "span"          # 휴일 빈칸은 선을 이어서
        ch.x_axis.delete = ch.y_axis.delete = False
        for name, color in series:
            col = head.index(name) + 1
            ch.add_data(Reference(ws_src, min_col=col, min_row=1, max_row=n), titles_from_data=True)
            s = ch.series[-1]
            s.graphicalProperties.line.solidFill = color
            s.graphicalProperties.line.width = 19050
            s.smooth = False
            s.marker.symbol = "none"
        ch.set_categories(dates)
        if ytitle == "금리(%)":           # 0부터 그리면 선이 붙어 보인다
            ch.y_axis.scaling.min, ch.y_axis.scaling.max, ch.y_axis.majorUnit = 2.5, 5.5, 0.5
        if len(series) == 1:
            ch.legend = None
        else:
            ch.legend.position = "b"
        wide = len(series) > 1
        ch.width, ch.height = (33 if wide else 16), (10 if wide else 9)
        anchor = "A48" if wide else ["A4", "J4", "A25", "J25"][i]
        ws.add_chart(ch, anchor)


def build(out):
    px = pd.read_csv("output/prices.csv", index_col=0, parse_dates=True)
    tbl, kind = change_table(px)
    wb = Workbook()
    ws = wb.active
    ws.title = "안내"
    for line in [
        [f"지표 정리 (기준 {TODAY})"],
        [],
        ["탭", "내용", "출처", "갱신"],
        ["기간별 등락", "현재값과 1W·1M·3M·6M·YTD·1Y 변화. 금리는 bp, 나머지는 %", "Yahoo Finance, FRED, 한국은행 ECOS", "자동(python indicator_sheet.py)"],
        ["가격(일별 1년)", "증시·금리·환율(DXY, 원화)·원자재 일별 종가", "같음", "자동"],
        ["매크로 발표", "美 CPI·PCE·ISM·PMI·고용, 韓 수출·CPI의 발표치·컨센서스·이전치와 원인", "증권사 리포트·외신·칼럼(council 노트)", "논의 회차마다 수동"],
        ["매크로 시계열", "美 CPI·PCE·고용·실업률, 韓 수출·CPI 월별", "FRED, 한국은행 ECOS", "자동"],
        ["통화정책", "FOMC·금통위 결정, 표결, 점도표와 뉘앙스", "리포트·외신", "회의마다 수동"],
        ["일정", "다음 점검 일정과 볼 것", "council 보고서", "회차마다 수동"],
        [],
        ["주의", "컨센서스는 출처마다 0.1%p씩 다를 수 있다. '확인 필요'는 노트에 수치가 없어 비워 둔 칸이다."],
        ["주의", "ISM·S&P Global PMI는 무료 시계열이 없어 발표 기사·리포트 수치만 적었다."],
    ]:
        ws.append(line)
    ws["A1"].font = Font(bold=True, size=14)
    for c in ws[3]:
        c.fill, c.font = HEAD, BOLD
    for col, w in zip("ABCD", [16, 60, 36, 28]):
        ws.column_dimensions[col].width = w

    grp = {}
    from config import GROUPS
    for g, items in GROUPS.items():
        for n, *_ in items:
            grp[n] = g
    rows = []
    for n, r in tbl.iterrows():
        unit = "bp" if kind[n] == "bp" else "%"
        rows.append([grp.get(n, ""), n, unit, pd.Timestamp(r["기준일"]).date(), round(float(r["현재"]), 2)]
                    + [None if pd.isna(r[p]) else round(float(r[p]), 1) for p in ["1W", "1M", "3M", "6M", "YTD", "1Y"]])
    write(wb.create_sheet("기간별 등락"), ["자산군", "지표", "변화 단위", "기준일", "현재", "1W", "1M", "3M", "6M", "YTD", "1Y"],
          rows, [10, 18, 9, 12, 11, 8, 8, 8, 8, 8, 8])

    d = px[px.index >= pd.Timestamp(TODAY) - pd.DateOffset(years=1)].dropna(how="all").sort_index(ascending=False)
    ws = wb.create_sheet("가격(일별 1년)")
    write(ws, ["날짜"] + list(d.columns),
          [[i.date()] + [None if pd.isna(v) else round(float(v), 4) for v in r] for i, r in d.iterrows()],
          [12] + [11] * len(d.columns))
    for c in ws["A"][1:]:
        c.number_format = "yyyy-mm-dd"

    write(wb.create_sheet("매크로 발표"),
          ["지역", "지표", "기준월", "발표일", "발표치", "컨센서스", "이전치", "결과", "왜 그렇게 나왔나", "출처"],
          MACRO, [7, 18, 9, 16, 20, 22, 18, 8, 70, 32])

    m = macro_series()
    write(wb.create_sheet("매크로 시계열"), ["월"] + list(m.columns),
          [[i.strftime("%Y-%m")] + [None if pd.isna(v) else float(v) for v in r] for i, r in m.iterrows()],
          [9] + [13] * len(m.columns))

    write(wb.create_sheet("통화정책"), ["기관", "회의일", "결정", "금리(결정 후)", "표결·소수의견", "뉘앙스·전망", "다음 회의", "출처"],
          POLICY, [8, 22, 18, 16, 20, 70, 10, 28])
    write(wb.create_sheet("일정"), ["일시(KST)", "이벤트", "볼 것", "결과에 따라 바뀌는 판단"], SCHEDULE, [14, 40, 36, 30])
    add_charts(wb)
    wb.save(out)
    return out


if __name__ == "__main__":
    print(build(f"output/지표정리_{TODAY}.xlsx"))
