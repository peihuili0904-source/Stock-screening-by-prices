"""가격 시계열 수집. 결과는 output/prices.csv 에 저장(매번 전체 재수집, 2년치)."""
import io, os, datetime as dt
import pandas as pd, requests, yfinance as yf
from config import GROUPS, SCALE, INVERT

START = (dt.date.today() - dt.timedelta(days=760)).isoformat()


def _fred(sid):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={START}"
    df = pd.read_csv(io.StringIO(requests.get(url, timeout=30).text), na_values=".")
    df.columns = ["date", "v"]
    return pd.Series(df.v.values, index=pd.to_datetime(df.date)).dropna()


def _ecos(code):
    key = os.environ.get("ECOS_API_KEY")
    if not key:
        return None
    stat, cycle, item = code.split("/")
    s, e = START.replace("-", ""), dt.date.today().strftime("%Y%m%d")
    url = f"https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr/1/10000/{stat}/{cycle}/{s}/{e}/{item}"
    rows = requests.get(url, timeout=30).json().get("StatisticSearch", {}).get("row", [])
    if not rows:
        return None
    return pd.Series([float(r["DATA_VALUE"]) for r in rows],
                     index=pd.to_datetime([r["TIME"] for r in rows])).sort_index()


def fetch():
    series, missing = {}, []
    yf_items = [(n, t) for g in GROUPS.values() for n, s, t, _ in g if s == "yf"]
    px = yf.download([t for _, t in yf_items], start=START, progress=False, auto_adjust=False)["Close"]
    for n, t in yf_items:
        s = px[t].dropna() if t in px else pd.Series(dtype=float)
        if s.empty:
            missing.append(n)
        else:
            series[n] = (1 / s if n in INVERT else s) * SCALE.get(n, 1)
    for g in GROUPS.values():
        for n, src, code, _ in g:
            if src == "yf":
                continue
            try:
                s = _fred(code) if src == "fred" else _ecos(code)
            except Exception:
                s = None
            if s is None or s.empty:
                missing.append(n)
            else:
                series[n] = s
    df = pd.DataFrame(series).sort_index()
    os.makedirs("output", exist_ok=True)
    df.to_csv("output/prices.csv", encoding="utf-8-sig")
    return df, missing


def change_table(df):
    """현재값과 1W/1M/3M/6M/YTD/1Y 변화. pct는 %, bp는 bp."""
    kind = {n: k for g in GROUPS.values() for n, _, _, k in g}
    offs = {"1W": pd.DateOffset(weeks=1), "1M": pd.DateOffset(months=1), "3M": pd.DateOffset(months=3),
            "6M": pd.DateOffset(months=6), "1Y": pd.DateOffset(years=1)}
    out = {}
    for n in df.columns:
        s = df[n].dropna()
        last_d, last = s.index[-1], s.iloc[-1]
        row = {"기준일": last_d.date(), "현재": last}
        for p in ["1W", "1M", "3M", "6M", "YTD", "1Y"]:
            ref_d = pd.Timestamp(last_d.year - 1, 12, 31) if p == "YTD" else last_d - offs[p]
            ref = s[:ref_d]
            if ref.empty:
                row[p] = None
                continue
            r = ref.iloc[-1]
            row[p] = (last - r) * 100 if kind[n] == "bp" else (last / r - 1) * 100
        out[n] = row
    return pd.DataFrame(out).T, kind
