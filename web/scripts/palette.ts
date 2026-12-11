/**
 * Palette and theme check: resolves FUSE tokens from the CSS the app ships, then measures
 * text contrast, non-text contrast and colour-blind distinguishability (culori: WCAG ratio, Machado 2009, CIEDE2000).
 * Run `npx tsx scripts/palette.ts` for the report; tests/palette.test.ts asserts the thresholds.
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import {
  differenceCiede2000,
  filterDeficiencyDeuter,
  filterDeficiencyProt,
  filterDeficiencyTrit,
  formatHex,
  parse as parseColor,
  wcagContrast,
} from "culori";
import { parse } from "yaml";

const root = (path: string) => fileURLToPath(new URL(`../${path}`, import.meta.url));
const css = ["src/assets/css/base.css", "src/assets/css/colors.css", "src/assets/css/globals.css", "src/assets/css/theme.css"]
  .map((file) => readFileSync(root(file), "utf8"))
  .join("\n");

export type Theme = "light" | "dark";
export const THEMES: Theme[] = ["light", "dark"];

interface Palette {
  thresholds: { text_contrast: number; non_text_contrast: number; cvd_delta_e: number };
  areas: Record<string, Record<Theme, string>>;
}

export const palette = parse(readFileSync(root("../config/palette.yaml"), "utf8")) as Palette;

const primitives = new Map(
  [...css.matchAll(/--color-([a-z0-9-]+):\s*(#[0-9a-fA-F]{3,8})\s*;/g)].map((match) => [match[1], match[2]]),
);

function block(selector: string): Map<string, string> {
  const tokens = new Map<string, string>();
  const pattern = new RegExp(`(^|\\n)${selector.replace(".", "\\.")}\\s*\\{([^}]*)\\}`, "g");
  for (const match of css.matchAll(pattern)) {
    for (const token of match[2].matchAll(/--([a-z0-9-]+):\s*([^;]+);/g)) tokens.set(token[1], token[2].trim());
  }
  return tokens;
}

const blocks: Record<Theme, Map<string, string>> = { light: block(":root"), dark: block(".dark") };

export function primitive(name: string): string {
  const hex = primitives.get(name);
  if (!hex) throw new Error(`FUSE primitive --color-${name} not found`);
  return hex;
}

export function token(name: string, theme: Theme): string {
  const value = (theme === "dark" && blocks.dark.get(name)) || blocks.light.get(name);
  if (!value) throw new Error(`token --${name} not found for ${theme}`);
  const reference = value.match(/^var\(--color-([a-z0-9-]+)\)$/);
  if (reference) return primitive(reference[1]);
  const alias = value.match(/^var\(--([a-z0-9-]+)\)$/);
  if (alias) return token(alias[1], theme);
  if (value.startsWith("#")) return value;
  throw new Error(`token --${name} has an unsupported value ${value}`);
}

export const TEXT_PAIRS: [string, string][] = [
  ["foreground", "background"],
  ["muted-foreground", "background"],
  ["muted-foreground", "muted"],
  ["card-foreground", "card"],
  ["primary-text", "background"],
  ["primary-text", "card"],
  ["primary-foreground", "primary"],
];

export const SURFACES = ["background", "card"];

export function textContrast(theme: Theme) {
  return TEXT_PAIRS.map(([text, surface]) => ({
    pair: `${text} on ${surface}`,
    ratio: wcagContrast(token(text, theme), token(surface, theme)),
  }));
}

export function areaContrast(theme: Theme) {
  return Object.entries(palette.areas).map(([area, shades]) => ({
    area,
    hex: primitive(shades[theme]),
    ratios: Object.fromEntries(SURFACES.map((s) => [s, wcagContrast(primitive(shades[theme]), token(s, theme))])),
  }));
}

function rgb(color: string) {
  const parsed = parseColor(color);
  if (!parsed) throw new Error(`not a colour: ${color}`);
  return parsed;
}

const VISION = {
  normal: (color: string) => color,
  protanopia: (color: string) => formatHex(filterDeficiencyProt(1)(rgb(color))),
  deuteranopia: (color: string) => formatHex(filterDeficiencyDeuter(1)(rgb(color))),
  tritanopia: (color: string) => formatHex(filterDeficiencyTrit(1)(rgb(color))),
};
export type Vision = keyof typeof VISION;

export function closestPair(theme: Theme, vision: Vision) {
  const difference = differenceCiede2000();
  const colors = Object.entries(palette.areas).map(([area, shades]) => [area, VISION[vision](primitive(shades[theme]))]);
  let closest = { pair: "", deltaE: Infinity };
  for (let i = 0; i < colors.length; i++) {
    for (let j = i + 1; j < colors.length; j++) {
      const deltaE = difference(colors[i][1], colors[j][1]);
      if (deltaE < closest.deltaE) closest = { pair: `${colors[i][0]} / ${colors[j][0]}`, deltaE };
    }
  }
  return closest;
}

export const VISIONS = Object.keys(VISION) as Vision[];

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const fixed = (value: number) => value.toFixed(2);
  for (const theme of THEMES) {
    console.log(`\n### ${theme}\n\n| Text pair | Ratio |\n|---|---|`);
    for (const row of textContrast(theme)) console.log(`| ${row.pair} | ${fixed(row.ratio)} |`);
    console.log(`\n| Area | Colour | vs background | vs card |\n|---|---|---|---|`);
    for (const row of areaContrast(theme)) {
      console.log(`| ${row.area} | \`${row.hex}\` | ${fixed(row.ratios.background)} | ${fixed(row.ratios.card)} |`);
    }
    console.log(`\n| Vision | Closest pair | ΔE2000 |\n|---|---|---|`);
    for (const vision of VISIONS) {
      const closest = closestPair(theme, vision);
      console.log(`| ${vision} | ${closest.pair} | ${fixed(closest.deltaE)} |`);
    }
  }
}
