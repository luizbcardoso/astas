"""Duplicate records within a collection and their merge.

Rule: title similarity ≥ 0.90 with compatible dates, or the same PDF (MD5) with similarity ≥ 0.80. Clusters by
union-find; the most complete record is kept, its empty fields filled from the twin, conflicts audited.
"""
import difflib
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from core.data.clean import COVERAGE_FIELDS, Audit, fold, pdf_checksums

TITLE = 0.90
TITLE_SAME_PDF = 0.80
CANDIDATE = 0.70
MERGE_FIELDS = ["title_en", "document_type", "degree", "issue_date", "co_supervisors", "referees", "abstract_pt",
                "abstract_en", "keywords_pt", "keywords_en", "research_line", "funding", "files"]
CONFLICT_FIELDS = ["issue_date", "document_type", "authors", "supervisors"]


@dataclass
class Dedup:
    pairs_compared: int = 0
    histogram: dict[str, int] = field(default_factory=dict)
    candidates: list[dict[str, Any]] = field(default_factory=list)
    clusters: list[list[str]] = field(default_factory=list)
    kept: dict[str, str] = field(default_factory=dict)

    @property
    def duplicates(self) -> list[dict[str, Any]]:
        return [c for c in self.candidates if c["decision"] == "duplicate"]


def title_similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def decide(pair: dict[str, Any], a: dict[str, Any], b: dict[str, Any]) -> tuple[str, str]:
    dates_compatible = a["issue_date"] is None or b["issue_date"] is None or a["issue_date"] == b["issue_date"]
    if pair["title_sim"] >= TITLE and dates_compatible:
        return "duplicate", "title"
    if pair["same_pdf"] and pair["title_sim"] >= TITLE_SAME_PDF:
        return "duplicate", "same_pdf"
    if pair["same_pdf"]:
        return "distinct", "same_pdf_unrelated_titles"
    if pair["title_sim"] >= TITLE:
        return "distinct", "date_conflict"
    return "distinct", "below_threshold"


def find_duplicates(records: list[dict[str, Any]]) -> Dedup:
    result = Dedup()
    by_collection: dict[str | None, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        by_collection[record["collection"]].append(record)
    keys = {r["handle"]: fold(r["title"] or "") for r in records}
    checksums = {r["handle"]: pdf_checksums(r) for r in records}
    bins: Counter = Counter()
    for members in by_collection.values():
        for i, a in enumerate(members):
            for b in members[i + 1:]:
                score = title_similarity(keys[a["handle"]], keys[b["handle"]])
                same_pdf = bool(checksums[a["handle"]] & checksums[b["handle"]])
                result.pairs_compared += 1
                bins[f"{min(int(score * 20), 19) / 20:.2f}"] += 1
                if score < CANDIDATE and not same_pdf:
                    continue
                pair = {"collection": a["collection"], "a": a["handle"], "b": b["handle"],
                        "title_sim": round(score, 3), "same_pdf": same_pdf,
                        "same_author": {fold(n) for n in a["authors"]} == {fold(n) for n in b["authors"]},
                        "date_a": a["issue_date"], "date_b": b["issue_date"],
                        "type_a": a["document_type"], "type_b": b["document_type"]}
                pair["decision"], pair["reason"] = decide({"title_sim": score, "same_pdf": same_pdf}, a, b)
                result.candidates.append(pair)
    result.histogram = dict(sorted(bins.items()))

    parent: dict[str, str] = {}

    def find(handle: str) -> str:
        parent.setdefault(handle, handle)
        while parent[handle] != handle:
            parent[handle] = parent[parent[handle]]
            handle = parent[handle]
        return handle

    for pair in result.duplicates:
        parent[find(pair["a"])] = find(pair["b"])
    groups: dict[str, list[str]] = defaultdict(list)
    for handle in parent:
        groups[find(handle)].append(handle)
    result.clusters = sorted(groups.values(), key=lambda group: sorted(group))
    return result


def completeness(record: dict[str, Any]) -> tuple[int, int, str]:
    return sum(1 for name in COVERAGE_FIELDS if record[name]), len(record["files"]), record["last_modified"]


def merge(records: list[dict[str, Any]], result: Dedup, suspects: set[str],
          author_evidence: Callable[[dict[str, Any], str, str], str], audit: Audit) -> list[dict[str, Any]]:
    """Keeps one record per cluster; returns the unique records."""
    by_handle = {r["handle"]: r for r in records}
    absorbed = set()
    for cluster in result.clusters:
        ranked = sorted((by_handle[h] for h in cluster), key=completeness, reverse=True)
        canonical = ranked[0]
        for donor in ranked[1:]:
            absorbed.add(donor["handle"])
            result.kept[donor["handle"]] = canonical["handle"]
            canonical["merged_handles"].append(donor["handle"])
            for name in MERGE_FIELDS:
                if not canonical[name] and donor[name]:
                    canonical[name] = donor[name]
                    audit.add("merge_backfill", canonical["handle"], donor=donor["handle"], field=name)
                    if name == "issue_date":
                        canonical["date_source"], canonical["date_precision"] = "duplicate", donor["date_precision"]
                        canonical["date_from"] = donor["handle"]
            if canonical["handle"] in suspects and donor["handle"] not in suspects:
                audit.add("merge_author_from_twin", canonical["handle"], donor=donor["handle"],
                          before=canonical["authors"], after=donor["authors"])
                canonical["authors"] = donor["authors"]
            if canonical["authors"] and donor["authors"] and canonical["authors"] != donor["authors"]:
                if author_evidence(canonical, canonical["authors"][0], donor["authors"][0]) == "typo":
                    audit.add("merge_author_from_pdf", canonical["handle"], donor=donor["handle"],
                              before=canonical["authors"], after=donor["authors"])
                    canonical["authors"] = donor["authors"]
            for name in CONFLICT_FIELDS:
                if canonical[name] and donor[name] and canonical[name] != donor[name]:
                    audit.add("merge_conflict", canonical["handle"], donor=donor["handle"], field=name,
                              kept=str(canonical[name]), discarded=str(donor[name]))
    return [record for record in records if record["handle"] not in absorbed]
