import AxeBuilder from "@axe-core/playwright";
import { expect, horizontalOverflow, prepare, settled, test } from "./fixtures";
import { dashboardAnswer, WORKS } from "./api-fixtures";

const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

async function clean(page: import("@playwright/test").Page, name: string) {
  await settled(page);
  expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  const axe = await new AxeBuilder({ page }).withTags(WCAG).analyze();
  expect(axe.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
  await page.screenshot({ path: `test-results/screens/${name}.png`, fullPage: true });
}

for (const language of ["pt-BR", "en"] as const) {
  const pt = language === "pt-BR";
  test(`empty and error states in ${language}`, async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 900 });
    await prepare(page, "light");
    const q = `lang=${language}`;

    await page.goto(`/dashboard/ppgnano/trabalhos/2?${q}`);
    await expect(page.getByText(pt ? "Resumo não disponível no TEDE." : "Abstract not available on TEDE.")).toBeVisible();
    await expect(page.getByRole("heading", { name: pt ? "Objetivos de Desenvolvimento Sustentável (ODS)" : "Sustainable Development Goals (SDGs)" })).toHaveCount(0);
    await clean(page, `empty-work-${language}`);

    await page.goto(`/dashboard/ppgnano/topicos/T03?${q}`);
    await expect(page.getByText(pt ? "Sem artigos do OpenAlex ligados a este tópico." : "No OpenAlex articles linked to this topic.")).toBeVisible();
    await clean(page, `empty-topic-${language}`);

    await page.goto(`/dashboard/ppgnano/trabalhos?q=xyz&${q}`);
    await expect(page.getByText(pt ? /Tente um sinônimo.*Não encontrar também é uma resposta/ : /Try a synonym.*Not finding anything is also an answer/)).toBeVisible();
    await clean(page, `empty-search-${language}`);

    await page.route("**/api/public/programs/ppgnano/overview", (route) => route.fulfill({ status: 500, json: {} }));
    await page.goto(`/dashboard/ppgnano?${q}`);
    await expect(page.getByRole("heading", { name: pt ? "Não foi possível carregar os dados" : "Could not load the data" })).toBeVisible();
    await expect(page.getByRole("button", { name: pt ? "Tentar de novo" : "Try again" })).toBeVisible();
    await clean(page, `error-load-${language}`);

    await page.goto(`/dashboard/ppgnano/nada/aqui?${q}`);
    await expect(page.locator("main h1")).toBeVisible();
    await clean(page, `not-found-${language}`);
  });
}

test("every row of the works list shows its year, also when the row above has the same year", async ({ page }) => {
  await prepare(page, "light");
  await page.route("**/api/public/programs/ppgnano/works?**", (route) => {
    const same = WORKS.slice(0, 2).map((work) => ({ ...work, year: 2019, matched: 0 }));
    return route.fulfill({ json: { ...(dashboardAnswer("works", new URLSearchParams()) as object), total: 2, items: same } });
  });
  await page.goto("/dashboard/ppgnano/trabalhos");
  const rows = page.locator("main li").filter({ has: page.locator("a.work-link") });
  await expect(rows).toHaveCount(2);
  for (const row of await rows.all()) {
    const year = row.getByText("2019", { exact: true });
    await expect(year).toBeVisible();
    expect((await year.boundingBox())?.width ?? 0).toBeGreaterThan(16);
  }
});

test("without OpenAlex series the World page says so once, instead of empty counts", async ({ page }) => {
  await prepare(page, "light");
  await page.route("**/api/public/programs/ppgnano/world", (route) => {
    const world = dashboardAnswer("world", new URLSearchParams()) as { topics: { trend: { period: string; program: number }[] }[] };
    const topics = world.topics.map((topic) => ({ ...topic, trend: topic.trend.map((cell) => ({ ...cell, world: null, brazil: null })) }));
    return route.fulfill({ json: { ...world, topics, sparse: { threshold: 250, window: 3, checked: 0, last_year: null, works: [] } } });
  });
  await page.goto("/dashboard/ppgnano/mundo");
  await expect(page.locator("main h1")).toBeVisible();
  await expect(page.getByText("Ainda não há dados do OpenAlex").first()).toBeVisible();
  await expect(page.getByText("0 de 0")).toHaveCount(0);
  await expect(page.getByText("Nenhum trabalho abaixo do limite.")).toHaveCount(0);
  await expect(page.getByText("—", { exact: false }).filter({ hasText: "dados vão até" })).toHaveCount(0);
});

test("without OpenAlex series a topic's evolution shows only the program", async ({ page }) => {
  await prepare(page, "light");
  await page.route((url) => url.pathname.endsWith("/api/public/programs/ppgnano/topics/T01"), (route) => {
    const topic = dashboardAnswer("topics/T01", new URLSearchParams()) as { trend: { periods: { period: string }[] } };
    const periods = topic.trend.periods.map((cell) => ({ ...cell, world: null, brazil: null }));
    return route.fulfill({ json: { ...topic, trend: { ...topic.trend, last_year: null, periods } } });
  });
  await page.goto("/dashboard/ppgnano/topicos/T01");
  await expect(page.locator("main h1")).toBeVisible();
  await expect(page.getByText("sem dados", { exact: true })).toHaveCount(0);
  await expect(page.getByText("Ainda não há dados do OpenAlex")).toBeVisible();
});

test("“O que o programa pesquisa” shows the areas and the map as cards, two per row", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano");
  const section = page.locator("section").filter({ has: page.getByRole("heading", { name: "O que o programa pesquisa" }) });
  const cards = section.locator("ul > li");
  await expect(cards.last().locator("svg")).toBeVisible();
  const boxes = await Promise.all((await cards.all()).map((card) => card.boundingBox()));
  expect(boxes.length).toBeGreaterThanOrEqual(3);
  expect(Math.abs(boxes[0]!.y - boxes[1]!.y)).toBeLessThan(2);
  expect(boxes[2]!.y).toBeGreaterThan(boxes[0]!.y + boxes[0]!.height - 2);
  await page.screenshot({ path: "test-results/screens/home-featured-1280.png", fullPage: true });
});

test("the SDG heading of a work names the acronym (ODS)", async ({ page }) => {
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano/trabalhos/1");
  await expect(page.getByRole("heading", { name: "Objetivos de Desenvolvimento Sustentável (ODS)" })).toBeVisible();
});

test("the English word cloud says how many works have keywords translated by AI", async ({ page }) => {
  await prepare(page, "light");
  await page.route((url) => url.pathname.endsWith("/api/public/programs/ppgnano/topics/T01"), (route) => {
    const topic = dashboardAnswer("topics/T01", new URLSearchParams()) as object;
    return route.fulfill({ json: { ...topic, keywords: { pt: [{ word: "pele", works: 2 }], en: [{ word: "skin", works: 2 }] }, keywords_ai: { en: 2 } } });
  });
  await page.goto("/dashboard/ppgnano/topicos/T01?lang=en");
  await expect(page.getByText("2 works with keywords translated by AI")).toBeVisible();
  await page.goto("/dashboard/ppgnano/topicos/T01?lang=pt-BR");
  await expect(page.getByText("palavras-chave traduzidas por IA")).toHaveCount(0);
});
