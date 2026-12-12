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
  test(`map of topics at ${width}px: every topic has a cell with its whole name, and the cell opens it`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    await page.goto("/dashboard/ppgnano/topicos");
    const cells = page.getByRole("region", { name: "Mapa dos tópicos" }).getByRole("link");
    await expect(cells).toHaveCount(3);
    await clean(page);
    await page.screenshot({ path: `test-results/screens/map-${width}-light-pt-BR.png`, fullPage: true });
    await cells.filter({ hasText: "Nanocápsulas para a pele" }).click();
    await expect(page).toHaveURL(/\/topicos\/T01/);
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

test("the world page groups the topics by whether they grow here and in the world, and writes every change", async ({ page }) => {
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano/mundo");
  await page.getByRole("link", { name: /^2 ?Crescem aqui e no mundo/ }).click();
  await expect(page).toHaveURL(/mundo#ritmo-both$/);
  const both = page.getByRole("region", { name: /^Crescem aqui e no mundo/ });
  await expect(both.getByRole("listitem")).toHaveCount(2);
  await expect(both.getByRole("listitem").first()).toContainText(/Programa.*cresceu 3 vezes.*Mundo.*cresceu 50%.*Brasil.*quase igual/s);
  await both.getByRole("link", { name: "Nanocápsulas para a pele" }).click();
  await expect(page).toHaveURL(/topicos\/T01$/);
});
