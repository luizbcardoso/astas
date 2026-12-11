# ASTAS

**AI-Driven Scientific Trend Analysis System.** ASTAS maps the research topics of a graduate program's theses and
dissertations and compares them with the world's literature in OpenAlex. It was built at the Graduate Program in
Nanosciences (PPGNano) of Universidade Franciscana (UFN), on the 244 works of its repository.

Leia em português: [README.pt-BR.md](README.pt-BR.md).

![Início of the PPGNano dashboard](docs/images/home-1280-light-pt-BR.png)

| Topics on the map | A topic | Works, on a phone | The program in the world |
|---|---|---|---|
| ![Map](docs/images/map-1280-dark-en.png) | ![Topic](docs/images/topic-1280-light-pt-BR.png) | ![Works](docs/images/works-360-light-pt-BR.png) | ![World](docs/images/world-1280-light-en.png) |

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

Developed by Luiz Batista Cardoso.

## License

Code under the [MIT License](LICENSE). Issues are welcome ([CONTRIBUTING.md](CONTRIBUTING.md)).
