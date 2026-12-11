"""The program's works that OpenAlex already indexes, and what OpenAlex itself says about them.

Each work's title is searched in OpenAlex (`title.search`, publication years within one of the work's), first in
Portuguese and, when nothing passes, in English. A candidate passes with every criterion fixed in the protocol
(00_protocolo.md): folded title similarity at least 0.90 (the deduplication rule, `core/data/dedup.py`), year within
one, at least one author with the same surname and first initial, and it must be the only candidate that passes. A
work with no match keeps the reason. For the matches, OpenAlex's primary topic, its topics and its SDGs are kept:
they come from OpenAlex's own classifiers, so they measure the consistency of the input, not validity. Answers are
cached, so a rerun pays nothing.
"""
from collections.abc import Callable
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.data.clean import fold
from core.data.dedup import title_similarity
from core.db.models import Authorship, Paper, Researcher
from core.openalex.api import Api, short
from core.openalex.literature import cached_get

TITLE = 0.90
YEARS = 1
PER_PAGE = 10
FIELDS = ("id,display_name,publication_year,type,doi,authorships,primary_topic,topics,sustainable_development_goals")
REASONS = ("no_candidates", "title_below", "year_off", "author_differs", "ambiguous")


def query_title(title: str) -> str:
    """The title as a `title.search` value: commas, colons and pipes would break the filter syntax."""
    return " ".join(fold(title).split())


def name_key(name: str) -> tuple[str, str] | None:
    """(surname, first initial), folded; for 'Surname, Given' and 'Given Surname' alike."""
    if "," in name:
        last, first = name.split(",", 1)
    else:
        parts = name.split()
        if len(parts) < 2:
            return None
        last, first = parts[-1], " ".join(parts[:-1])
    surnames, givens = fold(last).split(), fold(first).split()
    return (surnames[-1], givens[0][0]) if surnames and givens else None


def same_author(ours: list[str], authorships: list[dict[str, Any]]) -> bool:
    keys = {key for name in ours if (key := name_key(name))}
    for authorship in authorships:
        names = [authorship.get("raw_author_name") or "", (authorship.get("author") or {}).get("display_name") or ""]
        if any(name_key(name) in keys for name in names if name):
            return True
    return False


def judge(titles: list[str], year: int | None, authors: list[str], candidate: dict[str, Any]) -> dict[str, Any]:
    """Every criterion of one candidate, and whether it passes all of them."""
    similarity = max((title_similarity(fold(t), fold(candidate.get("display_name") or "")) for t in titles if t),
                     default=0.0)
    found_year = candidate.get("publication_year")
    year_ok = year is not None and found_year is not None and abs(found_year - year) <= YEARS
    author_ok = same_author(authors, candidate.get("authorships") or [])
    return {"openalex_id": short(candidate["id"]), "title": candidate.get("display_name"),
            "title_similarity": round(similarity, 4), "year": found_year, "year_ok": year_ok,
            "author_ok": author_ok, "passes": similarity >= TITLE and year_ok and author_ok}


def reason(judged: list[dict[str, Any]]) -> str:
    """Why no candidate was accepted: the first criterion the best candidates fail."""
    if not judged:
        return "no_candidates"
    if not any(j["title_similarity"] >= TITLE for j in judged):
        return "title_below"
    titled = [j for j in judged if j["title_similarity"] >= TITLE]
    if not any(j["year_ok"] for j in titled):
        return "year_off"
    return "author_differs"


def openalex_view(work: dict[str, Any]) -> dict[str, Any]:
    primary = work.get("primary_topic") or {}
    return {"type": work.get("type"), "doi": work.get("doi"),
            "primary_topic": short(primary["id"]) if primary.get("id") else None,
            "topics": [{"id": short(t["id"]), "score": t.get("score")} for t in work.get("topics") or []],
            "sdgs": [{"id": sdg_number(s["id"]), "score": s.get("score")}
                     for s in work.get("sustainable_development_goals") or []]}


def sdg_number(identifier: str) -> int:
    """'https://metadata.un.org/sdg/3' (or 'sdgs/3') -> 3."""
    return int(identifier.rstrip("/").rsplit("/", 1)[-1])


def candidates(session: Session, api: Api, title: str, year: int | None) -> list[dict[str, Any]]:
    filters = [f"title.search:{query_title(title)}"]
    if year is not None:
        filters.append(f"publication_year:{year - YEARS}-{year + YEARS}")
    data = cached_get(session, api, "works", {"filter": ",".join(filters), "per_page": PER_PAGE, "select": FIELDS})
    return list(data.get("results", []))


def authors_of(session: Session, papers: list[Paper]) -> dict[int, list[str]]:
    rows = session.execute(select(Authorship.paper_id, Researcher.name, Researcher.aliases)
                           .join(Researcher, Researcher.id == Authorship.researcher_id)
                           .where(Authorship.role == "author", Authorship.paper_id.in_([p.id for p in papers]))).all()
    found: dict[int, list[str]] = {}
    for paper_id, name, aliases in rows:
        found.setdefault(paper_id, []).extend([name, *(aliases or [])])
    return found


def match_one(session: Session, api: Api, paper: Paper, authors: list[str]) -> dict[str, Any]:
    titles = [t for t in (paper.title, paper.title_en) if t]
    judged: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    for title in titles:
        found = candidates(session, api, title, paper.year)
        for work in found:
            by_id.setdefault(short(work["id"]), work)
        judged = [judge(titles, paper.year, authors, work) for work in by_id.values()]
        if any(j["passes"] for j in judged):
            break
    passing = [j for j in judged if j["passes"]]
    best = sorted(judged, key=lambda j: -j["title_similarity"])[:3]
    if len(passing) == 1:
        chosen = passing[0]
        return {"status": "matched", **chosen, **openalex_view(by_id[chosen["openalex_id"]])}
    return {"status": "unmatched", "reason": "ambiguous" if len(passing) > 1 else reason(judged),
            "best_candidates": best}


def run(session: Session, api: Api, papers: list[Paper], on_work: Callable[[int, int], None] | None = None
        ) -> dict[str, Any]:
    authors = authors_of(session, papers)
    works: dict[str, dict[str, Any]] = {}
    for index, paper in enumerate(papers, start=1):
        works[paper.handle] = match_one(session, api, paper, authors.get(paper.id, []))
        if on_work:
            on_work(index, len(papers))
    matched = [w for w in works.values() if w["status"] == "matched"]
    return {"works": len(papers), "matched": len(matched),
            "reasons": {r: sum(w.get("reason") == r for w in works.values()) for r in REASONS},
            "matched_types": {t: sum(w.get("type") == t for w in matched) for t in sorted({w.get("type") or ""
                                                                                            for w in matched})},
            "criteria": {"title": TITLE, "years": YEARS, "author": "same surname and first initial", "unique": True},
            "per_work": works}
