import { createState, totalStats, expToNext, buy, equip, STAT_ORDER } from '../src/systems/progression';
import { runExpedition } from '../src/systems/battle';
import { ZONES } from '../src/data/zones';
import { ITEMS } from '../src/data/items';
import { MATERIAL_MAP } from '../src/data/materials';
import { exportPassword, importPassword } from '../src/systems/save';

const s = createState('テスト狩人');
let retreats = 0;
const N = 300;

for (let i = 0; i < N; i++) {
  const open = ZONES.filter((z) => z.reqLevel <= s.level);
  const zone = open[Math.max(0, open.length - 1 - (i % 2))]!;
  const r = runExpedition(s, zone.id);
  if (!r.ok) { console.log('FAIL', r.reason); break; }
  if (r.retreated) retreats++;

  // 素材を全部売る
  for (const [id, n] of Object.entries(s.materials)) {
    s.gold += (MATERIAL_MAP.get(id)?.price ?? 0) * n;
    delete s.materials[id];
  }
  // 買えるうち一番高い装備を買って着る
  for (const item of [...ITEMS].sort((a, b) => b.price - a.price)) {
    if (buy(s, item.id).ok) { equip(s, item.id); break; }
  }
  // ポイントは体力:攻撃:防御 = 1:1:1
  let k = 0;
  while (s.points > 0) {
    const key = (['hp', 'atk', 'def'] as const)[k++ % 3]!;
    s.points--; s.base[key] += key === 'hp' ? 12 : 2;
  }

  if (i % 25 === 0) {
    const t = totalStats(s);
    console.log(`#${String(i).padStart(3)} Lv${String(s.level).padStart(2)} exp=${s.exp}/${expToNext(s.level)} gold=${String(s.gold).padStart(6)} hp=${t.hp} atk=${t.atk} def=${t.def} ${zone.name}${r.retreated ? ' [撤退]' : ''}`);
  }
}
const t = totalStats(s);
console.log('final', { lv: s.level, gold: s.gold, retreatRate: (retreats / N).toFixed(2), stats: STAT_ORDER.map((k) => `${k}:${t[k]}`).join(' ') });
console.log('equipped', s.equipped);

const pw = exportPassword(s);
const back = importPassword(pw);
console.log('password roundtrip:', back.ok && back.state.level === s.level, 'len=', pw.length);
