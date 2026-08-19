# -*- coding: utf-8 -*-
"""
スプレッドシート入出力（xlsx / csv）
1件処理ごとに保存するので、中断しても続きから再開できる。
"""

from datetime import datetime
from pathlib import Path

import pandas as pd

# 出力列（この順でスプレッドシートに並ぶ）
COLUMNS = [
    "No", "都道府県", "会社名", "免許番号", "所在地",
    "電話番号", "支店長名",
    "新築", "売買仲介", "賃貸仲介", "賃貸管理", "記載無/不明",
    "企業HPの有無", "HP/URL",
    "情報源", "情報源URL", "取得ステータス", "更新日時",
]

STATUS_DONE = ("ok", "low_confidence")


def new_frame(records: list[dict]) -> pd.DataFrame:
    """収集した業者行から空欄付きのデータフレームを作る。"""
    df = pd.DataFrame(records)
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""
    df = df[COLUMNS].fillna("").astype(object)
    df["No"] = range(1, len(df) + 1)
    return df


def load(path: str | Path) -> pd.DataFrame:
    """既存のシートを読む（無ければ空のデータフレーム）。"""
    p = Path(path)
    if not p.exists():
        return new_frame([])
    df = pd.read_csv(p) if p.suffix.lower() == ".csv" else pd.read_excel(p)
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df[COLUMNS].fillna("").astype(object)


def save(df: pd.DataFrame, path: str | Path) -> None:
    """シートを保存する（拡張子で xlsx / csv を切り替え）。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix.lower() == ".csv":
        df.to_csv(p, index=False, encoding="utf-8-sig")
    else:
        df.to_excel(p, index=False)


def merge(df: pd.DataFrame, records: list[dict]) -> pd.DataFrame:
    """
    収集した業者行を既存シートへ追記する。
    会社名＋免許番号（免許番号が無ければ会社名＋所在地）で重複を判定。
    """
    def key(row: dict) -> tuple[str, str]:
        name = str(row.get("会社名", "")).strip()
        ident = str(row.get("免許番号", "")).strip() or str(row.get("所在地", "")).strip()
        return name, ident

    known = {key(r) for _, r in df.iterrows()}
    fresh = [r for r in records if r.get("会社名") and key(r) not in known]
    if not fresh:
        return df

    added = new_frame(fresh)
    merged = pd.concat([df, added], ignore_index=True)
    merged["No"] = range(1, len(merged) + 1)
    return merged.fillna("").astype(object)


def apply_result(df: pd.DataFrame, index: int, result: dict) -> None:
    """
    調査結果を1行に書き込む。
    値が空の項目は書き込まない（国交省・協会から取れている電話番号などを
    WEB調査の空振りで消してしまわないため）。
    """
    for key, value in result.items():
        if key not in df.columns:
            continue
        current = str(df.at[index, key]) if pd.notna(df.at[index, key]) else ""
        if value == "" and current.strip():
            continue
        df.at[index, key] = value
    df.at[index, "更新日時"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def pending_rows(df: pd.DataFrame, redo_low: bool = False) -> list[int]:
    """未調査（または再調査対象）の行番号を返す。"""
    status = df["取得ステータス"].astype(str)
    done = status == "ok"
    if not redo_low:
        done |= status == "low_confidence"
    return df.index[~done].tolist()
