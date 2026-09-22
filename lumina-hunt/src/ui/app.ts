import type { EquipSlot, GameState, OmenDef, StatKey } from '../types';
import { ITEMS, ITEM_MAP } from '../data/items';
import { MATERIALS, MATERIAL_MAP } from '../data/materials';
import { ZONES } from '../data/zones';
import { OMEN_MAP } from '../data/omens';
import {
  FATIGUE_MAX,
  MAX_LEVEL,
  STAT_LABELS,
  STAT_ORDER,
  buy,
  createState,
  equip,
  expToNext,
  fatigueMultiplier,
  spendPoint,
  totalStats,
} from '../systems/progression';
import { runExpedition, type ExpeditionResult } from '../systems/battle';
import * as Save from '../systems/save';
import { clear, el, num } from './dom';

type Tab = 'hunt' | 'gear' | 'market' | 'record';

const SLOT_LABELS: Record<EquipSlot, string> = {
  weapon: '武器',
  armor: '防具',
  charm: '装飾',
};

let state: GameState | null = null;
let tab: Tab = 'hunt';
let lastResult: ExpeditionResult | null = null;
let busy = false;

const root = document.getElementById('app');
if (!root) throw new Error('#app が見つかりません');

export function start(): void {
  state = Save.load();
  render();
}

function commit(): void {
  if (state) Save.save(state);
  render();
}

function render(): void {
  clear(root!);
  if (!state) {
    root!.append(titleScreen());
    return;
  }
  root!.append(hud(state), mainPanel(state), tabBar());
}

/* ------------------------------------------------------------------ */
/* タイトル                                                            */
/* ------------------------------------------------------------------ */

function titleScreen(): HTMLElement {
  const nameInput = el('input', {
    type: 'text',
    maxlength: 12,
    placeholder: '狩人の名前（12文字まで）',
    'aria-label': '狩人の名前',
  });
  const pwInput = el('textarea', { rows: 3, placeholder: '合言葉を貼り付けて引き継ぐ', 'aria-label': '合言葉' });
  const notice = el('div', { class: 'notice' });

  const saved = Save.load();

  return el(
    'div',
    { class: 'title-screen' },
    el('h1', {}, 'ルミナ・ハント'),
    el('p', {}, '狩場を巡り、装備を整え、静かな世界を少しずつ踏み分けていく。'),
    saved &&
      el(
        'button',
        {
          class: 'btn',
          onclick: () => {
            state = saved;
            render();
          },
        },
        `つづきから（${saved.name} / Lv${saved.level}）`,
      ),
    el('div', { class: 'card' }, nameInput, el(
      'button',
      {
        class: 'btn',
        onclick: () => {
          state = createState(nameInput.value);
          lastResult = null;
          tab = 'hunt';
          commit();
        },
      },
      'はじめから',
    )),
    el(
      'div',
      { class: 'card' },
      el('div', { class: 'card-title' }, '合言葉で引き継ぐ'),
      el('div', { class: 'card-desc' }, '別の端末で書き出した合言葉を貼り付けてください。'),
      el('div', { style: 'margin-top:10px' }, pwInput),
      el(
        'button',
        {
          class: 'btn ghost',
          onclick: () => {
            const res = Save.importPassword(pwInput.value);
            if (!res.ok) {
              notice.className = 'notice err';
              notice.textContent = res.reason;
              return;
            }
            state = res.state;
            lastResult = null;
            tab = 'hunt';
            commit();
          },
        },
        '読み込む',
      ),
      notice,
    ),
  );
}

/* ------------------------------------------------------------------ */
/* ヘッダー                                                            */
/* ------------------------------------------------------------------ */

function hud(s: GameState): HTMLElement {
  const need = expToNext(s.level);
  const ratio = need === Infinity ? 1 : Math.min(1, s.exp / need);
  return el(
    'header',
    { class: 'hud' },
    el(
      'div',
      { class: 'hud-top' },
      el(
        'div',
        {},
        el('span', { class: 'hud-name' }, s.name),
        el('span', { class: 'hud-level' }, `Lv${s.level}`),
      ),
      el('div', { class: 'hud-gold' }, `${num(s.gold)} G`),
    ),
    el('div', { class: 'bar' }, el('span', { style: `width:${ratio * 100}%` })),
    el(
      'div',
      { class: 'hud-exp' },
      need === Infinity ? '到達しうる限りの高みにいる' : `次のレベルまで ${num(need - s.exp)}`,
    ),
  );
}

/* ------------------------------------------------------------------ */
/* タブ                                                                */
/* ------------------------------------------------------------------ */

function tabBar(): HTMLElement {
  const defs: { id: Tab; label: string; badge?: number }[] = [
    { id: 'hunt', label: '狩り' },
    { id: 'gear', label: '装備', badge: state?.points ?? 0 },
    { id: 'market', label: '市場' },
    { id: 'record', label: '記録' },
  ];
  return el(
    'nav',
    {},
    ...defs.map((d) =>
      el(
        'button',
        {
          'aria-current': String(tab === d.id),
          onclick: () => {
            tab = d.id;
            render();
          },
        },
        d.label,
        d.badge ? el('span', { class: 'badge' }, String(d.badge)) : null,
      ),
    ),
  );
}

function mainPanel(s: GameState): HTMLElement {
  switch (tab) {
    case 'hunt':
      return huntTab(s);
    case 'gear':
      return gearTab(s);
    case 'market':
      return marketTab(s);
    case 'record':
      return recordTab(s);
  }
}

/* ------------------------------------------------------------------ */
/* 狩り                                                                */
/* ------------------------------------------------------------------ */

function huntTab(s: GameState): HTMLElement {
  const body = el('main', {});

  if (lastResult) {
    body.append(resultCard(lastResult));
  }

  body.append(el('h2', {}, '狩場'));

  for (const zone of ZONES) {
    const locked = s.level < zone.reqLevel;
    const fatigue = s.fatigue[zone.id] ?? 0;
    const mul = fatigueMultiplier(fatigue);

    body.append(
      el(
        'div',
        { class: 'card' },
        el(
          'div',
          { class: 'card-head' },
          el('div', { class: 'card-title' }, zone.name),
          locked
            ? el('span', { class: 'tag' }, `Lv${zone.reqLevel} から`)
            : fatigue > 0
              ? el('span', { class: 'tag warn' }, `経験値 ${Math.round(mul * 100)}%`)
              : el('span', { class: 'tag on' }, '万全'),
        ),
        el('div', { class: 'card-desc' }, zone.desc),
        el('div', { class: 'card-desc' }, `遭遇 ${zone.encounters} 回 ／ 通った回数 ${fatigue}/${FATIGUE_MAX}`),
        el(
          'button',
          {
            class: 'btn',
            disabled: locked || busy,
            onclick: () => hunt(zone.id),
          },
          locked ? '立ち入れない' : '遠征に出る',
        ),
      ),
    );
  }

  body.append(
    el(
      'div',
      { class: 'card' },
      el('div', { class: 'card-desc' },
        '同じ狩場に続けて通うと獲れる経験値が落ちていきます。別の狩場を挟むと少しずつ戻ります。'),
    ),
  );

  return body;
}

function hunt(zoneId: string): void {
  if (!state || busy) return;
  busy = true;
  lastResult = runExpedition(state, zoneId);
  busy = false;
  if (!lastResult.ok) {
    alert(lastResult.reason ?? '遠征に出られませんでした');
    lastResult = null;
    return;
  }
  commit();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function resultCard(r: ExpeditionResult): HTMLElement {
  const omen = OMEN_MAP.get(r.omen.id);
  return el(
    'div',
    { class: 'card' },
    el(
      'div',
      { class: 'card-head' },
      el('div', { class: 'card-title' }, r.retreated ? `${r.zoneName} — 撤退` : `${r.zoneName} — 帰還`),
      omen && omen.id !== 'none'
        ? el('span', { class: `tag ${isFavourable(omen) ? 'on' : 'warn'}` }, omen.name)
        : null,
    ),
    el(
      'div',
      { class: 'card-desc' },
      `体力 ${Math.round(r.hpLeft)} / ${r.hpMax}`,
    ),
    el(
      'div',
      { class: 'log', style: 'margin-top:10px' },
      ...r.log.map((line) => el('div', { class: `k-${line.kind}` }, line.text)),
    ),
    el(
      'button',
      {
        class: 'btn ghost',
        onclick: () => {
          lastResult = null;
          render();
        },
      },
      'ログを閉じる',
    ),
  );
}

/* ------------------------------------------------------------------ */
/* 装備                                                                */
/* ------------------------------------------------------------------ */

function gearTab(s: GameState): HTMLElement {
  const stats = totalStats(s);
  const body = el('main', {});

  body.append(el('h2', {}, `能力${s.points > 0 ? `（割り振り ${s.points}）` : ''}`));

  const grid = el('div', { class: 'stats' });
  for (const key of STAT_ORDER) {
    grid.append(
      el(
        'div',
        { class: 'stat' },
        el('div', { class: 'stat-label' }, STAT_LABELS[key]),
        el(
          'div',
          { class: 'stat-row' },
          el('div', { class: 'stat-value' }, num(stats[key])),
          el(
            'button',
            {
              class: 'plus',
              disabled: s.points <= 0,
              'aria-label': `${STAT_LABELS[key]}を上げる`,
              onclick: () => {
                if (spendPoint(s, key as StatKey)) commit();
              },
            },
            '+',
          ),
        ),
      ),
    );
  }
  body.append(el('div', { class: 'card' }, grid));

  for (const slot of Object.keys(SLOT_LABELS) as EquipSlot[]) {
    const owned = s.owned
      .map((id) => ITEM_MAP.get(id))
      .filter((i): i is NonNullable<typeof i> => !!i && i.slot === slot)
      .sort((a, b) => a.reqLevel - b.reqLevel);

    const card = el('div', { class: 'card' }, el('div', { class: 'card-title' }, SLOT_LABELS[slot]));

    for (const item of owned) {
      const isOn = s.equipped[slot] === item.id;
      const tooLow = s.level < item.reqLevel;
      card.append(
        el(
          'div',
          { class: 'row' },
          el(
            'div',
            { class: 'row-main' },
            el('div', {}, item.name),
            el('div', { class: 'row-sub' }, bonusText(item.bonus)),
          ),
          isOn
            ? el('span', { class: 'tag on' }, '装備中')
            : el(
                'button',
                {
                  class: 'btn small ghost',
                  disabled: tooLow,
                  onclick: () => {
                    if (equip(s, item.id)) commit();
                  },
                },
                tooLow ? `Lv${item.reqLevel}` : '装備',
              ),
        ),
      );
    }
    body.append(card);
  }

  return body;
}

/** 恩恵だけの兆しか（表示色の出し分けに使う）。 */
function isFavourable(omen: OmenDef): boolean {
  return omen.expMul >= 1 && omen.goldMul >= 1 && omen.dropMul >= 1 && omen.playerDefMul >= 1;
}

function bonusText(bonus: Partial<Record<StatKey, number>>): string {
  const parts = STAT_ORDER.filter((k) => bonus[k]).map((k) => {
    const v = bonus[k]!;
    return `${STAT_LABELS[k]} ${v > 0 ? '+' : ''}${v}`;
  });
  return parts.length ? parts.join(' / ') : '効果なし';
}

/* ------------------------------------------------------------------ */
/* 市場                                                                */
/* ------------------------------------------------------------------ */

function marketTab(s: GameState): HTMLElement {
  const body = el('main', {});
  const notice = el('div', { class: 'notice' });

  // --- 素材の売却 ---
  const held = MATERIALS.filter((m) => (s.materials[m.id] ?? 0) > 0);
  const sellCard = el('div', { class: 'card' }, el('div', { class: 'card-title' }, '素材を売る'));

  if (held.length === 0) {
    sellCard.append(el('div', { class: 'empty' }, '売れるものを持っていない。'));
  } else {
    let total = 0;
    for (const m of held) {
      const count = s.materials[m.id] ?? 0;
      total += count * m.price;
      sellCard.append(
        el(
          'div',
          { class: 'row' },
          el(
            'div',
            { class: 'row-main' },
            el('div', {}, `${m.name} ×${count}`),
            el('div', { class: 'row-sub' }, `1つ ${num(m.price)} G`),
          ),
          el(
            'button',
            {
              class: 'btn small ghost',
              onclick: () => {
                s.gold += count * m.price;
                delete s.materials[m.id];
                commit();
              },
            },
            `${num(count * m.price)} G`,
          ),
        ),
      );
    }
    sellCard.append(
      el(
        'button',
        {
          class: 'btn',
          onclick: () => {
            for (const m of held) {
              s.gold += (s.materials[m.id] ?? 0) * m.price;
              delete s.materials[m.id];
            }
            commit();
          },
        },
        `まとめて売る（${num(total)} G）`,
      ),
    );
  }
  body.append(el('h2', {}, '市場'), sellCard);

  // --- 装備の購入 ---
  const shopCard = el('div', { class: 'card' }, el('div', { class: 'card-title' }, '品揃え'));
  const forSale = ITEMS.filter((i) => i.price > 0 && !s.owned.includes(i.id) && i.reqLevel <= s.level + 4).sort(
    (a, b) => a.price - b.price,
  );

  if (forSale.length === 0) {
    shopCard.append(el('div', { class: 'empty' }, '今は並んでいる品がない。'));
  }

  for (const item of forSale) {
    const afford = s.gold >= item.price;
    const tooLow = s.level < item.reqLevel;
    shopCard.append(
      el(
        'div',
        { class: 'row' },
        el(
          'div',
          { class: 'row-main' },
          el('div', {}, `${item.name}　`, el('span', { class: 'row-sub' }, SLOT_LABELS[item.slot])),
          el('div', { class: 'row-sub' }, bonusText(item.bonus)),
          el('div', { class: 'row-sub' }, item.desc),
        ),
        el(
          'button',
          {
            class: 'btn small ghost',
            disabled: !afford || tooLow,
            onclick: () => {
              const res = buy(s, item.id);
              notice.className = `notice ${res.ok ? 'ok' : 'err'}`;
              notice.textContent = res.ok ? `${item.name} を手に入れた。` : (res.reason ?? '');
              if (res.ok) commit();
            },
          },
          tooLow ? `Lv${item.reqLevel}` : `${num(item.price)} G`,
        ),
      ),
    );
  }
  shopCard.append(notice);
  body.append(shopCard);

  return body;
}

/* ------------------------------------------------------------------ */
/* 記録                                                                */
/* ------------------------------------------------------------------ */

function recordTab(s: GameState): HTMLElement {
  const body = el('main', {});
  const pwArea = el('textarea', { rows: 4, readonly: true, 'aria-label': '合言葉' });
  const notice = el('div', { class: 'notice' });

  const heldCount = Object.values(s.materials).reduce((a, b) => a + b, 0);

  body.append(
    el('h2', {}, '記録'),
    el(
      'div',
      { class: 'card' },
      row('狩人', s.name),
      row('レベル', `${s.level} / ${MAX_LEVEL}`),
      row('遠征回数', num(s.expeditions)),
      row('所持金', `${num(s.gold)} G`),
      row('所持素材', `${num(heldCount)} 個`),
      row('所持装備', `${s.owned.length} 点`),
      row('はじめた日', new Date(s.createdAt).toLocaleDateString('ja-JP')),
    ),
  );

  body.append(
    el(
      'div',
      { class: 'card' },
      el('div', { class: 'card-title' }, '合言葉を書き出す'),
      el('div', { class: 'card-desc' }, '別の端末に引き継ぐための文字列です。控えておいてください。'),
      el('div', { style: 'margin-top:10px' }, pwArea),
      el(
        'button',
        {
          class: 'btn ghost',
          onclick: async () => {
            const pw = Save.exportPassword(s);
            pwArea.value = pw;
            try {
              await navigator.clipboard.writeText(pw);
              notice.className = 'notice ok';
              notice.textContent = 'コピーしました。';
            } catch {
              notice.className = 'notice';
              notice.textContent = '上の文字列を選択してコピーしてください。';
            }
          },
        },
        '書き出してコピー',
      ),
      notice,
    ),
  );

  body.append(
    el(
      'div',
      { class: 'card' },
      el('div', { class: 'card-title' }, 'はじめからやり直す'),
      el('div', { class: 'card-desc' }, '今の記録は消えます。先に合言葉を控えておいてください。'),
      el(
        'button',
        {
          class: 'btn danger',
          onclick: () => {
            if (!confirm('本当に最初からやり直しますか？ 今の記録は消えます。')) return;
            Save.clear();
            state = null;
            lastResult = null;
            render();
          },
        },
        '記録を消す',
      ),
    ),
  );

  body.append(
    el(
      'div',
      { class: 'card' },
      el('div', { class: 'card-title' }, '素材図鑑'),
      ...MATERIALS.map((m) =>
        row(m.name, `${num(s.materials[m.id] ?? 0)} 個　（${num(MATERIAL_MAP.get(m.id)?.price ?? 0)} G）`),
      ),
    ),
  );

  return body;
}

function row(label: string, value: string): HTMLElement {
  return el(
    'div',
    { class: 'row' },
    el('div', { class: 'row-main muted' }, label),
    el('div', {}, value),
  );
}
