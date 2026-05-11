"""
raw URL 데이터셋 수집 스크립트

피싱  URL: OpenPhish 공개 피드
정상  URL: Majestic Million 상위 도메인 기반으로 생성
           - 광고/트래킹 파라미터 포함 URL (오탐 방지)
           - UUID 경로 패턴 (Claude, Notion, Figma 등 현대 웹앱 오탐 방지)

결과: data/raw_urls.csv  (컬럼: url, label)  0=정상 / 1=피싱
"""

import os
import csv
import random
import sys
import uuid
import requests

SAVE_PATH = os.path.join(os.path.dirname(__file__), 'raw_urls.csv')

OPENPHISH_URL = "https://openphish.com/feed.txt"
MAJESTIC_URL  = "https://downloads.majestic.com/majestic_million.csv"

# 정상 사이트가 실제로 쓰는 경로 패턴
LEGIT_PATHS = [
    "/",
    "/index.html",
    "/about",
    "/products",
    "/contact",
    "/blog/post-1",
    "/search?q=test",
    "/login",
    "/shop/item?id=123",
    "/news/article?id=42&ref=home",
    "/docs/getting-started",
    "/api/v1/status",
    "/user/profile?tab=settings",
]

# 광고/트래킹 파라미터 포함 URL (오탐 케이스 학습용)
AD_PARAMS = [
    "?utm_source=google&utm_medium=cpc&utm_campaign=brand&gclid=abc123XYZ",
    "?utm_source=naver&utm_medium=cpc&utm_campaign=2024&utm_content=ad1",
    "?ref=newsletter&campaign_id=spring2024&click_id=xyz789&source=email",
    "?utm_source=google&utm_medium=paid&gad_source=1&gclid=CjwKCAbc&gbraid=0AAAAxyz",
    "?fbclid=IwAR1abcXYZ&utm_source=facebook&utm_medium=social&utm_campaign=retarget",
    "?utm_source=sem&utm_medium=cpc&utm_campaign=brand&pt=9008&mt=8&ct=p-growth",
    "?is_sa=1&android-min-version=301356232&ios-min-version=322.0&campaign_id=skws",
    "",  # 파라미터 없는 단순 URL
    "",
    "",
    "",
]

# UUID 경로 패턴 (Claude, Notion, Figma, Linear 등 현대 웹앱)
def _uuid_paths() -> list:
    return [
        f"/chat/{uuid.uuid4()}",
        f"/document/{uuid.uuid4()}",
        f"/file/{uuid.uuid4()}",
        f"/workspace/{uuid.uuid4()}/page/{uuid.uuid4()}",
        f"/issue/{uuid.uuid4()}",
        f"/app/{uuid.uuid4()}",
        f"/share/{uuid.uuid4()}?mode=view",
        f"/edit/{uuid.uuid4()}",
    ]


def fetch_phishing(limit: int) -> list:
    print(f"[피싱] OpenPhish 피드 다운로드 중...")
    try:
        resp = requests.get(OPENPHISH_URL, timeout=30)
        resp.raise_for_status()
        urls = [
            line.strip()
            for line in resp.text.splitlines()
            if line.strip().startswith("http")
        ]
        print(f"       {len(urls)}개 수집 → {min(len(urls), limit)}개 사용")
        return [(url, 1) for url in urls[:limit]]
    except Exception as e:
        print(f"       OpenPhish 실패: {e}")
        print("       PhishTank CSV를 data/ 에 직접 넣고 다시 시도하세요.")
        return []


def fetch_legitimate(limit: int) -> list:
    print(f"[정상] Majestic Million 다운로드 중...")
    try:
        resp = requests.get(MAJESTIC_URL, timeout=60, stream=True)
        resp.raise_for_status()

        lines = resp.text.splitlines()
        reader = csv.DictReader(lines)

        domains = []
        for row in reader:
            domain = row.get("Domain", "").strip()
            if domain and "." in domain:
                domains.append(domain)
            if len(domains) >= limit * 2:
                break

        random.shuffle(domains)
        urls = []
        uuid_paths = _uuid_paths()

        for i, domain in enumerate(domains[:limit]):
            scheme = "https"
            # 전체의 20%는 UUID 경로, 30%는 광고 파라미터, 50%는 일반 경로
            roll = i % 10
            if roll < 2:
                path = random.choice(uuid_paths + _uuid_paths())
                url  = f"{scheme}://{domain}{path}"
            elif roll < 5:
                params = random.choice([p for p in AD_PARAMS if p])
                url    = f"{scheme}://{domain}/{params}"
            else:
                path = random.choice(LEGIT_PATHS)
                url  = f"{scheme}://{domain}{path}"
            urls.append((url, 0))

        print(f"       {len(urls)}개 생성")
        return urls
    except Exception as e:
        print(f"       Majestic 실패: {e}")
        return []


def build(n_each: int = 5000):
    phishing  = fetch_phishing(n_each)
    legit     = fetch_legitimate(n_each)

    if not phishing or not legit:
        print("\n데이터 수집에 실패했습니다. 위 안내를 따라 수동으로 준비하세요.")
        sys.exit(1)

    # 클래스 균형 맞추기
    min_n = min(len(phishing), len(legit))
    data  = phishing[:min_n] + legit[:min_n]
    random.shuffle(data)

    with open(SAVE_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url", "label"])
        writer.writerows(data)

    n_phish = sum(1 for _, l in data if l == 1)
    n_legit = sum(1 for _, l in data if l == 0)
    print(f"\n저장 완료: {SAVE_PATH}")
    print(f"  피싱: {n_phish:,}개  |  정상: {n_legit:,}개  |  합계: {len(data):,}개")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=5000, help="클래스당 URL 수 (기본 5000)")
    args = parser.parse_args()
    build(args.n)
