# -*- coding: utf-8 -*-
"""スプレッドシート入出力のテスト"""

from real_estate_list import sheet


def _records():
    return [
        {"会社名": "株式会社アルファ不動産", "免許番号": "兵庫県知事(3)第01234号",
         "所在地": "神戸市中央区", "都道府県": "兵庫県"},
        {"会社名": "ベータ住宅有限会社", "免許番号": "兵庫県知事(1)第09999号",
         "所在地": "神戸市東灘区", "都道府県": "兵庫県"},
    ]


def test_new_frame_has_all_columns():
    df = sheet.new_frame(_records())
    assert list(df.columns) == sheet.COLUMNS
    assert df.at[0, "No"] == 1 and df.at[1, "No"] == 2
    assert df.at[0, "電話番号"] == ""


def test_merge_deduplicates():
    df = sheet.new_frame(_records())
    df = sheet.merge(df, _records())                       # 同じものは増えない
    assert len(df) == 2
    df = sheet.merge(df, [{"会社名": "ガンマ不動産", "免許番号": "兵庫県知事(1)第00001号"}])
    assert len(df) == 3
    assert list(df["No"]) == [1, 2, 3]


def test_apply_result_and_pending(tmp_path):
    df = sheet.new_frame(_records())
    assert sheet.pending_rows(df) == [0, 1]

    sheet.apply_result(df, 0, {"電話番号": "078-261-1452", "賃貸仲介": "○",
                               "企業HPの有無": "有", "取得ステータス": "ok"})
    assert sheet.pending_rows(df) == [1]
    assert df.at[0, "更新日時"] != ""

    sheet.apply_result(df, 1, {"取得ステータス": "low_confidence"})
    assert sheet.pending_rows(df) == []
    assert sheet.pending_rows(df, redo_low=True) == [1]


def test_save_and_load_roundtrip(tmp_path):
    df = sheet.new_frame(_records())
    sheet.apply_result(df, 0, {"電話番号": "078-261-1452", "取得ステータス": "ok"})

    for name in ("out.xlsx", "out.csv"):
        path = tmp_path / name
        sheet.save(df, path)
        loaded = sheet.load(path)
        assert list(loaded.columns) == sheet.COLUMNS
        assert loaded.at[0, "電話番号"] == "078-261-1452"
        assert loaded.at[1, "電話番号"] == ""


def test_load_missing_file(tmp_path):
    df = sheet.load(tmp_path / "nope.xlsx")
    assert len(df) == 0 and list(df.columns) == sheet.COLUMNS


def test_apply_result_keeps_existing_value_when_empty():
    df = sheet.new_frame(_records())
    df.at[0, "電話番号"] = "078-261-1452"          # 国交省から取得済み

    sheet.apply_result(df, 0, {"電話番号": "", "支店長名": "",
                               "企業HPの有無": "無", "取得ステータス": "not_found"})
    assert df.at[0, "電話番号"] == "078-261-1452"   # 空振りで消さない
    assert df.at[0, "取得ステータス"] == "not_found"

    sheet.apply_result(df, 0, {"電話番号": "078-999-9999"})
    assert df.at[0, "電話番号"] == "078-999-9999"   # 値があれば上書きする
