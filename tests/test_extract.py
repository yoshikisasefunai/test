# -*- coding: utf-8 -*-
"""抽出ロジックのテスト"""

from real_estate_list.extract import (
    classify_services, extract_manager, extract_phone, is_corporate_site,
    name_matches, normalize_phone, page_text, pretty_phone,
)


def test_normalize_phone():
    assert normalize_phone("078-261-1452") == "0782611452"
    assert normalize_phone("(078)261-1452") == "0782611452"
    assert normalize_phone("090-1234-5678") == "09012345678"
    assert normalize_phone("1234-5678") is None        # 0始まりでない
    assert normalize_phone("0120-1") is None           # 桁数不足


def test_pretty_phone():
    assert pretty_phone("0782611452") == "078-261-1452"
    assert pretty_phone("0312345678") == "03-1234-5678"
    assert pretty_phone("0612345678") == "06-1234-5678"
    assert pretty_phone("09012345678") == "090-1234-5678"


def test_extract_phone_prefers_tel_label():
    text = "所在地 神戸市中央区1-2-3 免許番号 兵庫県知事(3)第12345号 TEL 078-261-1452"
    assert extract_phone(text) == "078-261-1452"


def test_extract_phone_blocklist():
    text = "お問い合わせ 0120-000-000 電話 078-261-1452"
    assert extract_phone(text, blocklist={"0120000000"}) == "078-261-1452"


def test_extract_phone_none():
    assert extract_phone("電話番号の記載はありません") is None


def test_extract_manager_after_title():
    assert extract_manager("三宮支店 支店長　山田 太郎 / 宅地建物取引士") == "山田 太郎"
    assert extract_manager("店長：佐藤花子") == "佐藤花子"


def test_extract_manager_before_title():
    assert extract_manager("鈴木 一郎（支店長）が対応します") == "鈴木 一郎"


def test_extract_manager_rejects_noise():
    assert extract_manager("支店長 メッセージ") == ""
    assert extract_manager("当社の事業内容はこちら") == ""


def test_is_corporate_site():
    assert is_corporate_site("https://www.example-fudosan.co.jp/company/")
    assert not is_corporate_site("https://suumo.jp/library/xxx")
    assert not is_corporate_site("https://www.facebook.com/xxx")
    assert not is_corporate_site("")


def test_name_matches_ignores_legal_form():
    text = "会社概要 ○○不動産 は神戸で50年"
    assert name_matches("株式会社○○不動産", text)
    assert not name_matches("株式会社△△住宅", text)


def test_classify_services():
    text = "当社は賃貸物件のお部屋探しから賃貸管理、新築分譲住宅の販売まで対応します"
    services = classify_services(text)
    assert services["新築"] and services["賃貸仲介"] and services["賃貸管理"]
    assert not services["売買仲介"]


def test_classify_services_none():
    assert not any(classify_services("お知らせ 年末年始の営業について").values())


def test_page_text_drops_script():
    html = "<html><body><script>var a=1;</script><p>電話 078-261-1452</p></body></html>"
    text = page_text(html)
    assert "var a" not in text
    assert "078-261-1452" in text
