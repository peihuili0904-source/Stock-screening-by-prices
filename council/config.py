"""수집 대상과 페르소나 배정. 증권사·애널리스트를 바꾸려면 이 파일만 고친다."""

# 네이버 증권 리서치 카테고리 (m.stock.naver.com front-api 기준 이름)
CATEGORIES = {
    "daily": "시황",
    "invest": "투자전략",
    "economy": "경제분석",
    "debenture": "채권분석",
    "industry": "산업분석",
}

# A: 신한투자증권 — 모든 카테고리
A_BROKERS = {"신한투자증권": ["daily", "invest", "economy", "debenture", "industry"]}

# B: 타사 — 네이버에 올라오는 것만 자동. NH·신영·KB 전략·해외 IB는 드라이브 '주식전략' 폴더(수동)
B_BROKERS = {
    "한화투자증권": ["daily", "invest", "economy", "debenture"],
    "유진투자증권": ["daily", "invest", "economy", "debenture"],
    "KB증권": ["daily", "invest", "economy", "debenture"],
    "NH투자증권": ["daily", "invest", "economy", "debenture"],   # 현재 네이버 미게재 — 올라오면 자동 포함
    "신영증권": ["daily", "invest", "economy", "debenture"],     # 현재 네이버 미게재
}

# 빠짐없이 봐야 할 애널리스트 (PDF 첫 페이지에서 이름으로 판별)
MUST_READ = {"허재환": "유진투자증권", "김효진": "신영증권"}

DRIVE_FOLDER_B = "1MgqvsYEPdG05oBmor4DqE-LkrB-M3oay"   # 주식전략 (수동 업로드)

# C: Gmail — 외신 기사는 라벨 '투자' 하나에 모인다(사용자 지정, 2026-12-07). 이 라벨 밖의 메일은 열지 않는다.
GMAIL_LABELS = ["투자"]
GMAIL_QUERY = "label:투자 newer_than:31d"
# 같은 라벨(또는 substack.com 발신)에 오는 개인 칼럼 — 외신과 함께 C의 근거로 쓰되 '칼럼(의견)'으로 표시
SUBSTACK_AUTHORS = ["Mohamed El-Erian", "Steve Eisman", "Paul Krugman"]
GMAIL_SUBSTACK_QUERY = 'from:substack.com newer_than:31d ("El-Erian" OR "Eisman" OR "Krugman")' 
