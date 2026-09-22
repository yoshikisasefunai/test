import type { EquipSlot, GameState, StatKey, Stats } from '../types';
import { ITEM_MAP, STARTER_ITEMS } from '../data/items';

export const STAT_LABELS: Record<StatKey, string> = {
  hp: '体力',
  atk: '攻撃',
  def: '防御',
  spd: '敏捷',
  luk: '幸運',
};

export const STAT_ORDER: StatKey[] = ['hp', 'atk', 'def', 'spd', 'luk'];

/** 1ポイント割り振ったときの上昇量。 */
export const STAT_STEP: Stats = { hp: 12, atk: 2, def: 2, spd: 1, luk: 1 };

export const MAX_LEVEL = 30;
export const POINTS_PER_LEVEL = 3;

export const SAVE_VERSION = 2;

/** 次のレベルに必要な累積経験値。 */
export function expToNext(level: number): number {
  if (level >= MAX_LEVEL) return Infinity;
  return Math.round(24 * Math.pow(level, 1.85) + 16 * level);
}

export function createState(name: string): GameState {
  return {
    version: SAVE_VERSION,
    name: name.trim().slice(0, 12) || '名もなき狩人',
    level: 1,
    exp: 0,
    gold: 60,
    points: 0,
    base: { hp: 60, atk: 8, def: 4, spd: 6, luk: 3 },
    equipped: { weapon: 'w_branch', armor: 'a_cloth', charm: 'c_none' },
    owned: [...STARTER_ITEMS],
    materials: {},
    fatigue: {},
    lastZone: null,
    omen: 'none',
    expeditions: 0,
    createdAt: Date.now(),
  };
}

/** 装備込みの最終ステータス。 */
export function totalStats(s: GameState): Stats {
  const out: Stats = { ...s.base };
  for (const slot of Object.keys(s.equipped) as EquipSlot[]) {
    const id = s.equipped[slot];
    if (!id) continue;
    const item = ITEM_MAP.get(id);
    if (!item) continue;
    for (const key of STAT_ORDER) {
      out[key] += item.bonus[key] ?? 0;
    }
  }
  for (const key of STAT_ORDER) {
    out[key] = Math.max(key === 'hp' ? 1 : 0, Math.round(out[key]));
  }
  return out;
}

export interface LevelUpResult {
  levels: number;
  pointsGained: number;
}

/** 経験値を加算し、上がったレベル数を返す。 */
export function gainExp(s: GameState, amount: number): LevelUpResult {
  s.exp += Math.max(0, Math.round(amount));
  let levels = 0;
  while (s.level < MAX_LEVEL) {
    const need = expToNext(s.level);
    if (s.exp < need) break;
    s.exp -= need;
    s.level += 1;
    levels += 1;
  }
  if (s.level >= MAX_LEVEL) s.exp = 0;
  const pointsGained = levels * POINTS_PER_LEVEL;
  s.points += pointsGained;
  return { levels, pointsGained };
}

export function spendPoint(s: GameState, key: StatKey): boolean {
  if (s.points <= 0) return false;
  s.points -= 1;
  s.base[key] += STAT_STEP[key];
  return true;
}

/**
 * 同じ狩場に通い続けると獲得経験値が逓減する（飽き）。
 * 狩場を替えると、その他の狩場の飽きは1ずつ回復する。
 */
export const FATIGUE_MAX = 8;

export function fatigueMultiplier(fatigue: number): number {
  const f = Math.min(Math.max(fatigue, 0), FATIGUE_MAX);
  return Math.max(0.2, Math.pow(0.82, f));
}

export function applyFatigue(s: GameState, zoneId: string): void {
  for (const id of Object.keys(s.fatigue)) {
    if (id === zoneId) continue;
    const v = (s.fatigue[id] ?? 0) - 1;
    if (v <= 0) delete s.fatigue[id];
    else s.fatigue[id] = v;
  }
  s.fatigue[zoneId] = Math.min(FATIGUE_MAX, (s.fatigue[zoneId] ?? 0) + 1);
  s.lastZone = zoneId;
}

export function addMaterial(s: GameState, id: string, count: number): void {
  if (count <= 0) return;
  s.materials[id] = (s.materials[id] ?? 0) + count;
}

export function equip(s: GameState, itemId: string): boolean {
  const item = ITEM_MAP.get(itemId);
  if (!item) return false;
  if (!s.owned.includes(itemId)) return false;
  if (s.level < item.reqLevel) return false;
  s.equipped[item.slot] = itemId;
  return true;
}

export function buy(s: GameState, itemId: string): { ok: boolean; reason?: string } {
  const item = ITEM_MAP.get(itemId);
  if (!item) return { ok: false, reason: '存在しない品です' };
  if (s.owned.includes(itemId)) return { ok: false, reason: 'すでに所持しています' };
  if (s.level < item.reqLevel) return { ok: false, reason: `レベル${item.reqLevel}から扱えます` };
  if (s.gold < item.price) return { ok: false, reason: '路銀が足りません' };
  s.gold -= item.price;
  s.owned.push(itemId);
  return { ok: true };
}
