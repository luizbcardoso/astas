/** Admin end-to-end on a mocked admin API with hand-written state: no real account is created. */
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { expect, horizontalOverflow, prepare, settled, test } from "./fixtures";

type Row = { id: number; status: string; [key: string]: unknown };
interface State {
  signedIn: boolean; setup: boolean; process: boolean; jobs: Record<number, Row>; review: Row[];
  snapshots?: Row[]; actions?: string[];
}

const REPORT = {
  program: { id: 1, acronym: "PPGNano", name: { pt: "Programa de Pós-Graduação em Nanociências", en: "Graduate Program in Nanosciences" },
    works: 3, degree: { master: 2, doctorate: 1 }, first_year: 2010, last_year: 2024, with_abstract_en: 3,
    text_status: { full: 2, partial_only: 1 }, supervisors: 2,
    periods: [{ period: "2008-2014", master: 1 }, { period: "2021-2026", master: 1, doctorate: 1 }] },
  run: { id: 849, params: { text: "profile", method: "bertopic", clustering: "kmeans", embedding: "e5-instruct", setting: 2, seed: 3 },
    metrics: { n_topics: 2, coverage: 1, npmi: 0.121, supervisor_ami_all: 0.25 }, unassigned: 0,
    topics: [
      { code: "T01", label: { pt: "Nanoemulsões com óleos essenciais", en: "Nanoemulsions with essential oils" }, label_source: "llm",
        works: 2, share: 0.667, terms: ["nanoemulsion", "essential oil"], openalex_topic: "Essential Oils and Antimicrobial Activity",
        openalex_share: 0.5, openalex_field: "Pharmacology, Toxicology and Pharmaceutics", sdgs: [3],
        periods: { "2008-2014": 1, "2021-2026": 1 }, examples: [{ title: "Nanoemulsão de óleo de melaleuca", year: 2012, handle: "h1" }],
        literature: [{ title: "Essential oil nanoemulsions and food applications", year: 2015, doi: null, venue: "Food Research International" }] },
      { code: "T02", label: { pt: "Grafeno por DFT", en: "Graphene studied by DFT" }, label_source: "edited", works: 1, share: 0.333,
        terms: ["graphene", "dft"], openalex_topic: null, openalex_share: 0, openalex_field: null, sdgs: [],
        periods: { "2021-2026": 1 }, examples: [{ title: "Adsorção em grafeno", year: 2024, handle: "h3" }], literature: [] },
    ] },
  sdgs: [{ id: 3, name: { pt: "Saúde", en: "Health" }, works: 2, share: 0.667 }], sdg_cut: 0.5,
  snapshot: { version: 1, run_id: 849, frozen: false },
};

async function mockAdmin(page: Page, state: State) {
  const program = () => ({ id: 1, collection: "280", slug: "ppgnano", acronym: "PPGNano",
    name: { pt: "Programa de Pós-Graduação em Nanociências" }, process_enabled: state.process, publish_enabled: false,
    survey_url: null, papers: 3, pdfs_on_disk: 2 });
  await page.route("**/api/admin/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname.replace("/api/admin", "");
    const json = (body: unknown, status = 200) => route.fulfill({ status, json: body });
    if (path === "/setup" && request.method() === "GET") return json({ required: state.setup });
    if (path === "/setup" || path === "/login") {
      const body = request.postDataJSON();
      if (body.password !== "correct horse battery") return json({ detail: "invalid_credentials" }, 401);
      state.signedIn = true;
      state.setup = false;
      return json({ id: 1, email: body.email });
    }
    if (!state.signedIn) return json({ detail: "not_authenticated" }, 401);
    if (path === "/me") return json({ id: 1, email: "admin@example.org" });
    if (path === "/logout") { state.signedIn = false; return route.fulfill({ status: 204 }); }
    if (path === "/programs") return json([program()]);
    if (path === "/programs/1") { state.process = request.postDataJSON().process_enabled ?? state.process; return json({ id: 1 }); }
    if (path === "/programs/test-oai") return json({ ok: true, url: "http://tede.example/oai", repositoryName: "UFN" });
    if (path === "/jobs" && request.method() === "POST") {
      const id = 7;
      state.jobs[id] = { id, kind: request.postDataJSON().kind, status: "running", progress: 0.5, error: null, created_at: "", started_at: new Date().toISOString(), finished_at: null, params: {}, result: {}, log: "harvest.page 1\n" };
      return json({ id }, 201);
    }
    if (path.startsWith("/jobs/")) {
      const job = state.jobs[Number(path.split("/")[2])];
      if (path.endsWith("/cancel")) { job.status = "cancelled"; return json({ id: job.id, status: "cancelled" }); }
      job.status = "done"; job.progress = 1; job.finished_at = new Date().toISOString();
      return json(job);
    }
    if (path === "/harvest") return json({ records: 3, deleted: 0, per_collection: { "280": 3 }, running: [],
      last_harvest: { id: 2, kind: "harvest", status: "done", finished_at: new Date().toISOString(), result: { mode: "full", new: 3, changed: 0, unchanged: 0, deleted: 0, received: 3, complete_list_size: 3 } },
      web_check: { id: 3, kind: "web_check", status: "done", result: { collections: { "280": { oai: 3, web: 3 } } } } });
    if (path === "/cleaning") return json({ running: [], review_open: state.review.filter((r) => r.status === "open").length,
      last_clean: { id: 4, kind: "clean", status: "done", finished_at: new Date().toISOString(), result: {} },
      summary: { records: 3, people: 4, duplicate_pairs: 1, unique: 2, by_collection: { "280": { harvested: 3, pairs: 1, unique: 2 } }, files: { files: 2, kept: 2, embargoed: 0 } } });
    if (path === "/texts") return json({ works: 3, text_status: { full: 2, partial_only: 1 }, abstract_en: { metadata: 3 },
      sections: { resumo: { found: 3, omitted: 0, out_of_range: 0, missing: 0 }, abstract: { found: 3, omitted: 0, out_of_range: 0, missing: 0 },
        introduction: { found: 3, omitted: 0, out_of_range: 0, missing: 0 }, conclusion: { found: 2, omitted: 1, out_of_range: 0, missing: 0 } },
      embeddings: { abstract: 3, profile: 3 }, running: [], last_extract: null, last_embed: { id: 9, kind: "embed", status: "done", result: {} },
      last_tokens: { id: 8, kind: "tokens", status: "done", result: { context: { median: 4100, p95: 6900, max: 9800 }, fit: { budget: 12288, over_budget: [], over_window: [] } } },
      attention: [{ handle: "UFN-BDTD/1447", title: "Uma dissertação parcial", issues: ["text_partial_only", "conclusion_omitted"], file: "x_VersaoParcial.pdf",
        sections: { introduction: { status: "found", pages: [10, 14], chars: 2524, method: "toc" } } }] });
    if (path === "/openalex") return json({ route: "gpu", works: 3, taxonomy: { domain: 4, field: 26, subfield: 252, topic: 4516 },
      classified: { local: 3 }, fields: [{ id: "fields/25", name: "Materials Science", works: 2 }, { id: "fields/30", name: "Pharmacology, Toxicology and Pharmaceutics", works: 1 }],
      series: 139, with_sdg: 2, literature: 0, last_literature: null, running: [], last_openalex_taxonomy: null, last_openalex_classify: null, last_openalex_trends: null,
      last_sdg: { id: 12, kind: "sdg", status: "done", result: { consistency: { same_set: 1, mean_jaccard: 1, max_score_difference: 0 } } },
      sdgs: [{ id: 3, name: { pt: "Saúde e Bem-estar", en: "Good health and well-being" }, short: { pt: "Saúde", en: "Health" }, color: "#4C9F38", works: { "0.4": 2, "0.5": 2 } },
        { id: 7, name: { pt: "Energia Acessível e Limpa", en: "Affordable and clean energy" }, short: { pt: "Energia", en: "Energy" }, color: "#FCC30B", works: { "0.4": 0, "0.5": 0 } }] });
    if (path === "/jobs" && request.method() === "GET") {
      const status = new URL(request.url()).searchParams.get("status");
      const rows = [
        { id: 114, kind: "literature", status: "done", progress: 1, error: null, created_at: "2026-12-06T07:40:00Z", started_at: "2026-12-06T07:40:00Z", finished_at: "2026-12-06T08:10:00Z", params: {}, result: {} },
        { id: 113, kind: "literature", status: "failed", progress: 0.07, error: "HTTPStatusError: 400", created_at: "2026-12-06T07:37:00Z", started_at: "2026-12-06T07:37:00Z", finished_at: "2026-12-06T07:39:00Z", params: {}, result: {} },
      ];
      return json(rows.filter((row) => !status || row.status === status));
    }
    if (path === "/reports") return json({ program_id: 1, acronym: "PPGNano", runs: [
      { id: 849, topics: 2, params: REPORT.run.params, live: true }, { id: 391, topics: 10, params: { text: "abstract", method: "nmf", setting: 10 }, live: false }] });
    if (path.startsWith("/reports/")) return json(REPORT);
    if (path === "/publication") {
      const snapshots = state.snapshots ?? [];
      return json([{ id: 1, acronym: "PPGNano", publish_enabled: true, publishing: [],
        runs: [{ id: 849, topics: 2, params: REPORT.run.params, live: true }], snapshots }]);
    }
    if (path.startsWith("/publication/1/")) {
      const action = path.split("/")[3];
      state.actions = [...(state.actions ?? []), action];
      const live = state.snapshots?.find((s) => s.active);
      if (action === "freeze" && live) live.frozen_at = "2026-12-06T08:00:00Z";
      if (action === "unfreeze" && live) live.frozen_at = null;
      if (action === "unpublish" && live) { live.active = false; live.status = "archived"; }
      if (action === "rollback") {
        for (const s of state.snapshots ?? []) { s.active = s.id === request.postDataJSON().snapshot_id; s.status = s.active ? "published" : "archived"; }
      }
      return json({ program_id: 1, snapshots: state.snapshots });
    }
    if (path.startsWith("/review/")) {
      const item = state.review.find((r) => r.id === Number(path.split("/")[2]));
      if (!item) return json({ detail: "review_item_not_found" }, 404);
      item.status = request.postDataJSON().status;
      return json({ id: item.id, status: item.status });
    }
    if (path === "/review") {
      const status = new URL(request.url()).searchParams.get("status");
      const items = state.review.filter((r) => r.status === status);
      return json({ kinds: Object.fromEntries(items.map((r) => [r.kind, 1])), items });
    }
    return json({ detail: "not_found" }, 404);
  });
}

const fresh = (): State => ({ signedIn: false, setup: true, process: true, jobs: {}, review: [
  { id: 11, kind: "program_mismatch", status: "open", handle: "UFN-BDTD/763", title: "Um trabalho de teste",
    detail: { program_name: "Mestrado em Ciências da Saúde e da Vida", collection: "450" }, resolution: null, created_at: "" },
] });

async function axe(page: Page, name: string) {
  await settled(page);
  expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  const result = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(result.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
  await page.screenshot({ path: `test-results/screens/admin-${name}-${page.viewportSize()?.width}.png`, fullPage: true });
}

for (const width of [360, 1280]) {
  test(`admin at ${width}px: setup, programs, harvest job and review`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    const state = fresh();
    await mockAdmin(page, state);

    await page.goto("/admin/coleta");
    await expect(page).toHaveURL(/\/admin\/entrar\?next=/);
    await expect(page.getByRole("heading", { name: "Criar a conta de administração" })).toBeVisible();
    await axe(page, "setup");
    await page.getByLabel("Código de uso único").fill("123");
    await page.getByLabel("E-mail").fill("admin@example.org");
    await page.getByLabel("Senha").fill("errada-errada");
    await page.getByRole("button", { name: "Criar conta" }).click();
    await expect(page.getByRole("alert")).toHaveText("E-mail ou senha incorretos.");
    await page.getByLabel("Senha").fill("correct horse battery");
    await page.getByRole("button", { name: "Criar conta" }).click();

    await expect(page.locator("main h1")).toHaveText("Coleta");
    await axe(page, "harvest");
    await page.getByRole("button", { name: "Atualizar" }).click();
    await expect(page.getByText("Concluída")).toBeVisible();

    await page.goto("/admin/programas");
    await expect(page.locator("main h1")).toHaveText("Programas");
    await axe(page, "programs");
    await page.getByRole("switch").first().click();
    await expect(page.getByText("Salvo.")).toBeVisible();
    expect(state.process).toBe(false);
    await page.getByRole("button", { name: "Testar conexão" }).click();
    await expect(page.getByRole("status").first()).toContainText("Conectado: UFN");

    await page.goto("/admin/limpeza");
    await expect(page.locator("main h1")).toHaveText("Limpeza e revisão");
    await axe(page, "cleaning");
    await expect(page.getByText("Um trabalho de teste")).toBeVisible();
    await page.getByLabel("Nota").fill("a coleção decide");
    await page.getByRole("button", { name: "Descartar" }).click();
    await expect(page.getByText("Nada nesta lista.")).toBeVisible();
    expect(state.review[0].status).toBe("dismissed");
  });
}

for (const width of [360, 1280]) {
  test(`admin Textos at ${width}px: sections, context tokens and works to look at`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    const state = { ...fresh(), signedIn: true, setup: false };
    await mockAdmin(page, state);

    await page.goto("/admin/textos");
    await expect(page.locator("main h1")).toHaveText("Textos");
    await expect(page.getByText("Uma dissertação parcial")).toBeVisible();
    await expect(page.getByText("Conclusão em branco")).toBeVisible();
    await expect(page.getByText("Perfis convertidos")).toBeVisible();
    await axe(page, "texts");
    await page.getByRole("button", { name: "Extrair textos" }).click();
    await expect(page.getByText("Concluída")).toBeVisible();
  });
}

for (const width of [360, 1280]) {
  for (const theme of ["light", "dark"] as const) {
    test(`admin OpenAlex e ODS at ${width}px ${theme}: taxonomy, fields, SDGs and a job`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await prepare(page, theme);
      const state = { ...fresh(), signedIn: true, setup: false };
      await mockAdmin(page, state);

      await page.goto("/admin/openalex");
      await expect(page.locator("main h1")).toHaveText("OpenAlex e ODS");
      await expect(page.getByText("4.516 tópicos")).toBeVisible();
      await expect(page.getByText("Ciência dos Materiais")).toBeVisible();
      await expect(page.getByRole("rowheader", { name: /ODS 3 Saúde/ })).toBeVisible();
      await expect(page.getByRole("rowheader", { name: /ODS 7/ })).toHaveCount(0);
      await axe(page, `openalex-${theme}`);
      await page.getByRole("button", { name: "Marcar ODS" }).click();
      await expect(page.getByText("Concluída")).toBeVisible();
      expect(state.jobs[7].kind).toBe("sdg");
    });
  }
}

test("admin OpenAlex e ODS in English", async ({ page }) => {
  await page.setViewportSize({ width: 768, height: 900 });
  await prepare(page, "light");
  await mockAdmin(page, { ...fresh(), signedIn: true, setup: false });
  await page.goto("/admin/openalex?lang=en");
  await expect(page.locator("main h1")).toHaveText("OpenAlex and SDGs");
  await expect(page.getByRole("rowheader", { name: /SDG 3 Health/ })).toBeVisible();
  await axe(page, "openalex-en");
});

const SNAPSHOTS = (): Row[] => [
  { id: 3, version: 2, run_id: 849, status: "published", published_at: "2026-12-06T08:00:00Z", frozen_at: null, active: true, counts: { paper: 244 } },
  { id: 2, version: 1, run_id: 391, status: "archived", published_at: "2026-12-05T08:00:00Z", frozen_at: null, active: false, counts: { paper: 244 } },
];

for (const width of [360, 1280]) {
  for (const theme of ["light", "dark"] as const) {
    test(`admin Relatórios at ${width}px ${theme}: run report, language, CSV`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await prepare(page, theme);
      await mockAdmin(page, { ...fresh(), signedIn: true, setup: false });
      await page.goto("/admin/relatorios");
      await expect(page.locator("main h1")).toHaveText("Relatórios");
      await expect(page.getByRole("heading", { name: "Programa de Pós-Graduação em Nanociências (PPGNano)" })).toBeVisible();
      await expect(page.getByRole("rowheader", { name: /T01 Nanoemulsões com óleos essenciais/ })).toBeVisible();
      await expect(page.getByText("Essential oil nanoemulsions and food applications (2015, Food Research International)")).toBeVisible();
      await expect(page.getByText("Sem artigos do OpenAlex ligados a este tópico.")).toBeVisible();
      await axe(page, `reports-${theme}`);
      const csv = page.waitForEvent("download");
      await page.getByRole("button", { name: "Baixar CSV" }).first().click();
      expect((await csv).suggestedFilename()).toBe("relatorio-PPGNano-run-849-topicos-pt.csv");
      await page.getByRole("combobox", { name: "Idioma do relatório" }).click();
      await page.getByRole("option", { name: "English" }).click();
      await expect(page.getByRole("rowheader", { name: /T01 Nanoemulsions with essential oils/ })).toBeVisible();
      await expect(page.getByRole("heading", { name: "Topics in detail" })).toBeVisible();
      await expect(page.locator("main h1")).toHaveText("Relatórios");
    });

    test(`admin Publicação at ${width}px ${theme}: publish, freeze, roll back`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await prepare(page, theme);
      const state = { ...fresh(), signedIn: true, setup: false, snapshots: SNAPSHOTS() };
      await mockAdmin(page, state);
      await page.goto("/admin/publicacao");
      await expect(page.locator("main h1")).toHaveText("Publicação");
      await expect(page.getByText("Versão 2 no ar desde")).toBeVisible();
      await axe(page, `publication-${theme}`);

      await page.getByRole("button", { name: "Publicar", exact: true }).click();
      await expect(page.getByRole("alertdialog")).toContainText("Publicar uma nova versão de PPGNano?");
      await axe(page, `publication-dialog-${theme}`);
      await page.getByRole("alertdialog").getByRole("button", { name: "Publicar" }).click();
      await expect(page.getByText("Concluída")).toBeVisible();
      expect(state.jobs[7].kind).toBe("publish");

      await page.getByRole("button", { name: "Congelar" }).click();
      await page.getByRole("alertdialog").getByRole("button", { name: "Congelar" }).click();
      await expect(page.getByText("Congelada", { exact: true })).toBeVisible();
      await expect(page.getByRole("button", { name: "Despublicar" })).toBeDisabled();
      await expect(page.getByRole("button", { name: "Voltar para esta" })).toBeDisabled();
      await page.getByRole("button", { name: "Descongelar" }).click();
      await page.getByRole("alertdialog").getByRole("button", { name: "Descongelar" }).click();
      await page.getByRole("button", { name: "Voltar para esta" }).click();
      await page.getByRole("alertdialog").getByRole("button", { name: "Voltar para esta" }).click();
      await expect(page.getByText("Versão 1 no ar desde")).toBeVisible();
      expect(state.actions).toEqual(["freeze", "unfreeze", "rollback"]);
    });
  }
}

for (const width of [360, 1280]) {
  test(`admin Jobs at ${width}px: history, filter and log`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "light");
    const state = { ...fresh(), signedIn: true, setup: false };
    state.jobs[114] = { id: 114, kind: "literature", status: "done", progress: 1, error: null, created_at: "", started_at: "2026-12-06T07:40:00Z", finished_at: "2026-12-06T08:10:00Z", params: {}, result: {}, log: "literature.query 1\n" };
    await mockAdmin(page, state);
    await page.goto("/admin/jobs");
    await expect(page.locator("main h1")).toHaveText("Tarefas");
    await expect(page.getByRole("rowheader", { name: "114" })).toBeVisible();
    await axe(page, "jobs");
    await page.getByRole("combobox", { name: "Estado" }).click();
    await page.getByRole("option", { name: "Falhou" }).click();
    await expect(page.getByRole("rowheader", { name: "114" })).toHaveCount(0);
    await expect(page.getByRole("rowheader", { name: "113" })).toBeVisible();
    await page.getByRole("combobox", { name: "Estado" }).click();
    await page.getByRole("option", { name: "Todos os estados" }).click();
    await page.getByRole("button", { name: "Abrir a tarefa 114" }).click();
    await expect(page.getByText("Registro da tarefa")).toBeVisible();
  });
}

test("admin Relatórios, Publicação and Jobs in English", async ({ page }) => {
  await page.setViewportSize({ width: 768, height: 900 });
  await prepare(page, "light");
  await mockAdmin(page, { ...fresh(), signedIn: true, setup: false, snapshots: SNAPSHOTS() });
  await page.goto("/admin/relatorios?lang=en");
  await expect(page.locator("main h1")).toHaveText("Reports");
  await expect(page.getByRole("heading", { name: "Topics in detail" })).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Tópicos em detalhe" })).toBeVisible();  // the report keeps PT by default
  await axe(page, "reports-en");
  await page.goto("/admin/publicacao?lang=en");
  await expect(page.getByText("Version 2 live since")).toBeVisible();
  await axe(page, "publication-en");
  await page.goto("/admin/jobs?lang=en");
  await expect(page.getByRole("columnheader", { name: "Duration" })).toBeVisible();
  await axe(page, "jobs-en");
});

for (const width of [360, 1280]) {
  test(`admin account menu at ${width}px: change language and sign out`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await prepare(page, "dark");
    await mockAdmin(page, { ...fresh(), signedIn: true, setup: false });
    await page.goto("/admin/programas");
    await expect(page.locator("main h1")).toHaveText("Programas");
    const account = page.getByRole("button", { name: "admin@example.org" });
    const open = async () => {
      if (!(await account.isVisible())) await page.locator("header").getByRole("button").first().click();
      await account.click();
    };
    await open();
    await settled(page);
    await page.screenshot({ path: `test-results/screens/admin-account-${width}.png` });
    await page.getByRole("menuitem", { name: "English" }).click();
    await expect(page.locator("main h1")).toHaveText("Programs");
    await open();
    await page.getByRole("menuitem", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/admin\/entrar/);
  });
}
