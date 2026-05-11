import os
import sys
import pickle
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix

import xgboost as xgb

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from features.extractor import extract_features, FEATURE_NAMES

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(PROJECT_ROOT, 'model', 'saved', 'phishing_model.pkl')


# PhiUSIIL 포맷: URL 없이 피처가 미리 추출된 데이터셋
# 외부 조회가 필요해 예측 시 재현 불가능한 컬럼은 학습에서 제외
_EXTERNAL_COLS = {
    'time_response', 'domain_spf', 'asn_ip',
    'time_domain_activation', 'time_domain_expiration',
    'qty_ip_resolved', 'qty_nameservers', 'qty_mx_servers',
    'ttl_hostname', 'tls_ssl_certificate', 'qty_redirects',
    'url_google_index', 'domain_google_index',
}


def _load_csv(csv_path: str):
    """
    반환: (X: np.ndarray, y: np.ndarray, mode: str)
      mode = 'raw'       URL 컬럼이 있는 일반 데이터셋
      mode = 'phiusiil'  PhiUSIIL처럼 피처가 미리 추출된 데이터셋
    """
    df = pd.read_csv(csv_path)
    cols_lower = {c.strip().lower(): c for c in df.columns}

    # ── raw URL 데이터셋 ──────────────────────────────────────
    url_key   = next((cols_lower[k] for k in ('url', 'urls', 'address') if k in cols_lower), None)
    label_key = next((cols_lower[k] for k in ('label', 'labels', 'type', 'status', 'result', 'class') if k in cols_lower), None)

    if url_key and label_key:
        sub = df[[url_key, label_key]].dropna().copy()
        sub.columns = ['url', 'label']
        if sub['label'].dtype == object:
            phishing_terms = {'phishing', 'bad', 'malicious', 'spam', '1'}
            sub['label'] = sub['label'].apply(
                lambda v: 1 if str(v).strip().lower() in phishing_terms else 0
            )
        else:
            sub['label'] = sub['label'].astype(int)
        return sub, 'raw'

    # ── PhiUSIIL 포맷 (피처 미리 추출됨) ──────────────────────
    if 'phishing' in cols_lower:
        label_col = cols_lower['phishing']
        feature_cols = [c for c in df.columns
                        if c != label_col and c.strip().lower() not in _EXTERNAL_COLS]
        # extractor와 동일한 피처만 선택 (순서 맞춤)
        available = set(feature_cols)
        ordered = [c for c in FEATURE_NAMES if c in available]
        missing  = [c for c in FEATURE_NAMES if c not in available]
        if missing:
            print(f"  경고: 데이터셋에 없는 피처 {len(missing)}개 → 0으로 채움")

        sub = df[ordered + [label_col]].dropna().copy()
        # 누락 피처는 0 컬럼으로 추가
        for col in missing:
            sub[col] = 0
        sub = sub[FEATURE_NAMES + [label_col]]
        sub[label_col] = sub[label_col].astype(int)
        return sub.rename(columns={label_col: 'label'}), 'phiusiil'

    raise ValueError(
        f"지원하지 않는 CSV 포맷입니다.\n"
        f"  옵션 A: 'url' + 'label' 컬럼이 있는 파일\n"
        f"  옵션 B: PhiUSIIL 포맷 ('phishing' 컬럼 포함)\n"
        f"  발견된 컬럼: {list(df.columns[:10])} ..."
    )


def train(csv_path: str, model_save_path: str = MODEL_PATH):
    print(f"[1/4] 데이터 로드: {csv_path}")
    df, mode = _load_csv(csv_path)
    n_phish = df['label'].sum()
    n_legit = (df['label'] == 0).sum()
    print(f"      포맷: {mode}  |  총 {len(df):,}개  |  피싱: {n_phish:,}  |  정상: {n_legit:,}")

    print("[2/4] 피처 준비 중...")
    if mode == 'raw':
        X = np.array([extract_features(url) for url in df['url']])
    else:
        X = df[FEATURE_NAMES].values
    y = df['label'].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("[3/4] 모델 학습 중...")
    model = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.08,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric='logloss',
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train, verbose=False)

    print("[4/4] 평가 결과")
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    print(classification_report(y_test, y_pred, target_names=['정상', '피싱']))
    print(f"AUC-ROC : {roc_auc_score(y_test, y_prob):.4f}")

    cm = confusion_matrix(y_test, y_pred)
    print(f"혼동행렬 : TN={cm[0,0]}  FP={cm[0,1]}  FN={cm[1,0]}  TP={cm[1,1]}")

    print("\n상위 10 중요 피처:")
    pairs = sorted(zip(FEATURE_NAMES, model.feature_importances_), key=lambda x: -x[1])
    for name, imp in pairs[:10]:
        bar = '█' * int(imp * 200)
        print(f"  {name:<22} {imp:.4f}  {bar}")

    save_dir = os.path.dirname(model_save_path)
    os.makedirs(save_dir, exist_ok=True)
    print(f"\n저장 경로: {model_save_path}")
    with open(model_save_path, 'wb') as f:
        pickle.dump(model, f)
    print(f"모델 저장 완료")
    return model


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("사용법: python model/train.py <데이터셋.csv>")
        print("예시:   python model/train.py data/phishing_urls.csv")
        sys.exit(1)
    train(sys.argv[1])
