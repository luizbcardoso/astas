"""The OpenAlex topic classifier, local or through the API, on simulated models."""
import httpx
import pytest
from sqlalchemy import select

from core.db.models import Cache, OpenAlexTopic, PaperOpenAlexTopic
from core.openalex import classify
from core.openalex.api import Api
from tests.conftest import run_job
from worker import handlers


def api_answer(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"meta": {"cost_usd": 0.01},
                                     "topics": [{"id": "https://openalex.org/T10063", "score": 0.7}]})


def test_the_api_text_cuts_the_abstract_at_a_whole_word_and_keeps_the_release_input():
    title, abstract = "T" * 10, "word " * 500
    cut = classify.api_abstract(title, abstract)
    assert len(title) + 1 + len(cut) <= classify.API_CHARACTERS and not cut.endswith(" ") and cut.endswith("word")
    assert classify.work_text("Título", "", None) == "Title: Título\nVenue: (unknown)"


def test_the_api_classifies_what_the_local_model_cannot_and_each_answer_is_paid_once(db):
    works = [("h1", "Grafeno", "graphene sheets"), ("h2", "Lipossomas", "liposomes")]

    def local(texts):
        return [[("T10083", 0.9), ("T1", 0.05), ("T2", 0.01)] if "graphene" in t else
                [(classify.NOT_CLASSIFIABLE, 0.8), ("T1", 0.1), ("T2", 0.05)] for t in texts]

    api = Api(httpx.Client(transport=httpx.MockTransport(api_answer)))
    found = classify.classify(db, works, local, api, batch=2)
    assert found["h1"] == ("local", [("T10083", 0.9), ("T1", 0.05), ("T2", 0.01)])
    assert found["h2"] == ("api", [("T10063", 0.7)]) and api.calls == 1
    classify.classify(db, works, None, api)
    assert api.calls == 2 and len(db.scalars(select(Cache)).all()) == 2


def test_the_job_stores_three_ranks_and_repeats_the_local_runs(modeled, monkeypatch):
    db, _ = modeled
    db.add_all([OpenAlexTopic(id="T1", level="topic", name="one"), OpenAlexTopic(id="T2", level="topic", name="two")])
    db.commit()
    monkeypatch.setattr(classify, "load", lambda: lambda texts, top=3: [[("T2", 0.7), ("T1", 0.2), ("T9", 0.1)]
                                                                       for _ in texts])
    metric = run_job(db.get_bind(), handlers.openalex_classify, {"route": "gpu", "runs": 2})
    assert metric["classified"] == 8 and metric["sources"] == {"local": 8, "api": 0} and len(metric["runs"]) == 2
    rows = db.scalars(select(PaperOpenAlexTopic).order_by(PaperOpenAlexTopic.paper_id, PaperOpenAlexTopic.rank)).all()
    assert len(rows) == 16 and (rows[0].rank, rows[0].openalex_topic_id, rows[0].source) == (1, "T2", "local")


def test_the_api_route_needs_a_key(modeled):
    db, _ = modeled
    with pytest.raises(ValueError, match="OPENALEX_ROUTE=api needs OPENALEX_API_KEY"):
        run_job(db.get_bind(), handlers.openalex_classify, {"route": "api"})


def test_the_api_is_asked_for_version_2_and_the_version_is_in_the_cache_key(db):
    seen = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return api_answer(request)

    api = Api(httpx.Client(transport=httpx.MockTransport(answer)))
    classify.by_api(db, api, "Grafeno", "graphene sheets")
    assert seen == [{"version": "2"}]
    assert db.scalars(select(Cache)).one().value["topics"][0]["id"] == "https://openalex.org/T10063"


def test_the_summary_is_classified_locally_without_the_api_and_not_stored(modeled, monkeypatch):
    db, _ = modeled
    db.add(OpenAlexTopic(id="T1", level="topic", name="one"))
    db.commit()
    seen = []

    def local(texts, top=3):
        seen.extend(texts)
        return [[(classify.NOT_CLASSIFIABLE, 0.9), ("T1", 0.1)] for _ in texts]

    monkeypatch.setattr(classify, "load", lambda: local)
    monkeypatch.setenv("OPENALEX_API_KEY", "key")
    handlers.get_settings.cache_clear()
    try:
        metric = run_job(db.get_bind(), handlers.openalex_classify,
                         {"route": "gpu", "text": "summary", "api_fallback": False})
    finally:
        monkeypatch.undo()  # the environment back first, then the settings read again from it
        handlers.get_settings.cache_clear()
    assert metric["text"] == "summary" and metric["works"] == 8 and metric["api_calls"] == 0
    assert metric["classified"] == 0 and "stored_rows" not in metric
    assert all("Abstract: " in t and "Work " not in t for t in seen)
    assert not db.scalars(select(PaperOpenAlexTopic)).all()
