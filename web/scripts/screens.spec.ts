import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { settled } from "../e2e/fixtures";

/** `PAGES=home,topic` picks the pages; each is shot at 240, 360, 384 (Galaxy S24) and 1280 px, light and dark, PT and EN. */
const PATHS: Record<string, string> = {
  home: "",
  topics: "/topicos",
  map: "/topicos",
  topic: `/topicos/${process.env.TOPIC ?? "T01"}`,
  works: `/trabalhos?q=${encodeURIComponent(process.env.QUERY ?? "nanopartícula")}`,
  phrase: `/trabalhos?q=${encodeURIComponent("efeito das nanopartículas de prata na cicatrização")}&sdg=3`,
  filters: `/trabalhos?q=prata&sdg=3`,
  nothing: `/trabalhos?q=${encodeURIComponent("criptomoeda")}`,
  work: `/trabalhos/${process.env.WORK ?? "1012"}`,
  workb: "/trabalhos/1000",
  world: "/mundo",
  method: "/metodo",
};
const PAGES = (process.env.PAGES ?? Object.keys(PATHS).join(",")).split(",");
const WIDTHS = (process.env.WIDTHS ?? "240,360,384,1280").split(",").map(Number);
const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

for (const name of PAGES) {
  for (const width of WIDTHS) {
    for (const theme of ["light", "dark"] as const) {
      for (const language of ["pt-BR", "en"] as const) {
        test(`${name} ${width} ${theme} ${language}`, async ({ page }) => {
          const errors: string[] = [];
          page.on("console", (message) => message.type() === "error" && errors.push(message.text()));
          page.on("pageerror", (error) => errors.push(error.message));
          await page.addInitScript((value) => localStorage.setItem("fuse-ui-theme", value), theme);
          await page.emulateMedia({ colorScheme: theme });
          await page.setViewportSize({ width, height: width < 768 ? 780 : 900 });
          const path = PATHS[name];
          await page.goto(`/dashboard/ppgnano${path}${path.includes("?") ? "&" : "?"}lang=${language}`);
          await expect(page.locator("main h1")).toBeVisible();
          await page.waitForLoadState("networkidle");
          if (name === "filters" && width < 768) {
            await page.getByRole("button", { name: /^(Filtros|Filters)/ }).click();
            await expect(page.getByRole("dialog")).toBeVisible();
            await settled(page);
          }
          if (name === "map") {
            await page.locator("#mapa-topico").click();
            await page.getByRole("option", { name: new RegExp(`^${process.env.TOPIC ?? "T01"} `) }).click();
            await expect(page.locator("#lista-mapa li").first()).toBeVisible();
            await page.locator("#map").scrollIntoViewIfNeeded();
          }
          await settled(page);
          await page.evaluate(() => window.scrollTo(0, 0));
          // A full-page capture freezes sticky bars at one scroll position; static, they show where they sit in the flow.
          const unstick = await page.addStyleTag({ content: ".sticky { position: static !important; } aside[data-variant] { height: auto !important; align-self: stretch; }" });
          await page.screenshot({ path: `test-results/real/${name}-${width}-${theme}-${language}.png`, fullPage: true });
          await unstick.evaluate((style) => (style as HTMLStyleElement).remove());
          const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
          expect(overflow, "horizontal overflow in px").toBeLessThanOrEqual(0);
          const axe = await new AxeBuilder({ page }).withTags(WCAG).analyze();
          expect(axe.violations.map((v) => `${v.id}: ${v.nodes.slice(0, 3).map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
          expect(errors).toEqual([]);
        });
      }
    }
  }
}
