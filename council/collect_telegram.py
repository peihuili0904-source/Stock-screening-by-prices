"""텔레그램 공개 리서치 채널에서 B(타사) 리포트 수집 — 네이버에 없는 하우스를 메운다.

사용: python collect_telegram.py --since 2026-11-07 [--until 2026-12-07] [--channels mirae_dm,huhjae]
읽는 곳: https://t.me/s/<채널> 공개 웹 미리보기(로그인 없음). ?before=<글번호>로 과거 글을 넘겨 본다.
결과:
  ledger/report_index.csv  게시물마다 한 줄(category=telegram, page_url=t.me 글 주소, pdf_url=단축 URL을 푼 원문 주소)
  data/text/B/             게시물 본문 + PDF 본문 텍스트(커밋하지 않음)
PDF는 config.TELEGRAM_PDF_HOSTS 의 증권사 서버에서만 받는다. 뉴스 링크는 주소만 남긴다.
비공개 채널(숫자 ID만 있는 방)은 웹 미리보기가 없어 읽을 수 없다.
"""
import argparse, html, os, re, time, urllib.request
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlparse

from config import TELEGRAM_CHANNELS, TELEGRAM_PDF_HOSTS, MUST_READ
from collect_naver import load_index, save_index, _to_text, UA

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
SKIP_RESOLVE = {"buly.kr"}   # TLS가 끊겨 매번 시간 초과 — 주소만 남긴다
SHORTENERS = {"han.gl", "vo.la", "buly.kr", "tinyurl.com", "zrr.kr", "link24.kr", "alie.kr"}
KST = timezone(timedelta(hours=9))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _fetch(url, raw=False):
    for i in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
            time.sleep(0.7)
            return b if raw else b.decode("utf-8", "replace")
        except Exception:
            if i == 2:
                raise
            time.sleep(2 * (i + 1))


def _resolve(url):
    """단축 URL → 원문 주소(한 단계씩 최대 3번)."""
    op = urllib.request.build_opener(_NoRedirect)
    for _ in range(3):
        if urlparse(url).hostname in SKIP_RESOLVE:
            return url
        if urlparse(url).hostname not in SHORTENERS:
            return url
        try:
            op.open(urllib.request.Request(url, headers=UA, method="HEAD"), timeout=10)
            return url
        except urllib.error.HTTPError as e:
            loc = e.headers.get("Location")
            if not loc:
                return url
            url = loc
        except Exception:
            return url
    return url


def _clean(fragment):
    t = re.sub(r"<br\s*/?>", "\n", fragment)
    t = re.sub(r"<[^>]+>", "", t)
    return html.unescape(t).strip()


def _posts(channel, before=None):
    page = _fetch(f"https://t.me/s/{channel}" + (f"?before={before}" if before else ""))
    out = []
    for block in page.split('<div class="tgme_widget_message_wrap')[1:]:
        m = re.search(r'data-post="[^/"]+/(\d+)"', block)
        d = re.search(r'<time datetime="([^"]+)"', block)
        if not (m and d):
            continue
        tm = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', block, re.S)
        text = _clean(tm.group(1)) if tm else ""
        links = [html.unescape(l) for l in re.findall(r'href="(https?://[^"]+)"', tm.group(1))] if tm else []
        when = datetime.fromisoformat(d.group(1)).astimezone(KST)
        out.append({"id": int(m.group(1)), "when": when, "text": text,
                    "links": [l for l in dict.fromkeys(links) if urlparse(l).hostname != "t.me"]})
    return out


def collect(since, until, channels):
    idx = load_index()
    new = {}
    for ch in channels:
        broker, note = TELEGRAM_CHANNELS[ch]
        before, done = None, False
        while not done:
            posts = _posts(ch, before)
            if not posts:
                break
            for p in sorted(posts, key=lambda p: -p["id"]):
                day = p["when"].date().isoformat()
                if day < since:
                    done = True
                    break
                key = f"tg-{ch}-{p['id']}"
                if day > until or key in idx or not p["text"]:
                    continue
                resolved = [_resolve(l) for l in p["links"]]
                pdfs = [u for u in resolved if u.lower().split("?")[0].endswith(".pdf")
                        and urlparse(u).hostname in TELEGRAM_PDF_HOSTS]
                title = next((l.strip() for l in p["text"].splitlines() if len(l.strip()) > 8), p["text"][:60])[:120]
                safe = re.sub(r'[\\/:*?"<>|\n]', "_", title)[:80]
                pdf_path = os.path.join(DATA, "pdf", "B", f"{day}_{broker}_tg{p['id']}_{safe}.pdf")
                body_parts = []
                for i, u in enumerate(pdfs[:3]):
                    try:
                        os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
                        part = pdf_path.replace(".pdf", f"_{i}.pdf") if i else pdf_path
                        with open(part, "wb") as f:
                            f.write(_fetch(u, raw=True))
                        if i:
                            _, b = _to_text(part, "")
                            body_parts.append(b)
                            os.remove(part.replace("/pdf/", "/text/").replace(".pdf", ".txt"))
                    except Exception as e:
                        print("  PDF 실패", u, e)
                summary = p["text"] + "\n\n[링크]\n" + "\n".join(resolved)
                txt_path, body = _to_text(pdf_path, summary)
                if body_parts:
                    with open(txt_path, "a", encoding="utf-8") as f:
                        f.write("\n\n".join(body_parts))
                must = [n for n in MUST_READ if n in p["text"] or n in note]
                new[key] = {"key": key, "research_id": p["id"], "date": day, "broker": broker,
                            "category": "telegram", "title": title, "persona": "B",
                            "must_read": ",".join(must), "pdf_url": " ".join(pdfs) or (resolved[0] if resolved else ""),
                            "page_url": f"https://t.me/{ch}/{p['id']}",
                            "text_path": os.path.relpath(txt_path, os.path.dirname(HERE))}
            before = min(p["id"] for p in posts)
            if before <= 1:
                break
        got = {k: v for k, v in new.items() if k.startswith(f"tg-{ch}-")}
        if got:
            save_index(got)          # 채널마다 바로 기록: 중간에 멈춰도 앞 채널은 남는다
        print(ch, broker, len(got), "건", flush=True)
    return new


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", default=date.today().isoformat())
    ap.add_argument("--channels", help="쉼표로 구분. 기본은 config.TELEGRAM_CHANNELS 전부")
    a = ap.parse_args()
    chs = a.channels.split(",") if a.channels else list(TELEGRAM_CHANNELS)
    collect(a.since, a.until, chs)
