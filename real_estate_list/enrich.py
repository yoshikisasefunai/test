# -*- coding: utf-8 -*-
"""
1社ごとの調査（WEB検索 → 企業HP特定 → 電話番号 / 支店長名 / 取扱業務の抽出）
"""

from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from . import http_client as http
from . import websearch
from .config import SERVICE_COLUMNS
from .extract import (
    classify_services,
    extract_manager,
    extract_phone,
    is_corporate_site,
    name_matches,
    page_text,
)

# 取扱業務・責任者が載っていることが多い下層ページ
SUBPAGE_HINTS = [
    "会社概要", "会社案内", "企業情報", "店舗", "事業内容", "業務内容",
    "about", "company", "outline", "profile", "service", "shop", "staff",
]
MAX_SEARCH_PAGES = 4      # 1社あたり検索結果を何件まで開くか
MAX_SUBPAGES = 3          # 企業HP内で追加で開く下層ページ数


def find_corporate_site(company: str, pref_name: str, session) -> str:
    """WEB検索で企業の自社サイトURLを推定する。見つからなければ空文字。"""
    for url in websearch.search(f"{company} {pref_name} 不動産 会社概要", session, limit=10):
        if is_corporate_site(url):
            return url
    return ""


def _subpage_urls(html: str, base_url: str) -> list[str]:
    """会社概要・事業内容などの下層ページURLを拾う。"""
    soup = BeautifulSoup(html, "lxml")
    base_host = (urlparse(base_url).hostname or "").lower()
    found: list[str] = []
    for a in soup.find_all("a", href=True):
        label = (a.get_text(" ", strip=True) + " " + a["href"]).lower()
        if not any(h.lower() in label for h in SUBPAGE_HINTS):
            continue
        url = urljoin(base_url, a["href"])
        if (urlparse(url).hostname or "").lower() != base_host:
            continue
        if url not in found and url.rstrip("/") != base_url.rstrip("/"):
            found.append(url)
    return found[:MAX_SUBPAGES]


def investigate(company: str, pref_name: str, session,
                known_url: str = "", blocklist: set[str] | None = None) -> dict:
    """
    1社を調査して調査項目の dict を返す。

    戻り値のキー:
      電話番号 / 支店長名 / 新築 / 売買仲介 / 賃貸仲介 / 賃貸管理 /
      記載無・不明 / 企業HPの有無 / HP/URL / 取得ステータス / 情報源URL
    """
    result = {
        "電話番号": "", "支店長名": "",
        **{col: "" for col in SERVICE_COLUMNS},
        "記載無/不明": "", "企業HPの有無": "無", "HP/URL": "",
        "取得ステータス": "not_found", "情報源URL": "",
    }

    site = known_url if is_corporate_site(known_url) else ""
    if not site:
        site = find_corporate_site(company, pref_name, session)
        http.polite_sleep()

    pages: list[tuple[str, str]] = []      # (URL, 本文テキスト)

    if site:
        html = http.fetch(site, session)
        http.polite_sleep()
        if html:
            text = page_text(html)
            if name_matches(company, text):
                result["企業HPの有無"] = "有"
                result["HP/URL"] = site
                pages.append((site, text))
                for sub in _subpage_urls(html, site):
                    sub_html = http.fetch(sub, session)
                    http.polite_sleep(0.6)
                    if sub_html:
                        pages.append((sub, page_text(sub_html)))

    # 自社サイトが取れない場合は検索結果の上位ページから拾う
    if not pages:
        for url in websearch.search(f"{company} {pref_name} 電話番号", session,
                                    limit=MAX_SEARCH_PAGES):
            html = http.fetch(url, session)
            http.polite_sleep(0.6)
            if not html:
                continue
            text = page_text(html)
            if name_matches(company, text):
                pages.append((url, text))
            if len(pages) >= 2:
                break

    if not pages:
        return result

    merged = " ".join(text for _, text in pages)
    result["情報源URL"] = pages[0][0]
    result["電話番号"] = extract_phone(merged, blocklist) or ""
    result["支店長名"] = extract_manager(merged)

    services = classify_services(merged)
    for col in SERVICE_COLUMNS:
        result[col] = "○" if services[col] else ""
    if not any(services.values()):
        result["記載無/不明"] = "○"

    got_something = bool(result["電話番号"]) or any(services.values())
    result["取得ステータス"] = "ok" if got_something else "low_confidence"
    return result
