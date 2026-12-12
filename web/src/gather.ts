interface Place {
  x: number;
  y: number;
}

const LOYALTY = 0.05;
const JUMP = 6;
const ROUNDS = 20;
const between = (a: Place, b: Place) => Math.hypot(a.x - b.x, a.y - b.y);

function reach(places: Place[]): number {
  const gaps = places.map((place) => between(place, places[0]));
  const left = new Set(places.keys());
  let total = 0;
  while (left.size) {
    const next = [...left].reduce((best, index) => (gaps[index] < gaps[best] ? index : best));
    total += gaps[next] ** JUMP;
    left.delete(next);
    for (const index of left) gaps[index] = Math.min(gaps[index], between(places[index], places[next]));
  }
  return total;
}

export function gather(places: Place[], groups: unknown[]): Place[] {
  const near = places.map((place) => Math.min(...places.filter((other) => other !== place).map((other) => between(place, other))));
  const unit = near.reduce((sum, gap) => sum + gap, 0) / near.length || 1;
  const start = places.map(({ x, y }) => ({ x: x / unit, y: y / unit }));
  const result = [...start];
  const members = new Map([...new Set(groups)].map((group) => [group, groups.flatMap((other, index) => (other === group ? [index] : []))]));
  const cost = (pair: number[]) => [...new Set(pair.map((index) => groups[index]))].reduce<number>((sum, group) => sum + reach(members.get(group)!.map((index) => result[index])), 0)
    + LOYALTY * pair.reduce((sum, index) => sum + between(result[index], start[index]), 0);
  const swap = (a: number, b: number) => { [result[a], result[b]] = [result[b], result[a]]; };

  for (let round = 0, moved = true; moved && round < ROUNDS; round++) {
    moved = false;
    for (let a = 0; a < result.length; a++) for (let b = a + 1; b < result.length; b++) {
      if (groups[a] === groups[b]) continue;
      const before = cost([a, b]);
      swap(a, b);
      if (cost([a, b]) < before - 1e-6) moved = true;
      else swap(a, b);
    }
  }
  return result.map((place) => places[start.indexOf(place)]);
}
