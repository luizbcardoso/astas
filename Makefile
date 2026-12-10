.PHONY: ci up down lock hooks test-image lint typecheck test audit-python secrets dockerfiles

UV_IMAGE := ghcr.io/astral-sh/uv:0.13.8-python3.12-trixie-slim
GITLEAKS_IMAGE := zricethezav/gitleaks:v8.30.1
HADOLINT_IMAGE := hadolint/hadolint:v2.15.1
AS_ME := --user "$$(id -u):$$(id -g)" -e HOME=/tmp
TEST := docker compose --profile test run --rm --no-deps test
TEST_DB := docker compose --profile test run --rm test

# Everything the GitHub workflow runs, in the same order
ci: lint typecheck test audit-python secrets dockerfiles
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

secrets:
	docker run --rm $(AS_ME) -v "$(CURDIR)":/repo -w /repo $(GITLEAKS_IMAGE) git --redact --no-banner .

dockerfiles:
	for file in docker/*.Dockerfile; do docker run --rm -i $(HADOLINT_IMAGE) hadolint - < $$file || exit 1; done
