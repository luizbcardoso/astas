export interface Bubble { radius: number; group: string }
export type Placed<T extends Bubble = Bubble> = T & { x: number; y: number }
interface Space { near: number; apart: number; edge: number }

const SLACK = 1e-6;
const STEPS = 14;
const TOUCH = 1;
const ALONE = 200;
const TASTES = [0.6, 1, 1.3, 1.6];

function nearest<T extends Bubble>(bubble: T, placed: Placed<T>[], height: number, { near, apart, edge }: Space): Placed<T> | undefined {
  const [low, high] = [bubble.radius + edge, height - bubble.radius - edge];
  if (high < low) return undefined;
  const space = (other: Bubble) => other.radius + bubble.radius + (other.group === bubble.group ? near : apart);
  const spots = [{ x: low, y: low }, { x: low, y: high }];
  placed.forEach((a, index) => {
    const reach = space(a);
    for (const y of [low, high]) if (Math.abs(y - a.y) <= reach) spots.push({ x: a.x + Math.sqrt(reach ** 2 - (y - a.y) ** 2), y });
    if (Math.abs(low - a.x) <= reach) for (const side of [-1, 1]) spots.push({ x: low, y: a.y + side * Math.sqrt(reach ** 2 - (low - a.x) ** 2) });
    for (const b of placed.slice(index + 1)) {
      const other = space(b);
      const [dx, dy] = [b.x - a.x, b.y - a.y];
      const distance = Math.hypot(dx, dy);
      if (distance > reach + other) continue;
      const along = (reach ** 2 - other ** 2 + distance ** 2) / (2 * distance);
      const off = Math.sqrt(Math.max(reach ** 2 - along ** 2, 0));
      for (const side of [-1, 1]) spots.push({ x: a.x + (along * dx - side * off * dy) / distance, y: a.y + (along * dy + side * off * dx) / distance });
    }
  });
  const free = spots.filter(({ x, y }) => x >= low - SLACK && y >= low - SLACK && y <= high + SLACK
    && placed.every((other) => Math.hypot(x - other.x, y - other.y) >= space(other) - SLACK));
  const family = placed.filter((other) => other.group === bubble.group);
  const cost = ({ x, y }: { x: number; y: number }) => x + (family.length && !family.some((other) => Math.hypot(x - other.x, y - other.y) < space(other) + TOUCH) ? ALONE : 0);
  return { ...bubble, ...free.reduce((best, spot) => (cost(spot) < cost(best) ? spot : best)) };
}

function fill<T extends Bubble>(bubbles: T[], height: number, space: Space, taste: number): Placed<T>[] | undefined {
  const placed: Placed<T>[] = [];
  for (const group of new Set(bubbles.map((bubble) => bubble.group))) {
    const left = bubbles.filter((bubble) => bubble.group === group);
    while (left.length) {
      const options = left.map((bubble) => nearest(bubble, placed, height, space));
      if (options.includes(undefined)) return undefined;
      const start = (place: Placed) => place.x - taste * place.radius;
      const index = options.reduce((best, option, at) => (start(option!) < start(options[best]!) ? at : best), 0);
      placed.push(options[index]!);
      left.splice(index, 1);
    }
  }
  return placed;
}

export function pack<T extends Bubble>(bubbles: T[], width: number, space: Space): { places: Placed<T>[]; height: number } {
  if (!bubbles.length) return { places: [], height: 0 };
  const right = (places: Placed[]) => Math.max(...places.map(({ x, radius }) => x + radius)) + space.edge;
  const tallest = 2 * Math.max(...bubbles.map(({ radius }) => radius)) + 2 * space.edge;
  const column = bubbles.reduce((sum, { radius }) => sum + 2 * radius + space.apart, 2 * space.edge);
  return TASTES.map((taste) => {
    let [low, height] = [tallest, column];
    let places = fill(bubbles, height, space, taste)!;
    for (let step = 0; step < STEPS; step++) {
      const middle = (low + height) / 2;
      const next = fill(bubbles, middle, space, taste);
      if (next && right(next) <= width) [height, places] = [middle, next];
      else low = middle;
    }
    const spare = Math.max(width - right(places), 0) / 2;
    return { places: places.map((place) => ({ ...place, x: place.x + spare })), height };
  }).reduce((best, option) => (option.height < best.height ? option : best));
}
