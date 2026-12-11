"""The quality of a run's labels, by reassignment: each work's Portuguese title and English abstract go to the LLM
with the run's labels numbered in code order, and the LLM picks one. If the labels describe their topics, the works
go back where the model put them. Reasoning off, temperature 0. Measures against the run's primary topic: accuracy,
Cohen's kappa, AMI and recall per topic.
"""
import json
from collections.abc import Callable
from typing import Any

from sklearn.metrics import adjusted_mutual_info_score, cohen_kappa_score
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.db.models import Paper, Topic
from core.llm import client
from core.model import labels

INSTRUCTIONS = ("Below is the abstract of a master's dissertation or doctoral thesis of a Nanosciences graduate "
                "program in Brazil, followed by a numbered list of research topics. Which topic fits the work best? "
                "Answer with the number only.")
UNPARSED = "none"

# (system, prompt, schema) -> answer
Ask = Callable[[str, str, dict], client.Answer]


def schema(count: int) -> dict:
    return {"type": "object", "properties": {"topic": {"type": "integer", "minimum": 1, "maximum": count}},
            "required": ["topic"]}


def prompt(title: str, abstract: str, names: list[str]) -> str:
    options = "\n".join(f"{position}. {name}" for position, name in enumerate(names, start=1))
    return f"Title (Portuguese): {title}\nAbstract: {abstract}\n\nTopics:\n{options}"


def parse(content: str, count: int) -> int | None:
    try:
        value = json.loads(content).get("topic")
    except (json.JSONDecodeError, AttributeError):
        return None
    return value if isinstance(value, int) and 1 <= value <= count else None


def measures(truth: dict[str, str], answers: dict[str, str]) -> dict:
    handles = sorted(truth)
    first, second = [truth[h] for h in handles], [answers.get(h, UNPARSED) for h in handles]
    recall = {code: sum(a == b for a, b in zip(first, second, strict=True) if a == code) / first.count(code)
              for code in sorted(set(first))}
    return {"works": len(handles), "unparsed": second.count(UNPARSED),
            "accuracy": sum(a == b for a, b in zip(first, second, strict=True)) / len(handles),
            "kappa": float(cohen_kappa_score(first, second)), "ami": float(adjusted_mutual_info_score(first, second)),
            "recall": recall}


def labels_of(session: Session, run_id: int) -> dict[str, Any]:
    """A run's labels and each work's topic by handle: what another execution needs to reassign from them (the
    cross reassignment). Handles are the same in every execution, which start from the same common database."""
    topics = session.scalars(select(Topic).where(Topic.run_id == run_id).order_by(Topic.code)).all()
    groups = labels.members(session, run_id)
    handles = dict(session.execute(select(Paper.id, Paper.handle)).all())
    return {"run_id": run_id,
            "topics": [{"code": t.code, "label": t.label.get("en") or ", ".join(t.terms[:3])} for t in topics],
            "members": {handles[paper]: t.code for t in topics for paper in groups.get(t.id, [])}}


def reassign(session: Session, given: dict[str, Any], ask: Ask, on_work: Callable[[], None] | None = None) -> dict:
    """Every work of `given` (labels_of) reassigned from its labels; measures against its topics."""
    codes = [t["code"] for t in given["topics"]]
    names = [t["label"] for t in given["topics"]]
    truth = dict(given["members"])
    papers = session.scalars(select(Paper).where(Paper.handle.in_(truth)).order_by(Paper.id)).all()
    missing = sorted(set(truth) - {p.handle for p in papers})
    if missing:
        raise ValueError(f"{len(missing)} works of the labels are not in this database, e.g. {missing[:3]}")
    answers = {}
    for paper in papers:
        answer = ask(INSTRUCTIONS, prompt(paper.title, paper.abstract_en or "", names), schema(len(codes)))
        picked = parse(answer.content, len(codes))
        answers[paper.handle] = codes[picked - 1] if picked else UNPARSED
        if on_work:
            on_work()
    return {"run": given["run_id"], "labels": dict(zip(codes, names, strict=True)), **measures(truth, answers),
            "answers": {"truth": truth, "model": answers}}


def run(session: Session, run_id: int, ask: Ask, on_work: Callable[[], None] | None = None) -> dict:
    """The run's own reassignment: by the LLM of this execution, from the run's labels."""
    return reassign(session, labels_of(session, run_id), ask, on_work)
