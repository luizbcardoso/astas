# syntax=docker/dockerfile:1
FROM python:3.12.16-slim-trixie AS base
COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /usr/local/bin/uv
ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev --no-install-project
COPY alembic.ini ./
COPY config config
COPY core core
COPY migrations migrations

FROM base AS api
COPY api api
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn api.main:app --host 0.0.0.0 --port 8000 --no-access-log"]

FROM base AS worker-cpu
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev --group cpu --group model --group results --no-install-project
COPY worker worker
CMD ["python", "-m", "worker", "run"]

FROM base AS worker-gpu
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev --group gpu --group model --group results --no-install-project
COPY worker worker
CMD ["python", "-m", "worker", "run"]

FROM base AS test
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --group cpu --group model --group results --no-install-project
COPY api api
COPY worker worker
COPY tests tests
CMD ["pytest"]
