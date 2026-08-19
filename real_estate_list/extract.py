# -*- coding: utf-8 -*-
"""
ページ本文からの情報抽出（電話番号 / 支店長名 / 企業HP判定 / 取扱業務）
"""

import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from .config import NON_CORPORATE_DOMAINS, SERVICE_KEYWORDS

# 日本の電話番号らしき並び（例: 078-261-1452 / (078)261-1452 / 0783273410）
PHONE_RE = re.compile(r"0\d{1,4}[-‐－ｰ()（）\s]?\d{1,4}[-‐－ｰ()（）\s]?\d{3,4}")

# 「電話」ラベル近傍かどうかの判定
TEL_LABEL_RE = re.compile(r"(電話|ＴＥＬ|TEL|Tel|tel|℡|お問い?合わせ)")

# 支店長・店長・所長などの役職名（長い表記を先に並べる＝優先マッチ）
MANAGER_TITLES = [
    "支店長", "営業所長", "店長", "所長", "支社長", "センター長",
]

# 日本語の氏名らしき並び（姓 + 空白任意 + 名）
NAME_CHARS = r"[一-龥ぁ-んァ-ヶー々〆ヵヶA-Za-zＡ-Ｚａ-ｚ]"
NAME_RE = rf"{NAME_CHARS}{{1,5}}[\s　]?{NAME_CHARS}{{1,5}}"

# 役職 → 氏名（例: 「支店長　山田 太郎」「店長：佐藤花子」）
MANAGER_AFTER_RE = re.compile(
    rf"(?:{'|'.join(MANAGER_TITLES)})\s*[：:　\s]\s*({NAME_RE})"
)
# 氏名 → 役職（例: 「山田 太郎（支店長）」「佐藤花子 店長」）
MANAGER_BEFORE_RE = re.compile(
    rf"({NAME_RE})\s*[（(]?\s*(?:{'|'.join(MANAGER_TITLES)})\s*[）)]?"
)

# 氏名として採用しない語（肩書きの説明文などを誤検出しないため）
NAME_STOPWORDS = [
    "採用", "募集", "求人", "メッセージ", "挨拶", "あいさつ", "紹介", "一覧",
    "からの", "より", "です", "ます", "こちら", "詳細", "会社", "店舗", "物件",
    "不動産", "株式", "有限", "営業", "時間", "現在", "変更", "就任", "note",
]


# ---------------------------------------------------------------------------
# 電話番号
# ---------------------------------------------------------------------------
def normalize_phone(raw: str) -> str | None:
    """抽出文字列を数字だけ（例: 0783273410）に正規化。妥当でなければ None。"""
    digits = re.sub(r"\D", "", raw)
    if not digits.startswith("0"):
        return None
    if not (10 <= len(digits) <= 11):
        return None
    return digits


def pretty_phone(digits: str) -> str:
    """0783273410 → 078-327-3410 の形に整形（市外局番は簡易判定）。"""
    if len(digits) == 11:                      # 携帯・IP等
        return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
    if len(digits) == 10:
        if digits.startswith(("03", "06")):    # 東京・大阪の2桁市外局番
            return f"{digits[:2]}-{digits[2:6]}-{digits[6:]}"
        return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    return digits


def extract_phone(text: str, blocklist: set[str] | None = None) -> str | None:
    """本文から電話番号を1件抽出。「電話」ラベル近傍を優先する。"""
    blocklist = blocklist or set()
    fallback = None
    for m in PHONE_RE.finditer(text):
        digits = normalize_phone(m.group())
        if not digits or digits in blocklist:
            continue
        context = text[max(0, m.start() - 14):m.start()]
        if TEL_LABEL_RE.search(context):
            return pretty_phone(digits)
        if fallback is None:
            fallback = pretty_phone(digits)
    return fallback


# ---------------------------------------------------------------------------
# 支店長名
# ---------------------------------------------------------------------------
def _looks_like_name(candidate: str) -> bool:
    name = candidate.strip().replace("　", " ")
    if not (2 <= len(name.replace(" ", "")) <= 10):
        return False
    return not any(w in name for w in NAME_STOPWORDS)


def extract_manager(text: str) -> str:
    """本文から支店長・店長等の氏名を抽出。見つからなければ空文字。"""
    for regex in (MANAGER_AFTER_RE, MANAGER_BEFORE_RE):
        for m in regex.finditer(text):
            candidate = m.group(1)
            if _looks_like_name(candidate):
                return candidate.strip().replace("　", " ")
    return ""


# ---------------------------------------------------------------------------
# 企業HP判定
# ---------------------------------------------------------------------------
def is_corporate_site(url: str) -> bool:
    """ポータル・SNS・電話帳サイトを除外し、企業の自社サイトらしいURLか判定。"""
    if not url:
        return False
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return False
    return not any(bad in host for bad in NON_CORPORATE_DOMAINS)


def company_core(name: str) -> str:
    """照合用に会社名の主要部分を取り出す（法人格・記号を除去）。"""
    core = re.sub(r"(株式会社|有限会社|合同会社|合資会社|\(株\)|（株）|\(有\)|（有）)", "", name)
    return re.sub(r"[\s　・、,.／/]", "", core)


def name_matches(company: str, text: str) -> bool:
    """ページ本文に会社名（の主要部分）が含まれるか。"""
    if company and company in text:
        return True
    core = company_core(company)
    return bool(core) and core in re.sub(r"[\s　・、,.／/]", "", text)


# ---------------------------------------------------------------------------
# 取扱業務
# ---------------------------------------------------------------------------
def classify_services(text: str) -> dict[str, bool]:
    """本文のキーワードから取扱業務（新築/売買仲介/賃貸仲介/賃貸管理）を推定。"""
    return {
        service: any(kw in text for kw in keywords)
        for service, keywords in SERVICE_KEYWORDS.items()
    }


def page_text(html: str) -> str:
    """HTMLからテキストを取り出す（script/styleは除去）。"""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text(" ", strip=True)
