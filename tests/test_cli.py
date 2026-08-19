# -*- coding: utf-8 -*-
"""CLI引数のテスト"""

from real_estate_list.cli import build_parser
from real_estate_list.config import resolve_pref


def test_resolve_pref():
    assert resolve_pref("兵庫県") == ("28", "兵庫県")
    assert resolve_pref("兵庫") == ("28", "兵庫県")
    assert resolve_pref("28") == ("28", "兵庫県")
    assert resolve_pref("13") == ("13", "東京都")


def test_parser_defaults():
    args = build_parser().parse_args(["--pref", "兵庫県"])
    assert args.pref == ["兵庫県"]
    assert args.out.endswith(".xlsx")
    assert not args.collect and not args.survey


def test_parser_flags():
    args = build_parser().parse_args(
        ["--pref", "28", "13", "--survey", "--limit", "10", "--redo-low", "--no-mlit"])
    assert args.pref == ["28", "13"] and args.survey and args.limit == 10
    assert args.redo_low and args.no_mlit


def test_infer_pref():
    from real_estate_list.config import infer_pref
    assert infer_pref("兵庫県知事(3)第01234号", "神戸市中央区") == "兵庫県"
    assert infer_pref("国土交通大臣(2)第05678号", "北海道札幌市中央区北1条") == "北海道"
    assert infer_pref("大阪府知事(1)第00001号", "") == "大阪府"
    assert infer_pref("国土交通大臣(2)第05678号", "京都市下京区") == "京都府"  # 短縮形
    assert infer_pref("国土交通大臣(2)第05678号", "") == ""
