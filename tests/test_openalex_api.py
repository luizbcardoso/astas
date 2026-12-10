"""The OpenAlex client: retries, prices and errors, on a simulated API."""
import json

import httpx
import pytest

from core.api_error import ApiError
from core.openalex.api import Api, kind_of, short


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr("core.openalex.api.time.sleep", lambda seconds: None)


def test_short_ids_keep_the_entity_path():
    assert short("https://openalex.org/T10017") == "T10017"
    assert short("https://openalex.org/fields/17") == "fields/17"


def test_a_busy_answer_is_retried_and_each_call_logged_with_its_price(capsys):
    answers = iter([httpx.Response(429), httpx.Response(200, json={"meta": {"cost_usd": 0.001}, "results": []})])
    api = Api(httpx.Client(transport=httpx.MockTransport(lambda request: next(answers))), key="secret-key")
    assert api.get("works", {"search": "silver"}) == {"meta": {"cost_usd": 0.001}, "results": []}
    assert api.calls == 1 and api.spent == 0.001
    [call] = [json.loads(line) for line in capsys.readouterr().out.splitlines() if "openalex.call" in line]
    assert call["metric"] == {"kind": "search", "cost_usd": 0.001} and "secret-key" not in json.dumps(call)


def test_call_kinds():
    assert kind_of("POST", "text/topics", {}) == "classification"
    assert kind_of("GET", "works", {"filter": "title_and_abstract.search:silver"}) == "search"
    assert kind_of("GET", "works", {"group_by": "publication_year"}) == "group"
    assert kind_of("GET", "topics", {"per_page": 100}) == "list"


def test_a_refused_key_or_balance_says_what_to_check():
    for status, words in ((401, "the key was refused; check OPENALEX_API_KEY"), (402, "the balance is not enough")):
        api = Api(httpx.Client(transport=httpx.MockTransport(lambda request, s=status: httpx.Response(s))))
        with pytest.raises(ApiError, match=f"OpenAlex: {words}"):
            api.get("works")
