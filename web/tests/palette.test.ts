import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { areaContrast, closestPair, palette, textContrast, THEMES, VISIONS } from "../scripts/palette";

const { text_contrast, non_text_contrast, cvd_delta_e } = palette.thresholds;

describe.each(THEMES)("%s theme", (theme) => {
  it.each(textContrast(theme))("$pair reaches 4.5:1", ({ ratio }) => {
    expect(ratio).toBeGreaterThanOrEqual(text_contrast);
  });

  it.each(areaContrast(theme))("$area reaches 3:1 on page and card", ({ ratios }) => {
    for (const ratio of Object.values(ratios)) expect(ratio).toBeGreaterThanOrEqual(non_text_contrast);
  });

  it.each(VISIONS)("area colours stay apart under %s", (vision) => {
    expect(closestPair(theme, vision).deltaE).toBeGreaterThanOrEqual(cvd_delta_e);
  });
});

it("theme.css follows config/palette.yaml", () => {
  const css = readFileSync(new URL("../src/assets/css/theme.css", import.meta.url), "utf8");
  const [light, dark] = css.split(".dark");
  for (const [area, shades] of Object.entries(palette.areas)) {
    const name = `--area-${area.replaceAll("_", "-")}`;
    expect(light).toContain(`${name}: var(--color-${shades.light});`);
    expect(dark).toContain(`${name}: var(--color-${shades.dark});`);
  }
});
