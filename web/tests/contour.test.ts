import { expect, test } from "vitest";
import { circle, contour, fill, join } from "../src/contour";

const loops = (path: string) => path.split("M").filter(Boolean);
const places = (path: string) => [...path.matchAll(/(-?[\d.]+) (-?[\d.]+)/g)].map((match) => [Number(match[1]), Number(match[2])]);

test("the border of a circle is one closed curve on the circle", () => {
  const path = contour(circle(100, 80, 40), 200, 160);
  expect(loops(path)).toHaveLength(1);
  for (const [x, y] of places(path)) expect(Math.abs(Math.hypot(x - 100, y - 80) - 40)).toBeLessThan(1);
});

test("near shapes join and far ones stay apart", () => {
  expect(loops(contour(join([circle(60, 60, 30), circle(115, 60, 30)], 6), 300, 120))).toHaveLength(1);
  expect(loops(contour(join([circle(60, 60, 30), circle(220, 60, 30)], 6), 300, 120))).toHaveLength(2);
});

test("a ring of shapes is filled, and the sea around it stays sea", () => {
  const ring = join(Array.from({ length: 12 }, (_, i) => circle(150 + 80 * Math.cos((i * Math.PI) / 6), 150 + 80 * Math.sin((i * Math.PI) / 6), 25)), 6);
  expect(loops(contour(ring, 300, 300))).toHaveLength(2);
  expect(loops(contour(fill(ring, 300, 300), 300, 300))).toHaveLength(1);
});

test("a box of any size gets no strip of land at its far sides", () => {
  for (let extra = 0; extra < 8; extra++) expect(loops(contour(fill(circle(60, 60, 30), 200 + extra, 160 + extra), 200 + extra, 160 + extra))).toHaveLength(1);
});
