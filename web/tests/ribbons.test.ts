import { describe, expect, it } from "vitest";
import { ribbons, thickness } from "@/ribbons";

describe("ribbons", () => {
  it("keeps every ribbon inside its own row, also with many small parts", () => {
    const parts = [18, 6, 4, 3, 1].map((works) => ({ works }));
    const whole = thickness(parts, 0.25);
    const flows = ribbons(parts, 0.25);
    expect(flows.reduce((sum, flow) => sum + flow.height, 0)).toBeCloseTo(100);
    for (const flow of flows) expect(whole * flow.share).toBeLessThan(flow.height);
  });
});
