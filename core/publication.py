"""Publish a run of a program into `pub`, unpublish, roll back, freeze and unfreeze.

Publishing copies the program's works and the run's results from `work` into `pub` under a new snapshot id with one
INSERT ... SELECT per table; `pub.active_snapshot` is the only source of what is live, and `work.snapshot.status`
keeps the history (draft, published, archived). A frozen live snapshot cannot be unpublished, rolled back or replaced,
and the labels of its run cannot be edited; only unfreezing lifts that.
"""
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.orm import Session

from core.data.capes import NOT_INFORMED, line_key
from core.data.titles import load_terms, sentence_case
from core.db import models

LINE_LABELS = Path("config/research_lines.yaml")
PROGRAM_PAPERS = "SELECT id FROM work.paper WHERE program_id = :program"
RUN_TOPICS = "SELECT id FROM work.topic WHERE run_id = :run"
COPIES: dict[str, tuple[Any, str]] = {  # pub table: (model, the rows of `work` it takes)
    "program": (models.PubProgram, "id = :program"),
    "paper": (models.PubPaper, "program_id = :program"),
    "researcher": (models.PubResearcher, "id IN (SELECT researcher_id FROM work.authorship WHERE paper_id IN "  # noqa: S608
                                         f"({PROGRAM_PAPERS}))"),
    "authorship": (models.PubAuthorship, f"paper_id IN ({PROGRAM_PAPERS})"),
    "topic": (models.PubTopic, "run_id = :run"),
    "paper_topic": (models.PubPaperTopic, f"topic_id IN ({RUN_TOPICS})"),
    "openalex_topic": (models.PubOpenAlexTopic, "TRUE"),
    "paper_openalex_topic": (models.PubPaperOpenAlexTopic, f"paper_id IN ({PROGRAM_PAPERS})"),
    "sdg": (models.PubSdg, "TRUE"),
    "paper_sdg": (models.PubPaperSdg, f"paper_id IN ({PROGRAM_PAPERS})"),
    "facet": (models.PubFacet, "run_id = :run"),
    "openalex_trend": (models.PubOpenAlexTrend, "TRUE"),
    "related_work": (models.PubRelatedWork, "run_id = :run"),
    "paper_projection": (models.PubPaperProjection, "run_id = :run"),
    "literature_item": (models.PubLiteratureItem, "run_id = :run"),
    "metric": (models.PubMetric, "run_id = :run"),
}


class PublicationError(Exception):
    """A refused action; `code` is the admin error key."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def active(session: Session, program_id: int) -> models.Snapshot | None:
    snapshot_id = session.scalar(select(models.ActiveSnapshot.snapshot_id)
                                 .where(models.ActiveSnapshot.program_id == program_id))
    return session.get(models.Snapshot, snapshot_id) if snapshot_id is not None else None


def refuse_if_frozen(session: Session, program_id: int) -> models.Snapshot | None:
    live = active(session, program_id)
    if live is not None and live.frozen_at is not None:
        raise PublicationError("snapshot_frozen")
    return live


def frozen_run(session: Session, run_id: int) -> bool:
    """True when a frozen snapshot holds the run: its labels are locked."""
    return (session.scalar(select(func.count()).select_from(models.Snapshot).where(
        models.Snapshot.run_id == run_id, models.Snapshot.frozen_at.is_not(None))) or 0) > 0


def copy(session: Session, snapshot_id: int, program_id: int, run_id: int) -> dict[str, int]:
    counts = {}
    for name, (model, where) in COPIES.items():
        source = models.WorkBase.metadata.tables[f"work.{name}"].columns
        columns = [c.name for c in model.__table__.columns if c.name != "snapshot_id" and c.name in source]
        listed = ", ".join(f'"{c}"' for c in columns)
        result = session.execute(text(f'INSERT INTO pub."{name}" (snapshot_id, {listed}) '  # noqa: S608 - fixed names
                                      f'SELECT :snapshot, {listed} FROM work."{name}" WHERE {where}'),
                                 {"snapshot": snapshot_id, "program": program_id, "run": run_id})
        counts[name] = result.rowcount  # type: ignore[attr-defined]
    session.execute(text(  # the PDF link on TEDE of the chosen file; under embargo the dashboard links the page
        "UPDATE pub.paper p SET pdf_url = f.source_url FROM work.paper_file f "
        "WHERE p.snapshot_id = :snapshot AND f.paper_id = p.id AND f.is_chosen AND p.access_rights = 'open'"),
        {"snapshot": snapshot_id})
    set_display_titles(session, snapshot_id)
    counts.update(copy_lines(session, snapshot_id, program_id))
    return counts


def line_labels(collection: str, path: Path = LINE_LABELS) -> dict[str, dict[str, str]]:
    configured = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get(collection) or {}
    return {line_key(name): label for name, label in configured.items()}


def copy_lines(session: Session, snapshot_id: int, program_id: int) -> dict[str, int]:
    """The program's research lines, and for each work the line the CAPES catalogue records or, when it records
    none (not listed yet, or "NÃO INFORMADO"), the LLM's, which may be no line. The observed line always wins."""
    program = session.get(models.Program, program_id)
    assert program is not None
    labels = line_labels(program.collection)
    lines = sorted((line for line in session.scalars(select(models.ResearchLine)
                                                      .where(models.ResearchLine.program_id == program_id))
                    if line.name != NOT_INFORMED), key=lambda line: (-line.works, line.id))
    for position, line in enumerate(lines, start=1):
        shown = line.name.rstrip(" .")
        fallback = shown[:1].upper() + shown[1:].lower()
        session.add(models.PubResearchLine(snapshot_id=snapshot_id, id=line.id, program_id=program_id,
                                           label=labels.get(line_key(line.name)) or {"pt": fallback, "en": fallback},
                                           position=position))
    valid = {line.id for line in lines}
    chosen: dict[int, tuple[int | None, str]] = {}
    rows = session.execute(select(models.PaperLine.paper_id, models.PaperLine.source, models.PaperLine.line_id)
                           .join(models.Paper, models.Paper.id == models.PaperLine.paper_id)
                           .where(models.Paper.program_id == program_id,
                                  models.PaperLine.source.in_(("capes", "llm")))).all()
    for paper_id, source, line_id in sorted(rows, key=lambda row: row.source != "capes"):
        if paper_id in chosen:
            continue
        if source == "capes" and line_id in valid:
            chosen[paper_id] = (line_id, "capes")
        elif source == "llm" and (line_id is None or line_id in valid):
            chosen[paper_id] = (line_id, "llm")
    session.add_all(models.PubPaperLine(snapshot_id=snapshot_id, paper_id=paper_id, line_id=line_id, source=source)
                    for paper_id, (line_id, source) in chosen.items())
    session.flush()
    return {"research_line": len(lines), "paper_line": len(chosen)}


def set_display_titles(session: Session, snapshot_id: int) -> None:
    """Titles TEDE stores in capitals are shown in sentence case; the original stays for search."""
    terms = load_terms()
    changed = []
    for paper_id, title in session.execute(select(models.PubPaper.id, models.PubPaper.title)
                                           .where(models.PubPaper.snapshot_id == snapshot_id)):
        shown = sentence_case(title, terms)
        if shown != title:
            changed.append({"snapshot": snapshot_id, "id": paper_id, "shown": shown})
    if changed:
        session.execute(text("UPDATE pub.paper SET title_display = :shown WHERE snapshot_id = :snapshot AND id = :id"),
                        changed)


def publish(session: Session, program_id: int, run_id: int, by: int | None = None) -> models.Snapshot:
    program = session.get(models.Program, program_id)
    run = session.get(models.ModelRun, run_id)
    if program is None or run is None or run.program_id != program_id:
        raise PublicationError("run_not_found")
    if not program.publish_enabled:
        raise PublicationError("publish_disabled")
    previous = refuse_if_frozen(session, program_id)
    now = datetime.now(UTC)
    snapshot_id = 1 + max(session.scalar(select(func.max(models.Snapshot.id))) or 0,
                          session.scalar(select(func.max(models.PubSnapshot.id))) or 0)
    version = 1 + (session.scalar(select(func.max(models.Snapshot.version))
                                  .where(models.Snapshot.program_id == program_id)) or 0)
    snapshot = models.Snapshot(id=snapshot_id, program_id=program_id, run_id=run_id, version=version,
                               status="published", published_at=now)
    session.add(snapshot)
    session.add(models.PubSnapshot(id=snapshot_id, program_id=program_id, version=version, published_at=now))
    session.flush()
    counts = copy(session, snapshot_id, program_id, run_id)
    snapshot.manifest = {"run": run_id, "params": run.params, "counts": counts, "by": by}
    session.execute(update(models.PubSnapshot).where(models.PubSnapshot.id == snapshot_id)
                    .values(manifest=snapshot.manifest))
    activate(session, program_id, snapshot_id, previous)
    return snapshot


def activate(session: Session, program_id: int, snapshot_id: int, previous: models.Snapshot | None) -> None:
    if previous is not None and previous.id != snapshot_id:
        previous.status = "archived"
    session.execute(delete(models.ActiveSnapshot).where(models.ActiveSnapshot.program_id == program_id))
    session.flush()
    session.add(models.ActiveSnapshot(program_id=program_id, snapshot_id=snapshot_id))
    target = session.get(models.Snapshot, snapshot_id)
    if target is not None:
        target.status = "published"
    session.flush()


def unpublish(session: Session, program_id: int) -> None:
    live = refuse_if_frozen(session, program_id)
    if live is None:
        raise PublicationError("not_published")
    live.status = "archived"
    session.execute(delete(models.ActiveSnapshot).where(models.ActiveSnapshot.program_id == program_id))
    session.flush()


def roll_back(session: Session, program_id: int, snapshot_id: int) -> None:
    """Make an earlier snapshot of the program live again; its rows are still in `pub`."""
    target = session.get(models.Snapshot, snapshot_id)
    if target is None or target.program_id != program_id or session.get(models.PubSnapshot, snapshot_id) is None:
        raise PublicationError("snapshot_not_found")
    program = session.get(models.Program, program_id)
    if program is None or not program.publish_enabled:
        raise PublicationError("publish_disabled")
    activate(session, program_id, snapshot_id, refuse_if_frozen(session, program_id))


def freeze(session: Session, program_id: int, frozen: bool = True) -> models.Snapshot:
    live = active(session, program_id)
    if live is None:
        raise PublicationError("not_published")
    live.frozen_at = datetime.now(UTC) if frozen else None
    session.execute(update(models.PubSnapshot).where(models.PubSnapshot.id == live.id)
                    .values(frozen_at=live.frozen_at))
    session.flush()
    return live


def history(session: Session, program_id: int) -> list[dict[str, Any]]:
    live = active(session, program_id)
    return [{"id": s.id, "version": s.version, "run_id": s.run_id, "status": s.status,
             "published_at": s.published_at, "frozen_at": s.frozen_at, "active": live is not None and s.id == live.id,
             "counts": (s.manifest or {}).get("counts", {})}
            for s in session.scalars(select(models.Snapshot).where(models.Snapshot.program_id == program_id)
                                     .order_by(models.Snapshot.version.desc()))]
