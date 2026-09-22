import type { MaterialDef } from '../types';

export const MATERIALS: MaterialDef[] = [
  { id: 'mat_fang', name: '欠けた牙', price: 8 },
  { id: 'mat_hide', name: '粗い毛皮', price: 14 },
  { id: 'mat_shard', name: '曇った欠片', price: 26 },
  { id: 'mat_resin', name: '樹脂の粒', price: 42 },
  { id: 'mat_plume', name: '燐光の羽根', price: 78 },
  { id: 'mat_core', name: '静かな核', price: 140 },
  { id: 'mat_sigil', name: '古い刻印', price: 260 },
];

export const MATERIAL_MAP = new Map(MATERIALS.map((m) => [m.id, m]));
