# -*- coding: utf-8 -*-
"""
各都道府県 宅地建物取引業協会サイトからの会員業者取得

協会サイトはHTML構造が県ごとにバラバラなので、
  1. 会員検索ページのURLを takken_associations.csv で管理（--discover で自動補完）
  2. 一覧ページから「会社名 / 電話番号 / リンク先URL」を汎用ルールで拾う
という2段構えにしている。
"""

import csv
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from . import http_client as http
from . import websearch
from .config import DATA_DIR, PREFECTURES
from .extract import PHONE_RE, is_corporate_site, normalize_phone, pretty_phone

ASSOCIATION_CSV = DATA_DIR / "takken_associations.csv"

# 会員一覧ページに載りがちな、業者名ではないリンク文言（完全一致で判定する。
# 「デルタホーム株式会社」のような社名を落とさないため部分一致にはしない）
SKIP_LINK_LABELS = {
    "ホーム", "トップ", "トップページ", "検索", "会員検索", "次へ", "前へ", "一覧",
    "会員一覧", "お問い合わせ", "サイトマップ", "プライバシーポリシー", "協会について",
    "ログイン", "会員専用", "詳細", "PDF", "ページトップ",
}

# ナビゲーション由来の文言（完全一致では拾いきれないもの）
SKIP_LINK_RE = re.compile(r"^(次|前)の?\d*(件|ページ)|^\d+$|協会$")

COMPANY_NAME_RE = re.compile(
    r"(株式会社|有限会社|合同会社|\(株\)|（株）|\(有\)|（有）|不動産|住宅|ハウス|ホーム|建設|地所|開発)"
)


# ---------------------------------------------------------------------------
# 協会URLマスタ
# ---------------------------------------------------------------------------
def load_associations() -> dict[str, dict]:
    """都道府県コード → {都道府県, 協会名, 会員検索URL} を返す。"""
    if not ASSOCIATION_CSV.exists():
        return {code: {"都道府県": name, "協会名": "", "会員検索URL": ""}
                for code, name in PREFECTURES.items()}
    with ASSOCIATION_CSV.open(encoding="utf-8") as f:
        return {row["都道府県コード"]: row for row in csv.DictReader(f)}


def save_associations(table: dict[str, dict]) -> None:
    fields = ["都道府県コード", "都道府県", "協会名", "会員検索URL"]
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with ASSOCIATION_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for code in sorted(table):
            row = table[code]
            writer.writerow({k: row.get(k, "") for k in fields} | {"都道府県コード": code})


def discover_association_url(pref_name: str, session) -> str:
    """WEB検索で当該県の宅建協会 会員検索ページのURLを推定する。"""
    for query in (f"{pref_name} 宅地建物取引業協会 会員検索",
                  f"{pref_name} 宅建協会 会員名簿"):
        for url in websearch.search(query, session, limit=8):
            host = (urlparse(url).hostname or "").lower()
            if re.search(r"(takken|zentaku|takuken)", host) or host.endswith(".or.jp"):
                return url
        http.polite_sleep(0.5)
    return ""


# ---------------------------------------------------------------------------
# 一覧ページのパース
# ---------------------------------------------------------------------------
def _clean_name(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_member_list(html: str, base_url: str) -> list[dict]:
    """
    協会の会員一覧ページから業者行を抽出する。
    表形式・リスト形式のどちらでも拾えるよう、まず表を試し、なければリンクを見る。
    """
    soup = BeautifulSoup(html, "lxml")
    records: list[dict] = []
    seen: set[str] = set()

    def add(name: str, phone: str = "", url: str = "") -> None:
        name = _clean_name(name)
        if not name or name in seen:
            return
        if name in SKIP_LINK_LABELS or SKIP_LINK_RE.search(name):
            return
        if not COMPANY_NAME_RE.search(name):
            return
        seen.add(name)
        records.append({
            "会社名": name,
            "電話番号": phone,
            "HP/URL": url if is_corporate_site(url) else "",
            "情報源": "宅建協会",
        })

    # 1) 表形式
    for table in soup.find_all("table"):
        for tr in table.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            if not cells:
                continue
            name_cell = next((c for c in cells if COMPANY_NAME_RE.search(c)), "")
            if not name_cell:
                continue
            phone = ""
            for c in cells:
                m = PHONE_RE.search(c)
                if m:
                    digits = normalize_phone(m.group())
                    if digits:
                        phone = pretty_phone(digits)
                        break
            link = tr.find("a", href=True)
            url = urljoin(base_url, link["href"]) if link else ""
            add(name_cell, phone, url)

    # 2) 表が無い（リンク一覧）形式
    if not records:
        for a in soup.find_all("a", href=True):
            add(a.get_text(" ", strip=True), "", urljoin(base_url, a["href"]))

    return records


def collect(pref_code: str, session, discover: bool = True) -> list[dict]:
    """指定都道府県の協会サイトから会員業者を収集する。"""
    table = load_associations()
    row = table.get(pref_code) or {"都道府県": PREFECTURES.get(pref_code, ""), "会員検索URL": ""}
    pref_name = row.get("都道府県") or PREFECTURES.get(pref_code, "")
    url = (row.get("会員検索URL") or "").strip()

    if not url and discover:
        url = discover_association_url(pref_name, session)
        if url:
            row["会員検索URL"] = url
            row["都道府県"] = pref_name
            table[pref_code] = row
            save_associations(table)

    if not url:
        return []

    html = http.fetch(url, session)
    http.polite_sleep()
    if not html:
        return []

    records = parse_member_list(html, url)
    for rec in records:
        rec["情報源"] = f"{pref_name}宅建協会"
    return records
