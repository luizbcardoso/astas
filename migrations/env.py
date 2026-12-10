from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from core.config import get_settings
from core.db import models  # noqa: F401  (registers every table)
from core.db.base import PubBase, WorkBase

SCHEMAS = ("work", "pub")
config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)


def include_name(name, type_, parent_names):
    return name in SCHEMAS if type_ == "schema" else True


def run_migrations_online() -> None:
    url = config.attributes.get("url") or get_settings().database_url()
    with create_engine(url, poolclass=NullPool).connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=[WorkBase.metadata, PubBase.metadata],
            include_schemas=True,
            include_name=include_name,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
