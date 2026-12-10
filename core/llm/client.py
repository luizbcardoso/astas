"""LLM calls with a JSON schema, cached in `work.cache`: the local Qwen3 on Ollama, DeepSeek's own API, or any
OpenAI-compatible API. `LLM_PROVIDER` picks the model of every job (`primary`); `LLM_FALLBACK` answers an output the
primary one got wrong (`ask(valid=...)`). The cache key holds the provider, model, options and the whole prompt, so a
rerun reads the same answer and a change of any of them asks again. Every answer keeps its provider, model, tokens,
time and, for DeepSeek, its cost, and every call is logged (`llm.call`) with them.
"""
import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy.orm import Session

from core.api_error import network_failed, raise_for
from core.config import get_settings
from core.db.models import Cache
from core.log import log_event

DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_MAX_TOKENS = 32768
# https://api-docs.deepseek.com/quick_start/pricing, deepseek-flash, US$ per 1M tokens; peak is 01:00-04:00 and
# 06:00-10:00 UTC on weekdays (Chinese public holidays are off-peak too, not modelled: the cost is then overstated)
DEEPSEEK_USD_PER_MILLION = {"off_peak": {"cache_hit": 0.003, "input": 0.15, "output": 0.6},
                            "peak": {"cache_hit": 0.006, "input": 0.3, "output": 1.2}}
PEAK_HOURS_UTC = ((1, 4), (6, 10))
RETRIES = 6
BACKOFF_SECONDS = 30


@dataclass
class Answer:
    provider: str
    model: str
    content: str
    seconds: float
    prompt_tokens: int | None = None
    output_tokens: int | None = None
    thinking_chars: int = 0
    done_reason: str | None = None
    options: dict[str, Any] = field(default_factory=dict)
    cost_usd: float | None = None


@dataclass
class Settings:
    """One LLM configuration: provider, model, thinking and sampling."""

    name: str
    provider: str
    model: str
    think: bool | str = False  # on/off, or a level ("low", "medium", "high") for models that take one
    temperature: float = 0.0
    top_p: float | None = None
    top_k: int | None = None
    num_ctx: int = 20_480
    num_predict: int = 6_144

    def options(self, seed: int) -> dict[str, Any]:
        options: dict[str, Any] = {"temperature": self.temperature, "seed": seed, "num_ctx": self.num_ctx,
                                   "num_predict": self.num_predict}
        if self.top_p is not None:
            options["top_p"] = self.top_p
        if self.top_k is not None:
            options["top_k"] = self.top_k
        return options


def cache_key(settings: Settings, system: str, prompt: str, schema: dict[str, Any], seed: int) -> str:
    material = json.dumps([settings.provider, settings.model, settings.think, settings.options(seed), system, prompt,
                           schema], ensure_ascii=False, sort_keys=True)
    return "llm:" + hashlib.sha256(material.encode()).hexdigest()


def ollama(client: httpx.Client, url: str, settings: Settings, system: str, prompt: str, schema: dict[str, Any],
           seed: int) -> Answer:
    body = {"model": settings.model, "stream": False, "think": settings.think, "format": schema,
            "options": settings.options(seed), "keep_alive": "15m",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    start = time.perf_counter()
    response = client.post(f"{url.rstrip('/')}/api/chat", json=body)
    response.raise_for_status()
    data = response.json()
    message = data.get("message", {})
    return Answer("ollama", settings.model, message.get("content", ""), round(time.perf_counter() - start, 2),
                  data.get("prompt_eval_count"), data.get("eval_count"), len(message.get("thinking") or ""),
                  data.get("done_reason"), settings.options(seed))


def cached(session: Session, settings: Settings, system: str, prompt: str, schema: dict[str, Any],
           seed: int = 0) -> Answer | None:
    row = session.get(Cache, cache_key(settings, system, prompt, schema, seed))
    return Answer(**row.value) if row is not None else None


KEY_NAME = {"deepseek": "DEEPSEEK_API_KEY", "openai_compatible": "LLM_API_KEY"}


def post_with_retries(client: httpx.Client, url: str, body: dict[str, Any], key: str, provider: str) -> httpx.Response:
    for attempt in range(1, RETRIES + 1):
        try:
            response = client.post(url, json=body, headers={"Authorization": f"Bearer {key}"})
        except httpx.TransportError as error:
            if attempt == RETRIES:
                raise network_failed(provider, error) from error
            time.sleep(BACKOFF_SECONDS * attempt)
            continue
        if response.status_code not in (429, 500, 502, 503) or attempt == RETRIES:
            break
        time.sleep(BACKOFF_SECONDS * attempt)
    raise_for(provider, KEY_NAME.get(provider, "the key"), response)
    return response


def period(now: datetime) -> str:
    peak = now.weekday() < 5 and any(start <= now.hour < end for start, end in PEAK_HOURS_UTC)
    return "peak" if peak else "off_peak"


def deepseek_cost(usage: dict[str, int], now: datetime) -> float:
    price = DEEPSEEK_USD_PER_MILLION[period(now)]
    hit = usage.get("prompt_cache_hit_tokens", 0)
    miss = usage.get("prompt_cache_miss_tokens", usage.get("prompt_tokens", 0) - hit)
    output = usage.get("completion_tokens", 0)
    return (hit * price["cache_hit"] + miss * price["input"] + output * price["output"]) / 1e6


def chat_json(client: httpx.Client, url: str, key: str, provider: str, settings: Settings, system: str, prompt: str,
              schema: dict[str, Any], seed: int, extra: dict[str, Any],
              cost: Callable[[dict[str, int]], float] | None = None) -> Answer:
    """OpenAI's chat completions in JSON mode (`json_object`), the form DeepSeek and most APIs share: the schema goes
    in the system prompt, with the word "json" the mode asks for, and the caller validates the answer. Content that is
    not JSON may come back blank: it is asked again, and a blank answer is never returned (so never cached)."""
    body: dict[str, Any] = {
        "model": settings.model,
        "messages": [{"role": "system", "content": f"{system}\n\nAnswer with one json object that follows this JSON "
                                                   f"schema:\n{json.dumps(schema, ensure_ascii=False)}"},
                     {"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"}, **extra}
    start = time.perf_counter()
    usage: dict[str, int] = {}
    for _ in range(RETRIES):
        data = post_with_retries(client, url, body, key, provider).json()
        for name, value in (data.get("usage") or {}).items():
            if isinstance(value, int):
                usage[name] = usage.get(name, 0) + value
        choice = data["choices"][0]
        text = choice["message"].get("content") or ""
        if text.strip():
            break
    else:
        raise ValueError(f"{provider} answered blank {RETRIES} times")
    return Answer(provider, data.get("model", settings.model), text.strip(), round(time.perf_counter() - start, 2),
                  usage.get("prompt_tokens"), usage.get("completion_tokens"),
                  len(choice["message"].get("reasoning_content") or ""), choice.get("finish_reason"),
                  {"seed": seed, "think": settings.think, **({} if "thinking" in extra and settings.think
                                                             else {"temperature": settings.temperature})},
                  round(cost(usage), 6) if cost else None)


def deepseek(client: httpx.Client, key: str, settings: Settings, system: str, prompt: str, schema: dict[str, Any],
             seed: int) -> Answer:
    """DeepSeek's own API (https://api-docs.deepseek.com). Thinking is `thinking` plus `reasoning_effort` (low, high,
    max; medium counts as high), returned in `reasoning_content`; the temperature only applies with thinking off. The
    API takes no seed: `seed` only keys the cache."""
    extra: dict[str, Any] = {"max_tokens": DEEPSEEK_MAX_TOKENS,
                             "thinking": {"type": "enabled" if settings.think else "disabled"}}
    if settings.think:
        extra["reasoning_effort"] = settings.think if isinstance(settings.think, str) else "high"
    else:
        extra["temperature"] = settings.temperature
    return chat_json(client, DEEPSEEK_URL, key, "deepseek", settings, system, prompt, schema, seed, extra,
                     lambda usage: deepseek_cost(usage, datetime.now(UTC)))


def openai_compatible(client: httpx.Client, key: str, settings: Settings, system: str, prompt: str,
                      schema: dict[str, Any], seed: int) -> Answer:
    """Any OpenAI-compatible API (`LLM_API_BASE_URL`, e.g. GLM or OpenAI itself): temperature and seed only, since
    thinking switches differ between vendors. Its prices are not known here, so its answers carry no cost."""
    base = (get_settings().llm_api_base_url or "").rstrip("/")
    return chat_json(client, f"{base}/chat/completions", key, "openai_compatible", settings, system, prompt, schema,
                     seed, {"temperature": settings.temperature, "seed": seed})


def external(provider: str) -> Callable[..., Answer]:
    return {"deepseek": deepseek, "openai_compatible": openai_compatible}[provider]


def key_for(provider: str) -> str:
    config = get_settings()
    secret = {"deepseek": config.deepseek_api_key, "openai_compatible": config.llm_api_key}.get(provider)
    return secret.get_secret_value() if secret else ""


def api_model(provider: str) -> str:
    config = get_settings()
    return config.deepseek_model if provider == "deepseek" else config.llm_api_model or ""


def primary(name: str, model: str | None = None, **options: Any) -> Settings:
    """The primary model of the jobs: `model` (default `OLLAMA_MODEL`) on Ollama, or, with `LLM_PROVIDER` set to an
    API, that API's model with the same thinking and sampling, so a machine without a GPU runs every job."""
    config = get_settings()
    if config.llm_provider == "ollama":
        return Settings(name, "ollama", model or config.ollama_model, **options)
    return Settings(name, config.llm_provider, api_model(config.llm_provider), **options)


def fallback(settings: Settings) -> Settings | None:
    """`LLM_FALLBACK`'s model for an output `settings` got wrong, with the same thinking; None when unset or when it
    is the same provider."""
    provider = get_settings().llm_fallback
    if provider == "none" or provider == settings.provider:
        return None
    return replace(settings, name=f"{settings.name} fallback", provider=provider, model=api_model(provider))


def is_json(content: str) -> bool:
    """A readable answer: one JSON object (the check where a step has no stricter one)."""
    try:
        return isinstance(json.loads(content), dict)
    except ValueError:
        return False


def ask(session: Session, client: httpx.Client, settings: Settings, system: str, prompt: str, schema: dict[str, Any],
        seed: int = 0, ollama_url: str = "", api_key: str = "",
        valid: Callable[[str], bool] | None = None) -> tuple[Answer, bool]:
    """(answer, from_cache). The URL and key default to the configured ones. With `valid`, an answer that fails it is
    asked again of `LLM_FALLBACK`'s model, whose answer is returned with its own provider and model."""
    key = cache_key(settings, system, prompt, schema, seed)
    row = session.get(Cache, key)
    if row is not None:
        answer, cached = Answer(**row.value), True
    else:
        if settings.provider == "ollama":
            answer = ollama(client, ollama_url or get_settings().ollama_url, settings, system, prompt, schema, seed)
        else:
            answer = external(settings.provider)(client, api_key or key_for(settings.provider), settings, system,
                                                 prompt, schema, seed)
        session.add(Cache(key=key, kind="llm", value=asdict(answer)))
        session.flush()
        cached = False
    log_event("llm.call", {"provider": answer.provider, "model": answer.model, "cached": cached,
                           "prompt_tokens": answer.prompt_tokens, "output_tokens": answer.output_tokens,
                           "cost_usd": 0.0 if cached else answer.cost_usd}, 0.0 if cached else answer.seconds)
    if valid is None or valid(answer.content) or (other := fallback(settings)) is None:
        return answer, cached
    log_event("llm.fallback", {"from": f"{settings.provider} {settings.model}",
                               "to": f"{other.provider} {other.model}"})
    return ask(session, client, other, system, prompt, schema, seed)


def unload(client: httpx.Client, url: str, model: str) -> None:
    """Frees the GPU memory before another GPU step (keep_alive 0)."""
    client.post(f"{url.rstrip('/')}/api/generate", json={"model": model, "keep_alive": 0})


def release(client: httpx.Client, settings: Settings) -> None:
    """`unload` when the model runs on Ollama; nothing for an API."""
    if settings.provider == "ollama":
        unload(client, get_settings().ollama_url, settings.model)
