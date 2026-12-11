"""OpenAlex API (https://docs.openalex.org). The key goes as `api_key`; a free key has US$ 1 a day, and each answer
says its own price in `meta.cost_usd`, which is added to `spent` and logged with the call (`openalex.call`)."""
import time
from collections.abc import Iterator
from dataclasses import dataclass

import httpx

from core.api_error import network_failed, raise_for
from core.log import log_event

BASE = "https://api.openalex.org"
RETRY_STATUS = (429, 500, 502, 503, 504)
ATTEMPTS = 6


def kind_of(method: str, path: str, params: dict) -> str:
    if method == "POST" or path.startswith("text"):
        return "classification"
    if any(name.startswith("search") for name in params) or "search" in str(params.get("filter", "")):
        return "search"
    return "group" if "group_by" in params else "list"


@dataclass
class Api:
    client: httpx.Client
    key: str | None = None
    spent: float = 0.0
    calls: int = 0

    def get(self, path: str, params: dict | None = None) -> dict:
        return self.call("GET", path, params)

    def post(self, path: str, body: dict, params: dict | None = None) -> dict:
        return self.call("POST", path, params, body)

    def call(self, method: str, path: str, params: dict | None = None, body: dict | None = None) -> dict:
        query = {**(params or {}), **({"api_key": self.key} if self.key else {})}
        start = time.perf_counter()
        for attempt in range(ATTEMPTS):
            try:
                response = self.client.request(method, f"{BASE}/{path}", params=query, json=body)
            except httpx.TransportError as error:
                if attempt == ATTEMPTS - 1:
                    raise network_failed("OpenAlex", error) from error
            else:
                if response.status_code not in RETRY_STATUS or attempt == ATTEMPTS - 1:
                    raise_for("OpenAlex", "OPENALEX_API_KEY", response)
                    data: dict = response.json()
                    cost = float(data.get("meta", {}).get("cost_usd") or 0)
                    self.calls += 1
                    self.spent += cost
                    log_event("openalex.call", {"kind": kind_of(method, path, params or {}), "cost_usd": cost},
                              time.perf_counter() - start, path=path)
                    return data
                wait = response.headers.get("Retry-After", "")
                if wait.isdigit():
                    time.sleep(min(int(wait), 60))
                    continue
            time.sleep(2 ** attempt)
        raise RuntimeError("unreachable")

    def every(self, path: str, params: dict | None = None, per_page: int = 100) -> Iterator[dict]:
        """All results of a list, page by page with the cursor."""
        cursor = "*"
        while cursor:
            data = self.get(path, {**(params or {}), "per_page": per_page, "cursor": cursor})
            yield from data["results"]
            cursor = data["meta"].get("next_cursor")


def short(openalex_id: str) -> str:
    """'https://openalex.org/T10017' -> 'T10017'; 'https://openalex.org/fields/17' -> 'fields/17'."""
    return openalex_id.removeprefix("https://openalex.org/")
