# -*- coding: utf-8 -*-
"""
HTTPアクセス共通処理
  - 日本語サイトの文字コード自動判定
  - サーバ負荷に配慮したウェイト
  - 403/429/503 検知時の指数バックオフ
"""

import random
import time

import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
}

MIN_WAIT, MAX_WAIT = 2.5, 5.0   # 1リクエストごとのウェイト（秒）
TIMEOUT = 25


def polite_sleep(factor: float = 1.0) -> None:
    """相手サーバに負荷をかけないための待機。"""
    time.sleep(random.uniform(MIN_WAIT, MAX_WAIT) * factor)


def new_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(HEADERS)
    return session


def _decode(resp: requests.Response) -> str:
    """requests の推定 encoding が当てにならない日本語サイト対策。"""
    if resp.encoding is None or resp.encoding.lower() in ("iso-8859-1", "ascii"):
        resp.encoding = resp.apparent_encoding or "utf-8"
    return resp.text


def fetch(url: str, session: requests.Session, tries: int = 3,
          params: dict | None = None) -> str | None:
    """GETして本文(str)を返す。取得できなければ None。"""
    backoff = 1.0
    for _ in range(tries):
        try:
            r = session.get(url, params=params, timeout=TIMEOUT)
            if r.status_code == 200:
                return _decode(r)
            if r.status_code in (403, 429, 503):
                time.sleep(8 * backoff)
                backoff *= 2
                continue
            return None
        except requests.RequestException:
            time.sleep(3 * backoff)
            backoff *= 2
    return None


def post(url: str, data: dict, session: requests.Session,
         tries: int = 3) -> str | None:
    """POSTして本文(str)を返す。取得できなければ None。"""
    backoff = 1.0
    for _ in range(tries):
        try:
            r = session.post(url, data=data, timeout=TIMEOUT)
            if r.status_code == 200:
                return _decode(r)
            if r.status_code in (403, 429, 503):
                time.sleep(8 * backoff)
                backoff *= 2
                continue
            return None
        except requests.RequestException:
            time.sleep(3 * backoff)
            backoff *= 2
    return None
