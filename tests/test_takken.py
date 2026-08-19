# -*- coding: utf-8 -*-
"""宅建協会 会員一覧パースのテスト"""

from real_estate_list.takken import parse_member_list

TABLE_HTML = """
<html><body><table>
<tr><th>会員名</th><th>所在地</th><th>電話番号</th></tr>
<tr><td><a href="/member/1.html">株式会社アルファ不動産</a></td><td>神戸市中央区</td><td>078-261-1452</td></tr>
<tr><td>ベータ住宅有限会社</td><td>神戸市東灘区</td><td>(078)000-1111</td></tr>
<tr><td>次へ</td><td></td><td></td></tr>
</table></body></html>
"""

LINK_HTML = """
<html><body><ul>
<li><a href="/m/1">株式会社ガンマ不動産</a></li>
<li><a href="https://suumo.jp/x">お問い合わせ</a></li>
<li><a href="/m/2">デルタホーム株式会社</a></li>
</ul></body></html>
"""


def test_parse_member_list_table():
    rows = parse_member_list(TABLE_HTML, "https://example-takken.or.jp/list")
    names = [r["会社名"] for r in rows]
    assert names == ["株式会社アルファ不動産", "ベータ住宅有限会社"]
    assert rows[0]["電話番号"] == "078-261-1452"
    assert rows[1]["電話番号"] == "078-000-1111"
    assert rows[0]["HP/URL"] == "https://example-takken.or.jp/member/1.html"


def test_parse_member_list_links():
    rows = parse_member_list(LINK_HTML, "https://example-takken.or.jp/")
    assert [r["会社名"] for r in rows] == ["株式会社ガンマ不動産", "デルタホーム株式会社"]


def test_parse_member_list_dedupes():
    html = TABLE_HTML + TABLE_HTML
    assert len(parse_member_list(html, "https://example-takken.or.jp/")) == 2
