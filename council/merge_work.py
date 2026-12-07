"""notes/work/*_{claims,predictions}.csv 를 ledger 로 합친다(같은 id는 최신으로 교체)."""
import csv, glob, os
def merge(kind, idcol, ledger):
    with open(ledger, encoding="utf-8-sig") as f:
        rd = csv.DictReader(f); fields = rd.fieldnames; rows = {r[idcol]: r for r in rd}
    for p in sorted(glob.glob(f"notes/work/*_{kind}.csv")):
        tag = os.path.basename(p).split("_")[0]
        with open(p, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                rid = r.get(idcol) or ""
                if not rid.startswith(tag):
                    rid = f"{tag}-{rid}"
                r[idcol] = rid
                rows[rid] = {k: (r.get(k) or "") for k in fields}
    with open(ledger, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows.values())
    print(ledger, len(rows))
merge("claims", "claim_id", "ledger/claims.csv")
merge("predictions", "pred_id", "ledger/predictions.csv")
