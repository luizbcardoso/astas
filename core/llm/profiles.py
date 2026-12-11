"""The research-theme profile of every work, and the text the topic models read from it.

Input `pdf` (the AI summary): the LLM reads title, keywords and English abstract from the metadata, and resumo,
introduction and conclusion from the PDF (the metadata resumo when the PDF has none), in one call; works with only a
partial version are left out, since their missing pages would bias the profile. Input `metadata` (the ablation that
separates the LLM rewriting from the LLM reading the PDF): the same instructions over title, keywords and the two
abstracts of the metadata, for every work. A field whose evidence is not in the text the LLM read is left out of the
modeling text; the classes stay, they are not quotes.
"""
import statistics
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.db.models import Paper, PaperProfile, PaperSection, Program
from core.llm import client, profile


@dataclass
class Work:
    paper_id: int
    handle: str
    context: str
    source: str  # the text the evidence is checked against: the context and every section read from the PDF


def context(paper: Paper, sections: dict[str, PaperSection]) -> str:
    parts = [f"TITLE (Portuguese): {paper.title}",
             f"KEYWORDS: {', '.join(paper.keywords_en or [])}; {', '.join(paper.keywords_pt or [])}",
             f"ABSTRACT (English):\n{paper.abstract_en or ''}"]
    resumo = sections["resumo"].text if "resumo" in sections and sections["resumo"].status == "found" else None
    parts.append(f"RESUMO (Portuguese):\n{resumo or paper.abstract_pt or ''}")
    for kind, label in (("introduction", "INTRODUÇÃO"), ("conclusion", "CONCLUSÃO")):
        if kind in sections and sections[kind].status != "omitted":
            parts.append(f"{label}:\n{sections[kind].text}")
    return "\n\n".join(parts)


INPUTS = ("pdf", "metadata")


def metadata_context(paper: Paper) -> str:
    return "\n\n".join([f"TITLE (Portuguese): {paper.title}",
                         f"KEYWORDS: {', '.join(paper.keywords_en or [])}; {', '.join(paper.keywords_pt or [])}",
                         f"ABSTRACT (English):\n{paper.abstract_en or ''}",
                         f"RESUMO (Portuguese):\n{paper.abstract_pt or ''}"])


def works(session: Session, source: str = "pdf") -> list[Work]:
    """`pdf`: every work with a full version of the programs marked to process; `metadata`: every work of them."""
    if source == "metadata":
        papers = session.scalars(select(Paper).join(Program, Program.id == Paper.program_id)
                                 .where(Program.process_enabled).order_by(Paper.id)).all()
        return [Work(p.id, p.handle, metadata_context(p), metadata_context(p)) for p in papers]
    papers = session.scalars(select(Paper).join(Program, Program.id == Paper.program_id)
                             .where(Program.process_enabled, Paper.text_status == "full").order_by(Paper.id)).all()
    found: dict[int, dict[str, PaperSection]] = defaultdict(dict)
    for section in session.scalars(select(PaperSection).where(PaperSection.paper_id.in_([p.id for p in papers]))):
        found[section.paper_id][section.kind] = section
    result = []
    for paper in papers:
        sections = found[paper.id]
        text = context(paper, sections)
        read = [f"{kind.upper()}:\n{s.text}" for kind, s in sections.items() if s.status != "omitted" and s.text]
        result.append(Work(paper.id, paper.handle, text, "\n\n".join([text, *read])))
    return result


def modeling_text(item: profile.Profile, evidence: dict[str, bool]) -> str:
    """The English text the topic models read: problem, nanosystem, application, methods, findings, keywords."""
    parts = []
    if evidence.get("research_problem"):
        parts.append(item.research_problem.summary)
    parts.append(f"Nanosystem: {item.nanosystem.value}.")
    parts.append(f"Application: {item.application.value}.")
    methods = [profile.METHODS[key] for key in profile.methods_used(item)]
    if methods:
        parts.append("Methods: " + "; ".join(methods) + ".")
    if evidence.get("main_findings"):
        parts.append(item.main_findings.summary)
    if item.keywords_en:
        parts.append("Keywords: " + "; ".join(item.keywords_en) + ".")
    return "\n".join(part for part in parts if part.strip())


def timing(seconds: list[float]) -> dict[str, float]:
    if not seconds:
        return {}
    return {"median": round(statistics.median(seconds), 2), "max": round(max(seconds), 2),
            "total": round(sum(seconds), 2)}


def run(session: Session, ask: Callable[[Work], client.Answer],
        on_work: Callable[[int, int], None] | None = None, source: str = "pdf") -> dict[str, Any]:
    if source not in INPUTS:
        raise ValueError(f"input is pdf or metadata, not {source!r}")
    items = works(session, source)
    invalid, cut, seconds, rows = [], 0, [], []
    evidence_counts: dict[str, int] = dict.fromkeys(profile.EVIDENCE_FIELDS, 0)
    for index, work in enumerate(items, start=1):
        answer = ask(work)
        seconds.append(answer.seconds)
        cut += answer.done_reason in ("length", "MAX_TOKENS")
        item = profile.parse(answer.content)
        if item is None:
            invalid.append(work.handle)
        else:
            evidence = profile.checked(item, work.source)
            for name, found in evidence.items():
                evidence_counts[name] += found
            rows.append(PaperProfile(paper_id=work.paper_id, input=source, provider=answer.provider,
                                     model=answer.model, profile=item.model_dump(), evidence=evidence,
                                     text=modeling_text(item, evidence)))
        if on_work:
            on_work(index, len(items))
    # the earlier profiles go only now: a failed run must not leave the profiles half replaced
    session.execute(delete(PaperProfile).where(PaperProfile.input == source))
    session.add_all(rows)
    session.flush()
    valid = len(items) - len(invalid)
    return {"input": source, "works": len(items), "valid_json": valid / len(items) if items else 0.0,
            "invalid": invalid, "cut_by_length": cut,
            "evidence_by_field": {n: c / valid for n, c in evidence_counts.items()} if valid else {},
            "seconds_per_work": timing(seconds)}
