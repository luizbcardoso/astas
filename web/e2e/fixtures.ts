/** Hand-written public API answers for the layout tests. Not real data. */
import { test as base, expect, type Page } from "@playwright/test";
import { dashboardAnswer } from "./api-fixtures";

export const PROGRAM = {
  slug: "ppgnano",
  acronym: "PPGNano",
  name: { pt: "Programa de Pós-Graduação em Nanociências", en: "Graduate Program in Nanosciences" },
  is_validated: true,
  logo: {
    on_light: "brand/programs/ppgnano-horizontal-on-light.svg",
    on_dark: "brand/programs/ppgnano-horizontal-on-dark.svg",
    vertical_on_light: "brand/programs/ppgnano-vertical-on-light.svg",
    vertical_on_dark: "brand/programs/ppgnano-vertical-on-dark.svg",
  },
  version: 1,
  description: null,
  founded_on: null,
  published_at: "2026-12-01T00:00:00+00:00",
  survey_url: "https://forms.example/astas",
};

export async function mockApi(page: Page) {
  await page.route("**/api/public/programs", (route) =>
    route.fulfill({ json: [{ slug: PROGRAM.slug, acronym: PROGRAM.acronym, name: PROGRAM.name, is_validated: true, logo: PROGRAM.logo, version: 1 }] }),
  );
  await page.route("**/api/public/programs/**", (route) =>
    route.request().url().endsWith("/ppgnano")
      ? route.fulfill({ json: PROGRAM })
      : route.fulfill({ status: 404, json: { detail: "program_not_found" } }),
  );
  await page.route("**/api/public/programs/ppgnano/**", (route) => {
    const url = new URL(route.request().url());
    const answer = dashboardAnswer(url.pathname.replace("/api/public/programs/ppgnano/", ""), url.searchParams);
    return answer ? route.fulfill({ json: answer }) : route.fulfill({ status: 404, json: { detail: "not_found" } });
  });
}

export type Theme = "light" | "dark";

export async function prepare(page: Page, theme: Theme) {
  await page.addInitScript((value) => {
    if (!localStorage.getItem("fuse-ui-theme")) localStorage.setItem("fuse-ui-theme", value);
  }, theme);
  await page.emulateMedia({ colorScheme: theme });
  await mockApi(page);
}

/** Fails the test on any console error or uncaught exception. */
export const test = base.extend<{ consoleErrors: string[] }>({
  consoleErrors: [
    async ({ page }, use) => {
      const errors: string[] = [];
      page.on("console", (message) => {
        const url = message.location().url;
        const expected = (url.includes("/api/public/programs/") && /\b(404|500)\b/.test(message.text()))
          || (url.includes("/api/admin/") && message.text().includes("401"));
        if (message.type() === "error" && !expected) errors.push(message.text());
      });
      page.on("pageerror", (error) => errors.push(error.message));
      await use(errors);
      expect(errors, "console errors").toEqual([]);
    },
    { auto: true },
  ],
});

export { expect };

export async function horizontalOverflow(page: Page) {
  return page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
}

/** Entrance animations start at opacity 0 and Inter swaps in late; checks and screenshots wait for both. */
export async function settled(page: Page) {
  await page.evaluate(() => document.fonts.ready);
  const idle = () => document.getAnimations().every((animation) => animation.playState !== "running");
  await page.waitForFunction(() => [...document.images].every((image) => image.complete));
  await page.waitForFunction(idle);
  await page.waitForTimeout(350); // an element rendered on the last data answer starts its entrance a frame later
  await page.waitForFunction(idle);
}

/**
 * WCAG 2.5.8 Target Size (Minimum), AA: a target is at least 24 x 24 px, or, if smaller, a 24 px circle on its
 * centre touches no other target and no other small target's circle (the spacing exception). Returns the failures.
 */
export async function smallTargets(page: Page, selector: string) {
  return page.evaluate((query) => {
    const targets = [...document.querySelectorAll<HTMLElement>(query)]
      .filter((element) => element.offsetParent !== null && !element.closest(".sr-only"))
      .map((element) => ({ name: (element.innerText.trim() || element.getAttribute("aria-label") || "").slice(0, 30), box: element.getBoundingClientRect() }));
    const centre = (box: DOMRect) => ({ x: box.left + box.width / 2, y: box.top + box.height / 2 });
    const toBox = (point: { x: number; y: number }, box: DOMRect) =>
      Math.hypot(Math.max(box.left - point.x, 0, point.x - box.right), Math.max(box.top - point.y, 0, point.y - box.bottom));
    const small = targets.filter(({ box }) => box.width < 24 || box.height < 24);
    return small
      .filter((target) => targets.some((other) => other !== target && (
        toBox(centre(target.box), other.box) < 12
        || (small.includes(other) && Math.hypot(centre(target.box).x - centre(other.box).x, centre(target.box).y - centre(other.box).y) < 24))))
      .map(({ name, box }) => `${name} ${Math.round(box.width)}x${Math.round(box.height)}`);
  }, selector);
}
