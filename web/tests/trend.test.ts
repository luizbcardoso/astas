import { expect, test } from "vitest";
import { change, drawable, relative } from "@/trend";

test("the change is the last share over the first", () => {
  expect(change([0.1, 0.2, 0.3])).toBeCloseTo(3);
});

test("a topic with no share in the first period and a share in the last one appeared, it is not missing data", () => {
  expect(change([0, 0.03, 0.08])).toBe(Infinity);
});

test("missing values or no share at all are no data", () => {
  expect(change([null, 0.1, 0.2])).toBeNull();
  expect(change([0.1, 0.2, null])).toBeNull();
  expect(change([0, 0, 0])).toBeNull();
  expect(change([])).toBeNull();
});

test("the line of a topic that appeared later starts at its first share", () => {
  expect(relative([0, 0.03, 0.06])).toEqual([0, 1, 2]);
  expect(relative([0.1, null, 0.2])).toEqual([1, null, 2]);
  expect(relative([null, null])).toEqual([null, null]);
});

test("0 → 0 with a share in between is no change, not missing data", () => {
  expect(change([0, 0.05, 0])).toBe(1);
});

test("a series of zeros has nothing to draw, like a missing one", () => {
  expect(drawable([0, 0, 0])).toBe(false);
  expect(drawable([null, null])).toBe(false);
  expect(drawable([0, 0.01, 0])).toBe(true);
});
