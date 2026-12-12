# Interface: how the dashboard and the admin are built, and the rules to keep

The web app is Vue 3 with [FUSE UI](https://fuseui.overclk.tech/) components, charts on
[Unovis](https://unovis.dev/) through FUSE's chart components, and vue-i18n. The source is in `web/src`.

## Rules

- **FUSE components as the library ships them.** FUSE's CLI copies a component into `web/src/ui` (and charts
  into `web/src/charts`, their locales into `web/src/lib`); that code is not edited. Look is adjusted through tokens
  (`web/src/assets/css/theme.css`) and props. What FUSE lacks is composed from its components or taken from an
  established library. The map of topics is an SVG of its own (`web/src/components/TopicMap.vue`), after
  the bubble treemap of Görtler et al. (2018): one circle per topic, larger with more works, packed side by side
  (`web/src/bubbles.ts`), and one contour around each area, made only of arcs (`web/src/contour.ts`). It does not show which topics are alike; the topic
  page lists the nearest ones.
- **Every text in the translation files.** `web/src/locales/pt-BR.json` and `en.json`, the same keys in both (a unit
  test checks it). Portuguese is the default; the language is chosen in the sidebar and kept in the browser.
- **Three widths, two themes, two languages.** Every screen is checked at 360, 768 and 1280 px, light and dark,
  Portuguese and English. The sidebar shows from 1280 px; below, a top bar opens it as a drawer. Phones get cards
  where desktops get tables.
- **Nothing depends on hover.** Every value is written, not only shown in a tooltip; every action is a visible
  control.
- **Touch targets of at least 24 × 24 px** (WCAG 2.2, criterion 2.5.8, level AA), checked by the end-to-end tests.
- **Colour is never the only cue.** A topic's colour follows its large area (`config/palette.yaml`, checked for
  contrast and colour-blind distinction by `web/tests/palette.test.ts`), and the topic's name is
  always written, without its code (T01): a code means nothing to a first-time reader. Areas are marked by their icon, never by a coloured dot. The program, the world and Brazil are
  marked by their picture (`web/src/components/OriginBadge.vue`), with the name beside it.
- **Colour theme.** The primary blue comes from PPGNano's logo (`#1C4D87`) and the greys have no hue, like the ASTAS logo; the dark page is near black (`#0B0B0B`) with lighter cards. Both are FUSE's own scales recoloured in `web/src/assets/css/theme.css`, so components need no edit.
- **One page header.** Every page but Início opens with FUSE's `PageHeader`, without its divider: title and one-sentence description, the path to the page (`PageCrumbs`) only on a topic and on a work, facts about the page in `meta`, buttons in `actions`. Sections are set apart by space; lines are only for rows of a list.
- **AI is marked.** Labels, research lines and SDGs given by a model carry the "gerado por IA" mark.
- **No tracking.** No cookie on public pages, no analytics, no external font or script.

## Pages

`/` and `/dashboard` open the published program straight away while there is only one. From the second on, `/dashboard`
lists them as cards and the sidebar gains a selector under the logo that keeps the reader in the same section; nothing has to be changed in the code. A program with no
picture and no entry in `BANNER_COLOR` gets the ASTAS blue and molecule.

When data fails to load, or an address does not exist, the page shows the ASTAS molecule with a broken or missing
piece (`PageState.vue`, `BrokenMolecule.vue`), one sentence and one button.

| Dashboard (`/dashboard/<slug>`) | Admin (`/admin`) |
|---|---|
| Início: banner with the search (its picture is `public/brand/programs/<slug>-banner.webp` and its colour `BANNER_COLOR` in `program.ts`, both optional; the ppgnano photo is by Ecliptic Graphic on Unsplash, original in `src/assets/images/ppgnano-banner-original.jpg`), the areas with their largest topic beside a small version of the map of topics, the topics that changed the most, each a band as thick as its share in every period, works per year, research lines, SDGs | Programas: process and publish switches, questionnaire link, OAI-PMH test |
| Tópicos (the map of circles) and each topic: a summary in one sentence, a header panel in the area's colour with a faint cloud of the keywords its authors gave, cropped in the corner on large screens (the more works, the larger; screen readers get them as a list), its share per period in the program, the world and Brazil, as lines from one starting point with the change in words, the works flowing to their main nanosystem and application, works, research lines, SDGs, OpenAlex themes, related literature, the nearest topics on the map | Coleta and Limpeza: harvest, check, cleaning and the review queue |
| Trabalhos: search in Portuguese and English, filters (years on a chart; topic, degree, line and SDG with several values and their counts). Each work: the abstract first, keywords and advisors that open a search, its topic beside the title, committee, line, OpenAlex theme and SDGs beside the abstract, similar works and related literature | Textos: versions, sections, tokens, embeddings |
| Mundo: the topics grouped by whether they grow here and in the world, summed up on the Earth's horizon and each change written in words, and the works by large area and OpenAlex field, each as large as its share | OpenAlex e ODS: taxonomy, classification, series, SDGs |
| Como foi feito: the four steps as an illustrated path, the published model's measures in plain words, the AI marks and the limits | Relatórios (prints to PDF), Publicação, Tarefas |

The admin looks like the dashboard: both use the same frame (`web/src/layouts/SiteShell.vue`), page header and section
headers. Each stage of the data (Coleta, Limpeza, Textos, OpenAlex) opens with its actions, one per row with what it
does and when it last ran (`web/src/admin/StageSteps.vue`), and then shows the results.

The dashboard shows no questionnaire invitation; the link set in Programas is only stored.

## Checks

```sh
make web-lint   # ESLint and vue-tsc
make web-test   # unit tests (translations, palette, CSV)
make e2e        # Playwright with axe: every page at 360, 768 and 1280 px, both themes, both languages
make screens    # screenshots on the real published data, for review (not in CI)
```

The end-to-end tests run on simulated API answers (`web/e2e/api-fixtures.ts`), so they need no database.

## Known exceptions

Two places step outside the rules above, each for a reason:

- **Printing the report** (`web/src/pages/admin/ReportsPage.vue`): Reka UI's scroll area sets `overflow` as an inline
  style, which only `!important` overrides; without it a printed table is cut at the screen's width. The rules apply
  only to `@media print`.
- **Free-form job results** (`web/src/admin/api.ts`): job results and review details are JSON written by the worker,
  typed as `Record<string, any>` with the lint rule disabled on that one line; the screens read known keys.
