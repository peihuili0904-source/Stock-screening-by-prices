const fs = require('fs'), path = require('path');
const d = require('docx');
const { LineRuleType, Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType,
  BorderStyle, AlignmentType, LevelFormat, HeadingLevel, Footer, PageNumber, TableLayoutType } = d;
const C = require('./content.js');
const DIR = __dirname, FONT = '맑은 고딕';
const W = 9746; // A4 content width with ~2cm margins (11906 - 2*1080)

function runs(text, base = {}) {
  const out = [];
  text.split(/(\*\*[^*]+\*\*)/).forEach(s => {
    if (!s) return;
    if (s.startsWith('**')) out.push(new TextRun({ text: s.slice(2, -2), bold: true, ...base }));
    else out.push(new TextRun({ text: s, ...base }));
  });
  return out;
}
const border = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' };
const borders = { top: border, bottom: border, left: border, right: border };

function table(widths, head, rows) {
  const total = widths.reduce((a, b) => a + b, 0);
  const ws = widths.map(w => Math.round(w * W / total));
  ws[ws.length - 1] += W - ws.reduce((a, b) => a + b, 0);
  const cell = (t, i, hdr) => new TableCell({
    width: { size: ws[i], type: WidthType.DXA }, borders,
    shading: hdr ? { type: ShadingType.CLEAR, color: 'auto', fill: '1F3864' } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: [new Paragraph({ alignment: AlignmentType.LEFT, spacing: { before: 0, after: 0, line: 270, lineRule: LineRuleType.AUTO },
      children: runs(t, { size: 17, color: hdr ? 'FFFFFF' : '262626', bold: hdr || undefined }) })],
  });
  return new Table({
    width: { size: W, type: WidthType.DXA }, columnWidths: ws, layout: TableLayoutType.FIXED,
    rows: [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, i, true)) }),
      ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false)) }))],
  });
}

const kids = [];
kids.push(new Paragraph({ style: 'Title', children: [new TextRun('시장 논의 보고서')] }));
kids.push(new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: '2026년 12월 7일 · 대상 기간 11월 7일~12월 7일', size: 22, color: '595959' })] }));
kids.push(new Paragraph({ spacing: { after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: '1F3864', space: 6 } },
  children: [new TextRun({ text: 'A 신한투자증권 리포트 · B 타사 리포트와 시장 데이터 · C 외신, 세 시각의 논의 결과', size: 19, color: '7F7F7F' })] }));

let numRef = 0;
for (const b of C) {
  const [t] = b;
  if (t === 'h1') kids.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(b[1])] }));
  else if (t === 'h2') kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(b[1])] }));
  else if (t === 'p') kids.push(new Paragraph({ children: runs(b[1]) }));
  else if (t === 'note') kids.push(new Paragraph({ children: runs(b[1], { size: 18, color: '595959' }) }));
  else if (t === 'num') { const ref = 'n' + (numRef++);
    b[1].forEach(x => kids.push(new Paragraph({ numbering: { reference: ref, level: 0 }, children: runs(x) }))); }
  else if (t === 'bul') b[1].forEach(x => kids.push(new Paragraph({ numbering: { reference: 'bul', level: 0 }, children: runs(x) })));
  else if (t === 'img') {
    kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 40, line: 240, lineRule: LineRuleType.AUTO }, keepNext: true,
      children: [new ImageRun({ type: 'png', data: fs.readFileSync(path.join(DIR, b[1])), transformation: { width: 620, height: 318 } })] }));
    kids.push(new Paragraph({ spacing: { after: 160 }, children: [new TextRun({ text: b[2], size: 16, color: '7F7F7F' })] }));
  } else if (t === 'table') {
    kids.push(table(b[1], b[2], b[3]));
    kids.push(new Paragraph({ spacing: { after: 80 }, children: [] }));
  }
}

const numbering = { config: [{ reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT,
  style: { paragraph: { indent: { left: 400, hanging: 260 } } } }] }] };
for (let i = 0; i < numRef; i++) numbering.config.push({ reference: 'n' + i, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.',
  alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 300 } } } }] });

const doc = new Document({
  creator: 'Market Council', title: '시장 논의 보고서 2026-12-07',
  styles: {
    default: { document: { run: { font: FONT, size: 21, color: '262626' }, paragraph: { spacing: { after: 120, line: 320, lineRule: LineRuleType.AUTO }, alignment: AlignmentType.JUSTIFIED } } },
    paragraphStyles: [
      { id: 'Title', name: 'Title', basedOn: 'Normal', run: { font: FONT, size: 40, bold: true, color: '1F3864' }, paragraph: { spacing: { before: 0, after: 80 }, keepNext: true } },
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true, color: '1F3864' }, paragraph: { spacing: { before: 360, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 23, bold: true, color: '2E5597' }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering,
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1080, right: 1080 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
      new TextRun({ text: '시장 논의 보고서 2026-12-07  ·  ', size: 16, color: '7F7F7F' }), new TextRun({ children: [PageNumber.CURRENT], size: 16, color: '7F7F7F' })] })] }) },
    children: kids,
  }],
});
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(process.argv[2], buf); console.log('ok', process.argv[2]); });
