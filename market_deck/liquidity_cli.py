"""NH '글로벌 유동성 증가율과 경기선행지수 추이' 재구성 데이터 → Excel.

글로벌 유동성(대용치) = 주요국 M2(미국·유로존·일본·중국)를 일별 환율로 달러 환산해 합산한 값의 전년비(%).
OECD 경기선행지수 = OECD G20 CLI(진폭조정).
NH의 정확한 산식(국가 구성·M1/M2 여부)은 공개되지 않아 근사치다.

python liquidity_cli.py  →  output/글로벌유동성_OECD_CLI_<날짜>.xlsx
"""
import io
import json
import urllib.request
from datetime import date

import pandas as pd
import yfinance as yf
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.chart.axis import DateAxis
from openpyxl.styles import Alignment, Font, PatternFill

START = "2021-01-01"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8")


def oecd_cli():
    url = ("https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_CLI/"
           ".M.LI...AA...H?startPeriod=2021-01&dimensionAtObservation=AllDimensions"
           "&format=csvfilewithlabels")
    d = pd.read_csv(io.StringIO(get(url)))
    p = d.pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE")
    p.index = pd.PeriodIndex(p.index, freq="M")
    return p[["G20", "G7", "USA", "CHN"]]


def us_m2():  # 십억달러, SA
    d = pd.read_csv(io.StringIO(get(
        f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=M2SL&cosd={START}")))
    d.columns = ["date", "v"]
    return pd.Series(d.v.values / 1e3, index=pd.PeriodIndex(d.date, freq="M"))  # 조 USD


def ea_m2():  # 백만유로, SA
    d = pd.read_csv(io.StringIO(get(
        "https://data-api.ecb.europa.eu/service/data/BSI/M.U2.Y.V.M20.X.1.U2.2300.Z01.E"
        "?startPeriod=2021-01&format=csvdata")))
    return pd.Series(d.OBS_VALUE.values / 1e6, index=pd.PeriodIndex(d.TIME_PERIOD, freq="M"))  # 조 EUR


def jp_m2():  # 억엔, 평잔
    txt = get("https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en"
              "&db=MD02&code=MAM1NAM2M2MO&startDate=202101")
    rows = [l.split(",") for l in txt.splitlines() if l.startswith("MAM1NAM2M2MO")]
    return pd.Series([float(r[-1]) / 1e4 for r in rows],  # 조엔
                     index=pd.PeriodIndex([f"{r[-2][:4]}-{r[-2][4:]}" for r in rows], freq="M"))


def cn_m2():  # 억위안, 말잔 (중국 국가통계국, DBnomics 경유 — 최근 13개월만 제공)
    def series(code):
        d = json.loads(get(f"https://api.db.nomics.world/v22/series/NBS/M_A0D01/{code}?observations=1"))
        x = d["series"]["docs"][0]
        return pd.Series(x["value"], index=pd.PeriodIndex(x["period"], freq="M"), dtype=float)
    lvl, yoy = series("A0D0101"), series("A0D0102")
    # 1년 전 수준을 발표 증가율로 역산(통계국 증가율은 동일 기준 비교라 근사치)
    back = lvl / (1 + yoy / 100)
    back.index = back.index - 12
    out = pd.concat([back[~back.index.isin(lvl.index)], lvl]).sort_index()
    return out / 1e4, yoy  # 조위안


def fx():
    t = {"EURUSD": "EURUSD=X", "USDJPY": "JPY=X", "USDCNY": "CNY=X"}
    df = yf.download(list(t.values()), start=START, progress=False, auto_adjust=False)["Close"]
    df = df.rename(columns={v: k for k, v in t.items()})
    return df.dropna(how="all").ffill()


def build(out):
    cli, us, ea, jp, (cn, cn_yoy), f = oecd_cli(), us_m2(), ea_m2(), jp_m2(), cn_m2(), fx()
    m2 = pd.DataFrame({"US": us, "EA": ea, "JP": jp, "CN": cn}).sort_index()
    days = f.index
    per = days.to_period("M")
    last = {k: m2[k].dropna().index.max() for k in m2}

    def local(k):  # 해당 월 M2, 발표 전 월은 최신치 유지
        s = m2[k].dropna()
        return pd.Series([s.get(p, s.iloc[-1] if p > last[k] else float("nan")) for p in per], index=days)

    usd = pd.DataFrame(index=days)
    usd["US"] = local("US")
    usd["EA"] = local("EA") * f.EURUSD
    usd["JP"] = local("JP") / f.USDJPY
    usd["CN"] = local("CN") / f.USDCNY
    usd["G3"] = usd[["US", "EA", "JP"]].sum(axis=1)
    usd["G4"] = usd[["US", "EA", "JP", "CN"]].sum(axis=1)
    first_cn = m2["CN"].dropna().index.min()
    usd.loc[(per < first_cn) | (per > last["CN"]), "G4"] = float("nan")

    def yoy(s):
        prev = s.reindex(s.index - pd.DateOffset(years=1), method="ffill", tolerance=pd.Timedelta(days=5)).values
        return (s.values / prev - 1) * 100

    calc = usd.copy()
    calc["G3_yoy"] = yoy(usd.G3)
    calc["G4_yoy"] = yoy(usd.G4)  # 1년 전 4개국 합계가 없으면 NaN
    calc["CLI_G20"] = [cli.G20.get(p) for p in per]
    calc = calc[calc.index >= "2023-01-01"]

    wb = Workbook()
    ws = wb.active
    ws.title = "차트데이터(일별)"
    hdr = ["날짜", "글로벌 유동성 YoY(%) 美·유로·日·中", "글로벌 유동성 YoY(%) 美·유로·日",
           "OECD G20 CLI", "M2 합계 4개국(조달러)", "M2 합계 3개국(조달러)",
           "미국(조달러)", "유로존(조달러)", "일본(조달러)", "중국(조달러)"]
    ws.append(hdr)
    for d, r in calc.iterrows():
        ws.append([d.date(), *(None if pd.isna(x) else round(float(x), 4) for x in
                   (r.G4_yoy, r.G3_yoy, r.CLI_G20, r.G4, r.G3, r.US, r.EA, r.JP, r.CN))])
    n = ws.max_row
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E79")
        c.alignment = Alignment(wrap_text=True)
    for row in ws.iter_rows(min_row=2, max_col=1):
        row[0].number_format = "yyyy-mm-dd"
    for col, w in zip("ABCDEFGHIJ", [12, 16, 16, 12, 14, 14, 12, 12, 12, 12]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "B2"

    ch = LineChart()
    ch.title = "글로벌 유동성 증가율과 경기선행지수 추이 (재구성)"
    ch.y_axis.title = "% y-y"
    ch.x_axis = DateAxis(crossAx=100)
    ch.x_axis.number_format = "yy-mm"
    ch.x_axis.majorTimeUnit = "months"
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.display_blanks = "span"
    for col, color in ((2, "1F4FBF"), (3, "8FAADC")):
        ch.add_data(Reference(ws, min_col=col, min_row=1, max_row=n), titles_from_data=True)
        s = ch.series[-1]
        s.graphicalProperties.line.solidFill = color
        s.graphicalProperties.line.width = 22000 if col == 2 else 12000
        s.smooth = False
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=n))
    c2 = LineChart()
    c2.add_data(Reference(ws, min_col=4, min_row=1, max_row=n), titles_from_data=True)
    c2.series[0].graphicalProperties.line.solidFill = "F2C200"
    c2.series[0].graphicalProperties.line.width = 22000
    c2.y_axis.axId = 200
    c2.y_axis.title = "P"
    c2.y_axis.crosses = "max"
    c2.y_axis.scaling.min = 99.0
    c2.y_axis.scaling.max = 100.8
    c2.y_axis.delete = False
    ch.y_axis.scaling.min = -4
    ch.y_axis.scaling.max = 14
    ch += c2
    ch.x_axis.tickLblPos = "low"
    ch.legend.position = "b"
    ch.height, ch.width = 11, 26
    cs = wb.create_sheet("차트")
    cs.add_chart(ch, "A1")
    wb.move_sheet("차트", -1)

    def sheet(name, df, cols):
        w = wb.create_sheet(name)
        w.append(cols)
        for idx, r in df.iterrows():
            w.append([str(idx), *(None if pd.isna(x) else float(x) for x in r.values)])
        for c in w[1]:
            c.font = Font(bold=True)
        w.column_dimensions["A"].width = 12
        for col in "BCDEF":
            w.column_dimensions[col].width = 16

    m2["CN_yoy_local"] = cn_yoy
    sheet("원자료_M2(월)", m2, ["월", "미국 M2(조USD, SA)", "유로존 M2(조EUR, SA)",
                                "일본 M2 평잔(조엔)", "중국 M2 말잔(조위안)", "중국 M2 증가율(%, 위안 기준, 통계국)"])
    sheet("원자료_OECD CLI(월)", cli, ["월", "G20", "G7", "미국", "중국"])
    fw = wb.create_sheet("원자료_환율(일)")
    fw.append(["날짜", "EUR/USD", "USD/JPY", "USD/CNY"])
    for d, r in f[f.index >= "2022-01-01"].iterrows():
        fw.append([d.date(), *(round(float(x), 5) for x in r[["EURUSD", "USDJPY", "USDCNY"]])])
    for row in fw.iter_rows(min_row=2, max_col=1):
        row[0].number_format = "yyyy-mm-dd"

    note = wb.create_sheet("출처·산식")
    for line in [
        ["NH투자증권 안기태, 「경기와 유동성의 신호」(2026-12-08) 그림16 재구성. 출처 표기: 주요국 중앙은행, 경제협력개발기구"],
        ["NH의 정확한 산식은 공개되지 않음 → 아래 방식의 근사치. 모양은 비슷하나 수치는 다를 수 있음"],
        [],
        ["글로벌 유동성", "미국·유로존·일본·중국 M2를 일별 환율로 달러 환산해 합산 → 1년 전 같은 날 대비 증가율(%)"],
        ["", "월 M2는 그 달 모든 날에 같은 값 적용, 발표 전 최근 월은 최신치 유지(환율 효과만 반영)"],
        ["미국 M2", f"FRED M2SL (계절조정, 최신 {last['US']})"],
        ["유로존 M2", f"ECB BSI.M.U2.Y.V.M20.X.1.U2.2300.Z01.E (계절조정, 최신 {last['EA']})"],
        ["일본 M2", f"일본은행 MD02 MAM1NAM2M2MO (평잔, 최신 {last['JP']})"],
        ["중국 M2", f"중국 국가통계국 A0D0101·A0D0102 (DBnomics 경유, 최근 13개월만 제공: {m2['CN'].dropna().index.min()+12}~{last['CN']}). 그 이전 12개월은 발표 증가율로 역산"],
        ["", f"→ 4개국 증가율은 {m2['CN'].dropna().index.min()+12}~{last['CN']} 구간만 계산됨. 나머지 구간은 3개국(美·유로·日) 계열을 볼 것"],
        ["", "NH 원 그래프는 중국(위안 강세 포함)이 들어가 2026년 초 고점이 3개국 계열보다 높게 나오는 것으로 보임"],
        ["환율", "Yahoo Finance EURUSD=X, JPY=X, CNY=X 일별 종가"],
        ["OECD 경기선행지수", "OECD SDMX DSD_STES@DF_CLI, G20 진폭조정 CLI(LI, AA). G7·미국·중국 참고용 포함"],
        [],
        ["작성일", str(date.today())],
    ]:
        note.append(line)
    note.column_dimensions["A"].width = 18
    note.column_dimensions["B"].width = 110
    wb.save(out)
    return out, last, calc


if __name__ == "__main__":
    import os
    os.makedirs("output", exist_ok=True)
    out, last, calc = build(f"output/글로벌유동성_OECD_CLI_{date.today():%Y-%m-%d}.xlsx")
    print(out, last)
    print(calc[["G4_yoy", "G3_yoy", "CLI_G20"]].resample("QE").last().round(2))
