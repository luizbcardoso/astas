export interface ProgramLogo {
  on_light?: string;
  on_dark?: string;
  vertical_on_light?: string;
  vertical_on_dark?: string;
}

export interface ProgramSummary {
  slug: string;
  acronym: string;
  name: Record<string, string>;
  is_validated: boolean;
  logo: ProgramLogo | null;
  version: number;
}

export interface Program extends ProgramSummary {
  description: Record<string, string> | null;
  founded_on: string | null;
  published_at: string;
  survey_url?: string | null;
}

export type Localized = Record<string, string>;
/** A topic label: PT and EN, and whether the text is still the LLM's (the "gerado por IA" badge). */
export type Label = { pt: string; en: string; ai?: boolean };

export interface Sdg {
  id: number;
  name: Localized;
  short: Localized;
  color: string;
}

export interface Article {
  id: string;
  title: string;
  year: number | null;
  venue: string | null;
  url: string;
  terms: string[];
}
export type Area = "physical_sciences" | "life_sciences" | "health_sciences" | "social_sciences" | "multidisciplinary";
export type Degree = "master" | "doctorate";

export interface PeriodShare {
  period: string;
  works: number;
  share: number;
}

export interface TopicSummary {
  code: string;
  label: Label;
  terms: string[];
  works: number;
  doctorate: number;
  area: Area | null;
  periods: PeriodShare[];
}

/** Works in a research line, `ai` of them with the line assigned by the LLM, and per period. */
export interface LineCount {
  works: number;
  ai: number;
  periods: number[];
  ai_periods: number[];
}

export interface ResearchLine extends LineCount {
  id: number;
  label: Localized;
}

/** The lines of a program or topic; `none` the works the LLM placed in no line, `unknown` those with no line at all. */
export interface LineCounts {
  lines: ResearchLine[];
  none: LineCount;
  unknown: number;
}

export interface TopicChange {
  code: string;
  label: Label;
  area: Area | null;
  first: number;
  last: number;
}

export interface Overview {
  stats: {
    works: number; master: number; doctorate: number; first_year: number | null; last_year: number | null; advisors: number;
    without_year: number; co_supervised: number; open_access: number; with_sdg: number;
  };
  per_year: { year: number; master: number; doctorate: number }[];
  periods: string[];
  topics: TopicSummary[];
  grew: TopicChange[];
  shrank: TopicChange[];
  sdgs: (Sdg & { works: number })[];
  lines: LineCounts;
}

export interface WorkCard {
  id: number;
  title: string;
  title_en: string | null;
  year: number | null;
  degree: Degree;
  author: string;
  topic: { code: string; label: Label; area?: Area | null } | null;
}

export interface Page<T> {
  total: number;
  page: number;
  page_size: number;
  items: T[];
}

export interface Facet {
  key: string;
  value: string;
  works: number;
}

export interface TopicTrend {
  footprint: { id: string; name: string }[];
  periods: { period: string; program: number; world: number | null; brazil: number | null }[];
  last_year: number | null;
}

export interface TopicDetail extends TopicSummary, Page<WorkCard> {
  openalex: { path: string[]; works: number }[];
  facets: { nanosystem: Facet[]; application: Facet[] };
  lines: LineCounts;
  sdgs: (Sdg & { works: number })[];
  trend: TopicTrend;
  literature: Article[];
}

export interface WorkSearch extends Page<WorkCard & { matched: number; missing: string[] }> {
  terms: string[];
  all_terms: number;
  topics: { code: string; label: Label; works: number; all_terms?: number }[];
}

export interface WorkDetail {
  id: number;
  title: string;
  title_en: string | null;
  degree: Degree;
  year: number | null;
  defended_on: string | null;
  abstract_pt: string | null;
  abstract_en: string | null;
  keywords_pt: string[];
  keywords_en: string[];
  access: "open" | "embargoed" | null;
  source_url: string | null;
  pdf_url: string | null;
  ai: { title_en?: boolean; abstract_en?: boolean; keywords_en?: boolean };
  authors: string[];
  advisors: string[];
  co_advisors: string[];
  committee: string[];
  topics: { code: string; label: Label; primary: boolean }[];
  sdgs: (Sdg & { score: number })[];
  /** The CAPES line, or the LLM's (`ai`); `id` null when the LLM placed the work in no line. */
  line: { id: number | null; label: Localized | null; ai: boolean } | null;
  openalex: string[];
  similar: (WorkCard & { similarity: number })[];
  literature: Article[];
}

export interface MapPoint {
  id: number;
  x: number;
  y: number;
  code: string | null;
  area: Area | null;
}

export interface World {
  classified: number;
  domains: { name: string; area: Area | null; works: number }[];
  fields: { name: string; area: Area | null; works: number }[];
  subfields: { name: string; works: number }[];
  topics: { code: string; works: number; subfields: { name: string; works: number }[]; trend: TopicTrend["periods"] }[];
  sparse: { threshold: number; window: number; checked: number; last_year: number | null; works: { id: number; title: string; year: number; topic: string; world: number }[] };
}

export class NotFound extends Error {}

async function get<T>(path: string): Promise<T> {
  const response = await fetch(`/api/public${path}`, { headers: { Accept: "application/json" } });
  if (response.status === 404) throw new NotFound(path);
  if (!response.ok) throw new Error(`${response.status} ${path}`);
  return (await response.json()) as T;
}

function query(params: Record<string, string | number | undefined>): string {
  const entries = Object.entries(params).filter(([, value]) => value !== undefined && value !== "");
  return entries.length ? `?${new URLSearchParams(entries.map(([key, value]) => [key, String(value)]))}` : "";
}

const base = (slug: string) => `/programs/${encodeURIComponent(slug)}`;

export const api = {
  programs: () => get<ProgramSummary[]>("/programs"),
  program: (slug: string) => get<Program>(base(slug)),
  overview: (slug: string) => get<Overview>(`${base(slug)}/overview`),
  topics: (slug: string) => get<{ periods: string[]; topics: TopicSummary[] }>(`${base(slug)}/topics`),
  topic: (slug: string, code: string, page = 1) =>
    get<TopicDetail>(`${base(slug)}/topics/${encodeURIComponent(code)}${query({ page })}`),
  works: (slug: string, params: Record<string, string | number | undefined>) =>
    get<WorkSearch>(`${base(slug)}/works${query(params)}`),
  work: (slug: string, id: string) => get<WorkDetail>(`${base(slug)}/works/${encodeURIComponent(id)}`),
  world: (slug: string) => get<World>(`${base(slug)}/world`),
  method: (slug: string) => get<{ model: { text: string | null; method: string | null; clustering: string | null; embedding: string | null; topics: number; seed: number | null }; metrics: Record<string, number> }>(`${base(slug)}/method`),
  map: (slug: string) => get<{ works: number; points: MapPoint[] }>(`${base(slug)}/map`),
};
