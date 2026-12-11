import AxeBuilder from "@axe-core/playwright";
import { expect, horizontalOverflow, prepare, settled, smallTargets, test } from "./fixtures";

const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

async function clean(page: import("@playwright/test").Page) {
  await settled(page);
  expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  const axe = await new AxeBuilder({ page }).withTags(WCAG).analyze();
  expect(axe.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
}

for (const width of [360, 1280]) {
  test(`map at ${width}px: choosing a topic highlights its points and lists its works`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    await page.goto("/dashboard/ppgnano/topicos");
    await expect(page.getByRole("img", { name: /Mapa de 3 trabalhos/ })).toBeVisible();
    const colours = () => page.locator("[role=img] svg path, [role=img] svg circle").evaluateAll((nodes) =>
      nodes.map((node) => getComputedStyle(node).fill).filter((fill) => fill && fill !== "none"));
    const before = await colours();
    await page.locator("#mapa-topico").click();
    await page.getByRole("option", { name: /^T01 / }).click();
    await expect(page.getByRole("heading", { name: "Trabalhos de T01 (2)" })).toBeVisible();
    await expect(page.locator("#lista-mapa").getByRole("link", { name: "Hidrogel com nanocápsulas" })).toBeVisible();
    const after = await colours();
    expect(after).not.toEqual(before);
    expect(new Set(after).size).toBeGreaterThan(1);
    if (width < 768) await expect(page.getByText(/No celular, escolha um tópico/)).toBeVisible();
    await clean(page);
    await page.screenshot({ path: `test-results/screens/map-${width}-light-pt-BR.png`, fullPage: true });
  });
}

test("phone targets are at least 24 x 24 px on every dashboard page (WCAG 2.5.8)", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await prepare(page, "light");
  for (const path of ["/topicos", "/topicos/T01", "/trabalhos?q=nanocápsulas", "/trabalhos/1", "/mundo", "/metodo"]) {
    await page.goto(`/dashboard/ppgnano${path}`);
    await expect(page.locator("main h1")).toBeVisible();
    await settled(page);
    const small = await smallTargets(page, "main a, main button, footer a");
    expect(small, path).toEqual([]);
  }
});

test("the topic page on a phone shows “Este tópico no mundo” with the trend as cards", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano/topicos/T01");
  const world = page.getByRole("heading", { name: "Este tópico no mundo" });
  await world.scrollIntoViewIfNeeded();
  await expect(world).toBeInViewport();
  await expect(page.getByText("Indicação, não prova", { exact: false })).toBeVisible();
  await expect(page.locator("#world ul li").first()).toBeVisible();
  await clean(page);
  await page.screenshot({ path: "test-results/screens/topic-world-360-light-pt-BR.png", fullPage: true });
});
