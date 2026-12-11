"""퇴직연금 자산배분 엔진.

흐름: 설정(YAML) → 상품별 기대수익률(CMA) → 공분산 → 제약조건 하 최적화 → 몬테카를로.

기대수익률 산출 방식(product.method)
  ytm_hold     만기보유 회사채 · 만기매칭형 ETF. 입력한 YTM을 그대로 기대수익률로 사용.
               (만기가 투자기간보다 짧으면 만기 후 reinvest_rate로 재투자. 기본값은 같은 YTM이라
                결과적으로 기대수익률 = YTM.)
  per          주식. Grinold-Kroner: 배당 + 순자사주매입 + 실질이익성장 + 인플레이션
               + PER 회귀분((목표PER/현재PER)^(1/투자기간)-1).
               eps 관련 입력이 없으면 이익수익률(1/PER) + 인플레이션.
  rate         채권형 펀드/ETF. 시중금리(또는 펀드 YTM) + 스프레드.
  yield_growth 리츠 등. 배당수익률 + 성장률.
  fixed        금 등. 직접 입력한 기대수익률.
공통: fee(총보수)는 차감, fx_hedged: true 이면 (원화 단기금리 - 달러 단기금리) 헤지 손익 가산,
      fx_drift 는 환노출 자산의 연 기대 환율변화(기본 0).
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import numpy as np
import yaml
from scipy.optimize import minimize


# ---------------------------------------------------------------- 설정 로드
@dataclass
class Product:
    id: str
    name: str
    asset_class: str
    method: str
    params: dict
    risky: bool
    role: str | None
    min_w: float
    max_w: float
    er: float = 0.0
    vol: float = 0.0
    note: str = ""
    warnings: list = field(default_factory=list)


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    client = cfg["client"]
    if "horizon_years" not in client:
        client["horizon_years"] = client["retirement_age"] - client["age"]
    if client["horizon_years"] <= 0:
        raise ValueError("투자기간(horizon_years)은 0보다 커야 합니다.")
    cfg.setdefault("as_of", dt.date.today())
    return cfg


def _years_between(start, end) -> float:
    if isinstance(start, str):
        start = dt.date.fromisoformat(start)
    if isinstance(end, str):
        end = dt.date.fromisoformat(end)
    return (end - start).days / 365.25


# ---------------------------------------------------------------- 기대수익률
def expected_return(p: dict, horizon: float, macro: dict, as_of) -> tuple[float, str, list]:
    m = p["method"]
    fee = p.get("fee", 0.0)
    warns: list[str] = []

    if m == "ytm_hold":
        ytm = p["ytm"]
        if "maturity" in p:
            mat = _years_between(as_of, p["maturity"])
        else:
            mat = p.get("maturity_years")
        y = ytm - fee
        if mat is not None and mat <= 0:
            warns.append("이미 만기가 지났습니다.")
        if mat is not None and 0 < mat < horizon:
            r = p.get("reinvest_rate", y)
            growth = (1 + y) ** mat * (1 + r) ** (horizon - mat)
            er = growth ** (1 / horizon) - 1
            note = f"YTM {ytm:.2%} (잔존 {mat:.1f}년)"
            note += ", 만기 후 동일 YTM 재투자" if "reinvest_rate" not in p else f", 만기 후 {r:.2%} 재투자"
        else:
            er = y
            note = f"YTM {ytm:.2%}" + (f" (잔존 {mat:.1f}년)" if mat is not None else "")
            if mat is not None and mat > horizon + 1e-9:
                warns.append(f"만기({mat:.1f}년)가 투자기간({horizon:.0f}년)보다 길어 은퇴 시점에 중도매도(가격변동) 위험이 있습니다.")
        if fee:
            note += f", 보수 {fee:.2%} 차감"
        return er, note, warns

    if m == "per":
        per = p["per"]
        infl = p.get("inflation", macro["inflation"])
        if "real_growth" in p:
            dy = p.get("div_yield", 0.0)
            bb = p.get("buyback_yield", 0.0)
            g = p["real_growth"]
            tgt = p.get("target_per", per)
            val = (tgt / per) ** (1 / horizon) - 1
            er = dy + bb + g + infl + val
            note = (f"배당 {dy:.1%} + 자사주 {bb:.1%} + 실질성장 {g:.1%} + 물가 {infl:.1%}"
                    f" + PER회귀 {val:+.2%} (PER {per}→{tgt}, {horizon:.0f}년)")
        else:
            er = 1 / per + infl
            note = f"이익수익률 1/PER({per}) {1/per:.2%} + 물가 {infl:.1%}"
    elif m == "rate":
        er = p["rate"] + p.get("spread", 0.0)
        note = f"금리 {p['rate']:.2%}" + (f" + 스프레드 {p['spread']:.2%}" if p.get("spread") else "")
    elif m == "yield_growth":
        er = p["div_yield"] + p.get("growth", 0.0)
        note = f"배당 {p['div_yield']:.2%} + 성장 {p.get('growth', 0.0):+.2%}"
    elif m == "fixed":
        er = p["expected_return"]
        note = f"직접 입력 {er:.2%}"
    else:
        raise ValueError(f"알 수 없는 method: {m}")

    if p.get("fx_hedged"):
        h = macro["krw_short_rate"] - macro["usd_short_rate"]
        er += h
        note += f", 환헤지 {h:+.2%}"
    elif p.get("fx_drift"):
        er += p["fx_drift"]
        note += f", 환율 {p['fx_drift']:+.2%}"
    if fee:
        er -= fee
        note += f", 보수 {fee:.2%} 차감"
    return er, note, warns


# ---------------------------------------------------------------- 공분산
def _nearest_psd(c: np.ndarray) -> np.ndarray:
    c = (c + c.T) / 2
    vals, vecs = np.linalg.eigh(c)
    vals = np.clip(vals, 1e-10, None)
    return vecs @ np.diag(vals) @ vecs.T


def build_covariance(products: list[Product], classes: dict, class_corr: dict) -> np.ndarray:
    n = len(products)
    corr = np.eye(n)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = products[i], products[j]
            # 만기보유 상품은 만기까지 수익이 고정되므로 다른 자산과의 상관을 0으로 둔다.
            if a.method == "ytm_hold" or b.method == "ytm_hold":
                rho = 0.0
            elif a.asset_class == b.asset_class:
                rho = classes[a.asset_class].get("intra_corr", 0.9)
            else:
                rho = class_corr.get(a.asset_class, {}).get(b.asset_class)
                if rho is None:
                    rho = class_corr.get(b.asset_class, {}).get(a.asset_class, 0.0)
            corr[i, j] = corr[j, i] = rho
    corr = _nearest_psd(corr)
    vol = np.array([p.vol for p in products])
    return np.outer(vol, vol) * corr


def covariance_from_prices(csv_path: str, ids: list[str]) -> tuple[np.ndarray, list[str]]:
    """월말 가격 CSV(첫 열 날짜, 열 이름 = product id)로 연율화 공분산 계산."""
    import pandas as pd
    px = pd.read_csv(csv_path, index_col=0, parse_dates=True).sort_index()
    cols = [c for c in ids if c in px.columns]
    rets = px[cols].pct_change().dropna(how="all")
    return rets.cov().values * 12, cols


# ---------------------------------------------------------------- 모델 구성
def build_model(cfg: dict):
    client, macro = cfg["client"], cfg["macro"]
    horizon = client["horizon_years"]
    classes = cfg["asset_classes"]
    products: list[Product] = []
    for raw in cfg["products"]:
        cls = classes[raw["asset_class"]]
        p = Product(
            id=raw["id"], name=raw["name"], asset_class=raw["asset_class"], method=raw["method"],
            params=raw, risky=raw.get("risky", cls.get("risky", True)), role=raw.get("role", cls.get("role")),
            min_w=raw.get("min", 0.0), max_w=raw.get("max", 1.0),
        )
        p.er, p.note, p.warnings = expected_return(raw, horizon, macro, cfg["as_of"])
        if "vol" in raw:
            p.vol = raw["vol"]
        elif p.method == "ytm_hold":
            p.vol = cfg.get("defaults", {}).get("ytm_hold_vol", 0.01)
        else:
            p.vol = cls["vol"]
        products.append(p)

    cov = build_covariance(products, classes, cfg.get("correlations", {}))
    hist = cfg.get("history_csv")
    if hist:
        ids = [p.id for p in products]
        hcov, cols = covariance_from_prices(hist, ids)
        idx = [ids.index(c) for c in cols]
        cov[np.ix_(idx, idx)] = hcov
        cov = _nearest_psd(cov)
        for k, i in enumerate(idx):
            products[i].vol = float(np.sqrt(hcov[k, k]))
    return products, cov


# ---------------------------------------------------------------- 최적화
def _constraints(products: list[Product], cfg: dict, mu: np.ndarray, target: float | None):
    n = len(products)
    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
    c = cfg.get("constraints", {})

    risky = np.array([p.risky for p in products], float)
    cap = c.get("risky_asset_cap", 0.70)
    cons.append({"type": "ineq", "fun": lambda w: cap - risky @ w})

    for name, cls in cfg["asset_classes"].items():
        mask = np.array([p.asset_class == name for p in products], float)
        if not mask.any():
            continue
        lo, hi = cls.get("min", 0.0), cls.get("max", 1.0)
        cons.append({"type": "ineq", "fun": lambda w, m=mask, lo=lo: m @ w - lo})
        cons.append({"type": "ineq", "fun": lambda w, m=mask, hi=hi: hi - m @ w})

    sat_share = c.get("satellite_max_share_of_equity")
    if sat_share is not None:
        sat = np.array([p.role == "satellite" for p in products], float)
        eq = np.array([p.role in ("core", "satellite") for p in products], float)
        cons.append({"type": "ineq", "fun": lambda w: sat_share * (eq @ w) - sat @ w})

    if target is not None:
        cons.append({"type": "ineq", "fun": lambda w: mu @ w - target})
    return cons


def _solve(obj, products, cfg, mu, target=None):
    n = len(products)
    bounds = [(p.min_w, p.max_w) for p in products]
    x0 = np.clip(np.full(n, 1 / n), [b[0] for b in bounds], [b[1] for b in bounds])
    res = minimize(obj, x0, method="SLSQP", bounds=bounds,
                   constraints=_constraints(products, cfg, mu, target),
                   options={"maxiter": 1000, "ftol": 1e-12})
    w = np.clip(res.x, 0, None)
    return w / w.sum(), res.success


def optimize(products: list[Product], cov: np.ndarray, cfg: dict) -> dict:
    mu = np.array([p.er for p in products])
    client = cfg["client"]
    objective = client.get("objective", "target_return")
    var = lambda w: w @ cov @ w

    w_maxret, ok_max = _solve(lambda w: -(mu @ w), products, cfg, mu)
    max_er = float(mu @ w_maxret)
    w_minvar, _ = _solve(var, products, cfg, mu)
    info = {"max_feasible_return": max_er, "min_var_return": float(mu @ w_minvar)}

    if objective == "target_return":
        target = client["target_return"]
        if target > max_er + 1e-9:
            info["message"] = (f"목표수익률 {target:.2%}는 제약조건 하 최대 기대수익률 {max_er:.2%}를 넘습니다. "
                               "최대 기대수익률 포트폴리오를 제시합니다.")
            w = w_maxret
        elif target <= info["min_var_return"]:
            info["message"] = f"최소분산 포트폴리오로도 목표수익률 {target:.2%}를 달성합니다."
            w = w_minvar
        else:
            w, ok = _solve(var, products, cfg, mu, target)
            info["message"] = f"목표수익률 {target:.2%}를 달성하는 최소위험 포트폴리오." + ("" if ok else " (수렴 경고)")
    elif objective == "max_utility":
        lam = client.get("risk_aversion", 4)
        w, _ = _solve(lambda w: -(mu @ w - lam / 2 * var(w)), products, cfg, mu)
        info["message"] = f"효용 극대화 (위험회피계수 λ={lam})."
    else:
        raise ValueError(f"알 수 없는 objective: {objective}")

    info.update(weights=w, er=float(mu @ w), vol=float(np.sqrt(var(w))))
    return info


def efficient_frontier(products, cov, cfg, points: int = 12) -> list[dict]:
    mu = np.array([p.er for p in products])
    lo = float(mu @ _solve(lambda w: w @ cov @ w, products, cfg, mu)[0])
    hi = float(mu @ _solve(lambda w: -(mu @ w), products, cfg, mu)[0])
    out = []
    for t in np.linspace(lo, hi, points):
        w, ok = _solve(lambda w: w @ cov @ w, products, cfg, mu, t)
        if ok:
            out.append({"er": float(mu @ w), "vol": float(np.sqrt(w @ cov @ w))})
    return out


# ---------------------------------------------------------------- 몬테카를로
def simulate(er: float, vol: float, cfg: dict, n: int = 20000, seed: int = 0) -> dict:
    c = cfg["client"]
    years = int(round(c["horizon_years"]))
    s2 = np.log(1 + vol ** 2 / (1 + er) ** 2)
    m = np.log(1 + er) - s2 / 2
    rng = np.random.default_rng(seed)
    gross = np.exp(rng.normal(m, np.sqrt(s2), size=(n, years)))
    bal = np.full(n, float(c.get("initial_balance", 0)))
    contrib = float(c.get("annual_contribution", 0))
    for t in range(years):
        bal = (bal + contrib) * gross[:, t]  # 연초 납입 가정
    paid = c.get("initial_balance", 0) + contrib * years
    out = {
        "years": years, "paid_in": paid,
        "p5": float(np.percentile(bal, 5)), "p25": float(np.percentile(bal, 25)),
        "median": float(np.median(bal)), "p75": float(np.percentile(bal, 75)),
        "p95": float(np.percentile(bal, 95)),
        "prob_loss": float((bal < paid).mean()),
    }
    if c.get("target_amount"):
        out["target_amount"] = c["target_amount"]
        out["prob_target"] = float((bal >= c["target_amount"]).mean())
    return out
