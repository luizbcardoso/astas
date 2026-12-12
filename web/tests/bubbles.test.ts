import { expect, it } from "vitest";
import { pack } from "../src/bubbles";

const bubbles = Array.from({ length: 22 }, (_, i) => ({ radius: 140 - 3 * i, group: ["a", "b", "c"][i % 3] }));

it.each([1216, 928, 700])("keeps every bubble apart and inside a width of %i", (width) => {
  const { places, height } = pack(bubbles, width, { near: 6, apart: 36, edge: 16 });
  expect(places).toHaveLength(22);
  for (const [i, a] of places.entries()) {
    expect(a.x - a.radius).toBeGreaterThanOrEqual(0);
    expect(a.x + a.radius).toBeLessThanOrEqual(width);
    expect(a.y + a.radius).toBeLessThanOrEqual(height);
    for (const b of places.slice(i + 1)) expect(Math.hypot(a.x - b.x, a.y - b.y)).toBeGreaterThan(a.radius + b.radius);
  }
});
