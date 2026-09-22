// 主要な導線を一通り踏んで、コンソールエラーが出ないことを確かめる煙試験。
// 使い方: npm run build && npm run preview & ; node tools/smoke.mjs
import { chromium, devices } from 'playwright';

// 環境にプリインストールされた Chromium があればそれを使う
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_PATH || undefined;
const baseUrl = process.env.SMOKE_URL || 'http://127.0.0.1:4173/';
const browser = await chromium.launch(executablePath ? { executablePath } : {});
const ctx = await browser.newContext({ ...devices['iPhone 13'] });
const page = await ctx.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text()); });

await page.goto(baseUrl, { waitUntil: 'networkidle' });
await page.fill('input[type=text]', 'さくら');
await page.click('text=はじめから');
await page.waitForSelector('text=崩れた坑道');
await page.screenshot({ path: '/tmp/shot-hunt.png' });

// 遠征を5回
for (let i = 0; i < 5; i++) {
  await page.click('.card:has-text("崩れた坑道") button:has-text("遠征に出る")');
  await page.waitForTimeout(120);
}
await page.screenshot({ path: '/tmp/shot-result.png' });

// 装備タブ：割り振り
await page.click('nav button:has-text("装備")');
await page.waitForSelector('text=能力');
const plus = page.locator('.plus').first();
if (await plus.isEnabled()) await plus.click();
await page.screenshot({ path: '/tmp/shot-gear.png' });

// 市場：まとめて売る → 購入
await page.click('nav button:has-text("市場")');
await page.waitForSelector('text=品揃え');
const bulk = page.locator('button:has-text("まとめて売る")');
if (await bulk.count()) await bulk.click();
await page.screenshot({ path: '/tmp/shot-market.png' });

// 記録：合言葉の書き出し
await page.click('nav button:has-text("記録")');
await page.click('button:has-text("書き出してコピー")');
await page.waitForTimeout(200);
const pw = await page.locator('textarea').inputValue();
await page.screenshot({ path: '/tmp/shot-record.png' });

// リロードして継続保存を確認
await page.reload({ waitUntil: 'networkidle' });
const body = await page.textContent('body');

console.log(JSON.stringify({
  errors,
  passwordPrefix: pw.slice(0, 12),
  passwordLen: pw.length,
  persisted: body.includes('さくら'),
}, null, 2));

await browser.close();

if (errors.length) process.exit(1);
