import AxeBuilder from "@axe-core/playwright";
import { PROGRAM, expect, horizontalOverflow, prepare, settled, smallTargets, test, type Theme } from "./fixtures";

const WIDTHS = [240, 360, 768, 1280];
const THEMES: Theme[] = ["light", "dark"];
const LANGUAGES = ["pt-BR", "en"] as const;
const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

for (const width of WIDTHS) {
  for (const theme of THEMES) {
    for (const language of LANGUAGES) {
      test(`home ${width}px ${theme} ${language}`, async ({ page }) => {
        await page.setViewportSize({ width, height: width < 768 ? 780 : 900 });
        await prepare(page, theme);
        await page.goto(`/dashboard/ppgnano?lang=${language}`);
        await expect(page.locator("main h1")).toBeVisible();
        await settled(page);
        await expect(page.locator("html")).toHaveAttribute("lang", language);
        expect(await page.locator("html").getAttribute("class")).toContain(theme === "dark" ? "dark" : "");
        if (theme === "light") expect(await page.locator("html").getAttribute("class") ?? "").not.toContain("dark");

        expect(await horizontalOverflow(page), "horizontal overflow in px").toBeLessThanOrEqual(0);
        if (width < 1280) {
          const header = await page.locator("header.sticky").first().boundingBox();
          expect(header?.height, "the top bar stays on one row").toBeLessThanOrEqual(57);
        }

        const axe = await new AxeBuilder({ page }).withTags(WCAG).analyze();
        expect(axe.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);

        const name = `test-results/screens/home-${width}-${theme}-${language}`;
        await page.screenshot({ path: `${name}.png`, fullPage: true });
      });
    }
  }
}

test("one published program opens straight away", async ({ page }) => {
  await prepare(page, "light");
  await page.goto("/?lang=en");
  await expect(page).toHaveURL(/\/dashboard\/ppgnano\?lang=en$/);
  await expect(page.locator("main h1")).toBeVisible();
  await expect(page.getByRole("button", { name: /Change program/ })).toHaveCount(0);
});

for (const width of [360, 1280]) {
  test(`programs list, no program and 404 pass axe at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 780 });
    await prepare(page, "light");
    const second = { slug: "ppgehl", acronym: "PPGEHL", name: { pt: "Mestrado Acadêmico em Ensino de Humanidades e Linguagens" }, is_validated: false, logo: null, version: 1, works: 1 };
    let programs = [{ ...PROGRAM, works: 274 }, second];
    await page.route("**/api/public/programs", (route) => route.fulfill({ json: programs }));
    const check = async (name: string) => {
      await expect(page.locator("main h1")).toBeVisible();
      await settled(page);
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
      const axe = await new AxeBuilder({ page }).withTags(WCAG).analyze();
      expect(axe.violations.map((v) => v.id), name).toEqual([]);
      await page.screenshot({ path: `test-results/screens/${name}-${width}-light-pt-BR.png`, fullPage: true });
    };
    await page.goto("/dashboard");
    await expect(page.getByRole("heading", { name: "Ensino de Humanidades e Linguagens" })).toBeVisible();
    await check("programs");
    await page.getByRole("link", { name: /PPGNano/ }).click();
    await expect(page).toHaveURL(/\/dashboard\/ppgnano$/);
    if (width === 360) await page.locator("header button").first().click();
    await page.getByRole("button", { name: /Trocar de programa/ }).click();
    await expect(page.getByRole("menuitem", { name: /PPGEHL/ })).toHaveAttribute("href", "/dashboard/ppgehl");
    await page.getByRole("menuitem", { name: "Ver todos os programas" }).click();
    await expect(page).toHaveURL(/\/dashboard$/);
    programs = [];
    await page.reload();
    await check("no-programs");
    for (const path of ["/dashboard/ppgxyz", "/nada"]) {
      await page.goto(path);
      await check("not-found");
    }
  });
}

test("phone targets are at least 24 x 24 px (WCAG 2.5.8)", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await prepare(page, "light");
  await page.goto("/dashboard/ppgnano");
  await expect(page.locator("main h1")).toBeVisible();
  const small = await smallTargets(page, "a, button");
  expect(small).toEqual([]);
});
