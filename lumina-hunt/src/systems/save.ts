import type { GameState } from '../types';
import { SAVE_VERSION, createState } from './progression';

const KEY = 'lumina-hunt.save.v1';

function toBase64Url(bytes: Uint8Array): string {
  let bin = '';
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function fromBase64Url(text: string): Uint8Array {
  const pad = text.replace(/-/g, '+').replace(/_/g, '/');
  const bin = atob(pad + '='.repeat((4 - (pad.length % 4)) % 4));
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function checksum(text: string): string {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0).toString(36).padStart(7, '0').slice(-7);
}

export function save(state: GameState): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch {
    // ストレージが使えない環境でもゲームは続行できる
  }
}

export function load(): GameState | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    return migrate(JSON.parse(raw) as GameState);
  } catch {
    return null;
  }
}

export function clear(): void {
  try {
    localStorage.removeItem(KEY);
  } catch {
    // noop
  }
}

/** 引き継ぎ用の合言葉を書き出す。 */
export function exportPassword(state: GameState): string {
  const body = toBase64Url(new TextEncoder().encode(JSON.stringify(state)));
  return `LH1-${checksum(body)}-${body}`;
}

export type ImportResult =
  | { ok: true; state: GameState }
  | { ok: false; reason: string };

export function importPassword(text: string): ImportResult {
  const trimmed = text.trim().replace(/\s+/g, '');
  const parts = trimmed.split('-');
  if (parts.length < 3 || parts[0] !== 'LH1') return { ok: false, reason: '合言葉の形式が違います' };
  const sum = parts[1] ?? '';
  const body = parts.slice(2).join('-');
  if (checksum(body) !== sum) return { ok: false, reason: '合言葉が壊れています（打ち間違い？）' };
  try {
    const parsed = JSON.parse(new TextDecoder().decode(fromBase64Url(body))) as GameState;
    return { ok: true, state: migrate(parsed) };
  } catch {
    return { ok: false, reason: '合言葉を読み取れませんでした' };
  }
}

/** 旧バージョンのセーブを現行の形に整える。 */
function migrate(raw: GameState): GameState {
  const fresh = createState(raw.name ?? '');
  const merged: GameState = {
    ...fresh,
    ...raw,
    base: { ...fresh.base, ...(raw.base ?? {}) },
    equipped: { ...fresh.equipped, ...(raw.equipped ?? {}) },
    materials: { ...(raw.materials ?? {}) },
    fatigue: { ...(raw.fatigue ?? {}) },
    owned: Array.from(new Set([...fresh.owned, ...(raw.owned ?? [])])),
    version: SAVE_VERSION,
  };
  return merged;
}
