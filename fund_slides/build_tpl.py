"""Build fund/ETF one-pager slides on the user's template (layout '1_사용자 지정 레이아웃').

usage: python3 build_tpl.py template.pptx funds.json out.pptx
"""
import copy
import json
import sys

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TPL, DATA, OUT = sys.argv[1:4]
funds = json.load(open(DATA, encoding="utf-8"))

# ---- template palette / fonts (taken from the template's slides) ----
NAVY = RGBColor(0x00, 0x20, 0x60)       # table header fill
TITLE = RGBColor(0x0F, 0x2F, 0x5F)      # accent4 lumMod 50%
HEAD = RGBColor(0x2D, 0x4E, 0x6B)       # section header text (accent1 lumMod 50%)
TEXT = RGBColor(0x40, 0x40, 0x40)
MUTED = RGBColor(0x7F, 0x7F, 0x7F)
LIGHT = RGBColor(0xDD, 0xEB, 0xF7)
GRID = RGBColor(0xD6, 0xDC, 0xE4)
RED = RGBColor(0xC0, 0x00, 0x00)
BLUE = RGBColor(0x1F, 0x5F, 0xBF)
F_BOLD, F_MED, F_LIGHT = "원신한 Bold", "원신한 Medium", "원신한 Light"

prs = Presentation(TPL)
layout = next(l for m in prs.slide_masters for l in m.slide_layouts if l.part.partname.endswith("slideLayout8.xml"))

# remove every existing slide (unreferenced parts are not written on save)
sldIdLst = prs.slides._sldIdLst
for sldId in list(sldIdLst):
    prs.part.drop_rel(sldId.rId)
    sldIdLst.remove(sldId)

SW = prs.slide_width
L, R = Inches(0.47), Inches(10.38)
GAP = Inches(0.35)
CW = int((R - L - GAP) / 2)
X1, X2 = L, L + CW + GAP
Y1, Y2 = Inches(1.22), Inches(4.08)


def font(run, size, face=F_MED, color=TEXT, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", face)


def textbox(slide, x, y, w, h, text, size, face=F_MED, color=TEXT, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    tb = slide.shapes.add_textbox(x, y, w, h)
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    font(p.add_run(), size, face, color, bold)
    p.runs[0].text = text
    return tb


def section(slide, x, y, w, text, name):
    textbox(slide, x, y, w, Inches(0.28), text, 12, F_BOLD, HEAD, True, anchor=MSO_ANCHOR.BOTTOM, name=name + " heading")
    ln = slide.shapes.add_connector(1, x, y + Inches(0.32), x + w, y + Inches(0.32))
    ln.line.color.rgb = TITLE
    ln.line.width = Pt(1)
    ln.name = name + " heading rule"


def cell_border(cell, color="D6DCE4", w=6350):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
        ln = etree.SubElement(tcPr, qn(tag), w=str(w), cap="flat", cmpd="sng", algn="ctr")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr"), val=color)
    # schema order: borders must come before the fill
    fill = [c for c in tcPr if c.tag in (qn("a:solidFill"), qn("a:noFill"))]
    for f in fill:
        tcPr.remove(f)
        tcPr.append(f)


def set_cell(cell, text, size=10, face=F_MED, color=TEXT, bold=False, fill=None, align=PP_ALIGN.CENTER):
    cell.margin_left = cell.margin_right = Inches(0.06)
    cell.margin_top = cell.margin_bottom = Inches(0.02)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf = cell.text_frame
    tf.word_wrap = True
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        font(r, size if i == 0 else size - 1.5, face if i == 0 else F_LIGHT, color if i == 0 else MUTED, bold and i == 0)
    if fill is None:
        cell.fill.background()
    else:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    cell_border(cell)


def plain_table(shape):
    tbl = shape.table
    tblPr = tbl._tbl.tblPr
    for a in ("firstRow", "bandRow"):
        tblPr.set(a, "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is not None:
        tblPr.remove(sid)
    return tbl


def pct(v):
    return "-" if v is None else ("+" if v > 0 else "") + f"{v:.2f}"


def pcolor(v):
    return TEXT if v is None or v == 0 else (RED if v > 0 else BLUE)


def returns_table(slide, x, y, w, labels, rows, name):
    n = len(labels) + 1
    shp = slide.shapes.add_table(len(rows) + 1, n, x, y, w, Inches(0.26) * (len(rows) + 1))
    shp.name = name
    tbl = plain_table(shp)
    first = Inches(0.95)
    tbl.columns[0].width = first
    for j in range(1, n):
        tbl.columns[j].width = int((w - first) / (n - 1))
    for r in range(len(rows) + 1):
        tbl.rows[r].height = Inches(0.26)
    set_cell(tbl.cell(0, 0), "구분", 9.5, F_BOLD, RGBColor(0xFF, 0xFF, 0xFF), True, NAVY)
    for j, lab in enumerate(labels, 1):
        set_cell(tbl.cell(0, j), lab, 9.5, F_BOLD, RGBColor(0xFF, 0xFF, 0xFF), True, NAVY)
    for i, (rlab, vals, strong) in enumerate(rows, 1):
        set_cell(tbl.cell(i, 0), rlab, 9.5, F_BOLD if strong else F_MED, TEXT, strong, LIGHT if strong else None)
        for j, v in enumerate(vals, 1):
            txt = pct(v["v"]) + ("*" if v.get("partial") else "") if isinstance(v, dict) else pct(v)
            num = v["v"] if isinstance(v, dict) else v
            set_cell(tbl.cell(i, j), txt, 9.5, F_BOLD if strong else F_MED, pcolor(num), strong, LIGHT if strong else None)


def line_chart(slide, x, y, w, h, c, name):
    """Return lines only (used when no fund-size history is available)."""
    cd = CategoryChartData()
    cd.categories = c["dates"]
    cd.add_series("펀드 수익률(%)", c["fund"])
    if any(v is not None for v in c["bm"]):
        cd.add_series(c.get("bmLabel", "평가사 BM") + "(%)", c["bm"])
    gf = slide.shapes.add_chart(XL_CHART_TYPE.LINE, x, y, w, h, cd)
    gf.name = name
    chart = gf.chart
    for k, pl in enumerate(chart.plots[0].series):
        pl.format.line.color.rgb = RGBColor.from_string(["C00000", "8A93A3"][k])
        pl.format.line.width = Pt(1.75 if k == 0 else 1.25)
        pl.smooth = False
        from pptx.enum.chart import XL_MARKER_STYLE
        pl.marker.style = XL_MARKER_STYLE.NONE
    chart.has_title = False
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    chart.legend.font.size = Pt(8)
    chart.font.size = Pt(8)
    chart.font.name = F_LIGHT
    ca = chart.category_axis
    ca.tick_labels.font.size = Pt(8)
    ca.tick_labels.font.color.rgb = MUTED
    ca.format.line.color.rgb = GRID
    cat_ax = chart._chartSpace.find(qn("c:chart")).find(qn("c:plotArea")).find(qn("c:catAx"))
    cat_ax.find(qn("c:tickLblPos")).set("val", "low")
    va = chart.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = GRID
    va.major_gridlines.format.line.width = Pt(0.5)
    va.tick_labels.font.size = Pt(8)
    va.tick_labels.font.color.rgb = MUTED
    va.format.line.fill.background()
    return gf


def combo_chart(slide, x, y, w, h, c, name):
    """Lines (fund, BM) on the left axis; fund size bars on the right axis."""
    if all(v is None for v in c["aum"]):
        return line_chart(slide, x, y, w, h, c, name)
    cd = CategoryChartData()
    cd.categories = c["dates"]
    cd.add_series(c["aumLabel"], c["aum"])
    line_names = ["펀드 수익률(%, 좌)"]
    cd.add_series(line_names[0], c["fund"])
    has_bm = any(v is not None for v in c["bm"])
    if has_bm:
        line_names.append(c.get("bmLabel", "평가사 BM") + "(%, 좌)")
        cd.add_series(line_names[1], c["bm"])
    gf = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, x, y, w, h, cd)
    gf.name = name
    chart = gf.chart
    cs = chart._chartSpace
    plot = cs.find(qn("c:chart")).find(qn("c:plotArea"))
    bar = plot.find(qn("c:barChart"))
    sers = bar.findall(qn("c:ser"))
    ax_cat, ax_val = [a.get("val") for a in bar.findall(qn("c:axId"))]

    # move return series into a line chart on the primary (left) axes
    line = etree.Element(qn("c:lineChart"))
    etree.SubElement(line, qn("c:grouping"), val="standard")
    etree.SubElement(line, qn("c:varyColors"), val="0")
    colors = ["C00000", "8A93A3"]
    for k, s in enumerate(sers[1:]):
        bar.remove(s)
        inv = s.find(qn("c:invertIfNegative"))
        if inv is not None:
            s.remove(inv)
        old = s.find(qn("c:spPr"))
        if old is not None:
            s.remove(old)
        spPr = etree.fromstring(
            f'<c:spPr xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            f'<a:ln w="{22225 if k == 0 else 15875}" cap="rnd"><a:solidFill><a:srgbClr val="{colors[k]}"/></a:solidFill><a:round/></a:ln></c:spPr>')
        s.find(qn("c:tx")).addnext(spPr)
        marker = etree.fromstring('<c:marker xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:symbol val="none"/></c:marker>')
        spPr.addnext(marker)
        etree.SubElement(s, qn("c:smooth"), val="0")
        line.append(s)
    etree.SubElement(line, qn("c:marker"), val="1")
    etree.SubElement(line, qn("c:axId"), val=ax_cat)
    etree.SubElement(line, qn("c:axId"), val=ax_val)

    # bars -> secondary axes
    sec_cat, sec_val = "60000001", "60000002"
    for a, v in zip(bar.findall(qn("c:axId")), (sec_cat, sec_val)):
        a.set("val", v)
    bspPr = etree.fromstring(
        '<c:spPr xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:solidFill><a:srgbClr val="BDD7EE"/></a:solidFill></c:spPr>')
    s0 = bar.find(qn("c:ser"))
    old = s0.find(qn("c:spPr"))
    if old is not None:
        s0.remove(old)
    s0.find(qn("c:tx")).addnext(bspPr)
    gw = bar.find(qn("c:gapWidth"))
    if gw is None:
        gw = etree.Element(qn("c:gapWidth"))
        bar.find(qn("c:ser")).addprevious(gw) if False else None
    bar.addnext(line)

    cat_ax = plot.find(qn("c:catAx"))
    val_ax = plot.find(qn("c:valAx"))
    sec_cat_ax = copy.deepcopy(cat_ax)
    sec_val_ax = copy.deepcopy(val_ax)
    sec_cat_ax.find(qn("c:axId")).set("val", sec_cat)
    sec_cat_ax.find(qn("c:crossAx")).set("val", sec_val)
    sec_cat_ax.find(qn("c:delete")).set("val", "1")
    sec_val_ax.find(qn("c:axId")).set("val", sec_val)
    sec_val_ax.find(qn("c:crossAx")).set("val", sec_cat)
    sec_val_ax.find(qn("c:axPos")).set("val", "r")
    crosses = sec_val_ax.find(qn("c:crosses"))
    crosses.set("val", "max")
    val_ax.addnext(sec_cat_ax)
    sec_cat_ax.addnext(sec_val_ax)

    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    chart.legend.font.size = Pt(8)
    chart.legend.font.color.rgb = TEXT
    chart.font.size = Pt(8)
    chart.font.name = F_LIGHT

    # axis styling through python-pptx objects (primary) + xml (secondary)
    ca = chart.category_axis
    ca.tick_labels.font.size = Pt(8)
    ca.tick_labels.font.color.rgb = MUTED
    ca.has_major_gridlines = False
    ca.format.line.color.rgb = GRID
    va = chart.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = GRID
    va.major_gridlines.format.line.width = Pt(0.5)
    va.tick_labels.font.size = Pt(8)
    va.tick_labels.font.color.rgb = MUTED
    va.tick_labels.number_format = '0"%"'
    va.tick_labels.number_format_is_linked = False
    va.format.line.fill.background()
    # category label spacing and tick marks
    tlp = cat_ax.find(qn("c:tickLblPos"))
    if tlp is not None:
        tlp.set("val", "low")
    for ax in (cat_ax,):
        lbl = ax.find(qn("c:tickLblSkip"))
        if lbl is None:
            lbl = etree.SubElement(ax, qn("c:tickLblSkip"))
        lbl.set("val", "1")
        mk = ax.find(qn("c:tickMarkSkip"))
        if mk is None:
            mk = etree.SubElement(ax, qn("c:tickMarkSkip"))
        mk.set("val", "1")
        nm = ax.find(qn("c:noMultiLvlLbl"))
        if nm is not None:
            ax.remove(nm)
            ax.append(nm)
    for tag in ("c:majorGridlines",):
        g = sec_val_ax.find(qn(tag))
        if g is not None:
            sec_val_ax.remove(g)
    nf = sec_val_ax.find(qn("c:numFmt"))
    if nf is None:
        nf = etree.Element(qn("c:numFmt"))
        sec_val_ax.find(qn("c:axPos")).addnext(nf)
    nf.set("formatCode", "#,##0")
    nf.set("sourceLinked", "0")
    txpr = val_ax.find(qn("c:txPr"))
    if txpr is not None and sec_val_ax.find(qn("c:txPr")) is None:
        sec_val_ax.find(qn("c:crossAx")).addprevious(copy.deepcopy(txpr))
    return gf


for f in funds:
    s = prs.slides.add_slide(layout)
    kind = f.get("kind") or ("[ETF]" if f["type"] == "etf" else "[펀드]")
    f["chart"]["bmLabel"] = f.get("bmLabel", "평가사 BM")
    bsize = 10 if sum(len(t) for t in f["strategy"]) < 330 else 9.5
    title = s.shapes.title
    title.left, title.top, title.width, title.height = Inches(0.47), Inches(0.5), Inches(9.9), Inches(0.58)
    title.text_frame.text = f"{kind} {f['name']}"
    if len(f["name"]) > 34:
        for r in title.text_frame.paragraphs[0].runs:
            r.font.size = Pt(16)
    textbox(s, Inches(7.4), Inches(0.22), Inches(2.98), Inches(0.22), f"{f['asof']} 기준", 9, F_LIGHT, MUTED, align=PP_ALIGN.RIGHT, name="as-of date")

    # Q1 objective & strategy
    section(s, X1, Y1, CW, "펀드 목적 및 운용전략", "Q1")
    tb = s.shapes.add_textbox(X1, Y1 + Inches(0.45), CW, Inches(2.3))
    tb.name = "Q1 bullets"
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, t in enumerate(f["strategy"]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.16)))
        pPr.set("indent", str(-Inches(0.16)))
        ls = etree.SubElement(pPr, qn("a:lnSpc"))
        etree.SubElement(ls, qn("a:spcPct"), val="115000")
        sa = etree.SubElement(pPr, qn("a:spcAft"))
        etree.SubElement(sa, qn("a:spcPts"), val="500")
        etree.SubElement(pPr, qn("a:buFont"), typeface="맑은 고딕")
        etree.SubElement(pPr, qn("a:buChar"), char="–")
        if t.startswith("[투자목적] "):
            lr = p.add_run()
            lr.text = "투자목적  "
            font(lr, bsize, F_BOLD, TITLE, True)
            t = t[len("[투자목적] "):]
        r = p.add_run()
        r.text = t
        font(r, bsize, F_MED, TEXT)

    # Q2 product facts
    section(s, X2, Y1, CW, "상품 개요", "Q2")
    shp = s.shapes.add_table(len(f["info"]), 2, X2, Y1 + Inches(0.5), CW, Inches(0.52) * len(f["info"]))
    shp.name = "Q2 facts table"
    tbl = plain_table(shp)
    tbl.columns[0].width = Inches(1.75)
    tbl.columns[1].width = CW - Inches(1.75)
    for i, (k, v) in enumerate(f["info"]):
        tbl.rows[i].height = Inches(0.52)
        set_cell(tbl.cell(i, 0), k, 10, F_BOLD, TITLE, True, LIGHT)
        set_cell(tbl.cell(i, 1), v, 10.5, F_MED, TEXT, False, None, PP_ALIGN.LEFT)

    # Q3 returns
    section(s, X1, Y2, CW, "수익률 (단위: %)", "Q3")
    textbox(s, X1, Y2 + Inches(0.42), CW, Inches(0.2), "기간 수익률", 9, F_BOLD, MUTED, True, name="Q3 period caption")
    returns_table(s, X1, Y2 + Inches(0.62), CW, f["period"]["labels"],
                  [("펀드", f["period"]["fund"], True), (f.get("bmLabel", "평가사 BM"), f["period"]["bm"], False)], "Q3 period table")
    textbox(s, X1, Y2 + Inches(1.48), CW, Inches(0.2), "연도별 수익률", 9, F_BOLD, MUTED, True, name="Q3 yearly caption")
    returns_table(s, X1, Y2 + Inches(1.68), CW, f["yearly"]["labels"],
                  [("펀드", f["yearly"]["fund"], True), (f.get("bmLabel", "평가사 BM"), f["yearly"]["bm"], False)], "Q3 yearly table")

    # Q4 chart
    section(s, X2, Y2, CW, f["chartTitle"], "Q4")
    combo_chart(s, X2 - Inches(0.05), Y2 + Inches(0.4), CW + Inches(0.1), Inches(2.1), f["chart"], "Q4 return and size chart")

    # notes
    textbox(s, L, Inches(6.6), R - L, Inches(0.36), f["note"], 7.5, F_LIGHT, MUTED, name="source note")

prs.save(OUT)
print("saved", OUT, len(prs.slides._sldIdLst))
