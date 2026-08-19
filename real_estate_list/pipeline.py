# -*- coding: utf-8 -*-
"""
処理の流れ
  collect : 国交省検索 / 宅建協会サイト から会社リストを作る（シートに追記）
  survey  : 1社ずつWEB調査して調査項目を埋める（1件ごとに保存）
"""

from pathlib import Path

import pandas as pd

from . import enrich, http_client as http, mlit, sheet, takken
from .config import infer_pref, resolve_pref


def collect(prefs: list[str], out_path: str | Path,
            use_mlit: bool = True, use_takken: bool = True,
            mlit_files: list[str] | None = None,
            discover: bool = True) -> pd.DataFrame:
    """会社リストを収集してシートへ追記する。"""
    df = sheet.load(out_path)
    session = http.new_session()

    for pref in prefs:
        code, name = resolve_pref(pref)
        records: list[dict] = []

        if use_mlit:
            rows = mlit.search_prefecture(code, session)
            if not rows:
                print(f"  [国交省] {name}: オンライン取得できませんでした"
                      f"（--mlit-file で保存済みファイルを指定できます）")
            records += rows

        if use_takken:
            rows = takken.collect(code, session, discover=discover)
            if not rows:
                print(f"  [宅建協会] {name}: 会員検索URLが未設定または取得できませんでした")
            records += rows

        for rec in records:
            rec.setdefault("都道府県", name)

        before = len(df)
        df = sheet.merge(df, records)
        sheet.save(df, out_path)
        print(f"[収集] {name}: +{len(df) - before} 社 （累計 {len(df)} 社）")

    # 手元に保存した国交省の検索結果ファイル
    for path in mlit_files or []:
        records = mlit.load_local(path)
        for rec in records:
            if not rec.get("都道府県"):
                rec["都道府県"] = infer_pref(rec.get("免許番号", ""), rec.get("所在地", ""))
        before = len(df)
        df = sheet.merge(df, records)
        sheet.save(df, out_path)
        print(f"[収集] {path}: +{len(df) - before} 社 （累計 {len(df)} 社）")

    return df


def survey(out_path: str | Path, limit: int = 0, redo_low: bool = False,
           blocklist: set[str] | None = None) -> pd.DataFrame:
    """シート上の各社をWEB調査して埋める。1件ごとに保存する。"""
    df = sheet.load(out_path)
    targets = sheet.pending_rows(df, redo_low)
    if limit:
        targets = targets[:limit]

    print(f"対象: {len(targets)} 社 / 全 {len(df)} 社")
    session = http.new_session()

    for n, idx in enumerate(targets, 1):
        company = str(df.at[idx, "会社名"]).strip()
        pref = str(df.at[idx, "都道府県"]).strip()
        known_url = str(df.at[idx, "HP/URL"]).strip()
        try:
            result = enrich.investigate(company, pref, session,
                                        known_url=known_url, blocklist=blocklist)
        except Exception as e:                      # 1社の失敗で全体を止めない
            result = {"取得ステータス": f"error:{type(e).__name__}"}

        sheet.apply_result(df, idx, result)
        sheet.save(df, out_path)                    # チェックポイント保存

        tel = result.get("電話番号") or "—"
        status = result.get("取得ステータス", "")
        print(f"[{n}/{len(targets)}] {company}  →  TEL {tel} / "
              f"HP {result.get('企業HPの有無', '')}  ({status})")

    return df


def summarize(df: pd.DataFrame) -> str:
    """処理結果のサマリ文字列。"""
    status = df["取得ステータス"].astype(str)
    ok = int((status == "ok").sum())
    low = int((status == "low_confidence").sum())
    err = int(status.str.startswith("error").sum())
    nf = int((status == "not_found").sum())
    todo = len(df) - ok - low - err - nf
    hp = int((df["企業HPの有無"].astype(str) == "有").sum())
    return (f"完了  全{len(df)}社  ok={ok}  low={low}  not_found={nf}  error={err}  "
            f"未処理={todo}  企業HPあり={hp}")
