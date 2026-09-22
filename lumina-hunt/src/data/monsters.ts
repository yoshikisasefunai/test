import type { MonsterDef } from '../types';

export const MONSTERS: MonsterDef[] = [
  { id: 'm_mole',   name: 'あなぐらモグラ', level: 1,  stats: { hp: 28,   atk: 5,   def: 1,   spd: 4,  luk: 1 },  exp: 6,    gold: 5,    drops: [{ materialId: 'mat_fang', rate: 0.6, max: 2 }] },
  { id: 'm_hare',   name: '灰色の野兎',     level: 2,  stats: { hp: 40,   atk: 8,   def: 2,   spd: 9,  luk: 3 },  exp: 10,   gold: 9,    drops: [{ materialId: 'mat_hide', rate: 0.45, max: 2 }, { materialId: 'mat_fang', rate: 0.5, max: 1 }] },
  { id: 'm_boar',   name: '藪荒らしの猪',   level: 4,  stats: { hp: 95,   atk: 15,  def: 6,   spd: 5,  luk: 2 },  exp: 24,   gold: 20,   drops: [{ materialId: 'mat_hide', rate: 0.7, max: 3 }] },
  { id: 'm_lizard', name: '岩肌トカゲ',     level: 6,  stats: { hp: 150,  atk: 22,  def: 14,  spd: 7,  luk: 3 },  exp: 44,   gold: 36,   drops: [{ materialId: 'mat_shard', rate: 0.5, max: 2 }, { materialId: 'mat_hide', rate: 0.4, max: 2 }] },
  { id: 'm_moth',   name: '燐光のガ',       level: 8,  stats: { hp: 190,  atk: 30,  def: 10,  spd: 18, luk: 9 },  exp: 70,   gold: 52,   drops: [{ materialId: 'mat_plume', rate: 0.35, max: 2 }, { materialId: 'mat_shard', rate: 0.5, max: 2 }] },
  { id: 'm_sap',    name: '歩く樹液塊',     level: 10, stats: { hp: 340,  atk: 38,  def: 24,  spd: 4,  luk: 2 },  exp: 105,  gold: 84,   drops: [{ materialId: 'mat_resin', rate: 0.6, max: 3 }] },
  { id: 'm_owl',    name: '無音のフクロウ', level: 13, stats: { hp: 380,  atk: 58,  def: 20,  spd: 26, luk: 14 }, exp: 165,  gold: 130,  drops: [{ materialId: 'mat_plume', rate: 0.55, max: 3 }, { materialId: 'mat_resin', rate: 0.4, max: 2 }] },
  { id: 'm_husk',   name: '抜け殻の巨人',   level: 16, stats: { hp: 720,  atk: 78,  def: 42,  spd: 8,  luk: 4 },  exp: 250,  gold: 205,  drops: [{ materialId: 'mat_core', rate: 0.45, max: 2 }, { materialId: 'mat_resin', rate: 0.5, max: 3 }] },
  { id: 'm_warden', name: '沈黙の番人',     level: 20, stats: { hp: 1100, atk: 110, def: 60,  spd: 18, luk: 10 }, exp: 420,  gold: 360,  drops: [{ materialId: 'mat_core', rate: 0.6, max: 3 }, { materialId: 'mat_sigil', rate: 0.2, max: 1 }] },
  { id: 'm_echo',   name: '刻印の残響',     level: 25, stats: { hp: 1900, atk: 165, def: 88,  spd: 30, luk: 20 }, exp: 760,  gold: 640,  drops: [{ materialId: 'mat_sigil', rate: 0.45, max: 2 }, { materialId: 'mat_core', rate: 0.6, max: 3 }] },
];

export const MONSTER_MAP = new Map(MONSTERS.map((m) => [m.id, m]));
