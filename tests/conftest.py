"""Tests run against a real PostgreSQL with pgvector, in throwaway databases on the Compose `db` service."""
import os
import tempfile

os.environ["POSTGRES_DB"] = "astas_test"
os.environ["LOG_DIR"] = tempfile.mkdtemp(prefix="astas-logs-")
os.environ["ADMIN_SETUP_TOKEN"] = "test-setup-code"
os.environ["PUBLIC_ORIGIN"] = "http://localhost:8080"
# The test container reads .env: a real key there would let a test call a paid API. No test sees one; a test that
# needs a key sets a fake one.
for secret in ("OPENALEX_API_KEY", "DEEPSEEK_API_KEY", "LLM_API_KEY", "CLOUDFLARE_TUNNEL_TOKEN"):
    os.environ.pop(secret, None)

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import URL, Engine, create_engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from core.config import get_settings  # noqa: E402

pytest_plugins = ["tests.corpus", "tests.admin_client"]
from core.db.session import get_engine  # noqa: E402


def recreate_database(name: str) -> URL:
    settings = get_settings()
    admin = create_engine(settings.database_url("postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    admin.dispose()
    return settings.database_url(name)


def alembic_config(url: URL) -> Config:
    config = Config("alembic.ini")
    config.attributes["url"] = url
    return config


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    url = recreate_database("astas_test")
    command.upgrade(alembic_config(url), "head")
    engine = get_engine()
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with Session(engine, expire_on_commit=False) as session:
        yield session
    with engine.begin() as connection:
        tables = connection.execute(text(
            "SELECT string_agg(format('%I.%I', schemaname, tablename), ', ') FROM pg_tables "
            "WHERE schemaname IN ('work', 'pub')"
        )).scalar_one()
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


def run_job(engine: Engine, handler, params: dict | None = None) -> dict:
    """Runs one handler as the worker would, on a job row of its own, and returns its result."""
    from core.db.models import Job
    from core.jobs import JobContext

    with engine.begin() as connection:
        job_id = connection.execute(Job.__table__.insert().values(kind="test", status="queued")
                                    .returning(Job.id)).scalar_one()
    context = JobContext(engine, job_id, "test", params or {})
    handler(context)
    return context.metric
