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
  bounds: { left: number; right: number; top: number; bottom: number }, rounds = 1000): T[] {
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

/** Whether two of the names' boxes still overlap. */
export function overlapping(names: { x: number; y: number }[], wide: number, tall: number): boolean {
  return names.some((a, i) => names.slice(i + 1).some((b) => Math.abs(a.x - b.x) < wide - 0.5 && Math.abs(a.y - b.y) < tall - 0.5));
}

/** The fallback when pushing could not part every name: a grid of `wide` × `tall` cells inside the bounds, with room
 * for every name, and each name moved to the nearest free cell (the closest pairs first), so the map keeps its rough
 * layout and no name can cover another. If the bounds are too short, the last rows go below them. The cells ignore the
 * areas: a name may land among another area's names (only when pushing failed; the map height is sized to avoid it). */
export function snap<T extends { x: number; y: number }>(names: T[], wide: number, tall: number,
  bounds: { left: number; right: number; top: number; bottom: number }): T[] {
  const columns = Math.max(Math.floor((bounds.right - bounds.left) / wide) + 1, 1);
  const rows = Math.max(Math.floor((bounds.bottom - bounds.top) / tall) + 1, Math.ceil(names.length / columns));
  const step = (from: number, to: number, count: number) => (count > 1 ? (to - from) / (count - 1) : 0);
  // Cells never closer than a box: when the bounds are too short for every row, the last rows go below them
  const [dx, dy] = [step(bounds.left, bounds.right, columns), Math.max(step(bounds.top, bounds.bottom, rows), tall)];
  const cells = Array.from({ length: columns * rows }, (_, index) => ({
    x: columns > 1 ? bounds.left + (index % columns) * dx : (bounds.left + bounds.right) / 2,
    y: rows > 1 ? bounds.top + Math.floor(index / columns) * dy : (bounds.top + bounds.bottom) / 2,
  }));
  const pairs = names.flatMap((name, n) => cells.map((cell, c) => ({ n, c, distance: Math.hypot(name.x - cell.x, name.y - cell.y) })))
    .sort((a, b) => a.distance - b.distance);
  const [taken, placed] = [new Set<number>(), new Set<number>()];
  for (const { n, c } of pairs) {
    if (placed.has(n) || taken.has(c)) continue;
    Object.assign(names[n], cells[c]);
    placed.add(n);
    taken.add(c);
  }
  return names;
}
