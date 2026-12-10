"""OAI-PMH harvest of the TEDE in the DSpace `xoai` format.

Each record's XML is stored in `work.oai_record` with its SHA-256, so a later harvest tells new, changed, unchanged
and deleted records apart. A full harvest also marks as deleted what the repository no longer lists.
"""
import hashlib
import time
import xml.etree.ElementTree as ET  # noqa: S405 - the TEDE is the configured source
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.db.models import OaiRecord

OAI = "http://www.openarchives.org/OAI/2.0/"
XOAI = "http://www.lyncode.com/xoai"
NS = {"oai": OAI, "xoai": XOAI}
RETRIES = 4


@dataclass
class Page:
    records: list[ET.Element]
    token: str | None
    complete_list_size: int | None


@dataclass
class HarvestResult:
    mode: str
    pages: int = 0
    received: int = 0
    complete_list_size: int | None = None
    counts: dict[str, int] = field(default_factory=lambda: {"new": 0, "changed": 0, "unchanged": 0, "deleted": 0})

    def as_dict(self) -> dict[str, Any]:
        return {"mode": self.mode, "pages": self.pages, "received": self.received,
                "complete_list_size": self.complete_list_size, **self.counts}


def get(client: httpx.Client, url: str, params: dict[str, str], pause: float = 2.0) -> ET.Element:
    """GET with a few retries on network errors and 5xx answers; the TEDE is slow at times."""
    for attempt in range(1, RETRIES + 1):
        try:
            response = client.get(url, params=params)
            if response.status_code < 500:
                response.raise_for_status()
                return ET.fromstring(response.content)  # noqa: S314
        except httpx.TransportError:
            if attempt == RETRIES:
                raise
        time.sleep(pause * attempt)
    raise RuntimeError(f"OAI-PMH request failed {RETRIES} times: {params}")


def identify(client: httpx.Client, url: str) -> dict[str, str | None]:
    root = get(client, url, {"verb": "Identify"})
    node = root.find("oai:Identify", NS)
    if node is None:
        raise RuntimeError("Identify answered without an Identify element")
    return {key: node.findtext(f"oai:{key}", namespaces=NS)
            for key in ("repositoryName", "earliestDatestamp", "granularity", "deletedRecord")}


def pages(client: httpx.Client, url: str, prefix: str, since: str | None = None,
          pause: float = 1.0) -> Iterator[Page]:
    params = {"verb": "ListRecords", "metadataPrefix": prefix, **({"from": since} if since else {})}
    while True:
        root = get(client, url, params)
        error = root.find("oai:error", NS)
        if error is not None:
            if error.attrib.get("code") == "noRecordsMatch":
                yield Page([], None, 0)
                return
            raise RuntimeError(f"OAI-PMH error {error.attrib.get('code')}: {error.text}")
        token_node = root.find("oai:ListRecords/oai:resumptionToken", NS)
        size = token_node.attrib.get("completeListSize") if token_node is not None else None
        token = token_node.text if token_node is not None and token_node.text else None
        yield Page(root.findall("oai:ListRecords/oai:record", NS), token, int(size) if size else None)
        if token is None:
            return
        params = {"verb": "ListRecords", "resumptionToken": token}
        time.sleep(pause)


def header(record: ET.Element) -> dict[str, Any]:
    head = record.find("oai:header", NS)
    if head is None:
        raise RuntimeError("record without header")
    specs = [spec.text or "" for spec in head.findall("oai:setSpec", NS)]
    return {
        "identifier": head.findtext("oai:identifier", namespaces=NS),
        "datestamp": datetime.fromisoformat(head.findtext("oai:datestamp", default="", namespaces=NS)
                                            .replace("Z", "+00:00")),
        "deleted": head.attrib.get("status") == "deleted",
        "collection": next((spec for spec in specs if spec.startswith("col_")), None),
    }


def store(session: Session, records: list[ET.Element], result: HarvestResult, seen: set[str]) -> None:
    for record in records:
        head = header(record)
        record.tail = None  # whitespace after </record> depends on the record's place in the page
        xml = ET.tostring(record, encoding="unicode")
        digest = hashlib.sha256(xml.encode()).hexdigest()
        seen.add(head["identifier"])
        row = session.get(OaiRecord, head["identifier"])
        if row is None:
            result.counts["deleted" if head["deleted"] else "new"] += 1
            session.add(OaiRecord(identifier=head["identifier"], datestamp=head["datestamp"],
                                  set_spec=head["collection"], xml=xml, sha256=digest, deleted=head["deleted"]))
            continue
        if head["deleted"]:
            result.counts["deleted" if not row.deleted else "unchanged"] += 1
        else:
            result.counts["unchanged" if row.sha256 == digest and not row.deleted else "changed"] += 1
        row.datestamp, row.deleted, row.harvested_at = head["datestamp"], head["deleted"], datetime.now().astimezone()
        if not head["deleted"]:
            row.xml, row.sha256, row.set_spec = xml, digest, head["collection"]


def last_datestamp(session: Session) -> datetime | None:
    return session.scalar(select(OaiRecord.datestamp).order_by(OaiRecord.datestamp.desc()).limit(1))


def harvest(session: Session, client: httpx.Client, url: str, prefix: str, mode: str = "incremental",
            on_page: Callable[[HarvestResult], None] | None = None, pause: float = 1.0) -> HarvestResult:
    """`full` lists everything and marks unlisted records deleted (only when the list came complete);
    `incremental` asks `from=` the last datestamp."""
    since = None
    if mode == "incremental":
        latest = last_datestamp(session)
        since = latest.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if latest else None
        mode = "incremental" if since else "full"
    result = HarvestResult(mode)
    seen: set[str] = set()
    for page in pages(client, url, prefix, since, pause):
        result.pages += 1
        result.received += len(page.records)
        if page.complete_list_size is not None and result.complete_list_size is None:
            result.complete_list_size = page.complete_list_size
        store(session, page.records, result, seen)
        session.flush()
        if on_page:
            on_page(result)
    if result.complete_list_size is None:
        result.complete_list_size = result.received
    if mode == "full" and result.received == result.complete_list_size:
        for row in session.scalars(select(OaiRecord).where(OaiRecord.deleted.is_(False))):
            if row.identifier not in seen:
                row.deleted = True
                result.counts["deleted"] += 1
    return result


# ---------- reading a stored record (used by cleaning) ----------

def metadata(record_xml: str) -> dict[str, list[str]]:
    """Dotted paths of the xoai `name` tree (`dc.title.por`, `dc.contributor.advisor1.none`), bundles left out."""
    root = ET.fromstring(record_xml)  # noqa: S314
    node = root.find("oai:metadata", NS)
    if node is None:
        node = root.find("metadata")
    data: dict[str, list[str]] = {}
    if node is None:
        return data

    def walk(element: ET.Element, path: str) -> None:
        name = element.attrib.get("name", "")
        if name == "bundles":
            return
        current = f"{path}.{name}" if name else path
        children = list(element)
        if not children and element.text and element.text.strip():
            data.setdefault(current.lstrip(".").removesuffix(".value"), []).append(element.text.strip())
        for child in children:
            walk(child, current)

    walk(node, "")
    return data


def files(record_xml: str) -> list[dict[str, str | None]]:
    """One dict per bitstream, with its bundle (ORIGINAL, TEXT, THUMBNAIL, LICENSE)."""
    root = ET.fromstring(record_xml)  # noqa: S314
    found = []
    for bundle in root.findall(".//xoai:element[@name='bundle']", NS):
        name = bundle.findtext("xoai:field[@name='name']", namespaces=NS)
        for bitstream in bundle.findall(".//xoai:element[@name='bitstream']", NS):
            item: dict[str, str | None] = {"bundle": name}
            for leaf in bitstream.findall("xoai:field", NS):
                item[leaf.attrib["name"]] = leaf.text
            found.append(item)
    return found
