"""Topic codes ordered by size (T01 the largest) and a Portuguese and English label per topic by the LLM, from the
10 top terms and the titles of up to 15 works of the topic, nearest to its centre (BGE-M3 vectors of the abstract)
first. A label over 8 words or in title case is asked again with another seed, up to 3 times, then kept and flagged.
Labels are editable; the LLM's text is kept next to the edited one.
"""
import json
from collections import Counter
from collections.abc import Callable
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.db.models import Embedding, Paper, PaperTopic, Topic
from core.llm import client

if TYPE_CHECKING:
    import numpy as np

TOP_TERMS = 10
LABEL_TITLES = 15
MAX_WORDS = 8
ATTEMPTS = 3  # seeds 0, 1, 2 until both labels have at most MAX_WORDS words and no title case
VECTORS = ("bge-m3", "abstract")
INSTRUCTIONS = (
    "You will receive the top terms and the titles of up to 15 works of one research topic found in the master's "
    "dissertations and doctoral theses of a Nanosciences graduate program in Brazil. The titles are in Portuguese and "
    "are ordered from the most typical work of the topic. Write a label that describes what most of these works have "
    f"in common, not only the first ones, in at most {MAX_WORDS} words, in English (en) and in Portuguese (pt). Use "
    "sentence case: only the first word, proper names and acronyms start with a capital letter (e.g. 'Lipid "
    "nanocarriers for skin delivery', 'Nanocarreadores lipídicos para uso tópico'). The Portuguese label is wholly in "
    "Portuguese, with no English word.")
SCHEMA = {"type": "object", "properties": {"en": {"type": "string"}, "pt": {"type": "string"}},
          "required": ["en", "pt"]}

# (system, prompt, seed) -> answer
Ask = Callable[[str, str, int], client.Answer]


def members(session: Session, run_id: int) -> dict[int, list[int]]:
    """Topic id -> paper ids whose primary topic it is."""
    found: dict[int, list[int]] = {}
    for topic_id, paper_id in session.execute(
            select(PaperTopic.topic_id, PaperTopic.paper_id).join(Topic, Topic.id == PaperTopic.topic_id)
            .where(Topic.run_id == run_id, PaperTopic.is_primary).order_by(PaperTopic.paper_id)):
        found.setdefault(topic_id, []).append(paper_id)
    return found


def order_by_size(session: Session, run_id: int) -> list[Topic]:
    """Renames the codes T01, T02, ... by number of works (ties by the old code); returns the topics in that order."""
    sizes = Counter({topic_id: len(papers) for topic_id, papers in members(session, run_id).items()})
    topics = sorted(session.scalars(select(Topic).where(Topic.run_id == run_id)),
                    key=lambda t: (-sizes[t.id], t.code))
    for topic in topics:
        topic.code = f"tmp-{topic.id}"
    session.flush()
    for position, topic in enumerate(topics, start=1):
        topic.code = f"T{position:02d}"
    session.flush()
    return topics


def nearest(vectors: "np.ndarray", count: int) -> list[int]:
    """Row positions ordered by cosine to the normalised mean vector, nearest first."""
    import numpy as np  # not in the API image, which imports this module for the label screens

    centre = vectors.mean(axis=0)
    centre = centre / np.linalg.norm(centre)
    normalised = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    return [int(i) for i in np.argsort(normalised @ centre)[::-1][:count]]


def prompt(terms: list[str], titles: list[str]) -> str:
    return ("Top terms: " + ", ".join(term.replace("_", " ") for term in terms[:TOP_TERMS]) + "\nTitles:\n"
            + "\n".join(f"- {title}" for title in titles))


def sentence_case(text: str) -> str:
    text = " ".join(text.split()).rstrip(".")
    return text[:1].upper() + text[1:]


def title_case(text: str) -> bool:
    """More than one word after the first starts with a capital and goes on in lower case ('Nanocarriers For Skin')."""
    return sum(w[:1].isupper() and w[1:].islower() for w in text.split()[1:]) > 1


def acceptable(found: dict[str, str]) -> bool:
    return all(len(text.split()) <= MAX_WORDS and not title_case(text) for text in found.values())


def parse(content: str) -> dict[str, str] | None:
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or not all(isinstance(data.get(k), str) and data[k].strip() for k in ("en", "pt")):
        return None
    return {"en": sentence_case(data["en"]), "pt": sentence_case(data["pt"])}


def titles_of(session: Session, papers: list[int]) -> list[str]:
    import numpy as np

    vectors = dict(session.execute(select(Embedding.paper_id, Embedding.vector).where(
        Embedding.paper_id.in_(papers), Embedding.model == VECTORS[0], Embedding.input == VECTORS[1])).all())
    titles = dict(session.execute(select(Paper.id, Paper.title).where(Paper.id.in_(papers))).all())
    with_vector = [p for p in papers if p in vectors]
    order = nearest(np.array([vectors[p] for p in with_vector], dtype=float), LABEL_TITLES) if with_vector else []
    return [titles[with_vector[i]] for i in order]


def run(session: Session, run_id: int, ask: Ask, model: str) -> dict:
    topics = order_by_size(session, run_id)
    groups = members(session, run_id)
    invalid = []
    for topic in topics:
        titles = titles_of(session, groups.get(topic.id, []))
        found, attempts = None, 0
        while attempts < ATTEMPTS and (found is None or not acceptable(found)):
            answer = parse(ask(INSTRUCTIONS, prompt(topic.terms, titles), attempts).content)
            found = answer or found
            attempts += 1
        if found is None:
            invalid.append(topic.code)
            continue
        label = {**found, "source": "llm", "model": model, "llm": found, "titles": len(titles),
                 "attempts": attempts, "within_rules": acceptable(found)}
        if topic.label.get("source") == "edited":
            label.update({"en": topic.label["en"], "pt": topic.label["pt"], "source": "edited"})
        topic.label = label
    session.flush()
    return {"run": run_id, "topics": len(topics), "invalid": invalid,
            "sizes": {t.code: len(groups.get(t.id, [])) for t in topics}}


def edit(topic: Topic, en: str, pt: str) -> None:
    """A person's label replaces the shown one; the LLM's stays under `llm`."""
    topic.label = {**topic.label, "en": sentence_case(en), "pt": sentence_case(pt), "source": "edited"}
