# Benchmark: a full run from an empty database, on a GPU and on a CPU

This protocol measures what a full run takes, in time and money, on each kind of machine, and compares what the two
produce. It is written to be followed step by step and repeated by anyone; the reference results go at the end.

## The runs

Each run starts from an empty database, an empty LLM cache, an empty OpenAlex cache and an empty `logs/`. Model
weights already downloaded to `models/` may stay; note when one is downloaded for the first time.

| Run | `.env` | LLM | OpenAlex topic classifier | Expected spending |
|---|---|---|---|---|
| GPU | `COMPOSE_PROFILES=gpu`, `LLM_PROVIDER=ollama`, `OPENALEX_ROUTE=gpu` | Qwen3-14B, local | local, 8 bits | OpenAlex about US$ 0.52 |
| CPU | `COMPOSE_PROFILES=cpu`, `LLM_PROVIDER=deepseek`, `OPENALEX_ROUTE=api` | DeepSeek, API | OpenAlex API, every work | DeepSeek about US$ 0.9; OpenAlex about US$ 3.0 |

The two runs can share a machine as two copies (see [configuration.md](configuration.md)) or run on different
machines; `job.started` records which. [costs.md](costs.md) explains the estimates; DeepSeek costs half outside its
peak hours, so the time of day of the LLM jobs changes the price.

## Before each run

```sh
docker compose down -v          # removes this copy's database volume: everything in it is lost
rm -rf logs media               # empty logs and PDFs (keep models/)
cp .env.example .env            # then set the variables of the run, the keys and POSTGRES_PASSWORD
make up
make openalex-sdgs
make openalex-classifier        # GPU run only
```

Create the admin account at `/admin`, then in Programas switch on "processar" and "publicar" for PPGNano.

## The jobs, in order

`W=worker-gpu` or `W=worker-cpu`. Each command queues a job; wait for it to finish
(`docker compose exec $W python -m worker list`) before the next, and check what is noted.

| # | Command | Check |
|---|---|---|
| 1 | `docker compose exec $W python -m worker enqueue harvest --params '{"mode": "full"}'` | `received` equals the repository's count |
| 2 | `... enqueue web_check` | `mismatches` is 0 |
| 3 | `... enqueue clean` | works loaded; PDFs on disk |
| 4 | `... enqueue extract` | introduction and conclusion found per work |
| 5 | `... enqueue tokens` | works over the LLM window |
| 6 | `... enqueue embed` | vectors for every work with an English abstract |
| 7 | `... enqueue capes_lines` | works matched to the catalogue |
| 8 | `... enqueue profiles` | valid JSON and evidence per field |
| 9 | `... enqueue topics` | the chosen run, its K and seed |
| 10 | `... enqueue labels` | no invalid label |
| 11 | `... enqueue reassign` | accuracy and kappa |
| 12 | `... enqueue facets` | evidence per facet |
| 13 | `... enqueue lines` | works asked and their lines |
| 14 | `... enqueue openalex_taxonomy` | the four levels loaded |
| 15 | `... enqueue openalex_classify` | works classified, by source |
| 16 | `... enqueue openalex_trends` | topics followed |
| 17 | `... enqueue sdg` | runs (3 on GPU, 1 on CPU) and consistency |
| 18 | `... enqueue literature` | candidates, encoded, calls and cost |
| 19 | `... enqueue similar` | works on the map |
| 20 | `... enqueue publish --params '{"program_id": 1}'` | the snapshot; the dashboard shows it |

If an API refuses a call (balance, limit, key), the job fails with what to check. Fix it and queue the job again: it
continues from the cache.

## After each run

```sh
make report-run                                           # logs/report.md and logs/report.csv
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > data/run-<machine>-<date>.sql
cp -r logs data/logs-<machine>-<date>
```

Words the LLM read, for the reading-time context of [costs.md](costs.md):

```sh
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At' <<'SQL'
SELECT sum(array_length(regexp_split_to_array(trim(s.text), '\s+'), 1))
FROM work.paper_section s JOIN work.paper p ON p.id = s.paper_id
WHERE p.text_status = 'full' AND s.kind IN ('resumo', 'introduction', 'conclusion') AND s.status <> 'omitted';
SQL
```

## Comparing the two runs

Export the chosen run's topic of each work from each database:

```sh
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -F,' > data/topics-<machine>.csv <<'SQL'
SELECT p.handle, t.code FROM work.paper_topic pt
JOIN work.topic t ON t.id = pt.topic_id JOIN work.paper p ON p.id = pt.paper_id
JOIN work.model_run r ON r.id = t.run_id WHERE (r.params->>'chosen')::boolean AND pt.is_primary;
SQL
```

and compare them on the works both have:

```sh
docker compose run --rm --no-deps -v "$PWD/data":/data worker-cpu python -c '
import csv
from sklearn.metrics import adjusted_mutual_info_score as ami
a, b = (dict(csv.reader(open(f"/data/topics-{m}.csv"))) for m in ("gpu", "cpu"))
shared = sorted(set(a) & set(b))
print(len(shared), "works, AMI", round(ami([a[h] for h in shared], [b[h] for h in shared]), 3))'
```

| Comparison | What to measure |
|---|---|
| Topics, GPU against CPU | AMI of the chosen runs on shared works; K chosen; the measures side by side; the labels side by side |
| OpenAlex classifier, local against API | the same primary topic per work, and the same field (from `paper_openalex_topic`, rank 1) |
| LLM, local against API | valid JSON and evidence (profiles job results); agreement of facets and research lines per work |
| Time and cost | `logs/report.csv` of both runs |

## Reference results

To be filled with the two runs of the final version: the report table of each machine, the comparisons above, the
words read and the machine of each run.
