# Installing on a GPU machine or on a CPU-only machine

The same code runs on both; only `.env` changes.

| Variable | GPU machine | CPU-only machine |
|---|---|---|
| `COMPOSE_PROFILES` | `gpu` (worker with PyTorch and CUDA 13.0) | `cpu` (worker with CPU-only PyTorch) |
| `LLM_PROVIDER` | `ollama` (Qwen3-14B on the host's Ollama) | `deepseek`, or `openai_compatible` with `LLM_API_*` |
| `OPENALEX_ROUTE` | `gpu` (the local 8-bit classifier) | `api` (OpenAlex's classifier, US$ 0.01 a work) |
| `LLM_FALLBACK` | `deepseek` or `openai_compatible`, if wanted | `none` (the primary is already an API) |

Nothing else: the encoders use the GPU when PyTorch sees one, in half precision, and the CPU otherwise, in full
precision (several times faster there than half).

## Requirements

| | GPU machine | CPU-only machine |
|---|---|---|
| Docker with Compose | yes | yes |
| GPU | NVIDIA, 16 GB tested (RTX A4000), with the NVIDIA Container Toolkit | — |
| Ollama on the host | with `qwen3:14b` pulled | — |
| Keys | OpenAlex (free) | OpenAlex and an LLM API |
| Disk for `models/` | 22 GB (7.4 GB of encoders, 15 GB of topic classifier), plus Qwen3-14B in Ollama | 7.4 GB |

## Steps

1. `cp .env.example .env`; set `POSTGRES_PASSWORD`, the keys and the variables of the table.
2. `make up` builds and starts `db`, `api`, `web` and the worker of the profile, and creates `media/`, `models/`,
   `data/` and `logs/` as your user.
3. `make openalex-sdgs` fetches the SDG classifier at its pinned commit and runs its own check.
4. GPU only: `make openalex-classifier` downloads the topic classifier and checks each file's sha256.
5. Open `http://localhost:8080/admin` (or your `WEB_PORT`) and create the account with the setup code
   (`ADMIN_SETUP_TOKEN`, or the code the API printed: `docker compose logs api`).
6. In Programas, switch on "processar" and "publicar" for the programs you want.
7. Run the jobs in the order of [benchmark.md](benchmark.md), from the admin or with
   `docker compose exec worker-<gpu|cpu> python -m worker enqueue <kind>`.

`make down` stops everything; the database stays in its volume.

## What the CPU-only machine does not do

- The local OpenAlex topic classifier, which needs a GPU: `OPENALEX_ROUTE=api` classifies through OpenAlex instead.
- The local LLM: an API takes its place, at a price ([costs.md](costs.md)).

## Times measured

A full run on PPGNano (244 works) with an empty database, on one machine (Intel i7-13700 with 24 threads; NVIDIA RTX
A4000 for the GPU run), before the CPU speed-ups described below. The GPU column is the first run of each job without
cache.

| Job | CPU (min) | GPU (min) | Bound by |
|---|---:|---:|---|
| harvest, web check, tokens, taxonomy, publication | < 1 each | < 1 each | network or database |
| clean (with the PDF downloads) | 3.0 | 3.0 | network and CPU |
| extract | 5.0 | 3.7 | CPU |
| embed | 45 | 2.5 | **encoders** |
| capes_lines | 23.9 | 18.1 | network (CAPES files) |
| profiles (DeepSeek on CPU, Qwen3-14B on GPU) | 78.1 | 117.8 | LLM |
| topics | 10.9 | 11.8 | CPU |
| labels | 0.6 | 6.6 | LLM |
| reassign | 2.8 | 5.6 | LLM |
| lines by the LLM | 9.3 | 54.1 | LLM |
| openalex_classify | API | 2.4 | **GPU** locally |
| openalex_trends | 0.4 | 0.9 | network |
| sdg (3 runs) | 57.5 | 0.7 | **encoder** |
| literature | 260.6 | 24.8 | **encoder** (about 20 thousand candidate articles through BGE-M3) |

The encoders are what the GPU speeds up, 10 to 60 times. The LLM steps are faster on the CPU machine, because the API
does the work remotely.

### Speed-ups for the CPU, in this code

Measured on the same CPU with 64 texts of 512 tokens:

| Encoder | Before | After |
|---|---|---|
| e5 instruction model | half precision, 174 s | full precision, 49 s (3.6×) |
| BGE-M3 in the literature job | 512 tokens, 48 s | 256 tokens, 25 s (1.9×), with `LITERATURE_MAX_TOKENS=256` |

- The e5, SPECTER2 and SDG encoders load in full precision on a CPU; on a GPU each keeps its own precision.
- The SDG job runs once on a CPU, where its runs repeat exactly, and three times on a GPU.
- The literature job keeps each article's vector, so running it again encodes only new articles.

The times of a full run with these speed-ups are measured by the protocol of [benchmark.md](benchmark.md).
