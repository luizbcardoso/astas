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


def text_of(paper: Paper, summary: str | None = None) -> str:
    """Title, keywords and the Portuguese abstract (the English one when there is none); with `summary`, the AI
    summary (the LLM profile of the PDF) in the abstract's place, so only that part of the input changes."""
    keywords = "; ".join([*paper.keywords_pt, *paper.keywords_en])
    if summary is not None:
        return f"Título: {paper.title}\nPalavras-chave: {keywords}\nResumo da IA: {summary}"
    abstract = paper.abstract_pt or paper.abstract_en or ""
    return f"Título: {paper.title}\nPalavras-chave: {keywords}\nResumo: {abstract}"


def label(name: str) -> str:
    return name.rstrip(" .").capitalize()


def schema(count: int) -> dict:
    return {"type": "object", "properties": {"evidence": {"type": "string"},
                                             "line": {"type": "integer", "minimum": 0, "maximum": count}},
            "required": ["evidence", "line"]}


def prompt(paper: Paper, program: str, lines: list[ResearchLine], summary: str | None = None) -> str:
    options = "\n".join(f"{position}. {label(line.name)}" for position, line in enumerate(lines, start=1))
    return (f"Program: {program}\n\nResearch lines:\n{options}\n0. None of these lines fits the work\n\n"
            f"{text_of(paper, summary)}")


def parse(content: str, count: int) -> tuple[int | None, str]:
    try:
        answer = json.loads(content)
        value, evidence = answer.get("line"), str(answer.get("evidence", ""))
    except (json.JSONDecodeError, AttributeError):
        return None, ""
    return (value, evidence) if isinstance(value, int) and 0 <= value <= count else (None, evidence)


def by_llm(paper: Paper, program: str, lines: list[ResearchLine], ask: Ask, summary: str | None = None
           ) -> tuple[ResearchLine | None, dict[str, Any]]:
    answer = ask(INSTRUCTIONS, prompt(paper, program, lines, summary), schema(len(lines)))
    value, evidence = parse(answer.content, len(lines))
    detail = {"answer": value, "evidence": evidence,
              "evidence_found": bool(evidence) and evidence in text_of(paper, summary),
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


NONE, UNPARSED = "(none)", "(unparsed)"


def catalogue_lines(session: Session, papers: list[Paper]) -> dict[int, str]:
    """paper id -> the line the CAPES catalogue records, for the works it records one for."""
    rows = session.execute(select(PaperLine.paper_id, ResearchLine.name)
                           .join(ResearchLine, ResearchLine.id == PaperLine.line_id)
                           .where(PaperLine.source == "capes", ResearchLine.name != NOT_INFORMED,
                                  PaperLine.paper_id.in_([p.id for p in papers]))).all()
    return dict(rows)


def measures(truth: dict[str, str], given: dict[str, str], names: list[str]) -> dict[str, Any]:
    """Point measures of the LLM's lines against the catalogue's, and the most-common-line baseline; intervals and
    tests are computed later from `answers` (core/results)."""
    from collections import Counter

    from sklearn.metrics import cohen_kappa_score, f1_score, precision_recall_fscore_support

    handles = sorted(truth)
    first, second = [truth[h] for h in handles], [given[h] for h in handles]
    precision, recall, f1, support = precision_recall_fscore_support(first, second, labels=names, zero_division=0)
    majority, majority_count = Counter(first).most_common(1)[0]
    classes = [*names, NONE, UNPARSED]
    return {
        "works": len(handles), "accuracy": sum(a == b for a, b in zip(first, second, strict=True)) / len(handles),
        "kappa": float(cohen_kappa_score(first, second)),
        "macro_f1": float(f1_score(first, second, labels=names, average="macro", zero_division=0)),
        "per_line": {name: {"precision": float(p), "recall": float(r), "f1": float(f), "support": int(n)}
                     for name, p, r, f, n in zip(names, precision, recall, f1, support, strict=True)},
        "confusion": {"rows_catalogue": names, "columns_llm": classes,
                      "counts": [[sum(1 for a, b in zip(first, second, strict=True) if a == t and b == g)
                                  for g in classes] for t in names]},
        "none": second.count(NONE), "unparsed": second.count(UNPARSED),
        "baseline": {"line": majority, "accuracy": majority_count / len(handles), "kappa": 0.0}}


def evaluate(session: Session, program: Program, ask: Ask, summaries: dict[int, str] | None = None,
             on_work: Callable[[int, int], None] | None = None) -> dict[str, Any]:
    """The LLM's line for every work the catalogue records a line for, asked blind exactly as for the works it does
    not (same instructions and prompt), against the catalogue. With `summaries` (paper id -> AI summary) the summary
    replaces the abstract, and works without one are counted apart. Nothing is stored: the answers go to the result."""
    lines = lines_of(session, program.id)
    if len(lines) < 2:
        return {"program": program.slug, "works": 0, "reason": "fewer than two lines"}
    papers = list(session.scalars(select(Paper).where(Paper.program_id == program.id).order_by(Paper.id)))
    known = catalogue_lines(session, papers)
    asked = [p for p in papers if p.id in known and (summaries is None or p.id in summaries)]
    name = program.name.get("pt") or program.acronym
    truth, given, evidence = {}, {}, []
    for index, paper in enumerate(asked, start=1):
        chosen, detail = by_llm(paper, name, lines, ask, summaries.get(paper.id) if summaries else None)
        truth[paper.handle] = known[paper.id]
        given[paper.handle] = (chosen.name if chosen else NONE if detail["answer"] == 0 else UNPARSED)
        evidence.append(detail["evidence_found"])
        if on_work:
            on_work(index, len(asked))
    names = [line.name for line in lines]
    return {"program": program.slug, "input": "summary" if summaries is not None else "abstract",
            "catalogued": len(known), "without_summary": len(known) - len(asked) if summaries is not None else 0,
            **measures(truth, given, names), "evidence_found": sum(evidence) / len(evidence) if evidence else 0.0,
            "answers": {"truth": truth, "model": given}}
