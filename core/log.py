"""One JSON line per action, with `action`, `metric` and `seconds`: on stdout and appended to a file under LOG_DIR,
which keeps the record after the containers are gone. Inside a job, every event goes to the job's file
(`job_log`), so a call deep in `core` is recorded without passing the file along."""
import json
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from core.config import get_settings

SECRET_WORDS = ("password", "secret", "api_key", "cookie")
CURRENT_FILE: ContextVar[Path | None] = ContextVar("log_file", default=None)


def redact(fields: dict[str, Any]) -> dict[str, Any]:
    """Masks fields named like secrets; a count such as `prompt_tokens` stays, a `setup_token` does not."""
    return {name: "***" if any(word in name.lower() for word in SECRET_WORDS) or name.lower().endswith("token")
            else value for name, value in fields.items()}


def job_file(job_id: int, kind: str) -> Path:
    return Path(get_settings().log_dir) / "jobs" / f"{job_id}-{kind}.jsonl"


def daily_file(name: str) -> Path:
    return Path(get_settings().log_dir) / f"{name}-{datetime.now(UTC).date().isoformat()}.jsonl"


def log_event(action: str, metric: dict[str, Any] | None = None, seconds: float | None = None,
              to: Path | None = None, **fields: Any) -> str:
    record = {
        "time": datetime.now(UTC).isoformat(timespec="milliseconds"),
        "action": action,
        "metric": redact(metric or {}),
        "seconds": None if seconds is None else round(seconds, 3),
        **redact(fields),
    }
    line = json.dumps(record, ensure_ascii=False, default=str)
    sys.stdout.write(line + "\n")
    sys.stdout.flush()
    to = to or CURRENT_FILE.get()
    if to is not None:
        to.parent.mkdir(parents=True, exist_ok=True)
        with to.open("a", encoding="utf-8") as file:
            file.write(line + "\n")
    return line


@contextmanager
def job_log(path: Path) -> Iterator[None]:
    """Every event logged inside the block, in this thread, also goes to `path`."""
    token = CURRENT_FILE.set(path)
    try:
        yield
    finally:
        CURRENT_FILE.reset(token)


@contextmanager
def timed(action: str, to: Path | None = None, **fields: Any) -> Iterator[dict[str, Any]]:
    """Logs the action with its duration; the caller fills the yielded dict with metrics."""
    metric: dict[str, Any] = {}
    start = time.perf_counter()
    try:
        yield metric
    except Exception as error:
        log_event(action, metric, time.perf_counter() - start, to, status="error",
                  error=f"{type(error).__name__}: {error}", **fields)
        raise
    log_event(action, metric, time.perf_counter() - start, to, status="ok", **fields)
