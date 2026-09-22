/** mulberry32: 小さく高速な決定論的乱数。リプレイ・検証用にシードを保持できる。 */
export function makeRng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function randomSeed(): number {
  return (Math.random() * 0xffffffff) >>> 0;
}

export function pick<T>(rand: () => number, list: readonly T[]): T {
  const i = Math.min(Math.floor(rand() * list.length), list.length - 1);
  const v = list[i];
  if (v === undefined) throw new Error('pick() on empty list');
  return v;
}
