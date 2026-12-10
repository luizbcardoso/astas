import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from core.db import models  # noqa: F401
from core.db.base import PubBase, WorkBase
from tests.conftest import alembic_config, recreate_database

PUB_TABLES = {
    "active_snapshot", "authorship", "facet", "literature_item", "metric", "openalex_topic", "openalex_trend",
    "paper", "paper_line", "paper_openalex_topic", "paper_projection", "paper_sdg", "paper_topic", "program",
    "related_work", "research_line", "researcher", "sdg", "snapshot", "survey_link", "topic",
}
WORK_ONLY = {"app_user", "user_session", "login_attempt", "setting", "job", "audit_event", "review_item", "cache",
             "embedding", "oai_record", "paper_file", "paper_section", "model_run", "openalex_vector", "paper_profile"}


@pytest.fixture(scope="module")
def migration_url():
    return recreate_database("astas_migration_test")


def schema_state(url):
    engine = create_engine(url)
    with engine.connect() as connection:
        inspector = inspect(connection)
        schemas = {name for name in inspector.get_schema_names() if name in ("work", "pub")}
        tables = {schema: set(inspector.get_table_names(schema=schema)) for schema in schemas}
        extensions = set(connection.execute(text("SELECT extname FROM pg_extension")).scalars())
    engine.dispose()
    return tables, extensions


def test_upgrade_creates_both_schemas_and_extensions(migration_url):
    command.upgrade(alembic_config(migration_url), "head")
    tables, extensions = schema_state(migration_url)
    assert tables["work"] == {table.name for table in WorkBase.metadata.tables.values()}
    assert tables["pub"] == PUB_TABLES
    assert WORK_ONLY <= tables["work"] and not WORK_ONLY & tables["pub"]
    assert {"vector", "unaccent"} <= extensions


def test_models_match_migrations(migration_url):
    engine = create_engine(migration_url)
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={
            "include_schemas": True,
            "include_name": lambda name, type_, parents: name in ("work", "pub") if type_ == "schema" else True,
            "compare_server_default": True,
        })
        differences = compare_metadata(context, [WorkBase.metadata, PubBase.metadata])
    engine.dispose()
    assert differences == []


def test_downgrade_is_clean_and_upgrade_repeats(migration_url):
    config = alembic_config(migration_url)
    command.downgrade(config, "base")
    tables, extensions = schema_state(migration_url)
    assert tables == {}
    assert not {"vector", "unaccent"} & extensions
    command.upgrade(config, "head")
    tables, _ = schema_state(migration_url)
    assert len(tables["work"]) == len(WorkBase.metadata.tables)
    assert len(tables["pub"]) == len(PubBase.metadata.tables)


def test_pub_keys_include_the_snapshot(db):
    program = {"id": 1, "collection": "280", "slug": "ppgnano", "acronym": "PPGNano", "name": {"pt": "Nano"}}
    db.add_all([models.PubProgram(snapshot_id=1, **program), models.PubProgram(snapshot_id=2, **program)])
    db.commit()
    db.add(models.PubProgram(snapshot_id=1, **{**program, "id": 2}))
    with pytest.raises(IntegrityError, match="uq_program_snapshot_id_"):
        db.commit()


def test_work_constraints_hold(db):
    db.add(models.Program(id=1, collection="280", slug="ppgnano", acronym="PPGNano", name={"pt": "Nano"}))
    db.flush()
    db.add(models.Paper(program_id=1, handle="UFN-BDTD/1000", oai_identifier="oai:1000", degree="phd", title="X"))
    with pytest.raises(IntegrityError, match="ck_paper_degree"):
        db.commit()


def test_embedding_column_takes_any_dimension(db):
    db.add(models.Program(id=1, collection="280", slug="ppgnano", acronym="PPGNano", name={"pt": "Nano"}))
    db.flush()
    db.add(models.Paper(id=1, program_id=1, handle="UFN-BDTD/1000", oai_identifier="oai:1000", degree="master",
                        title="X"))
    db.flush()
    db.add_all([
        models.Embedding(paper_id=1, model="bge-m3", input="abstract", vector=[0.1] * 1024),
        models.Embedding(paper_id=1, model="specter2", input="abstract", vector=[0.1] * 768),
    ])
    db.commit()
    dimensions = db.execute(text("SELECT vector_dims(vector) FROM work.embedding ORDER BY id")).scalars().all()
    assert dimensions == [1024, 768]
