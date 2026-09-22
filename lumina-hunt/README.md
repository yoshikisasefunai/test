# ルミナ・ハント（Lumina Hunt）

狩場を巡り、装備を整え、静かな世界を少しずつ踏み分けていく一人用のハンティングRPG。
スマートフォン縦持ち前提のWebアプリとして実装し、Capacitor で iOS アプリとして包んで App Store に出せる構成になっています。

## 権利について

本作は**完全なオリジナル作品**です。既存のFlashゲームのコード・画像・音声・文章・固有名詞・数値データは一切使用していません。
「狩場を選んで自動戦闘、素材を売って装備を整え、同じ狩場に通い続けると実入りが減る」という**遊びの構造**はゲームジャンルとして一般的なもので、著作権の保護対象は表現であり、アイデアやルールそのものには及びません。

ただし App Store 提出時には、**タイトル・キャラクター名・アイコン・スクリーンショットのいずれも既存作品を想起させない**ことを最終確認してください（App Store Review Guideline 4.1 Copycats / 5.2 Intellectual Property）。

## 遊びの骨格

| 要素 | 内容 |
| --- | --- |
| 遠征 | 狩場を選ぶと 3〜5 回の遭遇を自動戦闘で処理し、結果をログで返す |
| 飽き（fatigue） | 同じ狩場に通うほど獲得経験値が逓減（最大 8 回で 20% まで低下）。別の狩場を挟むと 1 回ずつ回復 |
| 兆し（omen） | 遠征ごとにランダムな補正がかかる。実り／守り／猛り／飢え／幸運の 5 種と「兆しなし」 |
| 成長 | レベルアップで 3 ポイント。体力・攻撃・防御・敏捷・幸運に自由配分。最大 Lv30 |
| 市場 | 素材を売って路銀にし、武器・防具・装飾の 3 スロットを買い揃える |
| 引き継ぎ | localStorage に自動保存。加えて「合言葉」（チェックサム付き文字列）で端末間の移行が可能 |

戦闘は敏捷で先攻が決まり、幸運が会心率に、敏捷差が回避率に効きます。体力が尽きると撤退となり、その遠征の報酬は半分になります（ロストはありません）。

## 開発

```bash
npm install
npm run dev        # 開発サーバー
npm run build      # 型チェック + 本番ビルド（dist/）
npm run preview    # 本番ビルドをローカル確認
```

### 品質チェック

```bash
npm run typecheck  # tsc --noEmit（strict + noUncheckedIndexedAccess）

# 煙試験：主要導線を Chromium で一通り踏み、コンソールエラーが無いことを確認
npm run build && npm run preview &
npm run smoke
```

`tools/sim.ts` は 300 回の遠征を回してレベル曲線と撤退率を見るバランス確認用スクリプトです。

### アイコン

```bash
npm run icons      # public/icon-1024.png ほかを再生成（要 Pillow）
```

`public/icon-1024.png` が App Store Connect 提出用（1024×1024、アルファなし、角丸なし）です。

## iOS アプリとしてビルドする

iOS プロジェクトの生成とビルドには **macOS + Xcode** が必要です（この手順だけは Mac 上で実行してください）。

```bash
npm install
npm run build
npx cap add ios          # 初回のみ。ios/ が生成される
npx cap sync ios         # dist/ を iOS プロジェクトへ反映
npx cap open ios         # Xcode が開く
```

Xcode 側での設定：

1. **Signing & Capabilities** — チームを選び、Bundle Identifier を `capacitor.config.ts` の `appId` と一致させる
2. **General → Deployment Info** — iPhone のみ／Portrait のみにチェック
3. **App Icon** — `public/icon-1024.png` を AppIcon の 1024pt スロットに設定（Xcode が他サイズを自動生成）
4. 実機で動作確認 → **Product → Archive** → Organizer から App Store Connect へアップロード

`capacitor.config.ts` の `appId` は `com.example.luminahunt` のままなので、**App Store Connect で登録する Bundle ID に必ず差し替えてください**。

提出時の確認事項は [`docs/app-store-checklist.md`](docs/app-store-checklist.md) にまとめています。

## 構成

```
src/
  types.ts              型定義
  data/                 モンスター・狩場・装備・素材・兆しのデータ
  systems/
    rng.ts              決定論的乱数（シード保持でリプレイ可能）
    progression.ts      ステータス・レベル・飽き・売買
    battle.ts           遠征1回分のシミュレーション
    save.ts             localStorage と合言葉の読み書き
  ui/
    dom.ts              要素生成ヘルパー
    app.ts              画面描画（狩り／装備／市場／記録）
tools/
  sim.ts                バランス確認スクリプト
  smoke.mjs             Playwright による煙試験
  make_icon.py          アイコン生成
```

依存は Vite・TypeScript・Capacitor のみで、ゲームエンジンやUIフレームワークは使っていません。ビルド後の JS は約 20KB（gzip 9KB）です。
