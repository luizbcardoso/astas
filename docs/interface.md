# Interface: how the dashboard and the admin are built, and the rules to keep

The web app is Vue 3 with [FUSE UI](https://fuseui.overclk.tech/) components, charts on
[Unovis](https://unovis.dev/) through FUSE's chart components, and vue-i18n. The source is in `web/src`.

## Rules

- **FUSE components as the library ships them.** FUSE's CLI copies a component into `web/src/ui` (and charts
  into `web/src/charts`, their locales into `web/src/lib`); that code is not edited. Look is adjusted through tokens
  (`web/src/assets/css/theme.css`) and props. What FUSE lacks is composed from its components or taken from an
  established library (the map uses Unovis's Scatter directly, which colours each point and has point events).
- **Every text in the translation files.** `web/src/locales/pt-BR.json` and `en.json`, the same keys in both (a unit
  test checks it). Portuguese is the default; the language is chosen in the sidebar and kept in the browser.
- **Three widths, two themes, two languages.** Every screen is checked at 360, 768 and 1280 px, light and dark,
  Portuguese and English. The sidebar shows from 1280 px; below, a top bar opens it as a drawer. Phones get cards
  where desktops get tables.
- **Nothing depends on hover.** Every value is written, not only shown in a tooltip; every action is a visible
  control.
- **Touch targets of at least 24 × 24 px** (WCAG 2.2, criterion 2.5.8, level AA), checked by the end-to-end tests.
- **Colour is never the only cue.** A topic's colour follows its large area (`config/palette.yaml`, checked for
  contrast and colour-blind distinction by `web/tests/palette.test.ts`), and the topic code and the area name are
  always written. SDG colours are the official ones, shown as a dot beside the written number.
- **AI is marked.** Labels, research lines and SDGs given by a model carry the "gerado por IA" mark.
- **No tracking.** No cookie on public pages, no analytics, no external font or script.

## Pages

| Dashboard (`/dashboard/<slug>`) | Admin (`/admin`) |
|---|---|
| Início: works, research lines, works per year, topics with the most works, what changed, SDGs | Programas: process and publish switches, questionnaire link, OAI-PMH test |
| Tópicos and each topic: map, works, facets, lines, world series, related literature | Coleta and Limpeza: harvest, check, cleaning and the review queue |
| Trabalhos and each work: search in Portuguese and English, filters, similar works | Textos: versions, sections, tokens, embeddings |
| Mundo: the program in OpenAlex's classification and each topic against the world and Brazil | OpenAlex e ODS: taxonomy, classification, series, SDGs |
| Como foi feito: the method in plain language and the published model's measures | Relatórios (prints to PDF), Publicação, Tarefas |

The dashboard shows a questionnaire invitation only when the program has a link set in Programas.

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
