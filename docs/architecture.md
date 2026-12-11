# Architecture

ASTAS is four containers and a set of jobs. Everything a visitor sees is computed beforehand and published as a
fixed version; no model runs while a page is served.

```mermaid
flowchart LR
    TEDE[(TEDE<br/>OAI-PMH)] --> W
    OA[(OpenAlex API)] --> W
    CAPES[(CAPES catalogue)] --> W
    LLM[(Ollama or<br/>an LLM API)] --> W
    W[worker<br/>gpu or cpu] --> DB[(PostgreSQL<br/>work + pub)]
    API[api<br/>FastAPI] --> DB
    WEB[web<br/>nginx + Vue] --> API
    ADMIN((admin)) --> WEB
    VISITOR((visitor)) --> WEB
    TUNNEL[tunnel<br/>optional] --> WEB
```

| Container | What it does | Image |
|---|---|---|
| `db` | PostgreSQL 18 with pgvector | `pgvector/pgvector` |
| `api` | Public, dashboard and admin routes; applies the migrations at start | `docker/python.Dockerfile`, target `api` |
| `web` | The built Vue app; proxies `/api` | `docker/web.Dockerfile` |
| `worker-gpu` or `worker-cpu` | Runs the jobs, one at a time | `docker/python.Dockerfile`, target `worker-gpu` or `worker-cpu` |
| `tunnel` | Optional Cloudflare Tunnel to a public domain | `cloudflare/cloudflared` |

`COMPOSE_PROFILES` in `.env` picks the worker: `gpu` (PyTorch with CUDA) or `cpu` (CPU-only PyTorch). The two
dependency groups exclude each other (`pyproject.toml`), so an image never carries both.

## Code

| Folder | Content |
|---|---|
| `core/data/` | Harvest (OAI-PMH), web check, cleaning, people, duplicates, years, PDFs, load, CAPES catalogue |
| `core/corpus/` | Final PDF version, page reading, sections, English abstract, tokens, embeddings |
| `core/llm/` | LLM client (Ollama, DeepSeek, OpenAI-compatible), the research-theme profile |
| `core/model/` | Topic models, measures, the search over settings and seeds, labels, reassignment, facets, research lines, similar works |
| `core/openalex/` | OpenAlex client, taxonomy, topic classifier, yearly series, SDGs, related literature, the trend analysis |
| `core/publication.py` | Publish, roll back, freeze |
| `core/report.py`, `core/run_report.py` | The report of a run; the time and cost table from the logs |
| `core/jobs.py`, `worker/` | The job queue and the worker; `worker/handlers.py` maps each job kind to `core` |
| `api/` | FastAPI: `routes/public.py`, `routes/dashboard.py`, `routes/admin*.py`, `auth.py` |
| `web/` | Vue 3 with FUSE UI; `src/pages` (dashboard), `src/pages/admin`, `e2e/` (Playwright) |
| `migrations/` | Alembic; one initial migration |
| `config/` | Programs, CAPES codes, research line names, SDGs, palette, title terms |

## Data: `work` and `pub`

`work` holds everything the worker and the admin write. `pub` holds one copy of a program per published snapshot,
and `pub.active_snapshot` says which one is live. The dashboard reads only `pub`, so a job running in `work` never
changes what visitors see until the next publication. Each entity is declared once as a column mixin
(`core/db/models.py`) and built in both schemas.

## Jobs

Jobs wait in `work.job`. The worker claims the oldest one with `FOR UPDATE SKIP LOCKED`; a partial unique index lets
only one run at a time. A running job sends a heartbeat every 10 s; one without a heartbeat for 60 s returns to the
queue, up to three times. A cancelled job stops between items. Every job writes `logs/jobs/<id>-<kind>.jsonl`
([logs.md](logs.md)).

| Job | Needs | Writes |
|---|---|---|
| `harvest` | TEDE | `oai_record` |
| `web_check` | TEDE | the job result |
| `clean` | TEDE | `paper`, `researcher`, `authorship`, `paper_file`, `review_item`, PDFs in `media/` |
| `extract` | PDFs | `paper_section`, the final version |
| `tokens` | Hugging Face (tokenizer) | `paper_section.tokens` |
| `embed` | encoders | `embedding` (`abstract`) |
| `capes_lines` | CAPES open data | `research_line`, `paper_line` (`capes`) |
| `profiles` | LLM, encoders | `paper_profile`, `embedding` (`profile`) |
| `topics` | profiles or abstracts | `model_run`, `topic`, `paper_topic`, `metric` |
| `labels`, `reassign` | LLM | `topic.label`, the job result |
| `facets` | profiles | `facet` |
| `lines` | LLM | `paper_line` (`llm`) |
| `openalex_taxonomy`, `openalex_classify`, `openalex_trends` | OpenAlex (and the GPU classifier) | `openalex_topic`, `paper_openalex_topic`, `openalex_trend` |
| `sdg` | the SDG classifier | `sdg`, `paper_sdg` |
| `literature` | OpenAlex, BGE-M3 | `literature_item`, `openalex_vector` |
| `similar` | embeddings | `related_work`, `paper_projection` |
| `publish` | all of the above | a snapshot in `pub` |

A job built on a topic model takes `run` in its parameters or, without it, the chosen run of the latest `topics` job.

## Privacy

The public pages need no login, set no cookie and keep no access log: nginx logs only `/admin` and `/api/admin`, and
the public API logs counts and times only. The admin is a single account, with Argon2id passwords, hashed session
tokens, a lock after ten wrong passwords and an origin check on every change.

## Future work

When an external API fails in the middle of a job (no balance, rate limit, invalid key), the job fails with a clear
message and keeps what it already received in the cache; running it again continues from there. A fuller flow is
planned: a dialog in the admin that offers to check the API, keep the job pending to retry later, cancel it with
confirmation, or go on with the fallback provider, warned that results may differ. The pending state would live in
the existing PostgreSQL queue and cache.
