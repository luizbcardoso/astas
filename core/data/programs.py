"""The fixed program dictionary copied into `work.program`; admin choices stay untouched."""
from datetime import date
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.db.models import Program

CONFIG = Path("config/programs.yaml")


def load_config(path: Path = CONFIG) -> list[dict[str, Any]]:
    programs: list[dict[str, Any]] = yaml.safe_load(path.read_text(encoding="utf-8"))["programs"]
    return programs


def founded_on(value: str | None) -> date | None:
    """`2006`, `2004-03` or `2016-03-01`; a missing month or day means the first."""
    if not value:
        return None
    parts = [int(part) for part in str(value).split("-")] + [1, 1]
    return date(parts[0], parts[1], parts[2])


def sync_programs(session: Session, path: Path = CONFIG) -> int:
    existing = {program.collection: program for program in session.scalars(select(Program))}
    for entry in load_config(path):
        program = existing.get(entry["collection"])
        if program is None:
            program = Program(collection=entry["collection"], process_enabled=entry.get("process_by_default", False))
        program.slug = entry["slug"]
        program.acronym = entry["acronym"]
        program.name = {"pt": entry["name_pt"], **({"en": entry["name_en"]} if entry.get("name_en") else {})}
        program.former_names = entry.get("former_names", [])
        program.description = {key[-2:]: entry[key] for key in ("description_pt", "description_en") if entry.get(key)}
        program.founded_on = founded_on(entry.get("founded"))
        program.logo = entry.get("logo")
        program.is_validated = bool(entry.get("validated", False))
        session.add(program)
    session.flush()
    return len(existing)


def by_collection(session: Session) -> dict[str, Program]:
    return {program.collection: program for program in session.scalars(select(Program))}
