# -*- coding: utf-8 -*-
"""
国土交通省「建設業者・宅建業者等企業情報検索システム」からの宅建業者取得
  https://etsuran2.mlit.go.jp/TAKKEN/takkenKensaku.do?outPutKbn=1

検索フォームのパラメータ名はシステム改修で変わり得るため、決め打ちにせず
「検索画面のHTMLからフォーム定義を読み取って、その通りにPOSTする」方式にしている。
オフライン運用のために、手元に保存した検索結果HTML / CSV を読む経路も用意。
"""

import csv
import io
import re
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from . import http_client as http
from .config import MLIT_BASE_URL, MLIT_SEARCH_FORM_URL

# 結果表のヘッダ表記ゆれ → 内部キー
HEADER_MAP = {
    "会社名": ["商号", "商号又は名称", "名称", "業者名", "会社名"],
    "免許番号": ["免許番号", "許可番号", "免許証番号"],
    "所在地": ["所在地", "主たる事務所の所在地", "住所", "本店所在地"],
    "電話番号": ["電話番号", "電話", "TEL"],
    "代表者名": ["代表者", "代表者名", "代表者氏名"],
}


def _canonical_header(cell: str) -> str | None:
    """表ヘッダのセル文字列を内部キーに寄せる。該当なしは None。"""
    text = re.sub(r"\s|　", "", cell)
    for key, variants in HEADER_MAP.items():
        if any(v in text for v in variants):
            return key
    return None


def parse_result_table(html: str) -> list[dict]:
    """検索結果ページのHTMLから業者行を取り出す。"""
    soup = BeautifulSoup(html, "lxml")
    rows: list[dict] = []

    for table in soup.find_all("table"):
        trs = table.find_all("tr")
        if len(trs) < 2:
            continue

        # 1行目をヘッダとみなして内部キーへ対応付ける
        header_cells = [c.get_text(" ", strip=True) for c in trs[0].find_all(["th", "td"])]
        columns = [_canonical_header(c) for c in header_cells]
        if "会社名" not in columns:
            continue                     # 業者一覧の表ではない

        for tr in trs[1:]:
            cells = tr.find_all(["td", "th"])
            if not cells:
                continue
            record: dict = {}
            for col, cell in zip(columns, cells):
                if col:
                    record[col] = cell.get_text(" ", strip=True)
            if record.get("会社名"):
                link = tr.find("a", href=True)
                if link:
                    record["詳細URL"] = urljoin(MLIT_BASE_URL, link["href"])
                record["情報源"] = "国交省 宅建業者検索"
                rows.append(record)
    return rows


def parse_result_csv(text: str) -> list[dict]:
    """検索システムからダウンロードしたCSVを読む。"""
    reader = csv.reader(io.StringIO(text))
    rows_raw = [r for r in reader if any(c.strip() for c in r)]
    if not rows_raw:
        return []

    # ヘッダ行を探す（会社名に相当する列を含む最初の行）
    header_idx = 0
    for i, row in enumerate(rows_raw[:10]):
        if any(_canonical_header(c) == "会社名" for c in row):
            header_idx = i
            break
    columns = [_canonical_header(c) for c in rows_raw[header_idx]]

    records = []
    for row in rows_raw[header_idx + 1:]:
        record = {col: cell.strip() for col, cell in zip(columns, row) if col}
        if record.get("会社名"):
            record["情報源"] = "国交省 宅建業者検索(CSV)"
            records.append(record)
    return records


def load_local(path: str | Path) -> list[dict]:
    """手元に保存した検索結果ファイル（.html / .csv）を読み込む。"""
    p = Path(path)
    text = p.read_text(encoding="utf-8", errors="replace")
    if p.suffix.lower() in (".csv", ".txt"):
        try:
            return parse_result_csv(text)
        except csv.Error:
            pass
        # 文字化けする場合は Shift-JIS を試す
        return parse_result_csv(p.read_text(encoding="cp932", errors="replace"))
    return parse_result_table(text)


# ---------------------------------------------------------------------------
# オンライン検索（フォーム定義を読み取ってPOST）
# ---------------------------------------------------------------------------
def _discover_form(html: str) -> tuple[str, dict, str | None]:
    """
    検索フォームから (action URL, 初期パラメータ, 都道府県セレクトのname) を得る。
    """
    soup = BeautifulSoup(html, "lxml")
    form = soup.find("form")
    if form is None:
        raise RuntimeError("検索フォームが見つかりませんでした（画面仕様変更の可能性）")

    action = urljoin(MLIT_SEARCH_FORM_URL, form.get("action") or "")
    params: dict[str, str] = {}

    for inp in form.find_all("input"):
        name = inp.get("name")
        if not name:
            continue
        if (inp.get("type") or "text").lower() in ("checkbox", "radio"):
            if inp.has_attr("checked"):
                params[name] = inp.get("value", "on")
        else:
            params[name] = inp.get("value", "")

    pref_field = None
    for select in form.find_all("select"):
        name = select.get("name") or ""
        label = select.get("id", "") + name
        options = [o.get("value", "") for o in select.find_all("option")]
        params[name] = options[0] if options else ""
        if re.search(r"(ken|pref|todo)", label, re.I) or "都道府県" in select.get_text():
            pref_field = name
    return action, params, pref_field


def search_prefecture(pref_code: str, session, max_pages: int = 50) -> list[dict]:
    """
    指定都道府県の宅建業者を検索して行データを返す。

    ネットワーク遮断環境では取得できないため、その場合は空リストを返す
    （呼び出し側で --mlit-file による手元ファイル読み込みに切り替える）。
    """
    form_html = http.fetch(MLIT_SEARCH_FORM_URL, session)
    if not form_html:
        return []
    action, params, pref_field = _discover_form(form_html)
    if pref_field:
        params[pref_field] = pref_code

    http.polite_sleep()
    records: list[dict] = []
    seen: set[tuple[str, str]] = set()

    for page in range(1, max_pages + 1):
        page_params = dict(params)
        page_params.setdefault("pageNo", str(page))
        html = http.post(action, page_params, session)
        if not html:
            break
        page_rows = parse_result_table(html)
        if not page_rows:
            break

        new_rows = 0
        for row in page_rows:
            key = (row.get("会社名", ""), row.get("免許番号", ""))
            if key in seen:
                continue
            seen.add(key)
            records.append(row)
            new_rows += 1
        if new_rows == 0:               # 同じページが返り続ける＝最終ページ
            break
        http.polite_sleep()

    return records
