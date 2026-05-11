"""
피싱 URL 데이터셋 다운로드 스크립트

사용 가능한 공개 데이터셋:
  1. PhiUSIIL  (UCI ML Repository) - 235,795개 URL
     https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset

  2. PhishTank (실시간 피싱 목록, 회원가입 필요)
     https://www.phishtank.com/developer_info.php

이 스크립트는 GitHub에 공개된 경량 데이터셋을 자동으로 다운로드합니다.
대용량 데이터셋은 위 링크에서 수동으로 data/ 폴더에 저장하세요.
"""

import os
import sys
import requests

SAVE_DIR = os.path.dirname(os.path.abspath(__file__))

# 컬럼: url, label  (0=정상, 1=피싱)
DATASET_URL = (
    "https://raw.githubusercontent.com/GregaVrbancic/"
    "Phishing-Dataset/master/dataset_full.csv"
)
SAVE_PATH = os.path.join(SAVE_DIR, "phishing_urls.csv")


def download(url: str, dest: str):
    print(f"다운로드 중: {url}")
    resp = requests.get(url, stream=True, timeout=30)
    resp.raise_for_status()

    total = int(resp.headers.get('content-length', 0))
    done = 0
    with open(dest, 'wb') as f:
        for chunk in resp.iter_content(chunk_size=65536):
            f.write(chunk)
            done += len(chunk)
            if total:
                pct = done / total * 100
                print(f"\r  {pct:5.1f}%  ({done:,} / {total:,} bytes)", end='', flush=True)
    print(f"\n저장 완료: {dest}")


if __name__ == '__main__':
    if os.path.exists(SAVE_PATH):
        print(f"이미 존재: {SAVE_PATH}")
        sys.exit(0)

    try:
        download(DATASET_URL, SAVE_PATH)
    except Exception as e:
        print(f"\n다운로드 실패: {e}")
        print("\n수동 다운로드 방법:")
        print("  1. https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset 접속")
        print("  2. CSV 다운로드 후 data/phishing_urls.csv 로 저장")
        sys.exit(1)
