.PHONY: ci up down job jobs dump restore-common results monitor compare lock hooks test-image lint typecheck test audit-python web web-lint web-test e2e audit-web diagrams secrets dockerfiles openalex-classifier openalex-sdgs report-run screens

UV_IMAGE := ghcr.io/astral-sh/uv:0.13.8-python3.12-trixie-slim
GITLEAKS_IMAGE := zricethezav/gitleaks:v8.30.1
HADOLINT_IMAGE := hadolint/hadolint:v2.15.1
PLAYWRIGHT_IMAGE := mcr.microsoft.com/playwright:v1.65.1-noble
MERMAID_IMAGE := minlag/mermaid-cli:12.0.1
AS_ME := --user "$$(id -u):$$(id -g)" -e HOME=/tmp
TEST := docker compose --profile test run --rm --no-deps test
TEST_DB := docker compose --profile test run --rm test
# An execution (`make <target> RUN=r1`): config/run/$(RUN).env is loaded after .env, so its values win, and the run has
# its own Compose project (astas-$(RUN)): its own database, caches and logs/$(RUN)/. Without RUN, .env alone, as before.
RUN ?=
RUN_FILE := $(if $(RUN),config/run/$(RUN).env)
$(if $(RUN),$(if $(wildcard $(RUN_FILE)),,$(error no $(RUN_FILE): RUN is one of $(basename $(notdir $(wildcard config/run/*.env))))))
COMPOSE := docker compose --env-file .env $(if $(RUN),--env-file $(RUN_FILE) -p astas-$(RUN))
# The code each job ran on, written in its job.started event (core/machine.py); -dirty when the tree had changes
export ASTAS_COMMIT := $(shell git rev-parse --short=12 HEAD 2>/dev/null)$(shell git diff --quiet HEAD 2>/dev/null || echo -dirty)
# The worker of COMPOSE_PROFILES (in the run file, else in .env): gpu or cpu
PROFILE := $(shell sed -n 's/^COMPOSE_PROFILES=//p' $(or $(RUN_FILE),.env) 2>/dev/null | tr -d ' "' | cut -d, -f1)
PROFILE := $(if $(PROFILE),$(PROFILE),gpu)
WORKER := $(COMPOSE) --profile $(PROFILE) run --rm --no-deps $(AS_ME) worker-$(PROFILE)
EXEC := $(COMPOSE) exec -T worker-$(PROFILE)

# Everything the GitHub workflow runs, in the same order
ci: lint typecheck test audit-python web-lint web-test e2e audit-web diagrams secrets dockerfiles
	@echo "make ci: all checks passed"

# The runtime folders are created here, owned by the host user, before Docker would create them as root
up:
	mkdir -p media models data logs
	$(COMPOSE) up -d --build --wait

# Stops the containers; the database stays in its volume (this file never removes a volume)
down:
	$(COMPOSE) down

# Queue a job and wait for it: `make job RUN=r1 KIND=topics PARAMS='{"text": "metadata"}'`; fails when the job fails
job:
	@test -n "$(KIND)" || (echo "KIND is required" && exit 1)
	@id=$$($(EXEC) python -m worker enqueue $(KIND) --params '$(or $(PARAMS),{})' | tail -n 1) \
		&& echo "job $$id: $(KIND) $(PARAMS)" && $(EXEC) python -m worker wait $$id

jobs:
	$(EXEC) python -m worker list --limit 40

# The run's database to data/runs/<run>-<time>.dump (custom format, for pg_restore)
dump:
	@test -n "$(RUN)" || (echo "RUN is required" && exit 1)
	mkdir -p data/runs
	$(COMPOSE) exec -T db sh -c 'pg_dump -U "$$POSTGRES_USER" -Fc "$$POSTGRES_DB"' > data/runs/$(RUN)-$$(date +%Y%m%d-%H%M).dump
	@ls -l data/runs/$(RUN)-*.dump | tail -1

# A new run from the common phase, on the run's empty database before `make up RUN=<run>`:
# `make restore-common RUN=r1 DUMP=data/runs/common-<time>.dump`
restore-common:
	@test -n "$(RUN)" && test -n "$(DUMP)" || (echo "RUN and DUMP are required" && exit 1)
	$(COMPOSE) up -d --wait db
	$(COMPOSE) exec -T db sh -c 'pg_restore -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" --no-owner --exit-on-error' < $(DUMP)

lock:
	docker run --rm $(AS_ME) -e UV_CACHE_DIR=/tmp/uv -v "$(CURDIR)":/app -w /app $(UV_IMAGE) uv lock

hooks:
	git config core.hooksPath .githooks

test-image:
	docker compose --profile test build -q test

lint: test-image
	$(TEST) ruff check .

typecheck: test-image
	$(TEST) mypy

test: test-image
	$(TEST_DB) pytest --cov --cov-report=term

audit-python: test-image
	$(TEST) sh -c 'uv export --frozen --all-groups --no-group cpu --format requirements-txt --no-emit-project -o /tmp/requirements.txt -q && pip-audit -r /tmp/requirements.txt --disable-pip --progress-spinner off'

web:
	cd web && npm ci --no-fund --no-audit && npm run build

web-lint: web
	cd web && npm run lint && npm run typecheck

web-test: web
	cd web && npm run test:unit

e2e: web
	docker run --rm --ipc=host $(AS_ME) -e CI=1 -v "$(CURDIR)":/repo -w /repo/web $(PLAYWRIGHT_IMAGE) npx playwright test

audit-web:
	cd web && npm audit --audit-level=moderate

# Every Mermaid diagram of the Markdown files renders without a syntax error
diagrams:
	for file in $$(grep -rl '```mermaid' --include='*.md' README.md README.pt-BR.md docs); do \
		docker run --rm $(AS_ME) -v "$(CURDIR)":/data:ro $(MERMAID_IMAGE) -i "/data/$$file" -o /tmp/out.md -q || exit 1; done

secrets:
	docker run --rm $(AS_ME) -v "$(CURDIR)":/repo -w /repo $(GITLEAKS_IMAGE) git --redact --no-banner .

dockerfiles:
	for file in docker/*.Dockerfile; do docker run --rm -i $(HADOLINT_IMAGE) hadolint - < $$file || exit 1; done

# OpenAlex SDG classifier v1.0.0, pinned: https://github.com/ourresearch/openalex-sdgs
SDGS_COMMIT := 359e75f275653aad146577bf856c3029e7d5157c

# The OpenAlex topic classifier v2 into models/, each file checked against the release's sha256 (15 GB; only
# the GPU route uses it)
openalex-classifier:
	$(WORKER) python -m core.openalex.classify

# The SDG classifier at its pinned commit into models/, then its own check against the release's published scores
openalex-sdgs:
	test -d models/openalex-sdgs || git clone -q https://github.com/ourresearch/openalex-sdgs.git models/openalex-sdgs
	git -C models/openalex-sdgs fetch -q --depth 1 origin $(SDGS_COMMIT) && git -C models/openalex-sdgs checkout -q $(SDGS_COMMIT)
	$(COMPOSE) --profile $(PROFILE) run --rm --no-deps $(AS_ME) -w /app/models/openalex-sdgs worker-$(PROFILE) \
		python -m classifier.head --check

# The time and cost of every job, from logs/ only, into logs/report.md and logs/report.csv
report-run:
	$(WORKER) python -m core.run_report

# Everything an execution produced, to data/results/$(RUN)/ (core/results/export.py), with its time and cost table,
# its resource log when there is one, and on a GPU run the digest of the Ollama model (read on the host)
results: report-run
	@test -n "$(RUN)" || (echo "RUN is required" && exit 1)
	mkdir -p data/results/$(RUN)
	$(EXEC) python -m core.results.export data/results/$(RUN)
	cp logs/$(RUN)/report.csv logs/$(RUN)/report.md data/results/$(RUN)/
	test ! -f logs/$(RUN)/resources.csv || cp logs/$(RUN)/resources.csv data/results/$(RUN)/
	test "$(PROFILE)" != gpu || curl -sf http://localhost:11434/api/tags > data/results/$(RUN)/ollama-tags.json \
		|| echo "Ollama not reachable: no digest saved"

# GPU and worker load every 5 s to logs/$(RUN)/resources.csv, on the host, until stopped (Ctrl-C)
monitor:
	@test -n "$(RUN)" || (echo "RUN is required" && exit 1)
	python3 core/results/monitor.py logs/$(RUN)/resources.csv astas-$(RUN)-worker-$(PROFILE)-1

# The comparison of the executions (core/results/compare.py) from data/results only, then its tables, figures,
# sources.csv and decisions.json copied to the documents: `make compare EXECUTIONS="r1 cpu"` for the preliminary one
EXECUTIONS ?= r1 r2 r3 cpu
DOCS ?= /home/lb/astas-docs/04-astas-final
compare:
	$(WORKER) python -m core.results.compare data/results data/results/compare $(EXECUTIONS)
	mkdir -p $(DOCS)/tables $(DOCS)/figures
	cp data/results/compare/tables/* $(DOCS)/tables/
	cp data/results/compare/figures/* $(DOCS)/figures/
	cp data/results/compare/sources.csv data/results/compare/decisions.json $(DOCS)/

# Screenshots of the dashboard on the published data (the API on :8000 through the preview proxy), into
# web/test-results/real/; PAGES and WIDTHS narrow them
screens:
	cd web && npm run build
	docker run --rm --ipc=host --network host $(AS_ME) -e PAGES -e TOPIC -e WORK -e QUERY -e WIDTHS -v "$(CURDIR)":/repo -w /repo/web \
		$(PLAYWRIGHT_IMAGE) npx playwright test --config scripts/screens.config.ts
