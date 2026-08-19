# 不動産会社リスト作成システム

各都道府県の不動産会社を収集し、調査項目を埋めたスプレッドシート（.xlsx / .csv）を作るツールです。

## 取得元

| 取得元 | 役割 | モジュール |
| --- | --- | --- |
| 国交省「建設業者・宅建業者等企業情報検索システム」<br>https://etsuran2.mlit.go.jp/TAKKEN/takkenKensaku.do?outPutKbn=1 | 会社名・免許番号・所在地・電話番号の母集団 | `real_estate_list/mlit.py` |
| 各都道府県 宅地建物取引業協会サイト | 協会会員の補完（社名・電話・自社サイトリンク） | `real_estate_list/takken.py` |
| WEB検索（DuckDuckGo HTML版） | 企業HPの特定、支店長名・取扱業務の調査 | `real_estate_list/websearch.py` |

## 出力（スプレッドシートの列）

`No / 都道府県 / 会社名 / 免許番号 / 所在地 / 電話番号 / 支店長名 / 新築 / 売買仲介 / 賃貸仲介 / 賃貸管理 / 記載無/不明 / 企業HPの有無 / HP/URL / 情報源 / 情報源URL / 取得ステータス / 更新日時`

- 業務種別（新築・売買仲介・賃貸仲介・賃貸管理）は該当すれば `○`
- 4種いずれも判定できなかった場合は `記載無/不明` に `○`
- `企業HPの有無` は `有` / `無`（ポータル・SNS・電話帳サイトは企業HPとみなしません）
- `取得ステータス` は `ok` / `low_confidence` / `not_found` / `error:*`

## セットアップ

```bash
pip install -r requirements.txt
```

## 使い方

```bash
# 収集 → 調査 を通しで実行（兵庫県）
python build_real_estate_list.py --pref 兵庫県 --out 兵庫_不動産会社.xlsx

# まず会社リストだけ作る
python build_real_estate_list.py --collect --pref 兵庫県 大阪府 --out list.xlsx

# 作ったリストに対して調査だけ回す（まず30社で試す）
python build_real_estate_list.py --survey --out list.xlsx --limit 30

# 国交省サイトから手元にダウンロードした検索結果を取り込む
python build_real_estate_list.py --collect --mlit-file 兵庫県_宅建業者.csv --out list.xlsx

# CSVで出したい場合は拡張子を .csv にするだけ
python build_real_estate_list.py --pref 28 --out list.csv
```

主なオプション

| オプション | 説明 |
| --- | --- |
| `--pref` | 対象都道府県。`兵庫県` `兵庫` `28` のいずれの書き方でも可。`all` で全国 |
| `--out` | 出力ファイル。`.xlsx` / `.csv` |
| `--collect` / `--survey` | どちらか一方だけ実行（無指定なら両方） |
| `--mlit-file` | 保存済みの国交省検索結果（.html / .csv）を読み込む |
| `--no-mlit` / `--no-takken` | 取得元を絞る |
| `--no-discover` | 宅建協会の会員検索URLをWEB検索で自動推定しない |
| `--limit` | 調査件数の上限（動作確認用） |
| `--redo-low` | `low_confidence` の行も再調査する |

## 運用上のポイント

- **1件ごとに保存**します。中断しても再実行すれば未処理分から続きます（`ok` / `low_confidence` の行はスキップ）。
- **リクエスト間に2.5〜5秒のウェイト**を入れ、403/429/503 を検知したら指数バックオフします。相手サーバの利用条件を確認のうえ実行してください。
- **社内ネットワークから実行してください。** 外部通信が制限された環境では国交省サイト・協会サイト・検索エンジンに到達できず、収集は0件になります。その場合は国交省サイトの検索結果を手元に保存し `--mlit-file` で取り込む運用にしてください。

### 宅建協会サイトの会員検索URL

県ごとにページ構成が違うため、URLを `real_estate_list/data/takken_associations.csv` で管理しています。
初期状態は空欄で、実行時にWEB検索で推定したURLを自動的に書き戻します。
うまく取れない県は、この CSV の `会員検索URL` 列に会員検索ページのURLを直接記入してください。

### 調査項目の精度について

支店長名と取扱業務はページ本文からの推定です（役職名の近傍にある氏名、業務キーワードの有無）。
判定語は `real_estate_list/config.py` の `SERVICE_KEYWORDS`、除外ドメインは `NON_CORPORATE_DOMAINS` で調整できます。
重要な用途では `low_confidence` の行を中心に目視確認してください。

## テスト

```bash
python -m pytest tests -q
```

パース・判定ロジックはオフラインの固定データで検証しています（ネットワーク不要）。
