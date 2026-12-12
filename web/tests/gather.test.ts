import { expect, it } from "vitest";
import { gather } from "../src/gather";

const line = [0, 1, 2, 3, 4, 5].map((x) => ({ x, y: 0 }));

it("joins a split group into one region", () => {
  const groups = ["a", "b", "a", "a", "b", "b"];
  const places = gather(line, groups).map((place) => place.x);
  const of = (group: string) => places.filter((_, index) => groups[index] === group).sort();
  expect([of("a"), of("b")]).toEqual([[0, 1, 2], [3, 4, 5]]);
});

it("leaves groups that are already together where they are", () => {
  expect(gather(line, ["a", "a", "a", "b", "b", "b"])).toEqual(line);
});
