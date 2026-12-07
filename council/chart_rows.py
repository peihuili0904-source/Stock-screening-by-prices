"""Claude Docs 차트용 행(rows) 만들기. 근거 그래프는 이 행으로 Docs 안에서 직접 그린다.

예) python chart_rows.py KOSPI 2026-06-01 --mark 2026-11-23:신한_KOSPI밴드_제시 --band 3800:4600
    python chart_rows.py 반도체\(KR\) 2026-06-01 --vs KOSPI     (상대강도: 둘 다 시작일=100)
출력: JSON {rows:[{date, value[, vs]}], marks:[{date,label}], band:{lo,hi}} — 주 단위로 줄임
"""
import argparse, json
import pandas as pd
import prices

ap = argparse.ArgumentParser()
ap.add_argument("asset"); ap.add_argument("start"); ap.add_argument("--end")
ap.add_argument("--vs"); ap.add_argument("--mark", action="append", default=[])
ap.add_argument("--band"); ap.add_argument("--freq", default="W-FRI")
a = ap.parse_args()
s = prices.series(a.asset, a.start, a.end).resample(a.freq).last().dropna()
out = {"asset": a.asset}
if a.vs:
    b = prices.series(a.vs, a.start, a.end).resample(a.freq).last().reindex(s.index).ffill()
    out["rows"] = [{"date": d.strftime("%Y-%m-%d"), "value": round(v / s.iloc[0] * 100, 2),
                    "vs": round(w / b.iloc[0] * 100, 2)} for d, v, w in zip(s.index, s.values, b.values)]
    out["vs"] = a.vs
else:
    out["rows"] = [{"date": d.strftime("%Y-%m-%d"), "value": round(float(v), 4)} for d, v in s.items()]
out["marks"] = [{"date": m.split(":", 1)[0], "label": m.split(":", 1)[1]} for m in a.mark]
if a.band:
    lo, hi = a.band.split(":")
    out["band"] = {"lo": float(lo), "hi": float(hi)}
print(json.dumps(out, ensure_ascii=False))
