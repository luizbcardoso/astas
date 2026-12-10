"""Yearly world and Brazil series of OpenAlex topics, on a simulated API."""
import httpx
from sqlalchemy import select

from core.db.models import OpenAlexTopic, OpenAlexTrend, Paper, PaperOpenAlexTopic
from core.openalex import trends
from core.openalex.api import Api
from tests.conftest import run_job
from worker import handlers


def trends_answer(request: httpx.Request) -> httpx.Response:
    topic = "primary_topic.id" in request.url.params["filter"]
    if "country_code:br" in request.url.params["filter"]:
        groups = [{"key": "2010", "count": 1 if topic else 10}]
    else:
        groups = [{"key": "2010", "count": 2 if topic else 100}, {"key": "2011", "count": 0 if topic else 50}]
    return httpx.Response(200, json={"meta": {"cost_usd": 0.0001}, "group_by": groups})


def test_trends_store_counts_and_shares_per_scope_with_zero_years(db):
    db.add(OpenAlexTopic(id="T1", level="topic", name="one"))
    db.commit()
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return trends_answer(request)

    totals = trends.fetch(db, Api(httpx.Client(transport=httpx.MockTransport(answer))), ["T1"])
    db.commit()
    assert totals["world"] == {2010: 100, 2011: 50} and len(seen) == 4
    assert all("type:article|review" in r.url.params["filter"] and r.url.params["group_by"] == "publication_year"
               for r in seen)
    rows = {(r.scope, r.year): (r.count, r.share) for r in db.scalars(select(OpenAlexTrend))}
    assert rows[("world", 2010)] == (2, 0.02) and rows[("world", 2011)] == (0, 0.0)
    assert rows[("brazil", 2010)] == (1, 0.1) and rows[("brazil", 2025)] == (0, 0.0)
    assert len(rows) == 2 * (trends.LAST - trends.FIRST + 1)
    assert trends.primary("subfields/2505") == "primary_topic.subfield.id:subfields/2505"
    assert trends.primary("T1") == "primary_topic.id:T1"


def test_the_job_fetches_the_series_of_the_chosen_run_and_of_the_works(modeled, monkeypatch):
    db, run_id = modeled
    db.add(OpenAlexTopic(id="T1", level="topic", name="one"))
    db.flush()
    db.add_all([PaperOpenAlexTopic(paper_id=paper_id, rank=1, openalex_topic_id="T1", score=0.9, source="local")
                for paper_id in db.scalars(select(Paper.id))])
    db.commit()
    monkeypatch.setattr(handlers, "http_client", lambda: httpx.Client(transport=httpx.MockTransport(trends_answer)))
    metric = run_job(db.get_bind(), handlers.openalex_trends)
    assert metric["runs"] == [run_id] and metric["topics"] == 1 and metric["calls"] == 4
