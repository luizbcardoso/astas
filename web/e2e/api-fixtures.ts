const label = (pt: string, en: string) => ({ pt, en });
const periods = (a: number, b: number, c: number) => [
  { period: "2008–2014", works: a, share: a / 10 },
  { period: "2015–2020", works: b, share: b / 10 },
  { period: "2021–2026", works: c, share: c / 10 },
];

export const TOPICS = [
  { code: "T01", label: label("Nanocápsulas para a pele", "Nanocapsules for skin"), terms: ["skin", "nanocapsule"], works: 2, doctorate: 1, area: "life_sciences", periods: periods(1, 1, 0) },
  { code: "T02", label: label("Grafeno e moléculas", "Graphene and molecules"), terms: ["graphene", "molecule"], works: 1, doctorate: 0, area: "physical_sciences", periods: periods(0, 0, 1) },
  { code: "T03", label: label("Genes no câncer", "Genes in cancer"), terms: ["gene", "cancer"], works: 0, doctorate: 0, area: "health_sciences", periods: periods(0, 0, 0) },
];

const card = (id: number, title: string, year: number, degree: string, topic: number) => ({
  id, title, title_en: `${title} (en)`, year, degree, author: `Autora ${id}`,
  topic: { code: TOPICS[topic].code, label: TOPICS[topic].label },
});
export const WORKS = [card(1, "Hidrogel com nanocápsulas", 2012, "master", 0), card(2, "Nanocápsulas e radiação solar", 2018, "doctorate", 0), card(3, "Grafeno funcionalizado", 2024, "master", 1)];

const sdg = (id: number, pt: string, en: string, color: string) => ({ id, short: { pt, en }, name: { pt: `${pt} (nome completo)`, en: `${en} (full name)` }, color });
export const SDGS = [sdg(3, "Saúde", "Health", "#4C9F38"), sdg(6, "Água", "Water", "#26BDE2")];
const article = (id: string, title: string) => ({ id, title, year: 2020, venue: "Journal Example", url: `https://openalex.org/${id}`, terms: ["skin", "nanocapsule"] });

const line = (id: number, pt: string, en: string, works: number, ai: number, periods: number[], aiPeriods: number[]) =>
  ({ id, label: { pt, en }, works, ai, periods, ai_periods: aiPeriods });
export const LINES = {
  lines: [
    line(21, "Desenvolvimento e caracterização de sistemas bioativos e nanoestruturados", "Development and characterization of bioactive and nanostructured systems", 2, 0, [1, 1, 0], [0, 0, 0]),
    line(22, "Modelagem e simulação de biossistemas e nanomateriais", "Modeling and simulation of biosystems and nanomaterials", 1, 1, [0, 0, 1], [0, 0, 1]),
  ],
  none: { works: 0, ai: 0, periods: [0, 0, 0], ai_periods: [0, 0, 0] },
  unknown: 0,
};

export const OVERVIEW = {
  stats: { works: 3, master: 2, doctorate: 1, first_year: 2012, last_year: 2024, advisors: 2, without_year: 0, co_supervised: 1, open_access: 2, with_sdg: 2 },
  per_year: Array.from({ length: 13 }, (_, i) => ({ year: 2012 + i, master: [0, 12].includes(i) ? 1 : 0, doctorate: i === 6 ? 1 : 0 })),
  periods: ["2008–2014", "2015–2020", "2021–2026"],
  topics: TOPICS,
  grew: [{ code: "T02", label: TOPICS[1].label, area: "physical_sciences", first: 0, last: 1 }],
  shrank: [{ code: "T01", label: TOPICS[0].label, area: "life_sciences", first: 1, last: 0 }],
  sdgs: [{ ...SDGS[0], works: 2 }, { ...SDGS[1], works: 1 }],
  lines: LINES,
};

export const WORK = {
  ...WORKS[0], defended_on: null, abstract_pt: "Resumo escrito à mão para o teste.", abstract_en: "Hand-written abstract for the test.",
  keywords_pt: ["hidrogel", "pele"], keywords_en: ["hydrogel", "skin"], access: "open", source_url: "https://tede.example/1",
  ai: { title_en: true, keywords_en: false }, authors: ["Autora 1"], advisors: ["Orientadora A"], co_advisors: [], committee: ["Banca B"],
  topics: [{ code: "T01", label: TOPICS[0].label, area: "life_sciences", works: 2, primary: true }],
  sdgs: [{ ...SDGS[0], score: 0.8 }],
  line: { id: 21, label: LINES.lines[0].label, ai: false },
  openalex: ["Life Sciences", "Pharmacology", "Pharmaceutical Science", "Drug delivery"],
  similar: [{ ...WORKS[1], similarity: 0.71 }],
  literature: [article("W1", "Nanocapsules in topical delivery")],
};

const TREND = ["2008–2014", "2015–2020", "2021–2026"].map((period, i) => ({ period, program: [0.1, 0.2, 0.3][i], world: [0.001, 0.0012, 0.0015][i], brazil: [0.002, 0.002, 0.0019][i] }));

export const WORLD = {
  classified: 3,
  domains: [{ name: "Life Sciences", area: "life_sciences", works: 2 }, { name: "Physical Sciences", area: "physical_sciences", works: 1 }],
  fields: [{ name: "Pharmacology", area: "life_sciences", works: 2 }, { name: "Materials Science", area: "physical_sciences", works: 1 }],
  subfields: [{ name: "Pharmaceutical Science", works: 2 }, { name: "Materials Chemistry", works: 1 }],
  topics: [{ code: "T01", works: 2, subfields: [{ name: "Pharmaceutical Science", works: 2 }], trend: TREND }, { code: "T02", works: 1, subfields: [{ name: "Materials Chemistry", works: 1 }], trend: TREND }],
  sparse: { threshold: 250, window: 3, checked: 3, last_year: 2025, works: [{ id: 1, title: "Hidrogel com nanocápsulas", year: 2012, topic: "Drug delivery", world: 94 }] },
};

export const MAP = {
  works: 3,
  points: [
    { id: 1, x: 0.1, y: 0.2, code: "T01", area: "life_sciences" },
    { id: 2, x: 0.2, y: 0.1, code: "T01", area: "health_sciences" },
    { id: 3, x: 0.9, y: 0.8, code: "T02", area: "physical_sciences" },
  ],
};

const tally = (values: (string | number)[]) => values.reduce<Record<string, number>>((counts, value) => ({ ...counts, [value]: (counts[value] ?? 0) + 1 }), {});

export function dashboardAnswer(path: string, query: URLSearchParams): unknown {
  if (path === "overview") return OVERVIEW;
  if (path === "topics") return { periods: OVERVIEW.periods, topics: TOPICS };
  if (path === "world") return WORLD;
  if (path === "map") return MAP;
  if (path === "method") return { model: { text: "abstract", method: "nmf", clustering: null, embedding: null, topics: 3, seed: 0 }, metrics: { coverage: 0.95, npmi: 0.12 } };
  if (path === "works") {
    const term = (query.get("q") ?? "").toLowerCase();
    const items = WORKS.filter((work) => (!term || work.title.toLowerCase().includes(term)) && (!query.has("topic") || query.getAll("topic").includes(work.topic.code)));
    return { total: items.length, page: 1, page_size: 10, items: items.map((item) => ({ ...item, matched: term ? 1 : 0 })), terms: term ? [term] : [], all_terms: items.length, facets: { topic: tally(items.map((item) => item.topic.code)), degree: tally(items.map((item) => item.degree)), sdg: {}, line: {}, year: tally(items.map((item) => item.year)) }, topics: term ? [{ code: items[0]?.topic.code ?? "T01", label: TOPICS[0].label, works: items.length }].filter(() => items.length) : [] };
  }
  const topic = path.match(/^topics\/(T\d+)$/);
  if (topic) {
    const found = TOPICS.find((item) => item.code === topic[1]);
    const items = WORKS.filter((work) => work.topic.code === topic[1]);
    const empty = topic[1] === "T03";
    return found && {
      ...found, keywords: empty ? { pt: [], en: [] } : { pt: [{ word: "pele", works: 2 }, { word: "nanocápsulas", works: 1 }], en: [{ word: "skin", works: 2 }, { word: "nanocapsules", works: 1 }] },
      openalex: [{ path: WORK.openalex, works: items.length }], total: items.length, page: 1, page_size: 10, items,
      facets: { nanosystem: empty ? [] : [{ key: "nanoemulsions", value: "nanoemulsions", works: 2 }], application: empty ? [] : [{ key: "skin_cosmetics_and_topical_use", value: "skin, cosmetics and topical use", works: 2 }] },
      sdgs: empty ? [] : [{ ...SDGS[0], works: 2 }],
      lines: empty ? { ...LINES, lines: [] } : { ...LINES, lines: [LINES.lines[0]] },
      trend: { footprint: [{ id: "T1", name: "Drug delivery" }], last_year: 2025, periods: OVERVIEW.periods.map((period, i) => ({ period, program: [0.1, 0.2, 0.3][i], world: [0.001, 0.0012, 0.0015][i], brazil: [0.002, 0.002, 0.0019][i] })) },
      literature: empty ? [] : [article("W2", "Nanocapsules review")],
    };
  }
  if (path === "works/1") return WORK;
  if (path === "works/2") return { ...WORK, ...WORKS[1], abstract_pt: null, abstract_en: null, sdgs: [], literature: [], similar: [], keywords_pt: [], keywords_en: [], line: { id: null, label: null, ai: true } };
  return undefined;
}
