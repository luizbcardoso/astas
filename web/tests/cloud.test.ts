import { describe, expect, it, test } from "vitest";
import { cloud, frame, type Stamp } from "@/cloud";

const block = (width: number, height: number, hole = 0): Stamp => ({
  width, height,
  ink: Array.from({ length: width * height }, (_, index): [number, number] => [index % width, Math.floor(index / width)])
    .filter(([x, y]) => !(x >= 10 && x < 10 + hole && y >= 4 && y < 4 + hole)),
});

describe("cloud", () => {
  it("never puts ink over ink", () => {
    const stamps = [block(80, 24), block(60, 18), block(14, 50), block(40, 10), block(30, 8)];
    const cells = cloud(stamps, 1.8).flatMap((spot, index) => stamps[index].ink.map(([x, y]) => `${spot!.x + x},${spot!.y + y}`));
    expect(new Set(cells).size).toBe(cells.length);
  });

  it("lets a small word sit inside the hollow of a large one", () => {
    const [large, small] = cloud([block(40, 24, 16), block(4, 4)], 1);
    expect(small!.x).toBeGreaterThan(large!.x);
    expect(small!.x).toBeLessThan(large!.x + 40);
    expect(small!.y).toBeGreaterThan(large!.y);
    expect(small!.y).toBeLessThan(large!.y + 24);
  });

  it("leaves out a word that does not fit", () => {
    expect(cloud([block(1200, 10)], 1)).toEqual([undefined]);
  });
});

test("an empty cloud has no frame instead of an infinite one", () => {
  expect(frame([])).toBeUndefined();
  expect(frame([{ left: 10, top: 5, width: 40, height: 20 }, { left: 0, top: 30, width: 20, height: 10 }])).toEqual({ width: 50, box: "0 5 50 35" });
});
