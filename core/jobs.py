"""PostgreSQL job queue.

Jobs are claimed with `FOR UPDATE SKIP LOCKED`, so two workers never take the same job. Only one job runs at a time
overall: a partial unique index on `status = 'running'` makes the database refuse a second one. A running job sends
a heartbeat; a job without heartbeat for `STALL_SECONDS` returns to the queue, up to `MAX_ATTEMPTS`. Cancellation is a
flag that handlers check between items. Every event of a job goes to its own file under LOG_DIR and to its row.
"""
import json
import math
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from core.log import job_file, job_log, log_event
from core.machine import machine

STALL_SECONDS = 60
HEARTBEAT_SECONDS = 10
MAX_ATTEMPTS = 3


class Cancelled(Exception):
    pass


@dataclass
class JobContext:
    engine: Engine
    id: int
    kind: str
    params: dict[str, Any]
    metric: dict[str, Any] = field(default_factory=dict)

    def append_log(self, line: str) -> None:
        with self.engine.begin() as connection:
            connection.execute(text("UPDATE work.job SET log = log || :line WHERE id = :id"),
                               {"line": line + "\n", "id": self.id})

    def log(self, action: str, metric: dict[str, Any] | None = None, seconds: float | None = None,
            **fields: Any) -> None:
        self.append_log(log_event(action, metric, seconds, job_file(self.id, self.kind), job_id=self.id, **fields))

    def progress(self, fraction: float) -> None:
        with self.engine.begin() as connection:
            connection.execute(text("UPDATE work.job SET progress = :p, heartbeat_at = now() WHERE id = :id"),
                               {"p": min(max(fraction, 0.0), 1.0), "id": self.id})

    def check_cancel(self) -> None:
        with self.engine.connect() as connection:
            if connection.execute(text("SELECT cancel_requested FROM work.job WHERE id = :id"),
                                  {"id": self.id}).scalar_one():
                raise Cancelled


Handler = Callable[[JobContext], None]


def enqueue(engine: Engine, kind: str, params: dict[str, Any] | None = None, program_id: int | None = None) -> int:
    with engine.begin() as connection:
        job_id: int = connection.execute(
            text("INSERT INTO work.job (kind, params, program_id) VALUES (:kind, CAST(:params AS jsonb), :program) "
                 "RETURNING id"),
            {"kind": kind, "params": json.dumps(params or {}), "program": program_id},
        ).scalar_one()
    log_event("job.enqueued", job_id=job_id, kind=kind)
    return job_id


def claim(engine: Engine, worker: str) -> int | None:
    """Takes the oldest queued job, or nothing if the queue is empty or a job is already running."""
    try:
        with engine.begin() as connection:
            return connection.execute(text(
                "UPDATE work.job SET status = 'running', worker = :worker, started_at = now(), "
                "heartbeat_at = now(), attempts = attempts + 1 "
                "WHERE id = (SELECT id FROM work.job WHERE status = 'queued' ORDER BY id "
                "FOR UPDATE SKIP LOCKED LIMIT 1) RETURNING id"
            ), {"worker": worker}).scalar_one_or_none()
    except IntegrityError:
        return None


def requeue_stalled(engine: Engine, stall_seconds: int = STALL_SECONDS) -> list[int]:
    with engine.begin() as connection:
        rows = connection.execute(text(
            "UPDATE work.job SET "
            "status = CASE WHEN attempts >= :max THEN 'failed' ELSE 'queued' END, "
            "error = CASE WHEN attempts >= :max THEN 'stalled too many times' ELSE error END, "
            "finished_at = CASE WHEN attempts >= :max THEN now() END, worker = NULL "
            "WHERE status = 'running' AND heartbeat_at < now() - make_interval(secs => :stall) "
            "RETURNING id, status"
        ), {"max": MAX_ATTEMPTS, "stall": stall_seconds}).all()
    for job_id, status in rows:
        log_event("job.stalled", job_id=job_id, status=status)
    return [job_id for job_id, _ in rows]


def request_cancel(engine: Engine, job_id: int) -> str | None:
    """A queued job is cancelled at once; a running one stops at its next check."""
    with engine.begin() as connection:
        status = connection.execute(text(
            "UPDATE work.job SET cancel_requested = true, "
            "status = CASE WHEN status = 'queued' THEN 'cancelled' ELSE status END, "
            "finished_at = CASE WHEN status = 'queued' THEN now() ELSE finished_at END "
            "WHERE id = :id AND status IN ('queued', 'running') RETURNING status"
        ), {"id": job_id}).scalar_one_or_none()
    log_event("job.cancel_requested", job_id=job_id, status=status)
    return status


def execute(engine: Engine, job_id: int, handlers: dict[str, Handler],
            heartbeat_seconds: float = HEARTBEAT_SECONDS) -> str:
    with engine.connect() as connection:
        kind, params = connection.execute(text("SELECT kind, params FROM work.job WHERE id = :id"),
                                          {"id": job_id}).one()
    context = JobContext(engine, job_id, kind, params)
    stop = threading.Event()
    beat = threading.Thread(target=_heartbeat, args=(engine, job_id, stop, heartbeat_seconds), daemon=True)
    beat.start()
    context.log("job.started", kind=kind, params=params, machine=machine())
    start = time.perf_counter()
    status, error = "done", None
    try:
        if kind not in handlers:
            raise LookupError(f"unknown job kind {kind!r}")
        with job_log(job_file(job_id, kind)):
            handlers[kind](context)
    except Cancelled:
        status = "cancelled"
    except Exception as failure:
        status, error = "failed", f"{type(failure).__name__}: {failure}"
    finally:
        stop.set()
        beat.join()
    _finish(engine, job_id, status, error, context.metric)
    context.log("job.finished", context.metric, time.perf_counter() - start, kind=kind, status=status, error=error)
    return status


def run_once(engine: Engine, worker: str, handlers: dict[str, Handler]) -> str | None:
    requeue_stalled(engine)
    job_id = claim(engine, worker)
    return None if job_id is None else execute(engine, job_id, handlers)


def finite(value: Any) -> Any:
    """NaN and infinities as null: JSON has no such numbers and PostgreSQL refuses them (a metric's mean over no
    values is NaN)."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: finite(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [finite(item) for item in value]
    return value


def _finish(engine: Engine, job_id: int, status: str, error: str | None, result: dict[str, Any]) -> None:
    stored = json.dumps(finite(json.loads(json.dumps(result, default=str))), allow_nan=False)
    with engine.begin() as connection:
        connection.execute(text(
            "UPDATE work.job SET status = :status, error = :error, finished_at = now(), "
            "result = CAST(:result AS jsonb), progress = CASE WHEN :status = 'done' THEN 1 ELSE progress END "
            "WHERE id = :id AND status = 'running'"
        ), {"status": status, "error": error, "id": job_id, "result": stored})


def _heartbeat(engine: Engine, job_id: int, stop: threading.Event, every: float) -> None:
    while not stop.wait(every):
        with engine.begin() as connection:
            connection.execute(text("UPDATE work.job SET heartbeat_at = now() WHERE id = :id AND status = 'running'"),
                               {"id": job_id})
