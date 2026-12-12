"""Public, read-only routes over `pub`. No session, no cookies; only the live snapshot of each program.

Responses carry `Cache-Control: no-cache` and an ETag built from the live snapshots, so a cache may keep them but
must revalidate: a publish or rollback is seen at once, and an unchanged page costs a 304. Logs are anonymous
(action, count, seconds), with no IP or request data.
"""
import hashlib
import time

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import Select, func, select

from api.deps import Db
from core.db.models import ActiveSnapshot, PubPaper, PubProgram, PubSnapshot, SurveyLink
from core.log import log_event

routes = APIRouter(prefix="/api/public")
FIELDS = ("slug", "acronym", "name", "is_validated", "logo", "version")


def live_programs() -> Select:
    return (
        select(PubProgram.id, PubProgram.slug, PubProgram.acronym, PubProgram.name, PubProgram.is_validated,
               PubProgram.logo, PubProgram.description, PubProgram.founded_on, PubSnapshot.version,
               PubSnapshot.published_at, ActiveSnapshot.snapshot_id, SurveyLink.url.label("survey_url"))
        .join(ActiveSnapshot, (ActiveSnapshot.snapshot_id == PubProgram.snapshot_id)
              & (ActiveSnapshot.program_id == PubProgram.id))
        .join(PubSnapshot, PubSnapshot.id == ActiveSnapshot.snapshot_id)
        .outerjoin(SurveyLink, SurveyLink.program_id == PubProgram.id)
        .order_by(PubProgram.slug, ActiveSnapshot.activated_at.desc())
    )


def one_per_slug(rows: list) -> list:
    """Slugs are fixed, but `pub` makes them unique only per snapshot. If two live programs share one,
    the most recently activated wins and the conflict is logged instead of failing the request."""
    kept: dict[str, dict] = {}
    for row in rows:
        if row["slug"] in kept:
            log_event("public.slug_conflict", {"programs": 2}, slug=row["slug"])
            continue
        kept[row["slug"]] = row
    return list(kept.values())


def not_modified(request: Request, response: Response, tag: str) -> bool:
    etag = f'"{tag}"'
    response.headers["Cache-Control"] = "no-cache"
    response.headers["ETag"] = etag
    return request.headers.get("if-none-match") == etag


@routes.get("/programs", response_model=None)
def programs(db: Db, request: Request, response: Response) -> list[dict] | Response:
    start = time.perf_counter()
    rows = one_per_slug(list(db.execute(live_programs()).mappings()))
    rows.sort(key=lambda row: row["acronym"])
    tag = "programs-" + "-".join(f"{row['id']}.{row['snapshot_id']}" for row in rows)
    if not_modified(request, response, tag):
        log_event("public.programs", {"programs": len(rows), "not_modified": 1}, time.perf_counter() - start)
        return Response(status_code=304, headers=dict(response.headers))
    works = dict(db.execute(select(PubPaper.snapshot_id, func.count()).group_by(PubPaper.snapshot_id)
                            .where(PubPaper.snapshot_id.in_([row["snapshot_id"] for row in rows]))).all())
    log_event("public.programs", {"programs": len(rows)}, time.perf_counter() - start)
    return [{field: row[field] for field in FIELDS} | {"works": works.get(row["snapshot_id"], 0)} for row in rows]


@routes.get("/programs/{slug}", response_model=None)
def program(slug: str, db: Db, request: Request, response: Response) -> dict | Response:
    start = time.perf_counter()
    rows = one_per_slug(list(db.execute(live_programs().where(PubProgram.slug == slug)).mappings()))
    if not rows:
        log_event("public.program", {"found": 0}, time.perf_counter() - start)
        raise HTTPException(404, detail="program_not_found")
    row = rows[0]
    link = hashlib.sha256((row["survey_url"] or "").encode()).hexdigest()[:12]
    if not_modified(request, response, f"program-{row['id']}.{row['snapshot_id']}-{link}"):
        log_event("public.program", {"found": 1, "not_modified": 1}, time.perf_counter() - start)
        return Response(status_code=304, headers=dict(response.headers))
    log_event("public.program", {"found": 1}, time.perf_counter() - start)
    return {key: value for key, value in row.items() if key not in ("id", "snapshot_id")}
