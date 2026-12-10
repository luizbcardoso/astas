"""Two schemas from one set of column mixins.

`work` holds everything the worker and the admin write; `pub` holds only what the dashboard reads, one copy per
snapshot. Each entity is written once as a mixin; `work` classes get foreign keys and serial ids, `pub` classes get
`snapshot_id` in the primary key and no foreign keys (a snapshot is copied whole from a consistent `work` state).
"""
from datetime import date, datetime
from typing import Any

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import ARRAY, CheckConstraint, Date, DateTime, ForeignKey, Integer, MetaData, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

TYPES = {
    dict[str, Any]: JSONB,
    list[str]: ARRAY(Text),
    list[float]: VECTOR(),
    datetime: DateTime(timezone=True),
    date: Date,
    str: Text,
    int: Integer,
}


class WorkBase(DeclarativeBase):
    metadata = MetaData(schema="work", naming_convention=NAMING)
    type_annotation_map = TYPES


class PubBase(DeclarativeBase):
    metadata = MetaData(schema="pub", naming_convention=NAMING)
    type_annotation_map = TYPES


class Snapshotted:
    """Mixed into every `pub` copy: the snapshot is part of the key."""

    snapshot_id: Mapped[int] = mapped_column(primary_key=True)


def ref(table: str, *, column: str = "id", nullable: bool = False, primary_key: bool = False,
        ondelete: str = "CASCADE", kind=Integer) -> Any:
    """A reference to `work.<table>`: a foreign key in `work`, a plain indexed column in `pub`."""

    @declared_attr
    def attribute(cls) -> Mapped[Any]:
        if cls.metadata.schema == "work":
            key = ForeignKey(f"work.{table}.{column}", ondelete=ondelete)
            return mapped_column(kind, key, nullable=nullable, primary_key=primary_key, index=not primary_key)
        return mapped_column(kind, nullable=nullable, primary_key=primary_key, index=not primary_key)

    return attribute


def choice(column: str, values: tuple[str, ...]) -> CheckConstraint:
    listed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({listed})", name=column)


def table_args(cls, choices: dict[str, tuple[str, ...]] | None = None, unique: tuple[tuple[str, ...], ...] = (),
               checks: dict[str, str] | None = None):
    """Fresh constraints per class; in `pub` every unique key also includes the snapshot."""
    args: list = [choice(column, values) for column, values in (choices or {}).items()]
    args += [CheckConstraint(expression, name=name) for name, expression in (checks or {}).items()]
    prefix = () if cls.metadata.schema == "work" else ("snapshot_id",)
    args += [UniqueConstraint(*prefix, *columns) for columns in unique]
    return tuple(args)


