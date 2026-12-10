"""Every readable PDF of a work is read, its final version chosen and that version's sections
stored in `paper_section`; per-page readers go to `PaperFile.page_sources`. Works of programs marked to process only.
"""
import statistics
import time
from collections import Counter, defaultdict
from collections.abc import Callable
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.corpus import dspace, pages, sections, versions
from core.data import files
from core.data.load import load_review
from core.db.models import Paper, PaperFile, PaperSection, Program

REVIEW_KINDS = ("version_review", "section_missing", "section_out_of_range")
CONTEXT_KINDS = ("resumo", "abstract", "introduction", "conclusion")
COMPLETE_KINDS = ("introduction", "conclusion")


def read_file(row: PaperFile) -> tuple[pages.Pages, dict[str, sections.Section]]:
    read = pages.read(files.MEDIA / str(row.path))
    return read, sections.extract(read.texts, read.outline)


def candidate(row: PaperFile, found: dict[str, sections.Section] | None, chars: int) -> versions.Candidate:
    complete = sum(1 for kind in COMPLETE_KINDS if found and kind in found)
    return versions.Candidate(row.id, row.original_name, row.access_status, complete, chars)


def store_sections(session: Session, paper: Paper, file_id: int, found: dict[str, sections.Section]) -> None:
    session.execute(delete(PaperSection).where(PaperSection.paper_id == paper.id))
    for section in found.values():
        session.add(PaperSection(paper_id=paper.id, file_id=file_id, kind=section.kind, title=section.title,
                                 first_page=section.first_page, last_page=section.last_page, method=section.method,
                                 status=section.status, char_count=len(section.text), text=section.text))


def review_for(paper: Paper, choice: versions.Choice, found: dict[str, sections.Section]) -> list[dict[str, Any]]:
    items = []
    if choice.needs_review:
        items.append({"kind": "version_review", "key": paper.handle, "handle": paper.handle,
                      "detail": {"reason": choice.reason, "file_id": choice.file_id}})
    if choice.file_id is None:
        return items
    for kind in COMPLETE_KINDS:
        section = found.get(kind)
        if section is None and choice.text_status == "full":
            items.append({"kind": "section_missing", "key": f"{paper.handle}|{kind}", "handle": paper.handle,
                          "detail": {"section": kind}})
        elif section is not None and section.status == "out_of_range":
            items.append({"kind": "section_out_of_range", "key": f"{paper.handle}|{kind}", "handle": paper.handle,
                          "detail": {"section": kind, "chars": len(section.text), "pages": [
                              section.first_page, section.last_page]}})
    return items


def extract_paper(session: Session, paper: Paper, rows: list[PaperFile],
                  dspace_text: dspace.DspaceText | None = None) -> dict[str, Any]:
    found_by_file: dict[int, dict[str, sections.Section]] = {}
    visible: dict[int, int] = {}
    candidates = []
    for row in rows:
        found = None
        chars = 0
        if row.access_status == "on_disk" and row.path:
            read, found = read_file(row)
            found_by_file[row.id], chars, visible[row.id] = found, read.chars, read.visible_chars
            row.page_count, row.page_sources = len(read.texts), read.source_summary()
        candidates.append(candidate(row, found, chars))
    choice = versions.choose(candidates)
    for row in rows:
        row.is_chosen = row.id == choice.file_id
        row.choice_reason = choice.reason if row.is_chosen else None
        row.needs_review = row.is_chosen and choice.needs_review
    paper.text_status = choice.text_status
    found = found_by_file.get(choice.file_id, {}) if choice.file_id is not None else {}
    dspace_ratio = None
    if choice.file_id is not None:
        store_sections(session, paper, choice.file_id, found)
        chosen = next(row for row in rows if row.id == choice.file_id)
        if dspace_text:
            dspace_ratio = dspace.ratio(visible[chosen.id], dspace_text(paper, chosen))
            chosen.page_sources = {**chosen.page_sources, "dspace_ratio": dspace_ratio}
    else:
        session.execute(delete(PaperSection).where(PaperSection.paper_id == paper.id))
    return {"choice": choice, "sections": found, "review": review_for(paper, choice, found),
            "dspace_ratio": dspace_ratio}


def run(session: Session, check_cancel: Callable[[], None] = lambda: None,
        on_paper: Callable[[int, int], None] | None = None,
        dspace_text: dspace.DspaceText | None = None) -> dict[str, Any]:
    papers = session.scalars(select(Paper).join(Program, Program.id == Paper.program_id)
                             .where(Program.process_enabled).order_by(Paper.id)).all()
    rows_by_paper: dict[int, list[PaperFile]] = defaultdict(list)
    for row in session.scalars(select(PaperFile).where(PaperFile.paper_id.in_([p.id for p in papers]),
                                                       PaperFile.bundle == "ORIGINAL").order_by(PaperFile.id)):
        rows_by_paper[row.paper_id].append(row)
    reasons: Counter = Counter()
    statuses: Counter = Counter()
    per_kind: dict[str, Counter] = defaultdict(Counter)
    methods: Counter = Counter()
    page_sources: Counter = Counter()
    seconds, review, needs_review, partial_only = [], [], [], []
    ratios: dict[str, float] = {}
    for index, paper in enumerate(papers, start=1):
        check_cancel()
        start = time.perf_counter()
        result = extract_paper(session, paper, rows_by_paper[paper.id], dspace_text)
        seconds.append(time.perf_counter() - start)
        choice = result["choice"]
        reasons[choice.reason] += 1
        statuses[choice.text_status] += 1
        if choice.needs_review:
            needs_review.append(paper.handle)
        if choice.text_status == "partial_only":
            partial_only.append(paper.handle)
        for kind in sections.SECTION_KINDS:
            section = result["sections"].get(kind)
            per_kind[kind][section.status if section else "missing"] += 1
            if section and kind in COMPLETE_KINDS:
                methods[f"{kind}:{section.method}"] += 1
        review += result["review"]
        if result["dspace_ratio"] is not None:
            ratios[paper.handle] = result["dspace_ratio"]
        for row in rows_by_paper[paper.id]:
            page_sources.update(row.page_sources.get("counts", {}) if row.page_sources else {})
        if on_paper:
            on_paper(index, len(papers))
    ids = {paper.handle: paper.id for paper in papers}
    return {
        "papers": len(papers),
        "choice_reasons": dict(reasons),
        "text_status": dict(statuses),
        "needs_review": needs_review,
        "partial_only": sorted(partial_only, key=lambda handle: int(handle.rsplit("/", 1)[-1])),
        "sections": {kind: dict(counts) for kind, counts in per_kind.items()},
        "methods": dict(methods),
        "page_sources": dict(page_sources),
        "dspace": {"compared": len(ratios),
                   "median_ratio": statistics.median(ratios.values()) if ratios else None,
                   "low": {handle: value for handle, value in ratios.items() if value < dspace.LOW_RATIO}},
        "seconds_median": round(statistics.median(seconds), 2) if seconds else None,
        "review": load_review(session, review, ids, REVIEW_KINDS),
    }
