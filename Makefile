.PHONY: ci up down lock hooks test-image lint typecheck test audit-python web web-lint web-test e2e audit-web diagrams secrets dockerfiles openalex-classifier openalex-sdgs report-run screens

UV_IMAGE := ghcr.io/astral-sh/uv:0.13.8-python3.12-trixie-slim
GITLEAKS_IMAGE := zricethezav/gitleaks:v8.30.1
HADOLINT_IMAGE := hadolint/hadolint:v2.15.1
PLAYWRIGHT_IMAGE := mcr.microsoft.com/playwright:v1.65.1-noble
MERMAID_IMAGE := minlag/mermaid-cli:12.0.1
AS_ME := --user "$$(id -u):$$(id -g)" -e HOME=/tmp
TEST := docker compose --profile test run --rm --no-deps test
TEST_DB := docker compose --profile test run --rm test
# The worker of COMPOSE_PROFILES in .env (gpu or cpu), for the setup steps that run on either machine
PROFILE := $(shell sed -n 's/^COMPOSE_PROFILES=//p' .env 2>/dev/null | tr -d ' "' | cut -d, -f1)
PROFILE := $(if $(PROFILE),$(PROFILE),gpu)
WORKER := docker compose --profile $(PROFILE) run --rm --no-deps $(AS_ME) worker-$(PROFILE)

# Everything the GitHub workflow runs, in the same order
ci: lint typecheck test audit-python web-lint web-test e2e audit-web diagrams secrets dockerfiles
	@echo "make ci: all checks passed"

# The runtime folders are created here, owned by the host user, before Docker would create them as root
up:
	mkdir -p media models data logs
	docker compose up -d --build --wait

down:
	docker compose down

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
	docker compose --profile $(PROFILE) run --rm --no-deps $(AS_ME) -w /app/models/openalex-sdgs worker-$(PROFILE) \
		python -m classifier.head --check

# The time and cost of every job, from logs/ only, into logs/report.md and logs/report.csv
report-run:
	$(WORKER) python -m core.run_report

# Screenshots of the dashboard on the published data (the API on :8000 through the preview proxy), into
# web/test-results/real/; PAGES and WIDTHS narrow them
screens:
	cd web && npm run build
	docker run --rm --ipc=host --network host $(AS_ME) -e PAGES -e TOPIC -e WORK -e QUERY -e WIDTHS -v "$(CURDIR)":/repo -w /repo/web \
		$(PLAYWRIGHT_IMAGE) npx playwright test --config scripts/screens.config.ts
