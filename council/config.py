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

# C: Gmail 라벨 (외신 출처별)
GMAIL_LABELS = ["WSJ", "Barron's", "FT", "Economist"]
