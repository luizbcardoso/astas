"""OpenAlex's topic taxonomy, on a simulated API."""
import httpx
from sqlalchemy import select

from core.db.models import OpenAlexTopic
from core.openalex import taxonomy
from core.openalex.api import Api

TAXONOMY = {
    "domains": [{"id": "https://openalex.org/domains/3", "display_name": "Physical Sciences"}],
    "fields": [{"id": "https://openalex.org/fields/25", "display_name": "Materials Science",
                "domain": {"id": "https://openalex.org/domains/3"}}],
    "subfields": [{"id": "https://openalex.org/subfields/2505", "display_name": "Materials Chemistry",
                   "field": {"id": "https://openalex.org/fields/25"}}],
    "topics": [{"id": f"https://openalex.org/T1{i:04d}", "display_name": f"Topic {i}",
                "subfield": {"id": "https://openalex.org/subfields/2505"}} for i in range(3)],
}


def fake_api(seen: list[httpx.Request]) -> httpx.MockTransport:
    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        rows = TAXONOMY[request.url.path.strip("/")]
        size = int(request.url.params["per_page"])
        start = 0 if request.url.params.get("cursor", "*") == "*" else int(request.url.params["cursor"])
        following = start + size if start + size < len(rows) and size > 1 else None
        return httpx.Response(200, json={"meta": {"count": len(rows), "cost_usd": 0.0001,
                                                  "next_cursor": str(following) if following else None},
                                         "results": rows[start:start + size]})
    return httpx.MockTransport(answer)


def test_taxonomy_loads_every_level_with_its_parent_and_counts(db):
    seen: list[httpx.Request] = []
    api = Api(httpx.Client(transport=fake_api(seen)), key="k")
    counts = taxonomy.load(db, api)
    assert counts == {"domain": {"loaded": 1, "api_count": 1}, "field": {"loaded": 1, "api_count": 1},
                      "subfield": {"loaded": 1, "api_count": 1}, "topic": {"loaded": 3, "api_count": 3}}
    topic = db.get(OpenAlexTopic, "T10002")
    assert topic is not None and topic.parent_id == "subfields/2505" and topic.level == "topic"
    assert db.get(OpenAlexTopic, "fields/25").parent_id == "domains/3"
    assert all(r.url.params["api_key"] == "k" for r in seen)
    assert round(api.spent, 4) == round(0.0001 * api.calls, 4)
    TAXONOMY["topics"][0]["display_name"] = "Renamed"
    taxonomy.load(db, Api(httpx.Client(transport=fake_api([]))))
    assert db.get(OpenAlexTopic, "T10000").name == "Renamed"
    assert len(db.scalars(select(OpenAlexTopic)).all()) == 6
