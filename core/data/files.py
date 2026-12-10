"""The ORIGINAL PDFs synced into `media/` by the MD5 the TEDE gives, for programs marked to process.

Missing file → download; different MD5 → download and overwrite; equal → keep. An embargoed item (the TEDE answers
with its login page) is recorded as embargoed and not downloaded. A file is moved into place only after its MD5
matches, so a broken download never replaces a good file.
"""
import hashlib
import os
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.db.models import Paper, PaperFile, Program

MEDIA = Path(os.environ.get("ASTAS_MEDIA", "media"))


def digest(path: Path) -> tuple[str, str]:
    md5, sha = hashlib.md5(usedforsecurity=False), hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            md5.update(chunk)
            sha.update(chunk)
    return md5.hexdigest(), sha.hexdigest()


def target(collection: str, handle: str, file_id: int, name: str) -> Path:
    """Media/<collection>/<item>/<file id>.pdf: stable, free of the file name's spaces and accents."""
    return MEDIA / collection / handle.rsplit("/", 1)[-1] / f"{file_id}{Path(name).suffix.lower() or '.pdf'}"


def download(client: httpx.Client, url: str, destination: Path) -> str:
    """Streams to a temporary file next to the destination; returns `ok`, `restricted`, `http_<code>` or
    `network_error`."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    try:
        with client.stream("GET", url) as response:
            if "login" in str(response.url):
                return "restricted"
            if response.status_code != 200:
                return f"http_{response.status_code}"
            if "text/html" in response.headers.get("content-type", ""):
                return "restricted"
            with partial.open("wb") as handle:
                for chunk in response.iter_bytes(1 << 20):
                    handle.write(chunk)
    except httpx.TransportError:
        partial.unlink(missing_ok=True)
        return "network_error"
    partial.replace(destination.with_suffix(destination.suffix + ".new"))
    return "ok"


def sync(session: Session, client: httpx.Client, check_cancel: Callable[[], None] = lambda: None,
         on_file: Callable[[int, int], None] | None = None, pause: float = 0.3) -> dict[str, int]:
    rows = session.execute(
        select(PaperFile, Paper.handle, Program.collection)
        .join(Paper, Paper.id == PaperFile.paper_id).join(Program, Program.id == Paper.program_id)
        .where(Program.process_enabled, PaperFile.bundle == "ORIGINAL").order_by(PaperFile.id)).all()
    counts: Counter = Counter()
    for index, (row, handle, collection) in enumerate(rows, start=1):
        check_cancel()
        path = target(collection, handle, row.id, row.original_name)
        hashes = digest(path) if path.exists() else None
        if hashes and hashes[0] == row.md5:
            counts["kept"] += 1
            status = "ok"
        else:
            status = download(client, row.source_url, path) if row.source_url else "no_url"
            fresh = path.with_suffix(path.suffix + ".new")
            if status == "ok":
                new_hashes = digest(fresh)
                if row.md5 and new_hashes[0] != row.md5:
                    fresh.unlink()
                    status = "md5_mismatch"
                else:
                    fresh.replace(path)
                    counts["replaced" if hashes else "downloaded"] += 1
                    hashes = new_hashes
            if status != "ok":
                counts["embargoed" if status == "restricted" else status] += 1
            time.sleep(pause)
        if status == "ok" and hashes:
            row.path, row.sha256, row.access_status = str(path.relative_to(MEDIA)), hashes[1], "on_disk"
        else:
            row.access_status = "embargoed" if status == "restricted" else "missing"
        session.flush()
        if on_file:
            on_file(index, len(rows))
    counts["files"] = len(rows)
    return dict(counts)
