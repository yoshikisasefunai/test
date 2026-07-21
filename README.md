# 神戸支部 税理士事務所 電話番号 収集パイプライン

## ファイル構成
- `kobe_phone_scraper.py` … スクレイパー本体
- `kobe_offices_input.xlsx` … 入力兼出力（526事務所、重複除去済み）。※既知の3件は取得済みで登録済み
- `README.md` … 本ファイル

## セットアップ
```bash
pip install requests beautifulsoup4 openpyxl pandas lxml
```

## 実行
```bash
# まず動作確認（30件だけ）
python kobe_phone_scraper.py --limit 30

# 問題なければ全件（未取得のみ処理。ok行は自動スキップ）
python kobe_phone_scraper.py

# 名前が一致せず信頼度lowで拾った行を、後からやり直す
python kobe_phone_scraper.py --redo-low
```

## 仕組みと安全設計
- **1件ごとにExcel保存**するので、途中で止めても次回は続きから再開します。
- `取得ステータス` の意味:
  - `ok` … 事務所名がページ内で一致し、電話番号を取得（信頼度high）
  - `low_confidence` … 番号は拾えたが事務所名が一致せず。要目視確認
  - `not_found` … 見つからず。再実行で再挑戦されます
  - `error:...` … 通信エラー等。再実行で再挑戦されます
- 税務署・税理士会・紹介サービス等の代表番号は `BLOCKLIST_NUMBERS` で除外済み。
- サーバ負荷に配慮し1リクエスト2.5〜5秒待機。全526件で目安 **1〜2時間** 程度。

## 精度を上げたいとき（スクリプト内の調整ポイント）
- `TRUSTED_DOMAINS` … 優先して見る電話帳サイトの順序。取れ方を見て並べ替え可。
- `MAX_RESULT_PAGES` … 1事務所あたり本文を確認するページ数（増やすと精度↑・時間↑）。
- 検索エンジンに DuckDuckGo HTML版を使用。もしブロックされる場合は `ddg_search()` を
  Bing 等の別エンジンに差し替えるか、`MIN_WAIT/MAX_WAIT` を大きくしてください。

## 想定される取りこぼし
Web上に番号を公開していない個人事務所は `not_found` になります（例: 青木幸弘税理士事務所）。
最終的に `not_found` / `low_confidence` に残った分は、iタウンページ等での個別確認、
または近畿税理士会 神戸支部名簿との突き合わせで補完するのが現実的です。

## 注意
- 各サイトの利用規約・robots.txt を尊重してください。営業目的の連絡先利用は
  相手先サイトの規約で禁止されている場合があります。取得後の利用範囲にご注意ください。
