"""The cleaning run: harvested records → clean records → people → duplicates → dates → load.

Each step is a function over plain dicts, so it can be tested without the network or the database; the job
(`worker.handlers.clean_records`) wires them together and stores the counts in the job result.
"""
from collections import Counter
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.data import clean, dedup, oai, people, years
from core.data.tede import Tede
from core.db.models import OaiRecord

CASE_STUDY = "280"


def build_records(session: Session, audit: clean.Audit, harvest_year: int | None = None) -> list[dict[str, Any]]:
    year = harvest_year or date.today().year
    rows = session.scalars(select(OaiRecord).where(OaiRecord.deleted.is_(False)).order_by(OaiRecord.identifier))
    return [clean.build_record(row.identifier, row.set_spec, oai.metadata(row.xml), oai.files(row.xml), year, audit)
            for row in rows]


def cleaning_report(records: list[dict[str, Any]], audit: clean.Audit) -> dict[str, Any]:
    case = [record for record in records if record["collection"] == CASE_STUDY]
    short_keywords = Counter(k for r in records for k in r["keywords_pt"] + r["keywords_en"] if len(k) <= 2)
    return {
        "records": len(records),
        "case_study": len(case),
        "coverage_all": clean.coverage(records),
        "coverage_280": clean.coverage(case),
        "abstract_language": audit.counts["abstract_language"],
        "funding_dropped": audit.counts["funding_dropped"],
        "funders": dict(Counter(funder for record in records for funder in record["funding"])),
        "access": dict(Counter(str(record["access_rights"]) for record in records)),
        "keywords_pt": sum(len(record["keywords_pt"]) for record in records),
        "short_keywords": dict(short_keywords),
        "missing_date_280": sorted(r["handle"].rsplit("/", 1)[-1] for r in case if r["issue_date"] is None),
    }


def text_url(record: dict[str, Any]) -> tuple[str | None, str | None]:
    for item in record["files"]:
        if item["bundle"] == "TEXT":
            return item["url"], item["md5"]
    return None, None


def unify_people(records: list[dict[str, Any]], tede: Tede, audit: clean.Audit) -> people.People:
    """People over all records; the PDF text and the item page are read only for the near misses."""
    tokens_cache: dict[str, list[str] | None] = {}

    def tokens(record: dict[str, Any]) -> list[str] | None:
        if record["handle"] not in tokens_cache:
            url, md5 = text_url(record)
            answer = tede.text(url, md5) if url else {"text": None}
            text = answer.get("text")
            tokens_cache[record["handle"]] = clean.fold(text).split() if text else None
        return tokens_cache[record["handle"]]

    def evidence(record: dict[str, Any], given: str, other: str) -> str:
        return people.pdf_evidence(tokens(record), given, other)

    def tede_shows(record: dict[str, Any], given: str, other: str) -> bool:
        page = clean.fold(tede.item_page(record["handle"]).get("text") or "")
        distinct = set(people.name_words(given)) - set(people.name_words(other))
        return bool(page) and all(f" {word} " in f" {page} " for word in distinct)

    result = people.People()
    people.unify(records, result)
    people.review_typos(records, result, evidence, tede_shows, audit)
    return result


def people_report(result: people.People) -> dict[str, Any]:
    review = result.typo_review
    return {
        "spellings": result.spellings,
        "after_unification": result.unified_people,
        "groups_by_level": result.groups_by_level,
        "ambiguous_short_forms": len(result.ambiguous),
        "pairs_reviewed": len(review),
        "merged": sum(row["decision"] == "merge" for row in review),
        "records_checked": sum(row["records"] for row in review),
        "tede_shows_given": sum(row["tede_shows_given"] for row in review),
        "pdf_evidence": {kind: sum(row[f"pdf_{kind}"] for row in review)
                         for kind in ("typo", "as_given", "both", "not_found", "no_text")},
        "people": result.people,
    }


def deduplicate(records: list[dict[str, Any]], found: people.People, tede: Tede,
                audit: clean.Audit) -> tuple[list[dict[str, Any]], dedup.Dedup]:
    """Duplicates; the author check reuses the thesis text read for the people."""
    suspects = people.suspect_authors(records, audit)

    def author_evidence(record: dict[str, Any], given: str, other: str) -> str:
        url, md5 = text_url(record)
        text = tede.text(url, md5).get("text") if url else None
        return people.pdf_evidence(clean.fold(text).split() if text else None, given, other)

    result = dedup.find_duplicates(records)
    unique = dedup.merge(records, result, suspects, author_evidence, audit)
    return unique, result


def dedup_report(records: list[dict[str, Any]], unique: list[dict[str, Any]], result: dedup.Dedup) -> dict[str, Any]:
    duplicates = result.duplicates
    by_collection = {}
    for collection in sorted({r["collection"] for r in records if r["collection"]}, key=int):
        harvested = sum(1 for r in records if r["collection"] == collection)
        kept = sum(1 for r in unique if r["collection"] == collection)
        by_collection[collection] = {"harvested": harvested, "pairs": sum(1 for p in duplicates
                                                                          if p["collection"] == collection),
                                     "unique": kept}
    scores = [p["title_sim"] for p in duplicates]
    return {
        "pairs_compared": result.pairs_compared,
        "duplicate_pairs": len(duplicates),
        "cluster_sizes": dict(Counter(len(c) for c in result.clusters)),
        "decisions": dict(Counter(f"{p['decision']}:{p['reason']}" for p in result.candidates)),
        "similarity_of_duplicates": [min(scores), max(scores)] if scores else None,
        "below_0_90": sorted((p["a"], p["b"], p["title_sim"], p["reason"]) for p in duplicates
                             if p["title_sim"] < dedup.TITLE),
        "by_collection": by_collection,
        "kept_280": sorted(f"{absorbed.rsplit('/', 1)[-1]}->{kept.rsplit('/', 1)[-1]}"
                           for absorbed, kept in result.kept.items()
                           if any(r["handle"] == kept and r["collection"] == CASE_STUDY for r in unique)),
        "unique": len(unique),
    }


def head_reader(tede: Tede):
    def read(record: dict[str, Any]) -> tuple[str | None, str]:
        url, md5 = text_url(record)
        if url is None:
            return None, "no_text_bundle"
        answer = tede.text_head(url, md5)
        return answer.get("text"), answer["status"]
    return read


def dates_and_programs(records: list[dict[str, Any]], unique: list[dict[str, Any]], tede: Tede,
                       names_by_collection: dict[str, list[str]], audit: clean.Audit) -> dict[str, Any]:
    """Validate the cover rule on dated works of the case study, recover missing years, check programs."""
    read = head_reader(tede)
    # the merge already filled the canonical record's date in place: "duplicate" marks it as missing before
    missing_before = [r["handle"] for r in records if r["collection"] == CASE_STUDY
                      and (r["issue_date"] is None or r["date_source"] == "duplicate")]
    by_merge = [r["handle"] for r in records if r["collection"] == CASE_STUDY and r["date_source"] == "duplicate"] + [
        h for h in missing_before if any(h in r["merged_handles"] for r in unique)]
    validation = years.validate(unique, read, CASE_STUDY)
    recovered = years.recover(unique, read, audit)
    mismatches = years.program_mismatches(unique, names_by_collection, audit)
    case = [r for r in unique if r["collection"] == CASE_STUDY]
    return {
        "missing_280_before": len(missing_before),
        "resolved_by_merge_280": sorted(h.rsplit("/", 1)[-1] for h in by_merge),
        "cover_validation_280": validation,
        "cover_recovery": recovered,
        "dates_280": dict(Counter(str(r["date_source"]) for r in case)),
        "with_date_280": sum(1 for r in case if r["issue_date"]),
        "program_mismatches": mismatches,
    }
