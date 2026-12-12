import { expect, test } from "vitest";
import { overlapping, separate, snap, startOf } from "@/mapLayout";

test("a topic with points starts at the median of its points", () => {
  expect(startOf([0.1, 0.9, 0.3], [0.2, 0.4, 0.8], 0, 3)).toEqual({ x: 0.3, y: 0.4 });
});

test("topics without points start on distinct spots inside the map, not on one row", () => {
  const starts = Array.from({ length: 20 }, (_, index) => startOf([], [], index, 20));
  const spots = new Set(starts.map(({ x, y }) => `${x.toFixed(3)},${y.toFixed(3)}`));
  expect(spots.size).toBe(20);
  for (const { x, y } of starts) {
    expect(x).toBeGreaterThan(0.05);
    expect(x).toBeLessThan(0.95);
    expect(y).toBeGreaterThan(0.05);
    expect(y).toBeLessThan(0.95);
  }
  expect(new Set(starts.map(({ y }) => y.toFixed(2))).size).toBeGreaterThan(10);
});

test("the last pass leaves no two name boxes overlapping when the map has room", () => {
  const names = Array.from({ length: 20 }, (_, index) => ({ x: 500 + (index % 3), y: 400 + (index % 2) }));
  separate(names, 200, 120, { left: 100, right: 900, top: 60, bottom: 1000 });
  for (const [i, a] of names.entries()) for (const b of names.slice(i + 1)) {
    expect(Math.abs(a.x - b.x) >= 200 || Math.abs(a.y - b.y) >= 120).toBe(true);
  }
  for (const { x, y } of names) {
    expect(x).toBeGreaterThanOrEqual(100);
    expect(x).toBeLessThanOrEqual(900);
    expect(y).toBeGreaterThanOrEqual(60);
    expect(y).toBeLessThanOrEqual(1000);
  }
});

test("names that do not overlap stay where they are", () => {
  const names = [{ x: 100, y: 100 }, { x: 400, y: 100 }];
  separate(names, 200, 120, { left: 0, right: 1000, top: 0, bottom: 1000 });
  expect(names).toEqual([{ x: 100, y: 100 }, { x: 400, y: 100 }]);
});

test("the grid fallback parts every name and keeps them inside the map", () => {
  const names = Array.from({ length: 20 }, (_, index) => ({ x: 400 + (index % 4) * 30, y: 300 + (index % 5) * 20 }));
  const bounds = { left: 100, right: 1000, top: 80, bottom: 1100 };
  expect(overlapping(names, 220, 160)).toBe(true);
  snap(names, 220, 160, bounds);
  expect(overlapping(names, 220, 160)).toBe(false);
  for (const { x, y } of names) {
    expect(x).toBeGreaterThanOrEqual(100);
    expect(x).toBeLessThanOrEqual(1000);
    expect(y).toBeGreaterThanOrEqual(80);
    expect(y).toBeLessThanOrEqual(1100);
  }
});

test("the grid fallback never packs cells closer than a box, even when the bounds are too short", () => {
  const names = Array.from({ length: 40 }, (_, index) => ({ x: 450, y: 300 + index }));
  const bounds = { left: 0, right: 900, top: 0, bottom: 424 };
  snap(names, 122, 122, bounds);
  expect(overlapping(names, 122, 122)).toBe(false);
});
