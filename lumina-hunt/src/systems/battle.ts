import type { GameState, MonsterDef, OmenDef, Stats } from '../types';
import { MONSTER_MAP } from '../data/monsters';
import { ZONE_MAP } from '../data/zones';
import { OMEN_MAP, rollOmen } from '../data/omens';
import { MATERIAL_MAP } from '../data/materials';
import { addMaterial, applyFatigue, fatigueMultiplier, gainExp, totalStats } from './progression';
import { makeRng, pick, randomSeed } from './rng';

export type LogKind = 'info' | 'player' | 'enemy' | 'crit' | 'reward' | 'bad' | 'good';

export interface LogLine {
  kind: LogKind;
  text: string;
}

export interface ExpeditionResult {
  ok: boolean;
  /** 力尽きて撤退したか */
  retreated: boolean;
  zoneName: string;
  omen: OmenDef;
  exp: number;
  gold: number;
  materials: { name: string; count: number }[];
  levels: number;
  pointsGained: number;
  hpLeft: number;
  hpMax: number;
  fatigueMul: number;
  log: LogLine[];
  reason?: string;
}

function damage(atk: number, def: number, rand: () => number): { dmg: number; crit: boolean } {
  const variance = 0.85 + rand() * 0.3;
  const raw = atk * variance - def * 0.55;
  return { dmg: Math.max(1, Math.round(raw)), crit: false };
}

function critChance(luk: number): number {
  return Math.min(0.45, 0.03 + luk * 0.006);
}

function escapeChance(playerSpd: number, enemySpd: number): number {
  return Math.min(0.35, Math.max(0, (enemySpd - playerSpd) * 0.01));
}

/**
 * 1回の遠征をまるごとシミュレートする。
 * 成功時は state を直接更新する（経験値・路銀・素材・飽み）。
 */
export function runExpedition(state: GameState, zoneId: string, seed = randomSeed()): ExpeditionResult {
  const zone = ZONE_MAP.get(zoneId);
  const empty: ExpeditionResult = {
    ok: false, retreated: false, zoneName: '', omen: OMEN_MAP.get('none')!,
    exp: 0, gold: 0, materials: [], levels: 0, pointsGained: 0,
    hpLeft: 0, hpMax: 0, fatigueMul: 1, log: [],
  };
  if (!zone) return { ...empty, reason: '狩場が見つかりません' };
  if (state.level < zone.reqLevel) {
    return { ...empty, zoneName: zone.name, reason: `レベル${zone.reqLevel}から入れます` };
  }

  const rand = makeRng(seed);
  const omenId = rollOmen(rand);
  const omen = OMEN_MAP.get(omenId) ?? OMEN_MAP.get('none')!;
  state.omen = omenId;

  const stats: Stats = totalStats(state);
  const atk = stats.atk * omen.playerAtkMul;
  const def = stats.def * omen.playerDefMul;
  const hpMax = stats.hp;
  let hp = hpMax;

  const log: LogLine[] = [];
  log.push({ kind: 'info', text: `${zone.name} へ向かった。` });
  if (omenId !== 'none') {
    log.push({ kind: omen.expMul >= 1 && omen.goldMul >= 1 ? 'good' : 'bad', text: `祭壇に【${omen.name}】が出ている。${omen.desc}` });
  }

  const fatigueMul = fatigueMultiplier(state.fatigue[zoneId] ?? 0);

  let rawExp = 0;
  let rawGold = 0;
  const mats: Record<string, number> = {};
  let retreated = false;

  for (let i = 0; i < zone.encounters; i++) {
    const monster = MONSTER_MAP.get(pick(rand, zone.monsterIds));
    if (!monster) continue;

    const result = fight(monster, { atk, def, spd: stats.spd, luk: stats.luk }, hp, rand, log);
    hp = result.hp;

    if (!result.won) {
      retreated = true;
      log.push({ kind: 'bad', text: `立っていられない。${zone.name}から引き返した。` });
      break;
    }

    rawExp += monster.exp;
    rawGold += monster.gold;
    for (const drop of monster.drops) {
      if (rand() >= Math.min(0.95, drop.rate * omen.dropMul)) continue;
      const n = 1 + Math.floor(rand() * drop.max);
      mats[drop.materialId] = (mats[drop.materialId] ?? 0) + n;
    }

    // 戦闘後の小休止
    hp = Math.min(hpMax, hp + Math.round(hpMax * 0.06));
  }

  const penalty = retreated ? 0.5 : 1;
  const exp = Math.round(rawExp * omen.expMul * fatigueMul * penalty);
  const gold = Math.round(rawGold * omen.goldMul * penalty);

  state.gold += gold;
  const lv = gainExp(state, exp);
  const materials: { name: string; count: number }[] = [];
  for (const [id, count] of Object.entries(mats)) {
    const kept = retreated ? Math.floor(count / 2) : count;
    if (kept <= 0) continue;
    addMaterial(state, id, kept);
    materials.push({ name: MATERIAL_MAP.get(id)?.name ?? id, count: kept });
  }
  applyFatigue(state, zoneId);
  state.expeditions += 1;

  log.push({ kind: 'reward', text: `経験値 +${exp} / 路銀 +${gold}` });
  if (fatigueMul < 1) {
    log.push({ kind: 'bad', text: `同じ狩場に通いすぎている。経験値 ${Math.round(fatigueMul * 100)}%。` });
  }
  for (const m of materials) log.push({ kind: 'reward', text: `${m.name} ×${m.count}` });
  if (lv.levels > 0) {
    log.push({ kind: 'good', text: `レベルが ${lv.levels} 上がった。割り振りポイント +${lv.pointsGained}` });
  }

  return {
    ok: true, retreated, zoneName: zone.name, omen,
    exp, gold, materials, levels: lv.levels, pointsGained: lv.pointsGained,
    hpLeft: Math.max(0, hp), hpMax, fatigueMul, log,
  };
}

interface Fighter {
  atk: number;
  def: number;
  spd: number;
  luk: number;
}

function fight(
  monster: MonsterDef,
  player: Fighter,
  startHp: number,
  rand: () => number,
  log: LogLine[],
): { won: boolean; hp: number } {
  let hp = startHp;
  let ehp = monster.stats.hp;
  log.push({ kind: 'info', text: `${monster.name}（Lv${monster.level}）が現れた。` });

  const playerFirst = player.spd >= monster.stats.spd || rand() < 0.35;
  const MAX_TURNS = 60;

  for (let turn = 0; turn < MAX_TURNS; turn++) {
    const order = playerFirst ? ['p', 'e'] : ['e', 'p'];
    for (const side of order) {
      if (side === 'p') {
        const crit = rand() < critChance(player.luk);
        const { dmg } = damage(player.atk * (crit ? 1.8 : 1), monster.stats.def, rand);
        ehp -= dmg;
        const prefix = crit ? '会心の一撃！ ' : '';
        log.push({ kind: crit ? 'crit' : 'player', text: `${prefix}${monster.name}に ${dmg} のダメージ` });
        if (ehp <= 0) {
          log.push({ kind: 'good', text: `${monster.name}を仕留めた。` });
          return { won: true, hp };
        }
      } else {
        if (rand() < escapeChance(player.spd, monster.stats.spd)) {
          log.push({ kind: 'info', text: `${monster.name}の攻撃をかわした。` });
          continue;
        }
        const { dmg } = damage(monster.stats.atk, player.def, rand);
        hp -= dmg;
        log.push({ kind: 'enemy', text: `${monster.name}の攻撃。${dmg} のダメージを受けた（残り ${Math.max(0, hp)}）` });
        if (hp <= 0) return { won: false, hp: 0 };
      }
    }
  }

  log.push({ kind: 'bad', text: `決着がつかず、${monster.name}はどこかへ去った。` });
  return { won: true, hp };
}
