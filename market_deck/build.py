"""실행: python build.py [--sample-valuation]
1) 가격 수집 → 2) 기간별 등락 테이블 → 3) 1년 선그래프 → 4) 선행 EPS/PER 그래프 → 5) PPT
"""
import sys, datetime as dt
import numpy as np, pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from config import GROUPS, PERIODS
import data, charts, valuation

RED, BLUE, NAVY, GREY = RGBColor(0xD7, 0x26, 0x3D), RGBColor(0x1F, 0x5F, 0xBF), RGBColor(0x1B, 0x2A, 0x41), RGBColor(0x8A, 0x94, 0xA6)


def sample_valuation(names):
    rng = np.random.default_rng(1)
    idx = pd.bdate_range(end=dt.date.today(), periods=780)
    out = {}
    for i, n in enumerate(names):
        eps = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.004, len(idx)))), idx)
        per = pd.Series(15 + i + np.cumsum(rng.normal(0, 0.08, len(idx))), idx)
        out[n] = (eps, per)
    return out


def add_title(slide, text, sub=None):
    tb = slide.shapes.add_textbox(Inches(0.4), Inches(0.25), Inches(12.5), Inches(0.6)).text_frame
    tb.text = text
    tb.paragraphs[0].alignment = PP_ALIGN.LEFT
    tb.paragraphs[0].runs[0].font.size = Pt(22)
    tb.paragraphs[0].runs[0].font.bold = True
    tb.paragraphs[0].runs[0].font.color.rgb = NAVY
    if sub:
        p = tb.add_paragraph()
        p.text = sub
        p.alignment = PP_ALIGN.LEFT
        p.runs[0].font.size = Pt(10)
        p.runs[0].font.color.rgb = GREY


def add_table(slide, rows, kind, x, y, w):
    cols = ["지표", "현재"] + PERIODS
    t = slide.shapes.add_table(len(rows) + 1, len(cols), x, y, w, Inches(0.22) * (len(rows) + 1)).table
    t.columns[0].width, t.columns[1].width = Inches(1.3), Inches(0.95)
    for j in range(2, len(cols)):
        t.columns[j].width = int((w - Inches(2.25)) / (len(cols) - 2))
    for j, c in enumerate(cols):
        cell = t.cell(0, j)
        cell.text = c
    for i, (name, r) in enumerate(rows, 1):
        vals = [name, f"{r['현재']:,.2f}"] + [
            "-" if r[p] is None or pd.isna(r[p]) else (f"{r[p]:+.0f}bp" if kind[name] == "bp" else f"{r[p]:+.1f}%")
            for p in PERIODS]
        for j, v in enumerate(vals):
            t.cell(i, j).text = v
            run = t.cell(i, j).text_frame.paragraphs[0].runs[0]
            if j >= 2 and v != "-":
                run.font.color.rgb = RED if v.startswith("+") and not v.startswith("+0.0") and v != "+0bp" else (
                    BLUE if v.startswith("-") else GREY)
    for i in range(len(rows) + 1):
        for j in range(len(cols)):
            p = t.cell(i, j).text_frame.paragraphs[0]
            p.runs[0].font.size = Pt(8.5)
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
            t.cell(i, j).margin_top = t.cell(i, j).margin_bottom = Pt(1)


def main():
    df, missing = data.fetch()
    table, kind = data.change_table(df)
    asof = df.index[-1].date()
    table.to_excel("output/change_table.xlsx")

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    # 1) 금융시장 동향 테이블 (좌: 증시 / 우: 금리·환율·원자재)
    s = prs.slides.add_slide(blank)
    add_title(s, "최근 금융시장 동향", f"기준일 {asof} · 금리는 bp 변화, 그 외 등락률 · 출처: Yahoo Finance, FRED, 한국은행")
    left = [(n, table.loc[n]) for n, *_ in GROUPS["글로벌 증시"] if n in table.index]
    right = [(n, table.loc[n]) for g in ["금리", "환율", "원자재"] for n, *_ in GROUPS[g] if n in table.index]
    add_table(s, left, kind, Inches(0.4), Inches(1.2), Inches(6.1))
    add_table(s, right, kind, Inches(6.8), Inches(1.2), Inches(6.1))

    # 2) 자산군별 1년 선그래프
    for g, items in GROUPS.items():
        names = [n for n, *_ in items if n in df.columns]
        png = f"output/chart_{g.replace(' ', '_')}.png"
        charts.price_grid(df, names, kind, table, png)
        s = prs.slides.add_slide(blank)
        add_title(s, f"{g} 최근 1년 추이", f"기준일 {asof}")
        s.shapes.add_picture(png, Inches(0.4), Inches(1.1), width=Inches(12.5))

    # 3) 12M 선행 EPS·PER
    use_sample = "--sample-valuation" in sys.argv
    for label, path, names in [("미국·글로벌 (Bloomberg)", "inputs/valuation_us.xlsx", [n for n, _ in valuation.US]),
                               ("한국 (QuantiWise)", "inputs/valuation_kr.xlsx", valuation.KR)]:
        vd = valuation.load(path)
        is_sample = False
        if not vd and use_sample:
            vd, is_sample = sample_valuation(names), True
        png = f"output/valuation_{'us' if 'us' in path else 'kr'}.png"
        if charts.valuation_grid(vd, png, sample=is_sample):
            s = prs.slides.add_slide(blank)
            add_title(s, f"주요 지수 12M 선행 EPS·PER — {label}",
                      "샘플 데이터(형식 확인용)" if is_sample else f"출처: {label.split('(')[1][:-1]}")
            s.shapes.add_picture(png, Inches(0.4), Inches(1.1), width=Inches(12.5))
        else:
            print(f"[안내] {path} 데이터가 비어 있어 밸류에이션 차트를 건너뜀")

    out = f"output/market_deck_{asof}.pptx"
    prs.save(out)
    print("저장:", out)
    if missing:
        print("[미수집]", ", ".join(missing))


if __name__ == "__main__":
    main()
