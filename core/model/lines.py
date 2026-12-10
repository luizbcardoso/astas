"""Each work's research line: the one the CAPES catalogue records, and for a work the catalogue does not have yet (or
marks "NÃO INFORMADO") the line the LLM picks without seeing it. The LLM reads the title, the Portuguese and English
keywords and the Portuguese abstract (the English one when there is none) and the numbered lines, and picks one, or
0 when none fits, with a literal quote of the work as evidence; it never sees the supervisor or the topic.
"""
import json
from collections.abc import Callable
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.db.models import Paper, PaperLine, Program, ResearchLine
from core.llm import client

NOT_INFORMED = "NÃO INFORMADO"
INSTRUCTIONS = ("You read the title, keywords and abstract of a master's dissertation or doctoral thesis of a "
                "Brazilian graduate program, and the program's research lines, numbered. Which line does the work "
                "belong to? Answer in JSON: first 'evidence', one quote of 5 to 40 words copied exactly from the text "
                "that shows the theme of the work; then 'line', the number of the line, or 0 if no line fits the work.")
Ask = Callable[[str, str, dict], client.Answer]


def lines_of(session: Session, program_id: int) -> list[ResearchLine]:
    """The program's research lines in the catalogue, except the catalogue's 'not informed'."""
    return list(session.scalars(select(ResearchLine).where(ResearchLine.program_id == program_id,
                                                           ResearchLine.name != NOT_INFORMED)
                                .order_by(ResearchLine.id)))


def text_of(paper: Paper) -> str:
    keywords = "; ".join([*paper.keywords_pt, *paper.keywords_en])
    abstract = paper.abstract_pt or paper.abstract_en or ""
    return f"Título: {paper.title}\nPalavras-chave: {keywords}\nResumo: {abstract}"


def label(name: str) -> str:
    return name.rstrip(" .").capitalize()


def schema(count: int) -> dict:
    return {"type": "object", "properties": {"evidence": {"type": "string"},
                                             "line": {"type": "integer", "minimum": 0, "maximum": count}},
            "required": ["evidence", "line"]}


def prompt(paper: Paper, program: str, lines: list[ResearchLine]) -> str:
    options = "\n".join(f"{position}. {label(line.name)}" for position, line in enumerate(lines, start=1))
    return f"Program: {program}\n\nResearch lines:\n{options}\n0. None of these lines fits the work\n\n{text_of(paper)}"


def parse(content: str, count: int) -> tuple[int | None, str]:
    try:
        answer = json.loads(content)
        value, evidence = answer.get("line"), str(answer.get("evidence", ""))
    except (json.JSONDecodeError, AttributeError):
        return None, ""
    return (value, evidence) if isinstance(value, int) and 0 <= value <= count else (None, evidence)


def by_llm(paper: Paper, program: str, lines: list[ResearchLine], ask: Ask
           ) -> tuple[ResearchLine | None, dict[str, Any]]:
    answer = ask(INSTRUCTIONS, prompt(paper, program, lines), schema(len(lines)))
    value, evidence = parse(answer.content, len(lines))
    detail = {"answer": value, "evidence": evidence, "evidence_found": bool(evidence) and evidence in text_of(paper),
              "model": answer.model, "seconds": answer.seconds}
    return (lines[value - 1] if value else None), detail


def without_catalogue_line(session: Session, papers: list[Paper]) -> list[Paper]:
    known = set(session.scalars(select(PaperLine.paper_id).join(ResearchLine, ResearchLine.id == PaperLine.line_id)
                                .where(PaperLine.source == "capes", ResearchLine.name != NOT_INFORMED)))
    return [paper for paper in papers if paper.id not in known]


def run(session: Session, program: Program, ask: Ask, on_work: Callable[[int, int], None] | None = None
        ) -> dict[str, Any]:
    """The LLM's line for every work of `program` without a catalogue line, stored as `paper_line` with source
    `llm` and replacing the LLM's earlier answers."""
    lines = lines_of(session, program.id)
    if len(lines) < 2:
        return {"program": program.slug, "works": 0, "reason": "fewer than two lines"}
    every = list(session.scalars(select(Paper).where(Paper.program_id == program.id).order_by(Paper.id)))
    session.execute(delete(PaperLine).where(PaperLine.source == "llm", PaperLine.paper_id.in_([p.id for p in every])))
    papers = without_catalogue_line(session, every)
    name = program.name.get("pt") or program.acronym
    counts: dict[str, int] = {}
    for index, paper in enumerate(papers, start=1):
        chosen, detail = by_llm(paper, name, lines, ask)
        session.add(PaperLine(paper_id=paper.id, source="llm", line_id=chosen.id if chosen else None, detail=detail))
        key = chosen.name if chosen else ("none" if detail["answer"] == 0 else "unparsed")
        counts[key] = counts.get(key, 0) + 1
        if on_work:
            on_work(index, len(papers))
    session.flush()
    return {"program": program.slug, "works": len(every), "asked": len(papers), "lines": len(lines),
            "counts": counts}
