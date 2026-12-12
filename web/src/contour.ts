type Xy = [number, number];
export type Field = (x: number, y: number) => number;

export const circle = (cx: number, cy: number, r: number): Field => (x, y) => Math.hypot(x - cx, y - cy) - r;

export const box = (cx: number, cy: number, halfWidth: number, halfHeight: number, r: number): Field => (x, y) => {
  const [dx, dy] = [Math.abs(x - cx) - halfWidth + r, Math.abs(y - cy) - halfHeight + r];
  return Math.hypot(Math.max(dx, 0), Math.max(dy, 0)) + Math.min(Math.max(dx, dy), 0) - r;
};

export const join = (shapes: Field[], soft: number): Field => (x, y) => -soft * Math.log(shapes.reduce((sum, shape) => sum + Math.exp(-shape(x, y) / soft), 1e-300));

export const meet = (shapes: Field[], soft: number): Field => {
  const outside = join(shapes.map((shape): Field => (x, y) => -shape(x, y)), soft);
  return (x, y) => -outside(x, y);
};

const STEP = 8;
const at = (index: number) => (index - 0.5) * STEP;
const last = (side: number) => Math.ceil(side / STEP);

export function once(field: Field): Field {
  const seen: number[][] = [];
  return (x, y) => {
    const row = (seen[y / STEP + 0.5] ??= []);
    return (row[x / STEP + 0.5] ??= field(x, y));
  };
}

const INLAND = 5;

export function fill(field: Field, width: number, height: number): Field {
  const steps: number[][] = [];
  const around = ([column, row]: Xy): Xy[] => [[column + 1, row], [column - 1, row], [column, row + 1], [column, row - 1]];
  const reach = (places: Xy[], step: number) => places.filter(([column, row]) => {
    if (column < 1 || row < 1 || column > last(width) || row > last(height) || steps[row]?.[column] !== undefined) return false;
    if (!step && field(at(column), at(row)) < 0) return false;
    (steps[row] ??= [])[column] = step;
    return true;
  });
  let edge: Xy[] = [];
  for (let next = reach([[1, 1]], 0); next.length; next = reach(next.flatMap(around), 0)) edge.push(...next);
  for (let step = 1; step < INLAND; step++) edge = reach(edge.flatMap(around), step);
  return (x, y) => {
    const step = steps[y / STEP + 0.5]?.[x / STEP + 0.5] ?? INLAND;
    const value = field(x, y);
    return step === 0 || (step < INLAND && value < 0) ? value : Math.min(value, -step * STEP);
  };
}

export function contour(field: Field, width: number, height: number): string {
  const [columns, rows] = [last(width) + 1, last(height) + 1];
  const values = Array.from({ length: rows + 1 }, (_, row) => Array.from({ length: columns + 1 }, (_, column) =>
    (row && column && row < rows && column < columns ? field(at(column), at(row)) : 1e3)));
  const steps = new Map<string, { to: string; at: Xy }>();
  for (let row = 0; row < rows; row++) {
    for (let column = 0; column < columns; column++) {
      const corners: Xy[] = [[column, row], [column + 1, row], [column + 1, row + 1], [column, row + 1]];
      const inside = corners.map(([x, y]) => values[y][x] < 0);
      const name = (side: number) => [`h${column},${row}`, `v${column + 1},${row}`, `h${column},${row + 1}`, `v${column},${row}`][side];
      for (let side = 0; side < 4; side++) {
        if (!inside[side] || inside[(side + 1) % 4]) continue;
        const entry = [1, 2, 3].map((n) => (side + n) % 4).find((other) => !inside[other] && inside[(other + 1) % 4])!;
        const [a, b] = [corners[side], corners[(side + 1) % 4]];
        const part = values[a[1]][a[0]] / (values[a[1]][a[0]] - values[b[1]][b[0]]);
        steps.set(name(side), { to: name(entry), at: [at(a[0] + (b[0] - a[0]) * part), at(a[1] + (b[1] - a[1]) * part)] });
      }
    }
  }
  let path = "";
  const text = ([x, y]: Xy) => `${x.toFixed(1)} ${y.toFixed(1)}`;
  while (steps.size) {
    const loop: Xy[] = [];
    let key = steps.keys().next().value as string;
    for (let found = steps.get(key); found; found = steps.get(key)) {
      steps.delete(key);
      loop.push(found.at);
      key = found.to;
    }
    const half = (i: number): Xy => {
      const [a, b] = [loop[i % loop.length], loop[(i + 1) % loop.length]];
      return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    };
    path += `M${text(half(0))}${loop.map((_, i) => `Q${text(loop[(i + 1) % loop.length])} ${text(half(i + 1))}`).join("")}Z`;
  }
  return path;
}
