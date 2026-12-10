"""The clean records into `work` (paper, researcher, authorship, paper_file), the review queue and the audit.

Papers are kept by handle, so their ids survive a rerun (later stages point to them); a paper that is no longer a
unique work (deleted in TEDE or absorbed by a duplicate) is removed. Review items keep their status across reruns.
"""
from collections import defaultdict
from collections.abc import Collection
from datetime import date
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.corpus.versions import name_signal
from core.data.clean import Audit
from core.data.dedup import Dedup
from core.data.people import People
from core.db.models import AuditEvent, Authorship, Paper, PaperFile, Program, Researcher, ReviewItem

CLEAN_REVIEW_KINDS = ("name_ambiguous", "name_near_miss", "duplicate_same_pdf_unrelated_titles",
                      "duplicate_date_conflict", "merge_conflict", "program_mismatch", "no_year")
ACCESS = {"Acesso Aberto": "open", "Acesso Embargado": "embargoed"}
ROLES = (("authors", "author"), ("supervisors", "advisor"), ("co_supervisors", "co_advisor"))


def paper_fields(record: dict[str, Any]) -> dict[str, Any]:
    issued: date | None = record["issue_date"]
    provenance = {"year": record["date_source"]}
    if record.get("date_from"):
        provenance["year_from"] = record["date_from"]
    return {
        "oai_identifier": record["identifier"],
        "degree": record["degree"],
        "year": issued.year if issued else None,
        "year_source": record["date_source"],
        "defended_on": issued if issued and record["date_precision"] == "day" else None,
        "language": record["language"],
        "title": record["title"],
        "title_en": record["title_en"],
        "abstract_pt": record["abstract_pt"],
        "abstract_en": record["abstract_en"],
        "keywords_pt": record["keywords_pt"],
        "keywords_en": record["keywords_en"],
        "committee": record["referees"],
        "access_rights": ACCESS.get(record["access_rights"] or "", record["access_rights"]),
        "embargo_until": record["embargo_until"],
        "funding": record["funding"],
        "research_line": record["research_line"],
        "program_name": record["program_name"],
        "merged_handles": record["merged_handles"],
        "source_url": record["source_url"],
        "provenance": provenance,
    }


def load_papers(session: Session, unique: list[dict[str, Any]],
                programs: dict[str, Program]) -> tuple[dict[str, int], dict[str, int]]:
    existing = {paper.handle: paper for paper in session.scalars(select(Paper))}
    keep = {record["handle"] for record in unique if record["collection"] in programs}
    removed = [paper for handle, paper in existing.items() if handle not in keep]
    for paper in removed:
        session.delete(paper)
    ids = {}
    for record in unique:
        program = programs.get(record["collection"])
        if program is None:
            continue
        paper = existing.get(record["handle"]) or Paper(handle=record["handle"])
        from_pdf = (paper.provenance or {}).get("abstract_en") == "pdf" and not record["abstract_en"]
        kept_abstract = paper.abstract_en
        paper.program_id = program.id
        for key, value in paper_fields(record).items():
            setattr(paper, key, value)
        if from_pdf:  # the text step read it from the PDF; the metadata still has none
            paper.abstract_en, paper.provenance = kept_abstract, {**paper.provenance, "abstract_en": "pdf"}
        session.add(paper)
        session.flush()
        ids[record["handle"]] = paper.id
    return {"loaded": len(ids), "removed": len(removed)}, ids


def load_people(session: Session, unique: list[dict[str, Any]], found: People, ids: dict[str, int]) -> dict[str, int]:
    aliases: dict[str, set[str]] = defaultdict(set)
    for variant, canonical in found.canonical.items():
        if variant != canonical:
            aliases[canonical].add(variant)
    researchers = {r.name: r for r in session.scalars(select(Researcher))}
    session.execute(delete(Authorship).where(Authorship.paper_id.in_(list(ids.values()))))
    links = 0
    for record in unique:
        paper_id = ids.get(record["handle"])
        if paper_id is None:
            continue
        for field, role in ROLES:
            for position, name in enumerate(record[field]):
                researcher = researchers.get(name)
                if researcher is None:
                    researcher = researchers[name] = Researcher(name=name)
                    session.add(researcher)
                researcher.aliases = sorted(aliases.get(name, set()))
                session.flush()
                session.add(Authorship(paper_id=paper_id, researcher_id=researcher.id, role=role, position=position))
                links += 1
    used = {name for record in unique for field, _ in ROLES for name in record[field]}
    stale = [r for name, r in researchers.items() if name not in used]
    for researcher in stale:
        session.delete(researcher)
    return {"researchers": len(used), "authorships": links, "researchers_removed": len(stale)}


def load_files(session: Session, unique: list[dict[str, Any]], ids: dict[str, int]) -> int:
    """One row per ORIGINAL PDF bitstream; an existing row keeps its download state when the MD5 is unchanged."""
    existing: dict[tuple[int, str], PaperFile] = {(f.paper_id, f.original_name): f for f in session.scalars(
        select(PaperFile).where(PaperFile.paper_id.in_(list(ids.values()))))}
    wanted = set()
    for record in unique:
        paper_id = ids.get(record["handle"])
        if paper_id is None:
            continue
        for item in record["files"]:
            if item["bundle"] != "ORIGINAL" or item["format"] != "application/pdf":
                continue
            key = (paper_id, item["name"])
            wanted.add(key)
            row = existing.get(key) or PaperFile(paper_id=paper_id, original_name=item["name"], bundle="ORIGINAL",
                                                 access_status="missing")
            if row.md5 and row.md5 != item["md5"]:
                row.access_status = "missing"
            row.md5, row.source_url, row.name_signal = item["md5"], item["url"], name_signal(item["name"])
            session.add(row)
    for key, row in existing.items():
        if key not in wanted:
            session.delete(row)
    session.flush()
    return len(wanted)


def review_items(found: People, duplicates: Dedup, dates: dict[str, Any], audit: Audit) -> list[dict[str, Any]]:
    items = []
    for case in found.ambiguous:
        items.append({"kind": "name_ambiguous", "key": "|".join(case["short"]), "detail": case})
    for row in found.typo_review:
        if row["decision"] == "keep":
            items.append({"kind": "name_near_miss", "key": f"{row['given']}|{row['other']}", "detail": row})
    for pair in duplicates.candidates:
        if pair["reason"] in ("same_pdf_unrelated_titles", "date_conflict"):
            items.append({"kind": f"duplicate_{pair['reason']}", "key": f"{pair['a']}|{pair['b']}",
                          "handle": pair["a"], "detail": {k: str(v) for k, v in pair.items()}})
    for event in audit.events:
        if event["rule"] == "merge_conflict":
            items.append({"kind": "merge_conflict", "key": f"{event['handle']}|{event['field']}",
                          "handle": event["handle"], "detail": event})
    for case in dates["program_mismatches"]:
        items.append({"kind": "program_mismatch", "key": case["handle"], "handle": case["handle"], "detail": case})
    for case in dates["cover_recovery"]:
        if case["year"] is None:
            items.append({"kind": "no_year", "key": case["handle"], "handle": case["handle"], "detail": case})
    return items


def load_review(session: Session, items: list[dict[str, Any]], ids: dict[str, int],
                kinds: Collection[str] = CLEAN_REVIEW_KINDS) -> dict[str, int]:
    """Open items of `kinds` (the ones this job produces) are replaced; resolved or dismissed ones keep their
    decision and are not reopened; items of other kinds belong to other jobs and are left alone."""
    existing: dict[tuple[str, Any], ReviewItem] = {}
    for r in session.scalars(select(ReviewItem).where(ReviewItem.kind.in_(kinds)).order_by(ReviewItem.id)):
        key = (r.kind, r.detail.get("key"))
        if key in existing and r.status == "open":
            session.delete(r)
        else:
            existing[key] = r
    wanted = set()
    for item in items:
        key = (item["kind"], item["key"])
        if key in wanted:
            continue
        wanted.add(key)
        row = existing.get(key)
        detail = {"key": item["key"], **{k: v for k, v in item["detail"].items() if k != "scores"}}
        if row is None:
            session.add(ReviewItem(kind=item["kind"], paper_id=ids.get(item.get("handle", "")), detail=detail))
        elif row.status == "open":
            row.detail, row.paper_id = detail, ids.get(item.get("handle", ""))
    for key, row in existing.items():
        if key not in wanted and row.status == "open":
            session.delete(row)
    session.flush()
    return {"open": sum(1 for r in session.scalars(select(ReviewItem)) if r.status == "open"), "items": len(items)}


def load_audit(session: Session, audit: Audit, job_id: int | None) -> int:
    for event in audit.events:
        detail = {k: (str(v) if isinstance(v, date) else v) for k, v in event.items() if k not in ("rule", "handle")}
        session.add(AuditEvent(action=f"clean.{event['rule']}", target=event["handle"],
                               detail={**detail, "job_id": job_id}))
    session.flush()
    return len(audit.events)
