/** Where a topic's name starts on the map, in [0, 1]², before the names push each other apart.
 * The median of its works' points; a topic without points (no map computed yet) gets its own place on a sunflower
 * spiral around the middle, so that no two names start on the same spot. Names that start on one spot can only
 * push each other sideways, and end up in a single row. */
export function startOf(xs: number[], ys: number[], index: number, count: number): { x: number; y: number } {
  if (xs.length && ys.length) return { x: middle(xs), y: middle(ys) };
  const radius = 0.4 * Math.sqrt((index + 0.5) / Math.max(count, 1));
  const angle = index * Math.PI * (3 - Math.sqrt(5));
  return { x: 0.5 + radius * Math.cos(angle), y: 0.5 + radius * Math.sin(angle) };
}

function middle(values: number[]): number {
  return [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];
}

/** The last pass of the map: moves apart every two names whose boxes (`wide` × `tall`, centred on x, y) still
 * overlap, along the axis where they overlap least, and keeps them inside [left, right] × [top, bottom]. The forces
 * before it place the names near their works; this pass only guarantees that no name covers another. */
export function separate<T extends { x: number; y: number }>(names: T[], wide: number, tall: number,
  bounds: { left: number; right: number; top: number; bottom: number }, rounds = 300): T[] {
  for (let round = 0; round < rounds; round++) {
    let moved = false;
    names.forEach((a, i) => names.slice(i + 1).forEach((b) => {
      const [ox, oy] = [wide - Math.abs(b.x - a.x), tall - Math.abs(b.y - a.y)];
      if (ox <= 0 || oy <= 0) return;
      moved = true;
      const stepX = (ox / 2 + 0.5) * (b.x >= a.x ? 1 : -1);
      const stepY = (oy / 2 + 0.5) * (b.y >= a.y ? 1 : -1);
      const fitsX = inside(a.x - stepX, bounds.left, bounds.right) && inside(b.x + stepX, bounds.left, bounds.right);
      const fitsY = inside(a.y - stepY, bounds.top, bounds.bottom) && inside(b.y + stepY, bounds.top, bounds.bottom);
      if ((ox / wide < oy / tall && fitsX) || !fitsY) {
        a.x -= stepX;
        b.x += stepX;
      } else {
        a.y -= stepY;
        b.y += stepY;
      }
    }));
    for (const name of names) {
      name.x = Math.min(Math.max(name.x, bounds.left), bounds.right);
      name.y = Math.min(Math.max(name.y, bounds.top), bounds.bottom);
    }
    if (!moved) break;
  }
  return names;
}

const inside = (value: number, low: number, high: number) => value >= low && value <= high;
