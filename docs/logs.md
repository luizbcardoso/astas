# Logs

Every action is one JSON line, written to stdout and, for jobs and admin actions, to a file under `LOG_DIR`
(`logs/` by default, mounted into the containers and owned by your user). The files outlive the containers and are
the source of the time and cost table. `logs/` is not committed.

## Files

| File | What |
|---|---|
| `logs/jobs/<id>-<kind>.jsonl` | Everything one job did, from `job.started` to `job.finished` |
| `logs/admin-<date>.jsonl` | Admin actions of the day: sign-in, program changes, jobs started or cancelled, labels edited, publications |
| `logs/report.md`, `logs/report.csv` | The table `make report-run` builds from the job files |

Public pages are never logged: nginx keeps no access log for them and the public API logs only counts and times.

## Events

Each line has `time` (UTC), `action`, `metric` (numbers), `seconds` and the fields of the event. Fields named like
secrets (password, API key, cookie, anything ending in `token`) are masked.

| Action | When | What it records |
|---|---|---|
| `job.started` | a job begins | `kind`, `params` and `machine`: CPU model, threads, Python, PyTorch, device, GPU name and memory |
| `<kind>.<step>` | during the job | its own progress: pages harvested, works done, texts encoded, settings run |
| `llm.call` | every LLM answer | provider, model, whether it came from the cache, prompt and output tokens, price in US$, seconds |
| `openalex.call` | every paid OpenAlex call | kind (list, group, search, classification), price in US$, seconds, path |
| `job.finished` | the job ends | `status`, `seconds`, and the job's result as `metric` |

The job's row in the database (`work.job.log`) keeps the same lines, and the admin shows them on each job.

## The time and cost table

```sh
make report-run
```

reads `logs/jobs/` only and writes, per job: machine, status, seconds, LLM calls and cached answers, tokens, LLM
price, OpenAlex calls and price; then the totals per machine. Because it needs nothing but the logs, the numbers in
[benchmark.md](benchmark.md) can be checked against anyone's own run: keep the `logs/` folder of a run and build the
table from it.
