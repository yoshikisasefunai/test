import type { OmenDef, OmenId } from '../types';

/** 祭壇の兆し。遠征ごとに切り替わり、その回の遠征全体に効果が乗る。 */
export const OMENS: OmenDef[] = [
  { id: 'none',    name: '兆しなし',   desc: '祭壇は沈黙している。',                     expMul: 1,    goldMul: 1,    dropMul: 1,    playerAtkMul: 1,    playerDefMul: 1 },
  { id: 'harvest', name: '実りの兆し', desc: '獲れる素材が増える。',                     expMul: 1,    goldMul: 1,    dropMul: 1.6,  playerAtkMul: 1,    playerDefMul: 1 },
  { id: 'ward',    name: '守りの兆し', desc: '受ける傷が浅い。だが実入りは減る。',       expMul: 1,    goldMul: 0.8,  dropMul: 1,    playerAtkMul: 1,    playerDefMul: 1.35 },
  { id: 'frenzy',  name: '猛りの兆し', desc: '攻めが通る代わりに、守りが疎かになる。',   expMul: 1.25, goldMul: 1,    dropMul: 1,    playerAtkMul: 1.4,  playerDefMul: 0.75 },
  { id: 'famine',  name: '飢えの兆し', desc: '実入りが乏しい。経験だけは残る。',         expMul: 1.3,  goldMul: 0.5,  dropMul: 0.6,  playerAtkMul: 1,    playerDefMul: 1 },
  { id: 'fortune', name: '幸運の兆し', desc: '路銀も素材もよく集まる。',                 expMul: 1,    goldMul: 1.7,  dropMul: 1.3,  playerAtkMul: 1,    playerDefMul: 1 },
];

export const OMEN_MAP = new Map<OmenId, OmenDef>(OMENS.map((o) => [o.id, o]));

/** 「兆しなし」を出やすくした抽選テーブル。 */
const TABLE: OmenId[] = [
  'none', 'none', 'none', 'none',
  'harvest', 'harvest',
  'ward', 'ward',
  'frenzy', 'frenzy',
  'famine',
  'fortune',
];

export function rollOmen(rand: () => number): OmenId {
  const i = Math.floor(rand() * TABLE.length);
  return TABLE[Math.min(i, TABLE.length - 1)] ?? 'none';
}
