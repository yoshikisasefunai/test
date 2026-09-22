import type { ItemDef } from '../types';

export const ITEMS: ItemDef[] = [
  // --- 武器 ---
  { id: 'w_branch', name: '削った枝', slot: 'weapon', price: 0, reqLevel: 1, bonus: { atk: 2 }, desc: '最初から持っている頼りない棒。' },
  { id: 'w_hatchet', name: '狩人の手斧', slot: 'weapon', price: 120, reqLevel: 2, bonus: { atk: 6 }, desc: '実用一点張りの小振りな斧。' },
  { id: 'w_spear', name: '細身の槍', slot: 'weapon', price: 420, reqLevel: 5, bonus: { atk: 13, spd: 2 }, desc: '間合いを取って刺す。' },
  { id: 'w_saber', name: '磨かれた曲刀', slot: 'weapon', price: 1250, reqLevel: 9, bonus: { atk: 24, spd: 3 }, desc: '振り抜きが軽い。' },
  { id: 'w_glaive', name: '燐光のグレイブ', slot: 'weapon', price: 3400, reqLevel: 14, bonus: { atk: 42, spd: 4, luk: 2 }, desc: '刃が薄く光を帯びる。' },
  { id: 'w_relic', name: '刻印の大剣', slot: 'weapon', price: 9000, reqLevel: 20, bonus: { atk: 70, spd: 3, luk: 4 }, desc: '持ち主を選ぶと言われる。' },

  // --- 防具 ---
  { id: 'a_cloth', name: '擦り切れた外套', slot: 'armor', price: 0, reqLevel: 1, bonus: { def: 1, hp: 5 }, desc: '風はしのげる。' },
  { id: 'a_leather', name: '鞣し革の胴着', slot: 'armor', price: 150, reqLevel: 2, bonus: { def: 5, hp: 18 }, desc: '動きを邪魔しない。' },
  { id: 'a_scale', name: '鱗綴じの鎧', slot: 'armor', price: 500, reqLevel: 5, bonus: { def: 11, hp: 45 }, desc: '重いが硬い。' },
  { id: 'a_plate', name: '打ち出しの板金', slot: 'armor', price: 1500, reqLevel: 9, bonus: { def: 20, hp: 90, spd: -1 }, desc: '守りに全てを寄せた造り。' },
  { id: 'a_resin', name: '樹脂塗りの重鎧', slot: 'armor', price: 3900, reqLevel: 14, bonus: { def: 34, hp: 160 }, desc: '衝撃を樹脂が吸う。' },
  { id: 'a_sigil', name: '刻印の護鎧', slot: 'armor', price: 9800, reqLevel: 20, bonus: { def: 55, hp: 280 }, desc: '古い文字が薄く浮かぶ。' },

  // --- 装飾 ---
  { id: 'c_none', name: '麻の紐', slot: 'charm', price: 0, reqLevel: 1, bonus: {}, desc: 'ただの紐。' },
  { id: 'c_bead', name: '木の数珠', slot: 'charm', price: 90, reqLevel: 2, bonus: { luk: 3 }, desc: '気休め程度に運が向く。' },
  { id: 'c_feather', name: '風切り羽根', slot: 'charm', price: 380, reqLevel: 5, bonus: { spd: 6 }, desc: '足取りが軽くなる。' },
  { id: 'c_stone', name: '静穏の石', slot: 'charm', price: 1100, reqLevel: 9, bonus: { hp: 70, def: 4 }, desc: '握ると呼吸が整う。' },
  { id: 'c_plume', name: '燐光の護符', slot: 'charm', price: 3000, reqLevel: 14, bonus: { luk: 10, spd: 5 }, desc: '暗がりでほのかに光る。' },
  { id: 'c_core', name: '静かな核の首飾り', slot: 'charm', price: 8200, reqLevel: 20, bonus: { atk: 14, luk: 14, spd: 6 }, desc: '鼓動に合わせて脈打つ。' },
];

export const ITEM_MAP = new Map(ITEMS.map((i) => [i.id, i]));

export const STARTER_ITEMS = ['w_branch', 'a_cloth', 'c_none'];
