# -*- coding: utf-8 -*-
"""
WEB検索（DuckDuckGo HTML版）
検索結果URLのリストを返すだけの薄いラッパ。
"""

import re
from urllib.parse import unquote

from bs4 import BeautifulSoup

from . import http_client as http

DDG_URL = "https://html.duckduckgo.com/html/"


def search(query: str, session, limit: int = 10) -> list[str]:
    """検索結果URLを重複除去のうえ順序を保って返す。"""
    html = http.post(DDG_URL, {"q": query}, session)
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    urls: list[str] = []
    for a in soup.select("a.result__a, a.result__url"):
        href = a.get("href", "")
        m = re.search(r"uddg=([^&]+)", href)   # DuckDuckGoのリダイレクトを展開
        if m:
            href = unquote(m.group(1))
        if href.startswith("http"):
            urls.append(href)

    seen, ordered = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            ordered.append(u)
    return ordered[:limit]
