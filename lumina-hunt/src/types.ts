export type StatKey = 'hp' | 'atk' | 'def' | 'spd' | 'luk';

export type Stats = Record<StatKey, number>;

export type EquipSlot = 'weapon' | 'armor' | 'charm';

export interface ItemDef {
  id: string;
  name: string;
  slot: EquipSlot;
  price: number;
  /** 必要レベル */
  reqLevel: number;
  bonus: Partial<Stats>;
  desc: string;
}

export interface MaterialDef {
  id: string;
  name: string;
  price: number;
}

export interface DropDef {
  materialId: string;
  /** 0..1 */
  rate: number;
  max: number;
}

export interface MonsterDef {
  id: string;
  name: string;
  level: number;
  stats: Stats;
  exp: number;
  gold: number;
  drops: DropDef[];
}

export interface ZoneDef {
  id: string;
  name: string;
  desc: string;
  reqLevel: number;
  monsterIds: string[];
  /** 1回の遠征で遭遇する敵の数 */
  encounters: number;
}

export type OmenId = 'none' | 'harvest' | 'ward' | 'frenzy' | 'famine' | 'fortune';

export interface OmenDef {
  id: OmenId;
  name: string;
  desc: string;
  expMul: number;
  goldMul: number;
  dropMul: number;
  playerAtkMul: number;
  playerDefMul: number;
}

export interface GameState {
  version: number;
  name: string;
  level: number;
  exp: number;
  gold: number;
  /** 未割り振りのステータスポイント */
  points: number;
  base: Stats;
  equipped: Record<EquipSlot, string | null>;
  owned: string[];
  materials: Record<string, number>;
  /** 狩場ID -> 連続遠征回数（飽きカウンタ） */
  fatigue: Record<string, number>;
  /** 直近に遠征した狩場 */
  lastZone: string | null;
  omen: OmenId;
  /** 通算遠征回数 */
  expeditions: number;
  createdAt: number;
}
