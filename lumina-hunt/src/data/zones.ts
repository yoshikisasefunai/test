import type { ZoneDef } from '../types';

export const ZONES: ZoneDef[] = [
  { id: 'z_burrow', name: '崩れた坑道',   desc: '街のすぐ裏。小物しか出ないが安全。',           reqLevel: 1,  encounters: 3, monsterIds: ['m_mole', 'm_hare'] },
  { id: 'z_thicket', name: '朝靄の藪',     desc: '見通しが悪く、突進してくる獣が多い。',         reqLevel: 3,  encounters: 3, monsterIds: ['m_hare', 'm_boar'] },
  { id: 'z_ridge',  name: '風喰いの岩稜',  desc: '硬い皮膚の生き物が日を浴びている。',           reqLevel: 5,  encounters: 4, monsterIds: ['m_boar', 'm_lizard'] },
  { id: 'z_grove',  name: '燐光の森',      desc: '夜でも薄明るい。羽虫が光を曳いて飛ぶ。',       reqLevel: 8,  encounters: 4, monsterIds: ['m_lizard', 'm_moth', 'm_sap'] },
  { id: 'z_hollow', name: '樹脂の窪地',    desc: '足を取られる。動きの鈍い大物が沈んでいる。',   reqLevel: 11, encounters: 4, monsterIds: ['m_sap', 'm_owl'] },
  { id: 'z_ruin',   name: '抜け殻の遺構',  desc: '誰かが住んでいた形だけが残っている。',         reqLevel: 15, encounters: 5, monsterIds: ['m_owl', 'm_husk'] },
  { id: 'z_shrine', name: '沈黙の祭壇',    desc: '踏み込む者を番人が測る。',                     reqLevel: 19, encounters: 5, monsterIds: ['m_husk', 'm_warden'] },
  { id: 'z_echo',   name: '刻印の谺',      desc: '同じ音が返ってこない場所。',                   reqLevel: 24, encounters: 5, monsterIds: ['m_warden', 'm_echo'] },
];

export const ZONE_MAP = new Map(ZONES.map((z) => [z.id, z]));
