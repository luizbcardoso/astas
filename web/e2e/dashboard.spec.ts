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

test("the topic page on a phone shows how the topic evolved and “Este tópico no mundo”", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano/topicos/T01");
  await expect(page.getByText("Os trabalhos tratam principalmente de nanoemulsões, com aplicação em pele, cosméticos e uso tópico.")).toBeVisible();
  const world = page.getByRole("heading", { name: "Este tópico no mundo" });
  await world.scrollIntoViewIfNeeded();
  await expect(world).toBeInViewport();
  await expect(page.getByRole("heading", { name: "Como o tópico evoluiu" })).toBeVisible();
  await expect(page.getByText("Indicação, não prova", { exact: false })).toBeVisible();
  await expect(page.locator("#world ul li").first()).toBeVisible();
  await clean(page);
  await page.screenshot({ path: "test-results/screens/topic-world-360-light-pt-BR.png", fullPage: true });
});

test("the work page shows the abstract first and leads to the topic, the advisor's works and a keyword's works", async ({ page }) => {
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano/trabalhos/1");
  await expect(page.getByText("Resumo escrito à mão para o teste.")).toBeVisible();
  await clean(page);
  await page.getByRole("link", { name: "hidrogel", exact: true }).click();
  await expect(page).toHaveURL(/trabalhos\?q=hidrogel$/);
  await page.goBack();
  await page.getByRole("link", { name: "Orientadora A" }).click();
  await expect(page).toHaveURL(/trabalhos\?q=Orientadora(\+|%20)A$/);
  await page.goBack();
  await page.locator("section").filter({ has: page.getByRole("heading", { name: "Tópico", exact: true }) }).getByRole("link", { name: /^Nanocápsulas para a pele/ }).click();
  await expect(page).toHaveURL(/topicos\/T01$/);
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

test("the map of many topics keeps every circle apart and every name inside its circle", async ({ page }) => {
  await prepare(page, "light");
  const topic = (i: number) => ({ code: `T${i}`, label: { pt: `Nanomateriais para a liberação de fármacos e o tratamento de feridas, parte ${i}`, en: `Topic ${i}` }, terms: [], works: 3 + 2 * i, doctorate: 0, area: ["life_sciences", "physical_sciences", "health_sciences"][i % 3], periods: [] });
  await page.route("**/api/public/programs/ppgnano/map", (route) => route.fulfill({ json: { works: 600, points: [] } }));
  await page.route("**/api/public/programs/ppgnano/topics", (route) => route.fulfill({ json: { periods: [], topics: Array.from({ length: 22 }, (_, i) => topic(i + 1)) } }));
  for (const width of [768, 1280, 1920]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/dashboard/ppgnano/topicos");
    const cells = page.getByRole("region", { name: "Mapa dos tópicos" }).getByRole("link");
    await expect(cells).toHaveCount(22);
    await clean(page);
    const circles = await cells.evaluateAll((all) => all.map((cell) => {
      const { x, y, width: size } = cell.getBoundingClientRect();
      const [cx, cy] = [x + size / 2, y + size / 2];
      const words = document.createRange();
      words.selectNodeContents(cell);
      const far = [...words.getClientRects()].filter((line) => line.width < size).flatMap((line) => [line.left, line.right].flatMap((a) => [line.top + 3, line.bottom - 3].map((b) => Math.hypot(a - cx, b - cy))));
      return { cx, cy, radius: size / 2, text: Math.max(...far) };
    }));
    for (const [i, a] of circles.entries()) {
      expect(a.text).toBeLessThanOrEqual(a.radius);
      for (const b of circles.slice(i + 1)) expect(Math.hypot(a.cx - b.cx, a.cy - b.cy)).toBeGreaterThan(a.radius + b.radius);
    }
  }
});
