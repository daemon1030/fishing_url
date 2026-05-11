import re
from urllib.parse import urlparse, parse_qs
"""피처 추출 모듈
URL에서 다양한 특성을 추출하여 모델의 입력으로 사용할 수 있도록 함.
XGBoost 모델은 수치형 피처만 처리할 수 있으므로, URL의 구조적 특성을 수치로 변환하는 방식"""

_SPECIAL = ['dot', 'hyphen', 'underline', 'slash', 'questionmark',
            'equal', 'at', 'and', 'exclamation', 'space', 'tilde',
            'comma', 'plus', 'asterisk', 'hashtag', 'dollar', 'percent']

_CHAR_MAP = {
    'dot': '.', 'hyphen': '-', 'underline': '_', 'slash': '/',
    'questionmark': '?', 'equal': '=', 'at': '@', 'and': '&',
    'exclamation': '!', 'space': ' ', 'tilde': '~', 'comma': ',',
    'plus': '+', 'asterisk': '*', 'hashtag': '#', 'dollar': '$',
    'percent': '%',
}

_VOWELS = set('aeiouAEIOU')


_URL_SHORTENERS = {
    'bit.ly', 'tinyurl.com', 'goo.gl', 't.co', 'ow.ly',
    'is.gd', 'buff.ly', 'short.link', 'rb.gy', 'cutt.ly',
}
_COMMON_TLDS = {
    '.com', '.net', '.org', '.edu', '.gov', '.info', '.biz',
    '.xyz', '.io', '.co', '.uk', '.de', '.fr', '.ru', '.cn', '.br',
}

# 수정 2: 섹션별로 나눠서 가독성 향상
_URL_FEATS    = [f'qty_{k}_url'       for k in _SPECIAL] + ['qty_tld_url', 'length_url']
_DOMAIN_FEATS = [f'qty_{k}_domain'    for k in _SPECIAL] + ['qty_vowels_domain', 'domain_length', 'domain_in_ip', 'server_client_domain']
_DIR_FEATS    = [f'qty_{k}_directory' for k in _SPECIAL] + ['directory_length']
_FILE_FEATS   = [f'qty_{k}_file'      for k in _SPECIAL] + ['file_length']
_PARAM_FEATS  = [f'qty_{k}_params'    for k in _SPECIAL] + ['params_length', 'tld_present_params', 'qty_params']
_OTHER_FEATS  = ['email_in_url', 'url_shortened']

FEATURE_NAMES = _URL_FEATS + _DOMAIN_FEATS + _DIR_FEATS + _FILE_FEATS + _PARAM_FEATS + _OTHER_FEATS


def _special_counts(s: str) -> list:
    # 수정 3: s_lower를 공백(%20) 처리에만 사용하도록 명확히 분리
    result = []
    for k in _SPECIAL:
        ch = _CHAR_MAP[k]
        if ch == ' ':
            result.append(s.count(' ') + s.lower().count('%20'))
        else:
            result.append(s.count(ch))
    return result


def _tld_count(s: str) -> int:
    s_lower = s.lower()
    return sum(1 for tld in _COMMON_TLDS if tld in s_lower)


# 수정 4: IP 주소 각 숫자가 0~255 범위인지 검증
def _is_ip(domain: str) -> bool:
    parts = domain.split('.')
    if len(parts) != 4:
        return False
    return all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)


def extract_features(url: str) -> list:
    # 수정 5: 에러가 나면 경고를 출력해서 문제를 숨기지 않음
    try:
        parsed = urlparse(url)
        domain_full = parsed.netloc or ''
        domain = domain_full.split(':')[0]
        path = parsed.path or ''
        query = parsed.query or ''

        if '/' in path:
            last_slash = path.rfind('/')
            directory = path[:last_slash + 1]
            filename  = path[last_slash + 1:]
        else:
            directory = ''
            filename  = path

        feats = []

        feats += _special_counts(url)
        feats += [_tld_count(url), len(url)]

        feats += _special_counts(domain)
        feats += [
            sum(1 for c in domain if c in _VOWELS),
            len(domain),
            int(_is_ip(domain)),
            int('server' in domain.lower() or 'client' in domain.lower()),
        ]

        feats += _special_counts(directory)
        feats += [len(directory)]

        feats += _special_counts(filename)
        feats += [len(filename)]

        feats += _special_counts(query)
        feats += [
            len(query),
            int(_tld_count(query) > 0),
            len(parse_qs(query)),
        ]

        feats += [
            int(bool(re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', url))),
            int(any(s in url.lower() for s in _URL_SHORTENERS)),
        ]

        return feats
    except Exception as e:
        print(f"[경고] 피처 추출 실패: {url!r} → {e}")
        return [0] * len(FEATURE_NAMES)
