"""Cached LLM calls: Ollama, DeepSeek and an OpenAI-compatible API, all mocked."""
import json
from datetime import UTC, datetime

import httpx
import pytest

from core.api_error import ApiError
from core.llm import client

SCHEMA = {"type": "object", "properties": {"topic": {"type": "integer"}}, "required": ["topic"]}
ANSWER = '{"topic": 2}'


@pytest.fixture
def configured(monkeypatch):
    """Sets LLM variables for one test; the settings are read again before and after."""
    def set_env(**values: str) -> None:
        for name, value in values.items():
            monkeypatch.setenv(name, value)
        client.get_settings.cache_clear()

    yield set_env
    client.get_settings.cache_clear()


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(client.time, "sleep", lambda seconds: None)


def api_reply(content: str = ANSWER, usage: dict | None = None, **message):
    return httpx.Response(200, json={"model": "deepseek-flash", "usage": usage or {},
                                     "choices": [{"finish_reason": "stop", "message": {"content": content,
                                                                                       **message}}]})


def test_ask_calls_ollama_once_then_reads_the_cache(db):
    calls = []

    def ollama(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": ANSWER, "thinking": "hmm"}, "prompt_eval_count": 900,
                                         "eval_count": 300, "done_reason": "stop"})

    settings = client.Settings("profile", "ollama", "qwen3:14b", think=True)
    with httpx.Client(transport=httpx.MockTransport(ollama)) as http:
        first, cached = client.ask(db, http, settings, "system", "text", SCHEMA, 0, "http://ollama")
        again, cached_again = client.ask(db, http, settings, "system", "text", SCHEMA, 0, "http://ollama")
    assert (cached, cached_again, len(calls)) == (False, True, 1)
    assert calls[0]["think"] is True and calls[0]["format"] == SCHEMA and calls[0]["options"]["num_ctx"] == 20480
    assert again.content == first.content and again.thinking_chars == 3 and again.prompt_tokens == 900


def test_every_call_is_logged_with_tokens_and_cost(db, capsys):
    settings = client.Settings("d", "deepseek", "deepseek-flash")
    replies = httpx.MockTransport(lambda request: api_reply(usage={"prompt_tokens": 1000, "completion_tokens": 10}))
    with httpx.Client(transport=replies) as http:
        client.ask(db, http, settings, "s", "text", SCHEMA, 0, api_key="k")
        client.ask(db, http, settings, "s", "text", SCHEMA, 0, api_key="k")
    calls = [json.loads(line) for line in capsys.readouterr().out.splitlines() if '"llm.call"' in line]
    assert [c["metric"]["cached"] for c in calls] == [False, True]
    assert calls[0]["metric"]["prompt_tokens"] == 1000 and calls[0]["metric"]["cost_usd"] > 0
    assert calls[1]["metric"]["cost_usd"] == 0.0


def test_deepseek_retries_when_busy_and_counts_thinking(db):
    bodies = []

    def deepseek(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        assert request.headers["authorization"] == "Bearer k"
        if len(bodies) == 1:
            return httpx.Response(503)
        if len(bodies) == 2:
            raise httpx.RemoteProtocolError("peer closed connection")
        return api_reply(usage={"prompt_tokens": 10, "completion_tokens": 5}, reasoning_content="abc")

    settings = client.Settings("deepseek", "deepseek", "deepseek-x", think=True)
    with httpx.Client(transport=httpx.MockTransport(deepseek)) as http:
        result, _ = client.ask(db, http, settings, "system", "text", SCHEMA, 0, api_key="k")
    assert result.content == ANSWER and result.thinking_chars == 3 and len(bodies) == 3
    assert (result.prompt_tokens, result.output_tokens) == (10, 5) and bodies[2]["reasoning_effort"] == "high"


@pytest.mark.parametrize(("status", "words"), [(401, "the key was refused; check DEEPSEEK_API_KEY"),
                                               (402, "the balance is not enough"),
                                               (429, "the rate limit did not clear")])
def test_a_refused_call_fails_with_what_to_check_and_caches_nothing(db, status, words):
    settings = client.Settings("d", "deepseek", "deepseek-flash")
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(status))) as http:
        with pytest.raises(ApiError, match=f"deepseek: {words}.*HTTP {status}"):
            client.ask(db, http, settings, "s", "text", SCHEMA, 0, api_key="k")
    assert client.cached(db, settings, "s", "text", SCHEMA) is None


def test_a_network_that_keeps_failing_is_reported():
    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route")

    with httpx.Client(transport=httpx.MockTransport(down)) as http, pytest.raises(ApiError, match="network failed"):
        client.deepseek(http, "k", client.Settings("d", "deepseek", "deepseek-flash"), "s", "text", SCHEMA, 0)


def test_thinking_levels_reach_ollama_and_deepseek(db):
    bodies = []

    def server(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        if "api/chat" in str(request.url):
            return httpx.Response(200, json={"message": {"content": ANSWER}, "done_reason": "stop"})
        return api_reply()

    with httpx.Client(transport=httpx.MockTransport(server)) as http:
        client.ask(db, http, client.Settings("g", "ollama", "gpt-oss:20b", think="low"), "s", "text", SCHEMA, 0,
                   "http://ollama")
        client.ask(db, http, client.Settings("d", "deepseek", "deepseek", think="low"), "s", "text", SCHEMA, 0,
                   api_key="k")
    assert bodies[0]["think"] == "low" and bodies[1]["reasoning_effort"] == "low"


def test_deepseek_sends_the_schema_in_the_prompt_and_asks_again_after_a_blank_answer():
    sent = []

    def api(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return api_reply("   " if len(sent) == 1 else ANSWER, {"prompt_tokens": 50}, reasoning_content="thinking...")

    with httpx.Client(transport=httpx.MockTransport(api)) as http:
        warm = client.deepseek(http, "key", client.Settings("ds", "deepseek", "deepseek-flash", think=True),
                               "Pick a topic.", "Text", SCHEMA, 0)
        cold = client.deepseek(http, "key", client.Settings("ds", "deepseek", "deepseek-flash", think=False),
                               "Pick a topic.", "Text", SCHEMA, 0)
    assert warm.content == ANSWER and warm.provider == "deepseek" and warm.thinking_chars == 11
    assert len(sent) == 3 and sent[0]["response_format"] == {"type": "json_object"}
    assert '"topic"' in sent[0]["messages"][0]["content"] and "json" in sent[0]["messages"][0]["content"]
    assert sent[0]["thinking"] == {"type": "enabled"} and sent[0]["reasoning_effort"] == "high"
    assert "temperature" not in sent[0] and cold.options["temperature"] == 0.0
    assert sent[2]["thinking"] == {"type": "disabled"} and sent[2]["temperature"] == 0.0


def test_deepseek_cost_follows_the_peak_hours_and_the_cache_hits():
    usage = {"prompt_tokens": 1_000_000, "prompt_cache_hit_tokens": 400_000, "prompt_cache_miss_tokens": 600_000,
             "completion_tokens": 1_000_000}
    weekday_peak, weekday_off, saturday = (datetime(2026, 12, 9, 7, tzinfo=UTC), datetime(2026, 12, 9, 12, tzinfo=UTC),
                                           datetime(2026, 12, 12, 7, tzinfo=UTC))
    assert client.period(weekday_peak) == "peak" and client.period(saturday) == "off_peak"
    assert client.deepseek_cost(usage, weekday_off) == pytest.approx(0.4 * 0.003 + 0.6 * 0.15 + 0.6)
    assert client.deepseek_cost(usage, weekday_peak) == pytest.approx(2 * client.deepseek_cost(usage, weekday_off))


def test_openai_compatible_api_takes_its_base_url_temperature_and_seed(db, configured):
    configured(LLM_API_BASE_URL="https://llm.example/v1/", LLM_API_KEY="k", LLM_API_MODEL="glm-x")
    sent = []

    def api(request: httpx.Request) -> httpx.Response:
        sent.append((str(request.url), json.loads(request.content)))
        return api_reply()

    with httpx.Client(transport=httpx.MockTransport(api)) as http:
        result, _ = client.ask(db, http, client.Settings("x", "openai_compatible", "glm-x"), "s", "text", SCHEMA, 3)
    url, body = sent[0]
    assert url == "https://llm.example/v1/chat/completions" and body["seed"] == 3 and body["temperature"] == 0.0
    assert "thinking" not in body and result.provider == "openai_compatible" and result.cost_usd is None


def test_primary_is_ollama_or_the_configured_api_with_the_same_thinking(configured):
    configured(LLM_PROVIDER="ollama")
    local = client.primary("profile", think=True)
    assert (local.provider, local.model, local.think) == ("ollama", client.get_settings().ollama_model, True)
    configured(LLM_PROVIDER="deepseek", DEEPSEEK_API_KEY="k", DEEPSEEK_MODEL="deepseek-flash")
    remote = client.primary("profile", model="gemma4:e4b", think=True)
    assert (remote.provider, remote.model, remote.think) == ("deepseek", "deepseek-flash", True)


def test_a_wrong_local_answer_goes_to_the_fallback_only_when_one_is_set(db, configured):
    def server(request: httpx.Request) -> httpx.Response:
        if "api/chat" in str(request.url):
            return httpx.Response(200, json={"message": {"content": "{not json"}, "done_reason": "stop"})
        return api_reply(usage={"prompt_tokens": 100, "completion_tokens": 50})

    settings = client.Settings("profile", "ollama", "qwen3:14b", think=True)
    with httpx.Client(transport=httpx.MockTransport(server)) as http:
        configured(LLM_FALLBACK="none")
        kept, _ = client.ask(db, http, settings, "s", "text", SCHEMA, 0, "http://ollama", valid=client.is_json)
        configured(LLM_FALLBACK="deepseek", DEEPSEEK_API_KEY="k")
        fixed, cached = client.ask(db, http, settings, "s", "text", SCHEMA, 0, "http://ollama", valid=client.is_json)
        again, cached_again = client.ask(db, http, settings, "s", "text", SCHEMA, 0, "http://ollama",
                                         valid=client.is_json)
    assert kept.provider == "ollama" and fixed.provider == "deepseek" and client.is_json(fixed.content)
    assert (cached, cached_again, again.content) == (False, True, fixed.content) and fixed.cost_usd > 0
