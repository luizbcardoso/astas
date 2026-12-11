# Costs

Two external services can cost money: OpenAlex (always used) and an LLM API (used when `LLM_PROVIDER` or
`LLM_FALLBACK` points to one). Every call is logged with its price ([logs.md](logs.md)), and `make report-run` adds
them up per job. The APIs spend what the account holds; when the balance runs out, the job stops with a message
saying so, and the answers already received stay cached, so running it again pays only for what is missing.

## Prices

**OpenAlex** ([example costs](https://help.openalex.org/access/example-costs/), checked 2026-12-10). A free key
gives US$ 1 a day; each answer states its own price (`meta.cost_usd`), which is what the logs record.

| Call | US$ per call | Used by |
|---|---:|---|
| List with filters, group by (on a list) | 0.0001 | taxonomy, trends, literature (a topic's footprint) |
| Search, semantic search | 0.001 | literature |
| Text classification (`/text/topics`) | 0.01 | topic classifier on the API route |

The price page marks the text classification endpoint as deprecated; it still answered in December 2026.

**DeepSeek** ([pricing](https://api-docs.deepseek.com/quick_start/pricing)), `deepseek-flash`, US$ per million tokens.
The API charges half outside its peak hours (weekdays 01:00–04:00 and 06:00–10:00 UTC are peak); the logged cost
uses the price of the hour of each call.

| | Peak | Off-peak |
|---|---:|---:|
| Input, cache hit | 0.006 | 0.003 |
| Input, cache miss | 0.30 | 0.15 |
| Output | 1.20 | 0.60 |

An `openai_compatible` provider has prices the platform does not know; its calls are logged with their tokens and no
price.

## Estimating a run

With `W` works of the programs processed, `T` topics in the published runs and `F` distinct OpenAlex topics and
subfields to follow:

| Job | Calls | Estimate |
|---|---|---|
| `openalex_taxonomy` | about 55 lists | US$ 0.006, once |
| `openalex_classify`, API route | `W` classifications (only the works the local model cannot classify, on the GPU route) | `W` × US$ 0.01 |
| `openalex_trends` | 2 scopes × `F` group-by calls, plus 2 | (2`F` + 2) × US$ 0.0001 |
| `literature` | per query (`T` + `W`): 1 keyword search, 1 semantic search, up to 3 footprint lists | at most (`T` + `W`) × US$ 0.0023; repeated calls are cached |
| LLM jobs through DeepSeek | profiles: one call per work with a full version; labels: about one per topic; reassignment and lines: one short call per work | measured below |

The years covered do not change the price: each search covers 2008–2025 in one call, and each series is one group-by
call over all years. The cost grows with the number of works and topics.

## Measured

A full run on PPGNano (244 works, 15 topics) from an empty database, December 2026:

| Service | Job | Calls | US$ |
|---|---|---:|---:|
| OpenAlex | taxonomy | 55 | 0.006 |
| OpenAlex | trends | 78 | 0.008 |
| OpenAlex | literature | 532 | 0.51 |
| OpenAlex | classifier, API route | 30 of 244 works (stopped by a spending limit since removed) | 0.30 |
| DeepSeek | profiles (232 works, reasoning on, off-peak) | 232 | about 0.73 |
| DeepSeek | all LLM jobs | 719 answers | 0.85 |

Classifying all 244 works through the API would cost US$ 2.44, more than a free key's day. On a GPU machine with the
local model and classifier, the LLM and the classification cost nothing; only the literature and the series pay
OpenAlex (about US$ 0.52).

## Context: what a person would take

An adult reads English non-fiction silently at about 238 words per minute (Brysbaert, 2019, a meta-analysis of 190
studies). Reading the resumo, introduction and conclusion of each work, the part the LLM reads, takes
`words / 238` minutes; [benchmark.md](benchmark.md) counts those words for a run, so the time of the jobs can be set
beside the time of reading. This is context, not a comparison of quality: the platform does not replace reading.

BRYSBAERT, M. How many words do we read per minute? A review and meta-analysis of reading rate. Journal of Memory and
Language, 109, 104047, 2019 (doi:[10.1016/j.jml.2019.104047](https://doi.org/10.1016/j.jml.2019.104047)).
