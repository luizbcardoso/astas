"""Each collection's OAI-PMH count against the count the TEDE web interface shows."""
import re
from urllib.parse import urlsplit

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.db.models import OaiRecord

TOTAL = re.compile(r"Mostrando resultados \d+ a \d+ de (\d+)")
HANDLE = re.compile(r"handle/UFN-BDTD/(\d+)")


def web_base(oai_url: str) -> str:
    """The web interface lives on the same host as the OAI-PMH endpoint."""
    parts = urlsplit(oai_url)
    return f"{parts.scheme}://{parts.netloc}/handle/UFN-BDTD"


def web_count(client: httpx.Client, base: str, collection: str) -> int:
    response = client.get(f"{base}/{collection}/browse", params={"type": "dateissued"})
    response.raise_for_status()
    match = TOTAL.search(response.text)
    return int(match.group(1)) if match else 0


def web_handles(client: httpx.Client, base: str, collection: str) -> set[str]:
    response = client.get(f"{base}/{collection}/browse", params={"type": "title", "rpp": "2000"})
    response.raise_for_status()
    return set(HANDLE.findall(response.text))


def oai_counts(session: Session) -> dict[str, int]:
    rows = session.execute(select(OaiRecord.set_spec, func.count()).where(OaiRecord.deleted.is_(False))
                           .group_by(OaiRecord.set_spec))
    return {str(spec).removeprefix("col_UFN-BDTD_"): count for spec, count in rows if spec}


def compare(session: Session, client: httpx.Client, oai_url: str, collections: list[str]) -> dict:
    """Counts per collection; where they differ, the handles served by OAI-PMH but missing from the web listing."""
    base = web_base(oai_url)
    harvested = oai_counts(session)
    report = {}
    for collection in collections:
        oai, web = harvested.get(collection, 0), web_count(client, base, collection)
        entry: dict = {"oai": oai, "web": web}
        if oai != web:
            listed = web_handles(client, base, collection)
            identifiers = session.scalars(select(OaiRecord.identifier).where(
                OaiRecord.set_spec == f"col_UFN-BDTD_{collection}", OaiRecord.deleted.is_(False)))
            entry["oai_only"] = sorted(item.rsplit("/", 1)[-1] for item in identifiers
                                       if item.rsplit("/", 1)[-1] not in listed)
        report[collection] = entry
    return report
