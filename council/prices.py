"""자산 가격 조회(평가·근거 차트 공용)."""
import io, os, sys, urllib.request
import pandas as pd
from assets import ASSETS, ECOS

_cache = {}


def series(asset, start, end=None):
    """asset 이름 → 일별 종가 Series. start/end 는 'YYYY-MM-DD'."""
    key = (asset, start, end)
    if key in _cache:
        return _cache[key]
    if asset in ECOS:
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "market_deck"))
        import data as md
        md.START = start
        s = md._ecos(ECOS[asset])
        if s is None:
            raise RuntimeError(f"{asset}: ECOS_API_KEY 필요")
    else:
        src, code = ASSETS[asset]
        if src == "yf":
            import yfinance as yf
            df = yf.download(code, start=start, end=end, progress=False, auto_adjust=False)["Close"]
            s = (df[code] if hasattr(df, "columns") else df).dropna()
        else:
            url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}&cosd={start}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            d = pd.read_csv(io.BytesIO(urllib.request.urlopen(req, timeout=30).read()), na_values=".")
            s = pd.Series(d.iloc[:, 1].values, index=pd.to_datetime(d.iloc[:, 0])).dropna()
    if end:
        s = s[:end]
    _cache[key] = s
    return s
