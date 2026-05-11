# 피싱 URL 탐지기

URL을 입력하면 피싱 사이트인지 아닌지 예측해주는 머신러닝 프로그램입니다.

## 동작 방식

URL 문자열에서 숫자 피처 98개를 추출한 뒤 XGBoost 모델로 피싱 여부를 판별합니다.

```
URL 입력 → 피처 추출(98개 숫자) → XGBoost → 피싱 확률 출력
```

피처 예시: URL 길이, 특수문자 개수, 도메인 구조, 파라미터 수, 단축 URL 여부 등

## 프로젝트 구조

```
악성사이트/
├── data/
│   ├── collect.py      # 학습 데이터 수집 (OpenPhish + Majestic Million)
│   └── download.py     # 단일 데이터셋 다운로드
├── features/
│   └── extractor.py    # URL → 98개 숫자 피처 변환
├── model/
│   ├── train.py        # XGBoost 모델 학습
│   └── saved/          # 학습된 모델 저장 위치
├── main.py             # URL 판별 CLI
└── requirements.txt
```

## 설치

```bash
pip install -r requirements.txt
```

## 사용 방법

### 1단계: 학습 데이터 수집

```bash
python data/collect.py
# 피싱 URL (OpenPhish) + 정상 URL (Majestic Million) 각 5000개 수집
# → data/raw_urls.csv 생성
```

수집량을 늘리려면:
```bash
python data/collect.py --n 10000
```

### 2단계: 모델 학습

```bash
python model/train.py data/raw_urls.csv
```

학습이 완료되면 정확도, AUC-ROC, 피처 중요도를 출력하고 `model/saved/phishing_model.pkl` 에 저장합니다.

### 3단계: URL 판별

단일 URL 판별:
```bash
python main.py -u "https://example.com"
```

대화형 모드 (여러 URL 연속 입력):
```bash
python main.py -i
```

피처값 상세 출력 (디버깅용):
```bash
python main.py -u "https://example.com" --debug
```

## 출력 예시

```
URL      : https://paypa1-secure.login.xyz/verify?id=123
피싱 확률 : 94.3%
판정      : 위험 (피싱 의심)
```

| 판정 | 기준 |
|------|------|
| 안전 | 피싱 확률 60% 미만 |
| 주의 | 피싱 확률 60% 이상 |
| 위험 | 피싱 확률 70% 이상 |

## 피처 목록

URL, 도메인, 디렉토리, 파일명, 파라미터 각 구역에서 아래 항목을 추출합니다.

- 특수문자 17종 개수 (`.` `-` `_` `/` `?` `=` `@` `&` 등)
- 길이
- TLD 포함 횟수
- 모음 수, IP 주소 여부 (도메인 한정)
- 단축 URL 여부, 이메일 포함 여부

## 한계

URL만 분석하기 때문에 아래 경우에 오탐이 발생할 수 있습니다.

- 광고 추적 파라미터가 많은 정상 URL (utm_source, gclid 등)
- UUID 경로를 사용하는 정상 서비스 (Notion, Figma 등)
- 도메인에 "phish" 같은 단어가 포함된 보안 연구 사이트

정확도를 높이려면 WHOIS 도메인 나이, SSL 인증서, VirusTotal API 등 외부 정보를 추가로 활용하는 방법이 있습니다.

## 사용 데이터셋

| 출처 | 내용 |
|------|------|
| [OpenPhish](https://openphish.com) | 피싱 URL 피드 |
| [Majestic Million](https://majestic.com/reports/majestic-million) | 상위 100만 정상 도메인 |
