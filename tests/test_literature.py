"""Stage 8: related literature, scores and the job on a simulated OpenAlex with a known case."""
import httpx
import numpy as np
from sqlalchemy import select

from core.db.models import (
    Cache,
    LiteratureItem,
    ModelRun,
    OpenAlexTopic,
    OpenAlexVector,
    Paper,
    PaperOpenAlexTopic,
    PaperTopic,
    Topic,
)
from core.openalex import literature
from core.openalex.api import Api
from tests.conftest import run_job
from worker import handlers

CLIENT = httpx.Client

ARTICLES = [
    {"id": "https://openalex.org/W1", "title": "Concrete durability in coastal bridges", "publication_year": 2015,
     "abstract_inverted_index": {"Chloride": [0], "attack": [1], "on": [2], "concrete.": [3]},
     "topics": [{"id": "https://openalex.org/T9"}]},
    {"id": "https://openalex.org/W2", "title": "Silver nanoparticles against bacteria in wound dressings",
     "publication_year": 2018, "doi": "https://doi.org/10.1/x", "primary_location": {"source": {"display_name": "J"}},
     "abstract_inverted_index": {"Silver": [0], "nanoparticles": [1], "killed": [2], "bacteria.": [3]},
     "topics": [{"id": "https://openalex.org/T1"}]},
    {"id": "https://openalex.org/W3", "title": "Essential oil nanoemulsions against Candida", "publication_year": 2020,
     "abstract_inverted_index": {"Nanoemulsions": [0], "of": [1], "essential": [2], "oil": [3], "and": [4],
                                 "yeasts.": [5]},
     "topics": [{"id": "https://openalex.org/T2"}]},
    {"id": "https://openalex.org/W4", "title": "No abstract here", "publication_year": 2020,
     "abstract_inverted_index": None, "topics": []},
]


def encode(texts):
    def vector(text):
        lower = text.lower()
        return [1.0, 0, 0] if "silver" in lower else [0, 1.0, 0] if "nanoemulsion" in lower else [0, 0, 1.0]
    return np.array([vector(t) + [0.0] * 1021 for t in texts])


def test_abstract_bm25_and_stems():
    assert literature.abstract({"b": [1], "a": [0, 2]}) == "a b a"
    assert literature.tokens("The Nanoemulsions and studies") == ["nanoemulsion"]
    scores = literature.bm25(["silver"], [["silver", "silver"], ["oil"], ["silver", "oil", "oil", "oil"]])
    assert scores[0] > scores[2] > scores[1] == 0


def test_literature_job_ranks_the_known_article_first_with_its_reason(corpus, monkeypatch):
    db = corpus
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"meta": {"count": 4, "cost_usd": 0.001}, "results": ARTICLES})

    monkeypatch.setattr(handlers, "openalex_api", lambda client: Api(CLIENT(transport=httpx.MockTransport(answer))))
    monkeypatch.setattr(literature, "bge_encoder", lambda: encode)
    monkeypatch.setattr(literature, "SEMANTIC_PAUSE", 0)
    db.add_all([OpenAlexTopic(id=t, level="topic", name=t) for t in ("T1", "T2")])
    papers = db.scalars(select(Paper).order_by(Paper.id)).all()
    model_run = ModelRun(program_id=papers[0].program_id, params={})
    db.add(model_run)
    db.flush()
    topics = [Topic(run_id=model_run.id, code="T01", terms=["silver", "nanoparticle", "bacteria"],
                    label={"en": "Silver nanoparticles"}),
              Topic(run_id=model_run.id, code="T02", terms=["nanoemulsion", "essential_oil"], label={})]
    db.add_all(topics)
    db.flush()
    for i, paper in enumerate(papers):
        db.add(PaperTopic(paper_id=paper.id, topic_id=topics[i % 2].id, weight=1.0, is_primary=True))
        db.add(PaperOpenAlexTopic(paper_id=paper.id, rank=1, openalex_topic_id="T1" if i % 2 == 0 else "T2",
                                  score=0.9, source="local"))
    db.commit()
    metric = run_job(db.get_bind(), handlers.related_literature, {"runs": [model_run.id]})
    assert metric["topics"][f"topic:{model_run.id}:T01"]["candidates"] == 3  # W4 has no abstract
    assert metric["works"]["queries"] == 8 and metric["stored"] == 10 * 3
    calls = {r.url.params.get("search.semantic") is not None for r in seen}
    assert calls == {True, False} and all("has_abstract:true" in r.url.params["filter"] for r in seen)

    items = db.scalars(select(LiteratureItem).where(LiteratureItem.topic_id == topics[0].id)
                       .order_by(LiteratureItem.rank)).all()
    first = items[0]
    assert (first.openalex_work_id, first.rank, first.venue, first.doi) == ("W2", 1, "J", "https://doi.org/10.1/x")
    assert first.reason["cosine"] == 1.0 and "silver" in first.reason["shared_terms"]
    assert first.reason["shared_openalex_topics"] == ["T1"] and first.reason["topic_overlap"] == 1.0
    assert len(items) == 3 and items[1].score <= first.score
    second = db.scalars(select(LiteratureItem).where(LiteratureItem.topic_id == topics[1].id,
                                                     LiteratureItem.rank == 1)).one()
    assert second.openalex_work_id == "W3"
    work = db.scalars(select(LiteratureItem).where(LiteratureItem.paper_id == papers[0].id,
                                                   LiteratureItem.rank == 1)).one()
    assert work.openalex_work_id == "W2" and work.topic_id is None

    cached = len(db.scalars(select(Cache).where(Cache.kind == "openalex")).all())
    count = len(seen)
    again = run_job(db.get_bind(), handlers.related_literature, {"runs": [model_run.id], "weights": [1, 0, 0]})
    assert len(seen) == count and again["calls"] == 0 and again["weights"] == [1.0, 0.0, 0.0]
    assert len(db.scalars(select(Cache).where(Cache.kind == "openalex")).all()) == cached
    assert len(db.scalars(select(LiteratureItem)).all()) == 30
    assert metric["encoded"] == len(db.scalars(select(OpenAlexVector)).all()) > 0 and again["encoded"] == 0
    assert {v.model for v in db.scalars(select(OpenAlexVector))} == {"bge-m3:512"}
