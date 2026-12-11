# Configuration

Everything is set in `.env` (copied from `.env.example`, never committed). The API and the worker check it at start
and name any missing or wrong variable. After a change, `make up` recreates what changed.

## Variables

| Variable | Default | What it sets |
|---|---|---|
| `COMPOSE_PROFILES` | `gpu` | The worker: `gpu` or `cpu`; add `tunnel` for the public address (`gpu,tunnel`) |
| `COMPOSE_PROJECT_NAME` | `astas` | Needed only for a second copy on the same machine |
| `WEB_PORT`, `API_PORT` | `8080`, `8000` | Ports on the host; the API listens on `127.0.0.1` only |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | `astas`, `astas`, — | Database; the password is required |
| `ADMIN_SETUP_TOKEN` | generated | One-time code for creating the admin account; empty: the API prints one in its log |
| `PUBLIC_ORIGIN` | `http://localhost:8080` | The address the browser uses; admin changes must come from it |
| `TEDE_OAI_URL`, `TEDE_METADATA_PREFIX` | UFN's TEDE, `xoai` | The OAI-PMH source |
| `LOG_DIR` | `logs` | Where the job and admin logs go |
| `OPENALEX_API_KEY` | — | OpenAlex key (free: US$ 1 a day) |
| `OPENALEX_ROUTE` | `gpu` | Topic classifier: `gpu` (local) or `api` |
| `LITERATURE_MAX_TOKENS` | `512` | Tokens of each related article read by BGE-M3 |
| `LLM_PROVIDER` | `ollama` | `ollama`, `deepseek` or `openai_compatible` |
| `OLLAMA_URL`, `OLLAMA_MODEL` | host's Ollama, `qwen3:14b` | The local model |
| `DEEPSEEK_API_KEY`, `DEEPSEEK_MODEL` | —, `deepseek-flash` | DeepSeek's API |
| `LLM_API_BASE_URL`, `LLM_API_KEY`, `LLM_API_MODEL` | — | Any API with OpenAI's chat completions (base URL up to `/v1`) |
| `LLM_FALLBACK` | `none` | A second provider for answers the first one got wrong |
| `TOPIC_TEXT` | `profile` | `profile` or `abstract` |
| `TOPIC_METHOD` | `bertopic` | `bertopic`, `nmf` or `lda` |
| `TOPIC_CLUSTERING` | `kmeans` | For BERTopic: `kmeans` or `hdbscan` |
| `TOPIC_EMBEDDING` | `e5-instruct` | For BERTopic: `e5-instruct` or `bge-m3` |
| `CLOUDFLARE_TUNNEL_TOKEN` | — | Token of the optional tunnel |

[method.md](method.md) explains each default.

## Common changes

**Another LLM.** For a local model, pull it in Ollama and set `OLLAMA_MODEL`. For an API, set `LLM_PROVIDER` and its
key; with `openai_compatible`, any provider that speaks OpenAI's chat completions (OpenAI itself, GLM and others).
Answers are cached by provider, model and prompt, so a change asks again only what is new.

**Another topic model.** Set the `TOPIC_*` variables, or pass them to one run of the `topics` job:

```sh
docker compose exec worker-gpu python -m worker enqueue topics --params '{"text": "abstract", "method": "nmf"}'
```

The jobs built on a run (labels, reassignment, facets, similar works, literature, publication) take that run's id as
`run`, or use the chosen run of the latest `topics` job.

**No GPU.** See [cpu_gpu.md](cpu_gpu.md): `COMPOSE_PROFILES=cpu`, `LLM_PROVIDER=deepseek` (or another API) and
`OPENALEX_ROUTE=api`.

**A second copy on the same machine.** Another folder, `COMPOSE_PROJECT_NAME=astas-second`, other `WEB_PORT`,
`API_PORT` and `PUBLIC_ORIGIN`. Compose keeps separate containers and a separate database volume.

**Separate executions from one folder.** `config/run/<run>.env` holds what an execution changes over `.env` (machine
profile, LLM, OpenAlex route, topic model, `LOG_DIR`), never a secret. `make <target> RUN=<run>` loads it after `.env`
and gives the run its own Compose project (`astas-<run>`): its own database, caches and `logs/<run>/`. The runs of the
final study are `common` (the machine-independent jobs, run once), `r1`, `r2` and `r3` (GPU, local) and `cpu` (APIs),
with `cpu-smoke` for a trial on 3 works. `make dump RUN=common` saves a run's database and `make restore-common
RUN=r1 DUMP=…` starts another run from it. Every job writes its run and the code's commit in `job.started`.

**A public address.** Create a tunnel in the Cloudflare dashboard with a public hostname pointing to `http://web:80`,
paste its token in `CLOUDFLARE_TUNNEL_TOKEN`, add `tunnel` to `COMPOSE_PROFILES` and set `PUBLIC_ORIGIN` to the https
address. Without the profile, nothing of Cloudflare runs.

**Another program or institution.** `config/programs.yaml` lists each program's TEDE collection, public slug, names
and logo; `config/capes.yaml` its CAPES codes; `config/research_lines.yaml` how its lines are written on the
dashboard. `TEDE_OAI_URL` points to another DSpace repository with OAI-PMH.

## Running the jobs

From the admin (`/admin`, Tarefas and the other screens), or on the command line:

```sh
docker compose exec worker-gpu python -m worker enqueue harvest --params '{"mode": "full"}'
docker compose exec worker-gpu python -m worker list
docker compose exec worker-gpu python -m worker cancel 12
docker compose exec worker-gpu python -m worker check     # the machine the worker sees
```

Use `worker-cpu` on a CPU machine. The order of a full run is in [benchmark.md](benchmark.md). With a run,
`make job RUN=r1 KIND=topics PARAMS='{"text": "abstract"}'` queues a job and waits for it (`python -m worker wait ID`),
failing when the job fails, and `make jobs RUN=r1` lists the run's jobs.
