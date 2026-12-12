export interface Stamp {
  width: number;
  height: number;
  ink: [number, number][];
}

const SIDE = 1000;
const TURN = 0.12;
const REACH = 0.55;

export function cloud(stamps: Stamp[], stretch: number) {
  const taken = new Uint8Array(SIDE * SIDE);
  return stamps.map(({ width, height, ink }) => {
    for (let angle = 0; angle * REACH < SIDE / 2; angle += TURN) {
      const x = Math.round(SIDE / 2 + angle * REACH * stretch * Math.cos(angle) - width / 2);
      const y = Math.round(SIDE / 2 + angle * REACH * Math.sin(angle) - height / 2);
      if (x < 0 || y < 0 || x + width > SIDE || y + height > SIDE) continue;
      if (ink.some(([column, row]) => taken[(y + row) * SIDE + x + column])) continue;
      for (const [column, row] of ink) taken[(y + row) * SIDE + x + column] = 1;
      return { x, y };
    }
    return undefined;
  });
}
