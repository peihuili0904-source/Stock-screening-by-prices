"""네이버 증권 리서치에서 A(신한)·B(타사) 리포트 수집.

사용: python collect_naver.py --since 2026-12-01 [--until 2026-12-07]
결과:
  ledger/report_index.csv 리포트 목록(커밋 대상): id, 날짜, 증권사, 카테고리, 제목, 페르소나, 필독 애널리스트, 링크
  data/pdf/, data/text/   원문 PDF와 추출 텍스트(저작권 때문에 커밋하지 않음, 언제든 재수집 가능)
로그인하지 않는 공개 페이지만 쓴다. 요청 사이 0.5초 쉰다.
"""
import argparse, csv, html, json, os, re, subprocess, time, urllib.request
from datetime import date
from config import CATEGORIES, A_BROKERS, B_BROKERS, MUST_READ

BASE = "https://m.stock.naver.com"
UA = {"User-Agent": "Mozilla/5.0"}
HERE = os.path.dirname(os.path.abspath(__file__))
IDX = os.path.join(HERE, "ledger", "report_index.csv")
KEEP_PDF = False
FIELDS = ["key", "research_id", "date", "broker", "category", "title", "persona",
          "must_read", "pdf_url", "page_url", "text_path"]


def _get(url, raw=False):
    req = urllib.request.Request(url, headers=UA)
    for i in range(3):
        try:
            b = urllib.request.urlopen(req, timeout=30).read()
            time.sleep(0.5)
            return b if raw else json.loads(b)
        except Exception:
            if i == 2:
                raise
            time.sleep(2 * (i + 1))


def _persona(broker, cat):
    if cat in A_BROKERS.get(broker, []):
        return "A"
    if cat in B_BROKERS.get(broker, []):
        return "B"
    return None


def load_index():
    if not os.path.exists(IDX):
        return {}
    with open(IDX, encoding="utf-8-sig") as f:
        return {r["key"]: r for r in csv.DictReader(f)}


def save_index(rows):
    os.makedirs(os.path.dirname(IDX), exist_ok=True)
    merged = load_index()          # 병렬 실행 대비: 디스크의 최신 목록과 합친다
    merged.update(rows)
    rows = merged
    with open(IDX, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for r in sorted(rows.values(), key=lambda r: (r["date"], r["broker"]), reverse=True):
            w.writerow(r)


def _to_text(pdf_path, summary):
    txt_path = pdf_path.replace("/pdf/", "/text/").replace(".pdf", ".txt")
    os.makedirs(os.path.dirname(txt_path), exist_ok=True)
    body = ""
    if os.path.exists(pdf_path):
        try:
            body = subprocess.run(["pdftotext", "-layout", pdf_path, "-"], capture_output=True,
                                  text=True, timeout=60).stdout
        except Exception:
            body = ""
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("[네이버 요약]\n" + summary + "\n\n[PDF 본문]\n" + body)
    if body and not KEEP_PDF and os.path.exists(pdf_path):
        os.remove(pdf_path)          # 용량 절약: 텍스트만 남김 (차트 확인이 필요하면 pdf_url로 다시 받음)
    return txt_path, body


def collect(since, until, cats=None):
    idx = load_index()
    new = 0
    for cat in (cats or CATEGORIES):
        page = 1
        while True:
            rows = _get(f"{BASE}/front-api/research/list?category={cat}&page={page}&pageSize=50")["result"]
            if not rows:
                break
            for r in rows:
                d = r["writeDate"]
                if d > until:
                    continue
                if d < since:
                    continue
                persona = _persona(r["brokerName"], cat)
                key = f"{cat}-{r['researchId']}"
                if not persona or (key in idx and os.path.exists(os.path.join(HERE, idx[key]["text_path"]))):
                    continue
                safe = re.sub(r"[\\/:*?\"<>|]", "_", r["title"])[:60]
                txt_guess = os.path.join(HERE, "data", "text", persona, f"{d}_{r['brokerName']}_{r['researchId']}_{safe}.txt")
                if os.path.exists(txt_guess):      # 이미 받은 본문 → 목록만 등록
                    head = open(txt_guess, encoding="utf-8").read()[:4000]
                    must = [n for n, b in MUST_READ.items() if b == r["brokerName"] and n in head]
                    idx[key] = {"key": key, "research_id": r["researchId"], "date": d, "broker": r["brokerName"],
                                "category": CATEGORIES[cat], "title": r["title"], "persona": persona,
                                "must_read": ",".join(must), "pdf_url": "", "page_url": r.get("endUrl", ""),
                                "text_path": os.path.relpath(txt_guess, HERE)}
                    continue
                det = _get(f"{BASE}/api/research/{cat}/{r['researchId']}")["researchContent"]
                summary = html.unescape(re.sub(r"<[^>]+>", "\n", det.get("content") or ""))
                summary = re.sub(r"\n\s*\n+", "\n", summary).strip()
                pdf_url = det.get("attachUrl") or ""
                safe = re.sub(r"[\\/:*?\"<>|]", "_", r["title"])[:60]
                pdf_path = os.path.join(HERE, "data", "pdf", persona, f"{d}_{r['brokerName']}_{r['researchId']}_{safe}.pdf")
                if pdf_url:
                    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
                    try:
                        with open(pdf_path, "wb") as f:
                            f.write(_get(pdf_url, raw=True))
                    except Exception:
                        pdf_path = ""
                txt_path, body = _to_text(pdf_path or os.path.join(HERE, "data", "pdf", persona, f"{d}_{safe}.pdf"), summary)
                head = body[:3000]
                must = [n for n, b in MUST_READ.items() if b == r["brokerName"] and n in head]
                idx[key] = {"key": key, "research_id": r["researchId"], "date": d, "broker": r["brokerName"],
                            "category": CATEGORIES[cat], "title": r["title"], "persona": persona,
                            "must_read": ",".join(must), "pdf_url": pdf_url, "page_url": r.get("endUrl", ""),
                            "text_path": os.path.relpath(txt_path, HERE)}
                new += 1
                if new % 20 == 0:
                    save_index(idx)
            if rows[-1]["writeDate"] < since:
                break
            page += 1
    save_index(idx)
    return new, idx


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", default=date.today().isoformat())
    ap.add_argument("--keep-pdf", action="store_true")
    ap.add_argument("--categories", help="쉼표로 구분: daily,invest,economy,debenture,industry")
    a = ap.parse_args()
    KEEP_PDF = a.keep_pdf
    n, idx = collect(a.since, a.until, a.categories.split(",") if a.categories else None)
    sel = [r for r in idx.values() if a.since <= r["date"] <= a.until]
    print(f"새로 수집 {n}건 / 기간 내 {len(sel)}건")
    for p in ["A", "B"]:
        print(p, sum(r["persona"] == p for r in sel), "건")
    for r in sel:
        if r["must_read"]:
            print("  [필독]", r["date"], r["broker"], r["must_read"], r["title"])
