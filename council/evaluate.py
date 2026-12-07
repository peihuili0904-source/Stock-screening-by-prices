"""예측 장부 가격 평가: 2단계 평가 중 ② '자산가격이 말한 대로 움직였나'를 숫자로 채운다.
① '포인트가 실현됐나'(point_status)는 Claude가 근거와 함께 판정해 장부에 적는다.

사용: python evaluate.py            (평가일 = 오늘)
direction: up / down / outperform / underperform (outperform·underperform 은 benchmark 필수)
price_status:
  hit / miss            기간(horizon_end) 종료 후 최종 판정
  interim-hit / interim-miss   기간 진행 중 중간 점검
  n/a                   가격 데이터 없음(assets.py 에 자산 추가 필요)
금리 자산은 bp 변화, 그 외는 % 변화.
"""
import csv, os
from datetime import date
from assets import ASSETS, ECOS, RATE_ASSETS
import prices

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "ledger", "predictions.csv")


def chg(asset, start, end):
    s = prices.series(asset, start)
    s = s[:end]
    if len(s) < 2:
        return None, None, None
    a, b = float(s.iloc[0]), float(s.iloc[-1])
    return a, b, ((b - a) * 100 if asset in RATE_ASSETS else (b / a - 1) * 100)


def main():
    today = date.today().isoformat()
    with open(LEDGER, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
        fields = rows and list(rows[0].keys()) or None
    if not rows:
        print("장부가 비어 있음")
        return
    for r in rows:
        asset = r["asset"].strip()
        if not asset or (asset not in ASSETS and asset not in ECOS):
            r["price_status"] = "n/a"
            continue
        end = min(r["horizon_end"] or today, today)
        try:
            a, b, c = chg(asset, r["report_date"], end)
        except Exception as e:
            r["price_status"], r["notes"] = "n/a", f"{r['notes']} [가격오류 {e}]".strip()
            continue
        if c is None:
            continue
        r["price_start"], r["price_now"], r["price_change"] = f"{a:.4g}", f"{b:.4g}", f"{c:+.2f}"
        move = c
        bm = r["benchmark"].strip()
        if bm and (bm in ASSETS or bm in ECOS):
            _, _, cb = chg(bm, r["report_date"], end)
            if cb is not None:
                r["excess_vs_benchmark"] = f"{c - cb:+.2f}"
                move = c - cb
        d = r["direction"].strip()
        ok = move > 0 if d in ("up", "outperform") else move < 0 if d in ("down", "underperform") else None
        if ok is None:
            r["price_status"] = "n/a"
            continue
        final = bool(r["horizon_end"]) and r["horizon_end"] <= today
        r["price_status"] = ("hit" if ok else "miss") if final else ("interim-hit" if ok else "interim-miss")
        r["evaluated_on"] = today
    with open(LEDGER, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(Counter((r["persona"], r["point_status"] or "-", r["price_status"] or "-") for r in rows))


if __name__ == "__main__":
    main()
