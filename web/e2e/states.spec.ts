import AxeBuilder from "@axe-core/playwright";
import { expect, horizontalOverflow, PROGRAM, prepare, settled, test } from "./fixtures";

/** The questionnaire invite and the empty and error states, in PT and EN. */
const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

async function clean(page: import("@playwright/test").Page, name: string) {
  await settled(page);
  expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  const axe = await new AxeBuilder({ page }).withTags(WCAG).analyze();
  expect(axe.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
  await page.screenshot({ path: `test-results/screens/${name}.png`, fullPage: true });
}

for (const width of [360, 1280]) {
  test(`invite visible with a link at ${width}px: header, footer, topic page and search`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    await page.goto("/dashboard/ppgnano/topicos/T01");
    await expect(page.locator("main h1")).toHaveText("Nanocápsulas para a pele");
    const invites = page.getByRole("link", { name: /Avaliar/ });
    await expect(invites).toHaveCount(3); // top bar (phones) or sidebar (desktop), the topic card and the footer
    for (const link of await invites.all()) {
      await expect(link).toHaveAttribute("href", "https://forms.example/astas");
      await expect(link).toHaveAttribute("target", "_blank");
      await expect(link).toContainText("(abre em nova aba)");
    }
    await expect(page.getByText("Este tópico (T01) é da sua área? Diga o que achou no questionário: escolha T01.")).toBeVisible();
    if (width < 768) await expect(page.locator("header").getByRole("link", { name: /^Avaliar \(abre/ })).toBeVisible();
    await clean(page, `invite-topic-${width}`);
    await page.goto("/dashboard/ppgnano/trabalhos?q=grafeno");
    await expect(page.getByText("Encontrou sua área? Avalie os tópicos no questionário.")).toBeVisible();
    await expect(page.getByRole("link", { name: /Avaliar/ })).toHaveCount(3);
  });

  test(`invite hidden without a link at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    await page.route("**/api/public/programs/ppgnano", (route) => route.fulfill({ json: { ...PROGRAM, survey_url: null } }));
    for (const path of ["", "/topicos/T01", "/trabalhos?q=grafeno"]) {
      await page.goto(`/dashboard/ppgnano${path}`);
      await expect(page.locator("main h1")).toBeVisible();
      await settled(page);
      await expect(page.getByRole("link", { name: /Avaliar/ })).toHaveCount(0);
      await expect(page.getByText(/questionário/)).toHaveCount(0);
    }
    await clean(page, `no-invite-search-${width}`);
  });
}

for (const language of ["pt-BR", "en"] as const) {
  const pt = language === "pt-BR";
  test(`empty and error states in ${language}`, async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 900 });
    await prepare(page, "light");
    const q = `lang=${language}`;

    await page.goto(`/dashboard/ppgnano/trabalhos/2?${q}`);
    await expect(page.getByText(pt ? "Nenhum ODS marcado para este trabalho." : "No SDG tagged for this work.")).toBeVisible();
    await expect(page.getByText(pt ? "Resumo não disponível no TEDE." : "Abstract not available on TEDE.")).toBeVisible();
    await clean(page, `empty-work-${language}`);

    await page.goto(`/dashboard/ppgnano/topicos/T03?${q}`);
    await expect(page.getByText(pt ? "Sem artigos do OpenAlex ligados a este tópico." : "No OpenAlex articles linked to this topic.")).toBeVisible();
    await clean(page, `empty-topic-${language}`);

    await page.goto(`/dashboard/ppgnano/trabalhos?q=xyz&${q}`);
    await expect(page.getByText(pt ? /Tente um sinônimo.*Não encontrar também é uma resposta/ : /Try a synonym.*Not finding anything is also an answer/)).toBeVisible();
    await clean(page, `empty-search-${language}`);

    await page.route("**/api/public/programs/ppgnano/overview", (route) => route.fulfill({ status: 500, json: {} }));
    await page.goto(`/dashboard/ppgnano?${q}`);
    await expect(page.getByText(pt ? "Não foi possível carregar." : /Could not load/)).toBeVisible();
    await expect(page.getByRole("button", { name: pt ? "Tentar de novo" : "Try again" })).toBeVisible();
    await clean(page, `error-load-${language}`);

    await page.goto(`/dashboard/ppgnano/nada/aqui?${q}`);
    await expect(page.locator("main h1")).toBeVisible();
    await clean(page, `not-found-${language}`);
  });
}
