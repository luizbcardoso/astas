"""Admin screens: Programas, Coleta, Limpeza e revisão, Tarefas, Textos, the topic labels, OpenAlex e ODS,
Relatórios and Publicação.

Every route needs a session; every change also needs the configured origin and is written to the audit and to the
day's admin log.
Actions start jobs; the worker runs them, the screens read their progress, log and result.
"""
import xml.etree.ElementTree as ET  # noqa: S405 - only for its ParseError
from datetime import datetime
from typing import Annotated, Any, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from api.auth import audit
from api.deps import Admin, Db, current_user, same_origin
from core import publication, report
from core.config import get_settings
from core.data import oai
from core.data.programs import sync_programs
from core.db.models import (
    Embedding,
    Job,
    LiteratureItem,
    ModelRun,
    OaiRecord,
    OpenAlexTopic,
    OpenAlexTrend,
    Paper,
    PaperFile,
    PaperOpenAlexTopic,
    PaperSdg,
    PaperSection,
    Program,
    ReviewItem,
    Sdg,
    SurveyLink,
    Topic,
)
from core.jobs import enqueue, request_cancel
from core.model import labels

routes = APIRouter(prefix="/api/admin", dependencies=[Depends(current_user)])
changes = [Depends(same_origin)]
JOB_LOCK = 7_301  # advisory lock: one start_job check-and-enqueue at a time
JOB_FIELDS = ("id", "kind", "status", "progress", "error", "created_at", "started_at", "finished_at", "params")


def job_summary(job: Job, with_log: bool = False) -> dict[str, Any]:
    body = {name: getattr(job, name) for name in JOB_FIELDS}
    body["result"] = job.result
    if with_log:
        body["log"] = job.log[-20000:]
    return body


def last_job(db: Session, kind: str, done: bool = False) -> Job | None:
    query = select(Job).where(Job.kind == kind)
    if done:
        query = query.where(Job.status == "done")
    return db.scalars(query.order_by(Job.id.desc()).limit(1)).first()


# ---------- programs ----------

class ProgramChange(BaseModel):
    process_enabled: bool | None = None
    publish_enabled: bool | None = None
    survey_url: Annotated[str | None, Field(max_length=500, pattern=r"^(https://\S+)?$")] = None


@routes.get("/programs")
def programs(db: Db) -> list[dict[str, Any]]:
    sync_programs(db)
    db.commit()
    papers = dict(db.execute(select(Paper.program_id, func.count()).group_by(Paper.program_id)).all())
    on_disk = dict(db.execute(select(Paper.program_id, func.count()).join(PaperFile, PaperFile.paper_id == Paper.id)
                              .where(PaperFile.access_status == "on_disk").group_by(Paper.program_id)).all())
    rows = db.scalars(select(Program).order_by(Program.collection))
    return [{"id": p.id, "collection": p.collection, "slug": p.slug, "acronym": p.acronym, "name": p.name,
             "process_enabled": p.process_enabled, "publish_enabled": p.publish_enabled,
             "survey_url": p.survey_url, "papers": papers.get(p.id, 0), "pdfs_on_disk": on_disk.get(p.id, 0)}
            for p in rows]


def publish_survey_link(db: Session, program_id: int, url: str | None) -> None:
    """The link goes straight to `pub`, outside the snapshots, so it can be pasted into a frozen version."""
    link = db.get(SurveyLink, program_id)
    if url is None:
        if link is not None:
            db.delete(link)
    elif link is None:
        db.add(SurveyLink(program_id=program_id, url=url))
    else:
        link.url = url
        link.changed_at = func.now()


@routes.patch("/programs/{program_id}", dependencies=changes)
def change_program(program_id: int, body: ProgramChange, user: Admin, db: Db) -> dict[str, Any]:
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(404, detail="program_not_found")
    changed = body.model_dump(exclude_unset=True)
    if any(changed.get(name, False) is None for name in ("process_enabled", "publish_enabled")):
        raise HTTPException(422, detail="invalid_input")
    if "survey_url" in changed:
        changed["survey_url"] = changed["survey_url"] or None
        publish_survey_link(db, program.id, changed["survey_url"])
    for name, value in changed.items():
        setattr(program, name, value)
    audit(db, "program_changed", user.id, program=program.slug, **changed)
    db.commit()
    return {"id": program.id, **changed}


@routes.post("/programs/test-oai", dependencies=changes)
def test_oai(user: Admin, db: Db) -> dict[str, Any]:
    """The OAI-PMH URL from `.env` answers `Identify`."""
    url = get_settings().tede_oai_url
    try:
        with httpx.Client(timeout=20) as client:
            answer = {"ok": True, **oai.identify(client, url)}
    except (httpx.HTTPError, ET.ParseError, RuntimeError, ValueError) as error:
        answer = {"ok": False, "error": type(error).__name__}
    audit(db, "oai_tested", user.id, ok=answer["ok"])
    db.commit()
    return {"url": url, **answer}


# ---------- jobs ----------

class JobRequest(BaseModel):
    kind: Literal["harvest", "web_check", "clean", "extract", "tokens", "embed", "openalex_taxonomy",
                  "openalex_classify", "openalex_trends", "sdg", "literature", "publish"]
    mode: Literal["incremental", "full"] | None = None
    program_id: int | None = None
    run: int | None = None


@routes.get("/jobs")
def jobs(db: Db, kind: str | None = None, status: str | None = None,
         limit: Annotated[int, Query(ge=1, le=100)] = 20) -> list[dict[str, Any]]:
    query = select(Job).order_by(Job.id.desc()).limit(limit)
    if kind:
        query = query.where(Job.kind == kind)
    if status:
        query = query.where(Job.status == status)
    return [brief(job) or {} for job in db.scalars(query)]


@routes.get("/jobs/{job_id}")
def job(job_id: int, db: Db) -> dict[str, Any]:
    found = db.get(Job, job_id)
    if found is None:
        raise HTTPException(404, detail="job_not_found")
    return job_summary(found, with_log=True)


@routes.post("/jobs", dependencies=changes, status_code=201)
def start_job(body: JobRequest, user: Admin, db: Db) -> dict[str, Any]:
    db.execute(select(func.pg_advisory_xact_lock(JOB_LOCK)))
    active = db.scalar(select(Job.id).where(Job.kind == body.kind, Job.status.in_(("queued", "running"))).limit(1))
    if active:
        raise HTTPException(409, detail="job_already_queued")
    params: dict[str, Any] = {"mode": body.mode} if body.mode else {}
    if body.kind == "publish":
        if body.program_id is None or body.run is None:
            raise HTTPException(422, detail="invalid_input")
        program, run = db.get(Program, body.program_id), db.get(ModelRun, body.run)
        if program is None or run is None or run.program_id != program.id:
            raise HTTPException(404, detail="run_not_found")
        if not program.publish_enabled:
            raise HTTPException(409, detail="publish_disabled")
        try:
            publication.refuse_if_frozen(db, body.program_id)
        except publication.PublicationError as error:
            raise HTTPException(409, detail=error.code) from error
        params = {"program_id": body.program_id, "run": body.run}
    job_id = enqueue(db.get_bind(), body.kind, params)  # type: ignore[arg-type]
    audit(db, "job_started", user.id, job_id=job_id, kind=body.kind, **params)
    db.commit()
    return {"id": job_id}


@routes.post("/jobs/{job_id}/cancel", dependencies=changes)
def cancel_job(job_id: int, user: Admin, db: Db) -> dict[str, Any]:
    status = request_cancel(db.get_bind(), job_id)  # type: ignore[arg-type]
    if status is None:
        raise HTTPException(409, detail="job_not_active")
    audit(db, "job_cancelled", user.id, job_id=job_id)
    db.commit()
    return {"id": job_id, "status": status}


# ---------- harvest and cleaning ----------

@routes.get("/harvest")
def harvest_status(db: Db) -> dict[str, Any]:
    per_collection = dict(db.execute(select(OaiRecord.set_spec, func.count()).where(OaiRecord.deleted.is_(False))
                                     .group_by(OaiRecord.set_spec)).all())
    last, check = last_job(db, "harvest", done=True), last_job(db, "web_check", done=True)
    return {
        "records": sum(per_collection.values()),
        "deleted": db.scalar(select(func.count()).where(OaiRecord.deleted)) or 0,
        "per_collection": {str(k).removeprefix("col_UFN-BDTD_"): v for k, v in per_collection.items() if k},
        "last_harvest": job_summary(last) if last else None,
        "web_check": job_summary(check) if check else None,
        "running": [job_summary(j) for j in db.scalars(select(Job).where(
            Job.kind.in_(("harvest", "web_check")), Job.status.in_(("queued", "running"))))],
    }


@routes.get("/cleaning")
def cleaning_status(db: Db) -> dict[str, Any]:
    last = last_job(db, "clean", done=True)
    result = last.result if last else {}
    return {
        "last_clean": job_summary(last) if last else None,
        "summary": {
            "records": result.get("cleaning", {}).get("records"),
            "people": result.get("people", {}).get("people"),
            "duplicate_pairs": result.get("dedup", {}).get("duplicate_pairs"),
            "unique": result.get("dedup", {}).get("unique"),
            "by_collection": result.get("dedup", {}).get("by_collection"),
            "files": result.get("files"),
        },
        "running": [job_summary(j) for j in db.scalars(select(Job).where(
            Job.kind == "clean", Job.status.in_(("queued", "running"))))],
        "review_open": db.scalar(select(func.count()).where(ReviewItem.status == "open")) or 0,
    }


# ---------- texts ----------

CONTEXT_KINDS = ("resumo", "abstract", "introduction", "conclusion")
COMPLETE_KINDS = ("introduction", "conclusion")


def attention(paper: Paper, sections: dict[str, PaperSection], chosen: PaperFile | None) -> list[str]:
    """What a person should look at in a work's text: partial or missing PDF, version doubt, section problems."""
    issues = [] if paper.text_status == "full" else [f"text_{paper.text_status or 'unknown'}"]
    if chosen is not None and chosen.needs_review:
        issues.append("version_review")
    for kind in COMPLETE_KINDS:
        section = sections.get(kind)
        if section is None:
            issues.append(f"{kind}_missing")
        elif section.status != "found":
            issues.append(f"{kind}_{section.status}")
    return issues


@routes.get("/texts")
def texts_status(db: Db) -> dict[str, Any]:
    """The extraction, token and embedding jobs, counts per section and the works that need a look."""
    papers = db.scalars(select(Paper).join(Program, Program.id == Paper.program_id).where(Program.process_enabled)
                        .order_by(Paper.id)).all()
    ids = [paper.id for paper in papers]
    sections: dict[int, dict[str, PaperSection]] = {}
    for section in db.scalars(select(PaperSection).where(PaperSection.paper_id.in_(ids),
                                                         PaperSection.kind.in_(CONTEXT_KINDS))):
        sections.setdefault(section.paper_id, {})[section.kind] = section
    chosen = {row.paper_id: row for row in db.scalars(select(PaperFile).where(PaperFile.paper_id.in_(ids),
                                                                              PaperFile.is_chosen))}
    per_kind = {kind: {"found": 0, "omitted": 0, "out_of_range": 0, "missing": 0} for kind in CONTEXT_KINDS}
    text_status: dict[str, int] = {}
    abstract_en: dict[str, int] = {}
    works = []
    for paper in papers:
        found = sections.get(paper.id, {})
        for kind in CONTEXT_KINDS:
            per_kind[kind][found[kind].status if kind in found else "missing"] += 1
        status = paper.text_status or "unknown"
        text_status[status] = text_status.get(status, 0) + 1
        source = paper.provenance.get("abstract_en") or "none"
        abstract_en[source] = abstract_en.get(source, 0) + 1
        issues = attention(paper, found, chosen.get(paper.id))
        if issues:
            works.append({"handle": paper.handle, "title": paper.title, "issues": issues, "file":
                          chosen[paper.id].original_name if paper.id in chosen else None,
                          "sections": {kind: {"status": s.status, "pages": [s.first_page, s.last_page],
                                              "chars": s.char_count, "method": s.method}
                                       for kind, s in found.items()}})
    embedded = dict(db.execute(select(Embedding.input, func.count()).where(Embedding.paper_id.in_(ids))
                               .group_by(Embedding.input)).all())
    jobs = {kind: last_job(db, kind, done=True) for kind in ("extract", "tokens", "embed")}
    return {
        "works": len(papers),
        "text_status": text_status,
        "sections": per_kind,
        "abstract_en": abstract_en,
        "embeddings": embedded,
        "attention": works,
        **{f"last_{kind}": job_summary(job) if job else None for kind, job in jobs.items()},
        "running": [job_summary(j) for j in db.scalars(select(Job).where(
            Job.kind.in_(("extract", "tokens", "embed")), Job.status.in_(("queued", "running"))))],
    }


# ---------- OpenAlex and SDGs ----------

OPENALEX_JOBS = ("openalex_taxonomy", "openalex_classify", "openalex_trends", "sdg", "literature")
SDG_CUTS = (0.4, 0.5)  # analyses, dashboard (notes/sdg.md)


def brief(job: Job | None) -> dict[str, Any] | None:
    """A job without its per-run lists, which can hold every work's answer."""
    if job is None:
        return None
    body = job_summary(job)
    body["result"] = {k: v for k, v in (job.result or {}).items() if k not in ("runs", "footprints", "totals")}
    return body


@routes.get("/openalex")
def openalex_status(db: Db) -> dict[str, Any]:
    """Taxonomy, classification of the program's works, series and SDGs, and their jobs."""
    ids = select(Paper.id).join(Program, Program.id == Paper.program_id).where(Program.process_enabled)
    works = db.scalar(select(func.count()).select_from(ids.subquery())) or 0
    subfield, field = aliased(OpenAlexTopic), aliased(OpenAlexTopic)
    fields = db.execute(select(field.id, field.name, func.count()).select_from(PaperOpenAlexTopic)
                        .join(OpenAlexTopic, OpenAlexTopic.id == PaperOpenAlexTopic.openalex_topic_id)
                        .join(subfield, subfield.id == OpenAlexTopic.parent_id)
                        .join(field, field.id == subfield.parent_id)
                        .where(PaperOpenAlexTopic.rank == 1, PaperOpenAlexTopic.paper_id.in_(ids))
                        .group_by(field.id, field.name).order_by(func.count().desc())).all()
    goals = {goal.id: goal for goal in db.scalars(select(Sdg).order_by(Sdg.id))}
    counts = {cut: dict(db.execute(select(PaperSdg.sdg_id, func.count()).where(PaperSdg.paper_id.in_(ids),
                                                                               PaperSdg.score >= cut)
                                   .group_by(PaperSdg.sdg_id)).all()) for cut in SDG_CUTS}
    tagged = db.scalar(select(func.count(func.distinct(PaperSdg.paper_id))).where(
        PaperSdg.paper_id.in_(ids), PaperSdg.score >= SDG_CUTS[1])) or 0
    return {
        "route": get_settings().openalex_route,
        "works": works,
        "taxonomy": dict(db.execute(select(OpenAlexTopic.level, func.count()).group_by(OpenAlexTopic.level)).all()),
        "classified": dict(db.execute(select(PaperOpenAlexTopic.source, func.count())
                                      .where(PaperOpenAlexTopic.rank == 1, PaperOpenAlexTopic.paper_id.in_(ids))
                                      .group_by(PaperOpenAlexTopic.source)).all()),
        "fields": [{"id": f_id, "name": name, "works": count} for f_id, name, count in fields],
        "series": db.scalar(select(func.count(func.distinct(OpenAlexTrend.openalex_topic_id)))) or 0,
        "sdgs": [{"id": g.id, "name": g.name, "short": g.short, "color": g.color,
                  "works": {str(cut): counts[cut].get(g.id, 0) for cut in SDG_CUTS}} for g in goals.values()],
        "with_sdg": tagged,
        "literature": db.scalar(select(func.count(func.distinct(LiteratureItem.openalex_work_id)))) or 0,
        **{f"last_{kind}": brief(last_job(db, kind, done=True)) for kind in OPENALEX_JOBS},
        "running": [brief(j) for j in db.scalars(select(Job).where(Job.kind.in_(OPENALEX_JOBS),
                                                                    Job.status.in_(("queued", "running"))))],
    }


# ---------- review queue ----------

class ReviewDecision(BaseModel):
    status: Literal["resolved", "dismissed", "open"]
    note: Annotated[str, Field(max_length=1000)] = ""


@routes.get("/review")
def review(db: Db, status: Literal["open", "resolved", "dismissed"] = "open",
           kind: str | None = None) -> dict[str, Any]:
    query = select(ReviewItem, Paper.handle, Paper.title).outerjoin(Paper, Paper.id == ReviewItem.paper_id) \
        .where(ReviewItem.status == status).order_by(ReviewItem.kind, ReviewItem.id)
    if kind:
        query = query.where(ReviewItem.kind == kind)
    kinds = dict(db.execute(select(ReviewItem.kind, func.count()).where(ReviewItem.status == status)
                            .group_by(ReviewItem.kind)).all())
    items = [{"id": item.id, "kind": item.kind, "status": item.status, "detail": item.detail, "handle": handle,
              "title": title, "resolution": item.resolution, "created_at": item.created_at}
             for item, handle, title in db.execute(query)]
    return {"kinds": kinds, "items": items}


@routes.post("/review/{item_id}", dependencies=changes)
def decide(item_id: int, body: ReviewDecision, user: Admin, db: Db) -> dict[str, Any]:
    item = db.get(ReviewItem, item_id)
    if item is None:
        raise HTTPException(404, detail="review_item_not_found")
    item.status = body.status
    item.resolution = None if body.status == "open" else {"note": body.note, "by": user.id}
    item.resolved_at = None if body.status == "open" else datetime.now().astimezone()
    audit(db, "review_decided", user.id, item=item_id, kind=item.kind, status=body.status)
    db.commit()
    return {"id": item.id, "status": item.status}


# ---------- topic labels ----------

class LabelChange(BaseModel):
    en: Annotated[str, Field(min_length=1, max_length=120)]
    pt: Annotated[str, Field(min_length=1, max_length=120)]


@routes.get("/runs/{run_id}/topics")
def run_topics(run_id: int, db: Db) -> list[dict[str, Any]]:
    sizes = {topic_id: len(papers) for topic_id, papers in labels.members(db, run_id).items()}
    return [{"id": t.id, "code": t.code, "works": sizes.get(t.id, 0), "terms": t.terms[:labels.TOP_TERMS],
             "label": t.label} for t in db.scalars(select(Topic).where(Topic.run_id == run_id).order_by(Topic.code))]


@routes.patch("/topics/{topic_id}/label", dependencies=changes)
def change_label(topic_id: int, body: LabelChange, user: Admin, db: Db) -> dict[str, Any]:
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, detail="topic_not_found")
    if publication.frozen_run(db, topic.run_id):
        raise HTTPException(409, detail="labels_frozen")
    labels.edit(topic, body.en, body.pt)
    audit(db, "label_changed", user.id, topic=topic_id, run=topic.run_id, code=topic.code)
    db.commit()
    return {"id": topic.id, "code": topic.code, "label": topic.label}


# ---------- reports ----------

def default_program(db: Session) -> Program:
    program = db.scalars(select(Program).where(Program.process_enabled).order_by(Program.id)).first()
    if program is None:
        raise HTTPException(404, detail="program_not_found")
    return program


@routes.get("/reports")
def report_runs(db: Db, program_id: int | None = None) -> dict[str, Any]:
    program = db.get(Program, program_id) if program_id else default_program(db)
    if program is None:
        raise HTTPException(404, detail="program_not_found")
    return {"program_id": program.id, "acronym": program.acronym, "runs": report.runs(db, program.id)}


@routes.get("/reports/{run_id}")
def run_report(run_id: int, db: Db) -> dict[str, Any]:
    run = db.get(ModelRun, run_id)
    found = report.report(db, run.program_id, run_id) if run else None
    if found is None:
        raise HTTPException(404, detail="run_not_found")
    return found


# ---------- publication ----------

class Rollback(BaseModel):
    snapshot_id: int


@routes.get("/publication")
def publication_status(db: Db) -> list[dict[str, Any]]:
    """Programs to process or publish, each with its snapshots and the runs that can be published."""
    programs = db.scalars(select(Program).where(Program.process_enabled | Program.publish_enabled)
                          .order_by(Program.id)).all()
    return [{"id": p.id, "acronym": p.acronym, "publish_enabled": p.publish_enabled,
             "snapshots": publication.history(db, p.id), "runs": report.runs(db, p.id),
             "publishing": [job_summary(j) for j in db.scalars(select(Job).where(
                 Job.kind == "publish", Job.status.in_(("queued", "running")),
                 Job.params["program_id"].astext == str(p.id)))]} for p in programs]


def publication_action(db: Session, user_id: int, action: str, program_id: int, run: Any,
                       **detail: Any) -> dict[str, Any]:
    try:
        run()
    except publication.PublicationError as error:
        raise HTTPException(409, detail=error.code) from error
    audit(db, action, user_id, program=program_id, **detail)
    db.commit()
    return {"program_id": program_id, "snapshots": publication.history(db, program_id)}


@routes.post("/publication/{program_id}/unpublish", dependencies=changes)
def unpublish(program_id: int, user: Admin, db: Db) -> dict[str, Any]:
    return publication_action(db, user.id, "unpublished", program_id,
                              lambda: publication.unpublish(db, program_id))


@routes.post("/publication/{program_id}/rollback", dependencies=changes)
def roll_back(program_id: int, body: Rollback, user: Admin, db: Db) -> dict[str, Any]:
    return publication_action(db, user.id, "rolled_back", program_id,
                              lambda: publication.roll_back(db, program_id, body.snapshot_id),
                              snapshot=body.snapshot_id)


@routes.post("/publication/{program_id}/freeze", dependencies=changes)
def freeze(program_id: int, user: Admin, db: Db) -> dict[str, Any]:
    return publication_action(db, user.id, "frozen", program_id, lambda: publication.freeze(db, program_id))


@routes.post("/publication/{program_id}/unfreeze", dependencies=changes)
def unfreeze(program_id: int, user: Admin, db: Db) -> dict[str, Any]:
    return publication_action(db, user.id, "unfrozen", program_id,
                              lambda: publication.freeze(db, program_id, frozen=False))
