"""실행: python allocation/run.py [설정파일.yaml] [--out 결과.xlsx]"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine  # noqa: E402

METHOD_LABEL = {
    "ytm_hold": "YTM(만기보유)", "per": "PER 기반", "rate": "시중금리",
    "yield_growth": "배당+성장", "fixed": "직접입력",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?", default=os.path.join(os.path.dirname(__file__), "config.example.yaml"))
    ap.add_argument("--out", default=None, help="결과 엑셀 경로")
    args = ap.parse_args()

    cfg = engine.load_config(args.config)
    products, cov = engine.build_model(cfg)
    res = engine.optimize(products, cov, cfg)
    sim = engine.simulate(res["er"], res["vol"], cfg)
    frontier = engine.efficient_frontier(products, cov, cfg)
    w = res["weights"]
    classes = cfg["asset_classes"]
    c = cfg["client"]

    cma = pd.DataFrame([{
        "ID": p.id, "상품": p.name, "자산군": classes[p.asset_class]["label"],
        "산출방식": METHOD_LABEL[p.method], "기대수익률": p.er, "변동성": p.vol,
        "위험자산": "Y" if p.risky else "N", "근거": p.note, "경고": " / ".join(p.warnings),
    } for p in products])

    prod = pd.DataFrame([{
        "자산군": classes[p.asset_class]["label"], "상품": p.name, "비중": wi,
        "기대수익률": p.er, "기여수익률": wi * p.er, "산출방식": METHOD_LABEL[p.method],
    } for p, wi in zip(products, w) if wi > 1e-4]).sort_values(["자산군", "비중"], ascending=[True, False])

    alloc = (prod.groupby("자산군", sort=False)
             .agg(비중=("비중", "sum"), 기여수익률=("기여수익률", "sum")).reset_index())
    risky_w = float(sum(wi for p, wi in zip(products, w) if p.risky))

    summary = pd.DataFrame([
        ("투자기간(년)", c["horizon_years"]),
        ("목표/방식", res["message"]),
        ("포트폴리오 기대수익률", res["er"]),
        ("포트폴리오 변동성", res["vol"]),
        ("위험자산 비중", risky_w),
        ("제약 하 최대 기대수익률", res["max_feasible_return"]),
        ("총 납입원금", sim["paid_in"]),
        ("만기 평가액 중앙값", sim["median"]),
        ("만기 평가액 하위 5%", sim["p5"]),
        ("만기 평가액 상위 5%", sim["p95"]),
        ("원금 손실 확률", sim["prob_loss"]),
    ] + ([("목표금액 달성 확률", sim["prob_target"])] if "prob_target" in sim else []),
        columns=["항목", "값"])

    # ---- 콘솔 출력
    pd.set_option("display.width", 200)
    pd.set_option("display.max_colwidth", 80)
    pct = lambda x: f"{x:.2%}"
    print("\n[1] 상품별 기대수익률")
    print(cma[["상품", "산출방식", "기대수익률", "근거", "경고"]].to_string(index=False, formatters={"기대수익률": pct}))
    print("\n[2] 자산배분")
    print(alloc.to_string(index=False, formatters={"비중": pct, "기여수익률": pct}))
    print("\n[3] 상품 비중")
    print(prod[["자산군", "상품", "비중", "기대수익률"]].to_string(index=False, formatters={"비중": pct, "기대수익률": pct}))
    print("\n[4] 요약")
    for k, v in summary.values:
        if isinstance(v, float) and abs(v) < 1:
            v = pct(v)
        elif isinstance(v, float):
            v = f"{v:,.0f}"
        print(f"  {k}: {v}")

    out = args.out or os.path.splitext(args.config)[0] + "_result.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        summary.to_excel(xw, sheet_name="요약", index=False)
        alloc.to_excel(xw, sheet_name="자산배분", index=False)
        prod.to_excel(xw, sheet_name="상품비중", index=False)
        cma.to_excel(xw, sheet_name="기대수익률_근거", index=False)
        pd.DataFrame(frontier).rename(columns={"er": "기대수익률", "vol": "변동성"}).to_excel(xw, sheet_name="효율적투자선", index=False)
        pd.DataFrame(np.round(cov, 6), index=[p.id for p in products],
                     columns=[p.id for p in products]).to_excel(xw, sheet_name="공분산")
    print(f"\n결과 저장: {out}")


if __name__ == "__main__":
    main()
