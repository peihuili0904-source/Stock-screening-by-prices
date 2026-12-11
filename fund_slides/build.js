// Fund/ETF one-pager deck: one A4 landscape slide per product, 4 quadrants.
// Usage: node build.js funds.json out.pptx
const pptxgen = require('pptxgenjs');
const fs = require('fs');
const { applyTheme } = require(process.env.PPTX_SKILL + '/scripts/apply_theme.js');

const funds = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const OUT = process.argv[3];

const THEME = {
  name: 'Fund Sheet',
  headFontFace: '맑은 고딕',
  bodyFontFace: '맑은 고딕',
  colors: {
    dk1: '1B2430', lt1: 'FFFFFF', dk2: '1F3A5F', lt2: 'EEF2F7',
    accent1: '1F3A5F', accent2: 'D2473B', accent3: '8A96A8', accent4: 'B9C7DA',
    accent5: '2E6DB4', accent6: '5B6B80', hlink: '2E6DB4', folHlink: '5B6B80',
  },
};
const HEX = { navy: '1F3A5F', red: 'D2473B', grey: '8A96A8', bar: 'B9C7DA', blue: '2E6DB4', grid: 'DCE2EA', text: '1B2430', muted: '5B6B80', tint: 'EEF2F7', line: 'C9D2DE' };

const pres = new pptxgen();
pres.defineLayout({ name: 'A4L', width: 11.69, height: 8.27 });
pres.layout = 'A4L';
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = '펀드·ETF 한 장 요약';
const C = pres.SchemeColor;

const W = 11.69, M = 0.45, GAP = 0.3;
const COLW = (W - 2 * M - GAP) / 2;            // quadrant width
const ROW1 = 1.3, ROWH = 3.05, ROW2 = ROW1 + ROWH + 0.15;
const X1 = M, X2 = M + COLW + GAP;

pres.defineSlideMaster({
  title: 'FUND_SHEET',
  background: { color: 'FFFFFF' },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: M, y: 0.28, w: W - 2 * M, h: 0.55, fontSize: 24, bold: true, color: C.text2, align: 'left', valign: 'middle', margin: 0 }, text: '' } },
    { placeholder: { options: { name: 'sub', type: 'body', x: M, y: 0.83, w: W - 2 * M, h: 0.3, fontSize: 11, color: C.accent6, valign: 'middle', margin: 0 }, text: '' } },
    { placeholder: { options: { name: 'source', type: 'body', x: M, y: 7.72, w: W - 2 * M, h: 0.32, fontSize: 8, color: C.accent6, valign: 'top', margin: 0 }, text: '' } },
  ],
});

const pct = v => (v > 0 ? '+' : '') + v.toFixed(2);
const pctColor = v => (v > 0 ? HEX.red : v < 0 ? HEX.blue : HEX.text);

function card(slide, x, y, title, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: COLW, h: ROWH, fill: { color: C.background2 }, line: { type: 'none' }, rectRadius: 0.08, objectName: name + ' card' });
  slide.addText(title, { x: x + 0.22, y: y + 0.14, w: COLW - 0.44, h: 0.34, fontSize: 13, bold: true, color: C.text2, margin: 0, valign: 'middle', isTextBox: true, objectName: name + ' heading' });
}

function returnTable(slide, x, y, w, caption, labels, fund, bm, name) {
  slide.addText(caption, { x, y, w, h: 0.26, fontSize: 10, bold: true, color: C.accent6, margin: 0, isTextBox: true, objectName: name + ' caption' });
  const firstW = 1.05, cw = (w - firstW) / labels.length;
  const hdr = { bold: true, color: 'FFFFFF', fill: { color: HEX.navy }, align: 'center' };
  const rows = [
    [{ text: '구분', options: hdr }, ...labels.map(l => ({ text: l, options: hdr }))],
    [{ text: '펀드', options: { bold: true, align: 'center', fill: { color: 'FFFFFF' } } }, ...fund.map(v => ({ text: pct(v), options: { color: pctColor(v), bold: true, align: 'center', fill: { color: 'FFFFFF' } } }))],
    [{ text: '평가사 BM', options: { align: 'center', fill: { color: 'FFFFFF' } } }, ...bm.map(v => ({ text: pct(v), options: { color: pctColor(v), align: 'center', fill: { color: 'FFFFFF' } } }))],
  ];
  slide.addTable(rows, { x, y: y + 0.28, w, colW: [firstW, ...labels.map(() => cw)], rowH: 0.3, fontSize: 10, color: HEX.text, valign: 'middle', margin: 0.03, border: { type: 'solid', pt: 0.75, color: HEX.line }, objectName: name });
}

for (const f of funds) {
  const s = pres.addSlide({ masterName: 'FUND_SHEET' });
  const isEtf = f.type === 'etf';
  s.addText(f.name + (isEtf ? `  (${f.code})` : ''), { placeholder: 'title' });
  s.addText(`${isEtf ? '종목코드' : '펀드코드'} ${f.code}   |   기준일 ${f.asof}`, { placeholder: 'sub' });
  s.addText(f.source, { placeholder: 'source' });

  // Q1: objective & strategy
  card(s, X1, ROW1, '펀드 목적 및 운용전략', 'Q1');
  s.addText(f.strategy.map((t, i) => ({ text: t, options: { bullet: { indent: 12 }, breakLine: i < f.strategy.length - 1, paraSpaceAfter: 6 } })),
    { x: X1 + 0.22, y: ROW1 + 0.56, w: COLW - 0.44, h: ROWH - 0.7, fontSize: 10.5, color: C.text1, valign: 'top', margin: 0, lineSpacingMultiple: 1.1, isTextBox: true, objectName: 'Q1 bullets' });

  // Q2: product facts
  card(s, X2, ROW1, '상품 개요', 'Q2');
  const lab = { bold: true, color: HEX.navy, fill: { color: 'DDE5F0' } };
  s.addTable(f.info.map(([k, v]) => [{ text: k, options: lab }, { text: v, options: { fill: { color: 'FFFFFF' } } }]),
    { x: X2 + 0.22, y: ROW1 + 0.62, w: COLW - 0.44, colW: [2.15, COLW - 0.44 - 2.15], rowH: 0.5, fontSize: 11, color: HEX.text, valign: 'middle', margin: [0.04, 0.1, 0.04, 0.1], border: { type: 'solid', pt: 0.75, color: HEX.line }, objectName: 'Q2 facts table' });

  // Q3: returns
  card(s, X1, ROW2, '수익률 (단위: %)', 'Q3');
  const tw = COLW - 0.44;
  returnTable(s, X1 + 0.22, ROW2 + 0.56, tw, '기간 수익률', f.period.labels, f.period.fund, f.period.bm, 'Q3 period table');
  returnTable(s, X1 + 0.22, ROW2 + 1.78, tw, '연도별 수익률', f.yearly.labels, f.yearly.fund, f.yearly.bm, 'Q3 yearly table');

  // Q4: return (left axis) + fund size (right axis)
  card(s, X2, ROW2, f.chart.title, 'Q4');
  const cat = f.chart.dates;
  s.addChart([
    { type: pres.charts.BAR, data: [{ name: '순자산(억원, 우)', labels: cat, values: f.chart.aum }], options: { chartColors: [HEX.bar], barGapWidthPct: 40, secondaryValAxis: true, secondaryCatAxis: true } },
    { type: pres.charts.LINE, data: [{ name: '펀드 수익률(%, 좌)', labels: cat, values: f.chart.fund }, { name: '평가사 BM(%, 좌)', labels: cat, values: f.chart.bm }], options: { chartColors: [HEX.red, HEX.grey], lineSize: 2, lineDataSymbol: 'none' } },
  ], {
    x: X2 + 0.1, y: ROW2 + 0.5, w: COLW - 0.2, h: ROWH - 0.58,
    valAxes: [
      { showValAxisTitle: false, valAxisLabelFormatCode: '0', valAxisLabelColor: HEX.muted, valAxisLabelFontSize: 8, valAxisLabelFontFace: '+mn-lt', valGridLine: { color: HEX.grid, size: 0.5 } },
      { showValAxisTitle: false, valAxisLabelFormatCode: '#,##0', valAxisLabelColor: HEX.muted, valAxisLabelFontSize: 8, valAxisLabelFontFace: '+mn-lt', valGridLine: { style: 'none' }, valAxisMinVal: 0 },
    ],
    catAxes: [
      { catAxisLabelColor: HEX.muted, catAxisLabelFontSize: 8, catAxisLabelFontFace: '+mn-lt', catAxisLabelFrequency: 9, catAxisLabelRotate: 0, catAxisMajorTickMark: 'none', catGridLine: { style: 'none' } },
      { catAxisHidden: true },
    ],
    showLegend: true, legendPos: 'b', legendFontSize: 8, legendFontFace: '+mn-lt', legendColor: HEX.text,
    objectName: 'Q4 return and size chart',
  });
}

pres.writeFile({ fileName: OUT }).then(() => applyTheme(OUT, THEME)).then(() => console.log('wrote', OUT));
