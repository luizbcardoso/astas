<h1 align="center">
<picture><source media="(prefers-color-scheme: dark)" srcset="web/public/brand/astas/astas-horizontal-solid-on-dark.svg"><img src="web/public/brand/astas/astas-horizontal-solid-on-light.svg" alt="ASTAS" width="300"></picture>
</h1>

<p align="center"><b>AI-Driven Scientific Trend Analysis System</b><br>Maps the research topics of a graduate program's theses and dissertations<br>and compares them with the world's literature in OpenAlex.</p>

<p align="center"><a href="#quick-start">Quick start</a>&emsp;<a href="docs/method.md">Method</a>&emsp;<a href="#documentation">Documentation</a>&emsp;<a href="README.pt-BR.md">Português</a></p>

<p align="center"><img src="docs/images/demo.gif" alt="A tour of the dashboard: the program's home, the map of topics, one topic, the program in the world and the dark theme" width="100%"></p>

ASTAS was built at the Graduate Program in Nanosciences (PPGNano) of Universidade Franciscana (UFN), on the 244 works
of its repository. The numbers in the images are from the version published on
9 December 2026.

## What it answers

<table>
<tr>
<td width="50%" valign="top">
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/changes-dark.webp"><img src="docs/images/changes-light.webp" alt="Bands that widen or narrow with each topic's share of the works in three periods"></picture>
<br><b>What is the program researching more, and less?</b><br>Each topic's share of the works, period by period.
</td>
<td width="50%" valign="top">
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/evolution-dark.webp"><img src="docs/images/evolution-light.webp" alt="Lines of one topic's growth: 6.1 times in the program, 33% in the world, almost the same in Brazil"></picture>
<br><b>Does a topic follow the world?</b><br>Its growth in the program, in the world and in Brazil.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.webp"><img src="docs/images/flow-light.webp" alt="Flow from the main nanosystem of 32 works to their main application"></picture>
<br><b>What are the works about?</b><br>From the main nanosystem to its application.
</td>
<td width="50%" valign="top">
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/world-dark.webp"><img src="docs/images/world-light.webp" alt="The Earth's horizon with 7 topics growing only in the world, 4 growing here and in the world and 1 in neither"></picture>
<br><b>What grows here and out there?</b><br>The topics on the horizon, by how they move.
</td>
</tr>
</table>

<p align="center"><img src="docs/images/phones.webp" alt="Four phone screens of the dashboard, in the light and dark themes" width="100%"></p>

<p align="center">Made for phones too, in English and Portuguese, light and dark.</p>

## What it does

```mermaid
flowchart LR
    A[Harvest<br/>TEDE, OAI-PMH] --> B[Clean<br/>people, duplicates, years, PDFs]
    B --> C[Read the PDFs<br/>resumo, introduction, conclusion]
    C --> D[Profile<br/>an LLM writes each work's research theme]
    D --> E[Topics<br/>BERTopic, K chosen by a fixed rule]
    E --> F[Labels and checks<br/>labels, reassignment, facets]
    C --> G[OpenAlex<br/>topics, world series, SDGs, related literature]
    E --> G
    F --> H[Publish<br/>a fixed version]
    G --> H
    H --> I[Public dashboard]
```

- **Public dashboard** (`/dashboard/<program>`), in Portuguese and English, with no login and no tracking: the
  program's topics with their size and trend, the works with search and filters, each work's similar works and
  related world literature, research lines, Sustainable Development Goals, and how each topic compares with the
  world and with Brazil.
- **Admin** (`/admin`): runs the harvest, cleaning and processing jobs, reviews doubtful records, edits labels,
  prints reports and publishes versions.
- **Everything is computed beforehand** and published as a fixed version; nothing runs a model while a page is
  served.

Each step's method, and the experiment that made it the default, is in [docs/method.md](docs/method.md).

## Quick start

You need Docker with Compose. On a machine with an NVIDIA GPU, also the NVIDIA Container Toolkit and
[Ollama](https://ollama.com) with `qwen3:14b`; without a GPU, a DeepSeek (or other) API key instead. An
[OpenAlex](https://openalex.org) key is free.

```sh
git clone https://github.com/luizbcardoso/astas.git && cd astas
cp .env.example .env      # set POSTGRES_PASSWORD and the keys; on a CPU machine see below
make up                   # db, api, web and the worker
make openalex-sdgs        # the SDG classifier
make openalex-classifier  # the OpenAlex topic classifier (GPU machines only)
```

Open `http://localhost:8080/admin`, create the account with the setup code (`docker compose logs api` shows it),
switch the program on in Programas and run the jobs in order ([docs/benchmark.md](docs/benchmark.md)).

**On a CPU-only machine** set, in `.env`:

```sh
COMPOSE_PROFILES=cpu
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=...
OPENALEX_ROUTE=api
```

Nothing else changes; [docs/cpu_gpu.md](docs/cpu_gpu.md) has the details and the times measured on each machine.

## Time and cost

A full run on the 244 works, from an empty database, measured in December 2026:

| | GPU machine (RTX A4000) | CPU-only machine (i7-13700) |
|---|---|---|
| Time | about 4 h 45 min, mostly the local LLM | about 9 h 20 min before the CPU speed-ups in this code, mostly the encoders |
| LLM | local, free | DeepSeek, about US$ 0.85 |
| OpenAlex | about US$ 0.52 | about US$ 0.83 (classifying every work through the API: US$ 2.44) |

Every job logs its time and the price of each call; `make report-run` builds the table
([docs/logs.md](docs/logs.md), [docs/costs.md](docs/costs.md)).

## Documentation

| Page | What |
|---|---|
| [method.md](docs/method.md) | Each step, its parameters and the evidence behind each default ([português](docs/method.pt-BR.md)) |
| [architecture.md](docs/architecture.md) | Containers, code, data, jobs, privacy |
| [configuration.md](docs/configuration.md) | Every variable; changing the model, the LLM, the machine or the address |
| [cpu_gpu.md](docs/cpu_gpu.md) | Installing on a GPU or a CPU-only machine |
| [costs.md](docs/costs.md) | Prices and how to estimate a run |
| [logs.md](docs/logs.md) | What is logged and the time and cost table |
| [benchmark.md](docs/benchmark.md) | The protocol of a full measured run |
| [interface.md](docs/interface.md) | Rules and checks of the dashboard and the admin |

## Development

```sh
make ci     # Python lint, types and tests; web lint, types, unit and end-to-end tests; audits; secret scan
make hooks  # pre-commit: Ruff and gitleaks
```

The tests run in Docker against PostgreSQL and need no GPU. The GitHub workflow runs `make ci` on every push.

## References

The pipeline and the topic modeling are described in:

- CARDOSO, L. B. *et al.* Automated extraction of a digital library to a structured database from a nanosciences
  graduate program. Preprint, 2026 (doi:[10.13140/RG.2.2.15334.59204](https://doi.org/10.13140/RG.2.2.15334.59204)).
- CARDOSO, L. B. *et al.* Automatic mapping of research lines on nanosciences literature with topic modeling, LLMs
  and the OpenAlex classifier. Preprint, 2026 (doi:[10.13140/RG.2.2.14836.59523](https://doi.org/10.13140/RG.2.2.14836.59523)).

## Credits

- **[Universidade Franciscana (UFN)](https://www.ufn.edu.br)** and its Graduate Program in Nanosciences, where ASTAS
  was built.
- **[IBICT](https://www.gov.br/ibict)**, for TEDE, the system of theses and dissertations whose OAI-PMH feed is the
  source of the works.
- **[FUSE UI](https://fuseui.overclk.tech/)** by **Overclock**, the design system of the interface.
- **[OpenAlex](https://openalex.org)** (OurResearch), for the world literature, its topic classifier and its SDG
  classifier, and the **CAPES** catalogue of theses and dissertations, for the research lines.

Developed by [Overclock Tech](https://overclk.tech/).

## License

Code under the [MIT License](LICENSE). Issues are welcome ([CONTRIBUTING.md](CONTRIBUTING.md)).
