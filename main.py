import os
import sys
import pickle
import argparse
import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'model', 'saved', 'phishing_model.pkl')

RED    = "\033[91m"
YELLOW = "\033[93m"
GREEN  = "\033[92m"
RESET  = "\033[0m"
BOLD   = "\033[1m"


def load_model():
    if not os.path.exists(MODEL_PATH):
        print("모델 파일이 없습니다. 먼저 학습을 실행하세요:")
        print("  python model/train.py data/raw_urls.csv")
        sys.exit(1)
    with open(MODEL_PATH, 'rb') as f:
        return pickle.load(f)


def predict(url: str, model, debug: bool = False) -> float:
    from features.extractor import extract_features, FEATURE_NAMES

    feats = extract_features(url)
    features = np.array([feats])
    prob = model.predict_proba(features)[0][1]

    if prob >= 0.7:
        color, level = RED, "위험 (피싱 의심)"
    elif prob >= 0.6:
        color, level = YELLOW, "주의"
    else:
        color, level = GREEN, "안전"

    print(f"\n  URL      : {url}")
    print(f"  피싱 확률 : {color}{BOLD}{prob * 100:.1f}%{RESET}")
    print(f"  판정      : {color}{BOLD}{level}{RESET}")

    if debug:
        print(f"\n  {'피처':<30} {'값':>6}")
        print("  " + "─" * 38)
        for name, val in zip(FEATURE_NAMES, feats):
            if val != 0:
                print(f"  {name:<30} {val:>6}")

    return prob


def main():
    parser = argparse.ArgumentParser(
        description='피싱 URL 탐지기',
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument('--url', '-u', type=str, help='분석할 URL')
    parser.add_argument('--interactive', '-i', action='store_true', help='대화형 모드')
    parser.add_argument('--debug', '-d', action='store_true', help='피처 값 출력')
    args = parser.parse_args()

    model = load_model()

    if args.url:
        predict(args.url, model, debug=args.debug)

    elif args.interactive:
        print(f"{BOLD}피싱 URL 탐지기{RESET}  (종료: q)")
        print("─" * 50)
        while True:
            try:
                url = input("\nURL 입력 > ").strip()
            except (KeyboardInterrupt, EOFError):
                break
            if url.lower() in ('q', 'quit', 'exit'):
                break
            if url:
                predict(url, model, debug=args.debug)

    else:
        parser.print_help()
        print("\n빠른 시작:")
        print("  python main.py -u https://example.com")
        print("  python main.py -i")


if __name__ == '__main__':
    main()
