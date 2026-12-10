"""The defence year read from the cover page, and the program named in the record against its collection.

Cover rule: the first `Santa Maria … YYYY` (at most 40 non-digits between them) in the first 3000
characters of the TEXT bitstream. Only the year is known, so the date is stored as the year with `cover` as source.
"""
import re
from collections import Counter
from collections.abc import Callable
from datetime import date
from typing import Any

from core.data.clean import Audit, fold

COVER_YEAR = re.compile(r"Santa Maria[^0-9]{0,40}((?:19|20)\d{2})")
# (text or None, status) of the first bytes of a record's TEXT bitstream
Head = Callable[[dict[str, Any]], tuple[str | None, str]]


def cover_year(head: str | None, status: str) -> tuple[int | None, str]:
    if head is None:
        return None, status
    match = COVER_YEAR.search(re.sub(r"\s+", " ", head[:3000]))
    return (int(match.group(1)), "ok") if match else (None, "no_match")


def validate(records: list[dict[str, Any]], read_head: Head, collection: str) -> dict[str, Any]:
    """The rule against the metadata year on dated records, before it is used."""
    outcome: Counter = Counter()
    mismatches = []
    for record in records:
        if record["collection"] != collection or record["date_source"] != "metadata":
            continue
        year, status = cover_year(*read_head(record))
        if status != "ok":
            outcome[status] += 1
        elif year == record["issue_date"].year:
            outcome["match"] += 1
        else:
            outcome["mismatch"] += 1
            mismatches.append((record["handle"], str(record["issue_date"]), year))
    return {"outcome": dict(outcome), "mismatches": mismatches}


def recover(records: list[dict[str, Any]], read_head: Head, audit: Audit) -> list[dict[str, Any]]:
    found = []
    for record in records:
        if record["issue_date"] is not None:
            continue
        year, status = cover_year(*read_head(record))
        found.append({"handle": record["handle"], "collection": record["collection"], "year": year, "status": status})
        if year is not None:
            record["issue_date"], record["date_source"], record["date_precision"] = date(year, 1, 1), "cover", "year"
            audit.add("year_from_cover", record["handle"], year=year)
    return found


def program_mismatches(records: list[dict[str, Any]], names_by_collection: dict[str, list[str]],
                       audit: Audit) -> list[dict[str, Any]]:
    """A record whose program name is not one of its collection's names goes to review."""
    known = {collection: {fold(name) for name in names} for collection, names in names_by_collection.items()}
    found = []
    for record in records:
        allowed = known.get(record["collection"] or "")
        if allowed is None or fold(record["program_name"] or "") in allowed:
            continue
        found.append({"handle": record["handle"], "collection": record["collection"],
                      "program_name": record["program_name"]})
        audit.add("program_mismatch", record["handle"], collection=record["collection"],
                  program_name=record["program_name"])
    return found
