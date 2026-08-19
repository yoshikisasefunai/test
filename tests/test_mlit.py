# -*- coding: utf-8 -*-
"""国交省 宅建業者検索のパースのテスト"""

from real_estate_list.mlit import _discover_form, parse_result_csv, parse_result_table

RESULT_HTML = """
<html><body>
<table><tr><th>件数</th></tr><tr><td>2件</td></tr></table>
<table>
  <tr><th>商号又は名称</th><th>免許番号</th><th>主たる事務所の所在地</th><th>電話番号</th></tr>
  <tr>
    <td><a href="/TAKKEN/detail.do?id=1">株式会社アルファ不動産</a></td>
    <td>兵庫県知事(3)第01234号</td><td>神戸市中央区1-2-3</td><td>078-261-1452</td>
  </tr>
  <tr>
    <td>有限会社ベータ住宅</td>
    <td>国土交通大臣(2)第05678号</td><td>神戸市東灘区4-5-6</td><td>078-000-1111</td>
  </tr>
</table>
</body></html>
"""

FORM_HTML = """
<html><body><form action="takkenListSearch.do" method="post">
  <input type="hidden" name="outPutKbn" value="1">
  <input type="text" name="gyoushaMei" value="">
  <input type="checkbox" name="genzai" value="1" checked>
  <input type="checkbox" name="haigyou" value="1">
  <select name="kenCd" id="kenCd"><option value="">選択</option><option value="28">兵庫県</option></select>
</form></body></html>
"""


def test_parse_result_table():
    rows = parse_result_table(RESULT_HTML)
    assert len(rows) == 2
    assert rows[0]["会社名"] == "株式会社アルファ不動産"
    assert rows[0]["免許番号"] == "兵庫県知事(3)第01234号"
    assert rows[0]["所在地"] == "神戸市中央区1-2-3"
    assert rows[0]["電話番号"] == "078-261-1452"
    assert rows[0]["詳細URL"].endswith("/TAKKEN/detail.do?id=1")
    assert rows[1]["会社名"] == "有限会社ベータ住宅"


def test_parse_result_table_ignores_other_tables():
    # 件数表示だけの表は業者行として拾わない
    assert all("件" != r["会社名"] for r in parse_result_table(RESULT_HTML))


def test_parse_result_csv():
    csv_text = (
        "宅建業者検索結果\n"
        "商号,免許番号,所在地,電話番号\n"
        "株式会社アルファ不動産,兵庫県知事(3)第01234号,神戸市中央区1-2-3,078-261-1452\n"
        ",,,\n"
    )
    rows = parse_result_csv(csv_text)
    assert len(rows) == 1
    assert rows[0]["会社名"] == "株式会社アルファ不動産"
    assert rows[0]["情報源"].startswith("国交省")


def test_discover_form():
    action, params, pref_field = _discover_form(FORM_HTML)
    assert action.endswith("/TAKKEN/takkenListSearch.do")
    assert params["outPutKbn"] == "1"
    assert params["genzai"] == "1"        # checked のみ送る
    assert "haigyou" not in params
    assert pref_field == "kenCd"
