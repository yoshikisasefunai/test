#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
神戸支部 税理士事務所 電話番号 収集パイプライン
================================================

入力 : kobe_offices_input.xlsx  （列: 事務所名 / 電話番号 / 情報源URL / 取得ステータス / 照合信頼度 / 所属人数 / 登録番号_代表）
出力 : 同ファイルを上書き更新（1件処理ごとに保存 = 中断しても続きから再開できる）

処理の流れ（1事務所あたり）
  1. DuckDuckGo(HTML版) で「<事務所名> 神戸 電話番号」を検索し、結果URLを取得
  2. 信頼できる電話帳系ドメイン（mapion / navitime / zeiri4 / yayoi / manegy / mypl 等）を優先
  3. 上位ページを順に fetch し、電話番号を正規表現で抽出
  4. ページ内に事務所名（の主要部分）が含まれるかで信頼度 high / low を判定
  5. 1件ごとに Excel へ保存（チェックポイント）

特徴
  - 既に「取得ステータス == ok」の行はスキップ → 何度でも再実行して穴埋め可能
  - Shift-JIS / EUC-JP など日本語サイトの文字コードを自動判定
  - サーバ負荷に配慮したウェイト & リトライ
  - 429/ブロック検知時は待機時間を自動で延ばす

使い方（Claude Code / ローカル）
  pip install requests beautifulsoup4 openpyxl pandas lxml
  python kobe_phone_scraper.py                 # 全件（未取得のみ）
  python kobe_phone_scraper.py --limit 30      # 動作確認用に30件だけ
  python kobe_phone_scraper.py --redo-low      # low_confidence も再取得対象にする
"""

import argparse
import random
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# 設定
# ---------------------------------------------------------------------------
INPUT_XLSX = Path(__file__).parent / "kobe_offices_input.xlsx"

# 電話番号を載せている信頼度の高いドメイン（この順で優先的に見る）
TRUSTED_DOMAINS = [
    "mapion.co.jp",
    "navitime.co.jp",
    "zeiri4.com",
    "yayoi-kk.co.jp",
    "manegy.com",
    "mypl.net",
    "mapfan.com",
    "its-mo.com",
    "accnt.jp",
    "mytaxpro.jp",
]

# 明らかに事務所本体ではない番号（税務署・紹介サービス等）を弾く
BLOCKLIST_NUMBERS = {
    "0783917161",  # 神戸税務署
    "0669416886",  # 近畿税理士会
    "0357700931", "0354350931",  # 日税連
    "0120205553", "0120951761", "0120489017",
    "0503819007", "0503819007",
    "0570078401", "0570083330", "0570005901",
}

# 日本の固定電話番号らしき並びを拾う正規表現
# 例: 078-261-1452 / (078)261-1452 / 0783273410 / 06-1234-5678
PHONE_RE = re.compile(
    r"0\d{1,4}[\-\(\)\s]?\d{1,4}[\-\(\)\s]?\d{3,4}"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
}

MIN_WAIT, MAX_WAIT = 2.5, 5.0   # 1リクエストごとのウェイト（秒）
TIMEOUT = 20
MAX_RESULT_PAGES = 4            # 1事務所あたり最大何ページ本文を見るか


# ---------------------------------------------------------------------------
# ユーティリティ
# ---------------------------------------------------------------------------
def polite_sleep(factor: float = 1.0):
    time.sleep(random.uniform(MIN_WAIT, MAX_WAIT) * factor)


def fetch(url: str, session: requests.Session, tries: int = 3) -> str | None:
    """URLを取得して本文(str)を返す。文字コードは自動判定。失敗時 None。"""
    backoff = 1.0
    for attempt in range(tries):
        try:
            r = session.get(url, headers=HEADERS, timeout=TIMEOUT)
            if r.status_code == 200:
                # requests の推定 encoding が当てにならない日本語サイト対策
                r.encoding = r.apparent_encoding or r.encoding
                return r.text
            if r.status_code in (403, 429, 503):
                # ブロック/レート制限 → 待って再試行
                time.sleep(8 * backoff)
                backoff *= 2
                continue
        except requests.RequestException:
            time.sleep(3 * backoff)
            backoff *= 2
    return None


def ddg_search(query: str, session: requests.Session) -> list[str]:
    """DuckDuckGo HTML版で検索し、結果URLのリストを返す。"""
    url = "https://html.duckduckgo.com/html/"
    try:
        r = session.post(url, data={"q": query}, headers=HEADERS, timeout=TIMEOUT)
        r.encoding = r.apparent_encoding or "utf-8"
    except requests.RequestException:
        return []
    soup = BeautifulSoup(r.text, "lxml")
    links = []
    for a in soup.select("a.result__a, a.result__url"):
        href = a.get("href", "")
        # DuckDuckGoは実URLを uddg= に包む場合がある → 展開
        m = re.search(r"uddg=([^&]+)", href)
        if m:
            from urllib.parse import unquote
            href = unquote(m.group(1))
        if href.startswith("http"):
            links.append(href)
    # 重複を除きつつ順序維持
    seen, ordered = set(), []
    for h in links:
        if h not in seen:
            seen.add(h)
            ordered.append(h)
    return ordered


def rank_urls(urls: list[str]) -> list[str]:
    """信頼ドメインを前に寄せる。"""
    def score(u: str) -> int:
        for i, d in enumerate(TRUSTED_DOMAINS):
            if d in u:
                return i
        return len(TRUSTED_DOMAINS) + 1
    return sorted(urls, key=score)


def normalize_phone(raw: str) -> str | None:
    """抽出文字列を 0783273410 形式の数字だけに正規化。妥当でなければ None。"""
    digits = re.sub(r"\D", "", raw)
    if not digits.startswith("0"):
        return None
    if not (10 <= len(digits) <= 11):
        return None
    if digits in BLOCKLIST_NUMBERS:
        return None
    return digits


def pretty_phone(digits: str) -> str:
    """0783273410 → 078-327-3410 のように見やすく整形（市外局番は簡易判定）。"""
    if len(digits) == 10:
        # 078 / 06 など地域で桁が違うが、神戸は 078- が大半
        if digits.startswith("06"):
            return f"{digits[:2]}-{digits[2:6]}-{digits[6:]}"
        return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    if len(digits) == 11:
        return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
    return digits


def office_core(name: str) -> str:
    """照合用に事務所名の主要部分を取り出す（『税理士事務所』『税理士法人』等を除く）。"""
    core = re.sub(r"(税理士法人|税理士事務所|会計事務所|事務所|　.*事務所)", "", name)
    core = re.sub(r"\s+", "", core)
    return core


def extract_phone_from_page(html: str, office_name: str) -> tuple[str | None, bool]:
    """
    ページ本文から電話番号候補を1件返す。
    戻り値 (整形済み電話番号 or None, 事務所名がページ内にあったか)
    """
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text(" ", strip=True)

    core = office_core(office_name)
    name_hit = (office_name in text) or (core and core in text)

    # 「電話」「TEL」の近傍を優先的に見る
    candidates = []
    for m in PHONE_RE.finditer(text):
        span_start = max(0, m.start() - 12)
        context = text[span_start:m.start()]
        near_tel = bool(re.search(r"(電話|ＴＥＬ|TEL|Tel|℡)", context))
        digits = normalize_phone(m.group())
        if digits:
            candidates.append((digits, near_tel))

    if not candidates:
        return None, name_hit

    # 「電話」ラベル近傍を最優先、なければ最初の候補
    for digits, near in candidates:
        if near:
            return pretty_phone(digits), name_hit
    return pretty_phone(candidates[0][0]), name_hit


# ---------------------------------------------------------------------------
# メイン
# ---------------------------------------------------------------------------
def process_office(name: str, session: requests.Session) -> dict:
    """1事務所を検索→抽出し、結果 dict を返す。"""
    query = f"{name} 神戸 電話番号"
    urls = rank_urls(ddg_search(query, session))
    polite_sleep()

    if not urls:
        return {"電話番号": "", "情報源URL": "", "取得ステータス": "not_found", "照合信頼度": ""}

    best = None
    for url in urls[:MAX_RESULT_PAGES]:
        html = fetch(url, session)
        polite_sleep()
        if not html:
            continue
        phone, name_hit = extract_phone_from_page(html, name)
        if phone:
            if name_hit:
                # 事務所名一致 & 電話あり → 即確定
                return {"電話番号": phone, "情報源URL": url,
                        "取得ステータス": "ok", "照合信頼度": "high"}
            # 名前一致しないが番号は拾えた → 保留（もっと良いのが無ければ採用）
            if best is None:
                best = {"電話番号": phone, "情報源URL": url,
                        "取得ステータス": "low_confidence", "照合信頼度": "low"}

    if best:
        return best
    return {"電話番号": "", "情報源URL": "", "取得ステータス": "not_found", "照合信頼度": ""}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="処理件数の上限（0=全件）")
    ap.add_argument("--redo-low", action="store_true",
                    help="low_confidence の行も再取得対象にする")
    ap.add_argument("--input", default=str(INPUT_XLSX))
    args = ap.parse_args()

    path = Path(args.input)
    df = pd.read_excel(path)
    for col in ["電話番号", "情報源URL", "取得ステータス", "照合信頼度"]:
        df[col] = df[col].astype(object).fillna("")

    done_mask = df["取得ステータス"] == "ok"
    if not args.redo_low:
        done_mask |= df["取得ステータス"] == "low_confidence"
    todo_idx = df.index[~done_mask].tolist()
    if args.limit:
        todo_idx = todo_idx[: args.limit]

    print(f"対象: {len(todo_idx)} 件 / 全 {len(df)} 件")
    session = requests.Session()

    for n, i in enumerate(todo_idx, 1):
        name = df.at[i, "事務所名"]
        try:
            res = process_office(name, session)
        except Exception as e:  # noqa
            res = {"電話番号": "", "情報源URL": "", "取得ステータス": f"error:{e}",
                   "照合信頼度": ""}
        for k, v in res.items():
            df.at[i, k] = v

        status = res["取得ステータス"]
        tel = res["電話番号"] or "—"
        print(f"[{n}/{len(todo_idx)}] {name}  →  {tel}  ({status})")

        # チェックポイント保存（毎件）
        df.to_excel(path, index=False)

    ok = (df["取得ステータス"] == "ok").sum()
    low = (df["取得ステータス"] == "low_confidence").sum()
    nf = (df["取得ステータス"] == "not_found").sum()
    print(f"\n完了  ok={ok}  low={low}  not_found={nf}  未処理={len(df)-ok-low-nf}")


if __name__ == "__main__":
    sys.exit(main())
