import { describe, expect, it } from "vitest";
import { contour } from "../src/contour";

const radii = (path: string) => [...path.matchAll(/A(\S+)/g)].map(([, radius]) => Number(radius)).sort((a, b) => a - b);
const loops = (path: string) => path.split("M").length - 1;

describe("contour", () => {
  it("follows a lone circle at the same distance all around", () => {
    expect(radii(contour([{ x: 0, y: 0, radius: 50 }], 10, 40))).toEqual([60, 60]);
  });

  it("joins two circles with the same curve on both sides", () => {
    const path = contour([{ x: 0, y: 0, radius: 50 }, { x: 125, y: 0, radius: 70 }], 10, 40);
    expect(loops(path)).toBe(1);
    expect(radii(path)).toEqual([40, 40, 60, 80]);
  });

  it("leaves no hole inside a ring and keeps distant circles apart", () => {
    const ring = Array.from({ length: 8 }, (_, i) => ({ x: 140 * Math.cos((i * Math.PI) / 4), y: 140 * Math.sin((i * Math.PI) / 4), radius: 50 }));
    expect(loops(contour(ring, 5, 10))).toBe(1);
    expect(loops(contour([...ring, { x: 900, y: 0, radius: 50 }], 5, 10))).toBe(2);
  });
});
