"""앞으로 중요해질 요인(factor) 추적.
  python factors.py report [--last 6]   회차별 중요도 비교표(마크다운) — 보고서에 그대로 붙인다
  python factors.py template <날짜>      이번 회차에 채울 factor_log 행(활성·관찰 요인) 출력
  python factors.py check                은퇴 규칙 적용 후 factors.csv 갱신
규칙: 중요도 1–5. 최근 2회 연속 ≤1 → retired(기록은 남김), 최근값 2 → watch, ≥3 → active(은퇴 요인도 다시 오르면 부활).
"""
import csv, sys, os
H = os.path.dirname(os.path.abspath(__file__))
F, L = os.path.join(H, "ledger", "factors.csv"), os.path.join(H, "ledger", "factor_log.csv")
def rd(p):
    with open(p, encoding="utf-8-sig") as f:
        r = csv.DictReader(f); return r.fieldnames, list(r)
def hist():
    _, log = rd(L); h = {}
    for r in sorted(log, key=lambda r: r["date"]):
        h.setdefault(r["factor_id"], []).append(r)
    return h
def report(last=6):
    _, fs = rd(F); h = hist()
    dates = sorted({r["date"] for v in h.values() for r in v})[-last:]
    print("| 요인 | 상태 | " + " | ".join(d[5:] for d in dates) + " | 최근 변화 근거 |")
    print("|---|---|" + "---|" * len(dates) + "---|")
    for f in sorted(fs, key=lambda f: (f["status"] == "retired", f["factor_id"])):
        by = {r["date"]: r for r in h.get(f["factor_id"], [])}
        cells = [(by[d]["importance"] + {"↑": "↑", "↓": "↓"}.get(by[d]["change"], "")) if d in by else "–" for d in dates]
        ev = h[f["factor_id"]][-1]["evidence"] if f["factor_id"] in h else ""
        print(f"| {f['factor_id']} {f['name']} | {f['status']} | " + " | ".join(cells) + f" | {ev} |")
def template(date):
    _, fs = rd(F); h = hist()
    w = csv.writer(sys.stdout)
    for f in fs:
        if f["status"] == "retired":
            continue
        prev = h.get(f["factor_id"], [{}])[-1].get("importance", "")
        w.writerow([date, f["factor_id"], prev, "→", f"(지난 {prev}) {f['name']}: 무엇이 바뀌었나", "grow/shrink/-", ""])
def check():
    fields, fs = rd(F); h = hist()
    for f in fs:
        v = [int(r["importance"]) for r in h.get(f["factor_id"], []) if r["importance"].strip()]
        if not v:
            continue
        old = f["status"]
        if len(v) >= 2 and v[-1] <= 1 and v[-2] <= 1:
            f["status"] = "retired"
            if old != "retired":
                f["retired_on"] = h[f["factor_id"]][-1]["date"]; f["retire_reason"] = "2회 연속 중요도 ≤1"
        elif v[-1] == 2 or (v[-1] <= 1 and old != "retired"):
            f["status"] = "watch"
        elif v[-1] >= 3:
            f["status"] = "active"
            if old == "retired":
                f["retired_on"] = f["retire_reason"] = ""
        f["last_updated"] = h[f["factor_id"]][-1]["date"]
        if old != f["status"]:
            print(f"{f['factor_id']} {f['name']}: {old} → {f['status']}")
    with open(F, "w", encoding="utf-8-sig", newline="") as fo:
        w = csv.DictWriter(fo, fields); w.writeheader(); w.writerows(fs)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "report": report(int(sys.argv[3]) if len(sys.argv) > 3 else 6)
    elif cmd == "template": template(sys.argv[2])
    elif cmd == "check": check()
