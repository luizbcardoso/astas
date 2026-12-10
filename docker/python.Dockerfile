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
COPY core core
COPY migrations migrations

FROM base AS test
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --group cpu --group model --no-install-project
COPY tests tests
CMD ["pytest"]
