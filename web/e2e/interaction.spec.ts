import AxeBuilder from "@axe-core/playwright";
import { expect, horizontalOverflow, prepare, settled, test } from "./fixtures";

const focusVisible = () => {
  const element = document.activeElement as HTMLElement | null;
  if (!element || element === document.body) return { name: "body", visible: false };
  const style = getComputedStyle(element);
  const boxes = element.tagName === "INPUT" ? [element, element.parentElement, element.parentElement?.parentElement] : [element];
  const ring = boxes.some((box) => box && getComputedStyle(box).boxShadow !== "none");
  const outline = style.outlineStyle !== "none" && parseFloat(style.outlineWidth) > 0;
  const name = (element.getAttribute("aria-label") || element.innerText || element.tagName).trim().split("\n")[0];
  return { name, visible: outline || ring };
};

for (const width of [360, 1280]) {
  test(`keyboard order and visible focus at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    await page.goto("/dashboard/ppgnano");
    await expect(page.locator("main h1")).toBeVisible();

    const order: string[] = [];
    for (let step = 0; step < 40; step++) {
      await page.keyboard.press("Tab");
      const focused = await page.evaluate(focusVisible);
      if (focused.name === "body") break;
      expect(focused.visible, `focus ring on "${focused.name}"`).toBe(true);
      order.push(focused.name);
    }
    expect(order[0]).toBe("Pular para o conteúdo");
    expect(order.length).toBeGreaterThanOrEqual(8);
    test.info().annotations.push({ type: "tab order", description: order.join(" → ") });

    await page.goto("/dashboard/ppgnano");
    await expect(page.locator("main h1")).toBeVisible();
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link", { name: "Pular para o conteúdo" })).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/#conteudo$/);
    await expect(page.locator("#conteudo")).toBeFocused();
  });
}

test("route change moves focus to the heading, updates the title and keeps ?lang", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano?lang=en");
  await expect(page).toHaveTitle("Home · PPGNano · ASTAS");
  await page.getByRole("link", { name: "Topics", exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard\/ppgnano\/topicos\?lang=en$/);
  await expect(page.locator("main h1")).toBeFocused();
  await expect(page).toHaveTitle("Topics · PPGNano · ASTAS");
});

test("language and theme switches are remembered", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano");
  await page.getByRole("combobox", { name: "Idioma" }).click();
  await page.getByRole("option", { name: "English" }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await page.getByLabel("Dark theme").click();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await page.goto("/dashboard/ppgnano/mundo");
  await expect(page.locator("main h1")).toHaveText("The program in world literature");
  await expect(page.locator("html")).toHaveClass(/dark/);
});

test("phone: the top bar holds the theme, the App Shell drawer the sections and language", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano");
  await expect(page.locator("header.sticky").getByLabel("Tema escuro")).toBeVisible();
  await page.getByRole("button", { name: "Abrir ou fechar a barra lateral" }).click();
  const drawer = page.getByRole("dialog");
  await expect(drawer.getByLabel("Tema escuro")).toHaveCount(0);
  await expect(drawer.getByRole("combobox", { name: "Idioma" })).toBeVisible();
  await drawer.getByRole("link", { name: "Trabalhos" }).click();
  await expect(page.locator("main h1")).toHaveText("Trabalhos");
  await expect(drawer).toBeHidden();
  await page.getByRole("button", { name: "Abrir ou fechar a barra lateral" }).click();
  await expect(page.getByRole("dialog").getByRole("link", { name: "Trabalhos" })).toHaveAttribute("aria-current", "page");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
});

test("nothing depends on hover: no element is hidden until hovered", async ({ page }) => {
  for (const width of [360, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    await page.goto("/dashboard/ppgnano");
    await expect(page.locator("main h1")).toBeVisible();
    const revealing = await page.evaluate(() => {
      const found: string[] = [];
      const visit = (rules: CSSRuleList) => {
        for (const rule of rules) {
          if (rule instanceof CSSStyleRule && rule.selectorText.includes(":hover")) {
            const base = rule.selectorText.replace(/:hover/g, "").replace(/::?(after|before)/g, "");
            let elements: Element[] = [];
            try {
              elements = [...document.querySelectorAll(base)];
            } catch {
              continue;
            }
            for (const element of elements) {
              const style = getComputedStyle(element);
              if (style.display === "none" || style.visibility === "hidden" || parseFloat(style.opacity) < 0.1) {
                found.push(`${rule.selectorText} on ${element.tagName.toLowerCase()}`);
              }
            }
          }
          if ("cssRules" in rule && (rule as CSSGroupingRule).cssRules) visit((rule as CSSGroupingRule).cssRules);
        }
      };
      for (const sheet of document.styleSheets) visit(sheet.cssRules);
      return found;
    });
    expect(revealing, `${width}px`).toEqual([]);
  }
});

test("prefers-reduced-motion ends every animation and content starts visible", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano");
  await expect(page.locator("main h1")).toBeVisible();
  const report = await page.evaluate(() => {
    const animated = [...document.querySelectorAll<HTMLElement>("*")].filter((e) => getComputedStyle(e).animationName !== "none");
    return {
      animated: animated.length,
      slow: animated.filter((e) => parseFloat(getComputedStyle(e).animationDuration) * 1000 > 0.01).map((e) => e.className),
      hidden: [...document.querySelectorAll<HTMLElement>("main *")].filter((e) => getComputedStyle(e).display === "none" && e.textContent?.trim()).map((e) => e.className),
    };
  });
  test.info().annotations.push({ type: "animated elements", description: String(report.animated) });
  expect(report.slow).toEqual([]);
  expect(report.hidden).toEqual([]);
});

for (const width of [360, 1280]) {
  test(`a reader's path at ${width}px: home, topic, work, search, world and method pass axe`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    const check = async (heading: string | RegExp) => {
      await expect(page.locator("main h1")).toHaveText(heading);
      await settled(page);
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
      const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
      expect(axe.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
    };
    await page.goto("/dashboard/ppgnano");
    await check(/^Nanociências/);
    await page.getByRole("link", { name: /Ver os 3 tópicos/ }).click();
    await check("Tópicos");
    await page.getByRole("link", { name: "Nanocápsulas para a pele" }).first().click();
    await check("Nanocápsulas para a pele");
    await page.getByRole("link", { name: "Hidrogel com nanocápsulas" }).click();
    await check("Hidrogel com nanocápsulas");
    await expect(page.locator("main h1")).toBeFocused();
    await expect(page.getByRole("link", { name: /Abrir no TEDE/ })).toHaveAttribute("href", "https://tede.example/1");
    await page.getByRole("link", { name: "Trabalhos", exact: true }).first().click();
    await check("Trabalhos");
    await page.getByLabel("Buscar nos trabalhos").fill("grafeno");
    await page.getByRole("button", { name: "Buscar" }).click();
    await check("Trabalhos");
    await expect(page.getByRole("heading", { name: "1 trabalho" })).toBeVisible();
    await page.goto("/dashboard/ppgnano/mundo");
    await check("O programa na literatura mundial");
    await page.goto("/dashboard/ppgnano/metodo");
    await check("Como foi feito");
    await page.getByRole("button", { name: "O que é o ASTAS?" }).click();
    await expect(page.getByText(/AI-Driven Scientific Trend Analysis System/)).toBeVisible();
  });

  test(`dashboard: works are filtered by year and by several topics at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    await page.goto("/dashboard/ppgnano/trabalhos");
    const applied = page.getByRole("list", { name: "Filtros aplicados" });
    await page.getByRole("slider", { name: "Ano inicial" }).press("ArrowRight");
    await expect(page).toHaveURL(/year_from=2013&year_to=2024/);
    await applied.getByRole("button", { name: "Tirar o filtro 2013 a 2024" }).click();
    await expect(page).not.toHaveURL(/year_/);
    const chart = (await page.locator("section[aria-labelledby=por-ano] [aria-hidden]").first().boundingBox())!;
    const point = (year: number) => [chart.x + ((year - 2012 + 0.5) / 13) * chart.width, chart.y + 70] as const;
    await page.mouse.click(...point(2016));
    await expect(page).toHaveURL(/year_from=2016&year_to=2016/);
    await page.mouse.move(point(2016)[0], chart.y + chart.height + 12);
    await page.mouse.down();
    await page.mouse.move(point(2019)[0], chart.y + chart.height + 12, { steps: 5 });
    await page.mouse.up();
    await expect(page).toHaveURL(/year_from=2016&year_to=2019/);
    await page.mouse.click(...point(2014));
    await expect(page).toHaveURL(/year_from=2014&year_to=2014/);
    await page.mouse.click(...point(2014));
    await expect(page).not.toHaveURL(/year_/);
    if (width < 1280) await page.getByRole("button", { name: "Filtros" }).click();
    await page.getByRole("checkbox", { name: /^Nanocápsulas para a pele/ }).click();
    await expect(page).toHaveURL(/topic=T01$/);
    await page.getByRole("checkbox", { name: /Dissertação/ }).click();
    await expect(page).toHaveURL(/topic=T01&degree=master/);
    if (width < 1280) await page.getByRole("button", { name: /^Ver \d+ trabalho/ }).click();
    await expect(applied.getByRole("button", { name: /^Tirar o filtro/ })).toHaveCount(2);
    await applied.getByRole("button", { name: "Limpar os filtros" }).click();
    await expect(page).toHaveURL(/trabalhos$/);
  });
}
