# -*- coding: utf-8 -*-
"""コマンドラインインタフェース"""

import argparse
import sys

from . import pipeline, sheet
from .config import PREFECTURES


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="build_real_estate_list.py",
        description="不動産会社リスト作成システム（国交省宅建業者検索 / 宅建協会 / WEB検索）",
    )
    ap.add_argument("--pref", nargs="+", default=[],
                    help="対象都道府県（例: 兵庫県 大阪府 / コード 28 も可 / all で全国）")
    ap.add_argument("--out", default="real_estate_companies.xlsx",
                    help="出力スプレッドシート（.xlsx または .csv）")
    ap.add_argument("--collect", action="store_true", help="会社リストの収集のみ実行")
    ap.add_argument("--survey", action="store_true", help="調査項目の収集のみ実行")
    ap.add_argument("--no-mlit", action="store_true", help="国交省検索を使わない")
    ap.add_argument("--no-takken", action="store_true", help="宅建協会サイトを使わない")
    ap.add_argument("--mlit-file", nargs="+", default=[],
                    help="保存済みの国交省検索結果（.html/.csv）を読み込む")
    ap.add_argument("--no-discover", action="store_true",
                    help="宅建協会の会員検索URLをWEB検索で自動推定しない")
    ap.add_argument("--limit", type=int, default=0, help="調査件数の上限（0=全件）")
    ap.add_argument("--redo-low", action="store_true",
                    help="low_confidence の行も再調査する")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    prefs = args.pref
    if prefs == ["all"] or prefs == ["全国"]:
        prefs = list(PREFECTURES.values())

    # 既定では 収集 → 調査 を通しで実行
    do_collect = args.collect or not args.survey
    do_survey = args.survey or not args.collect

    if do_collect:
        if not prefs and not args.mlit_file:
            print("--pref か --mlit-file のいずれかを指定してください", file=sys.stderr)
            return 2
        pipeline.collect(prefs, args.out,
                         use_mlit=not args.no_mlit,
                         use_takken=not args.no_takken,
                         mlit_files=args.mlit_file,
                         discover=not args.no_discover)

    if do_survey:
        pipeline.survey(args.out, limit=args.limit, redo_low=args.redo_low)

    print(pipeline.summarize(sheet.load(args.out)))
    return 0
