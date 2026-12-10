"""Reads from the TEDE web interface that the cleaning needs as evidence: TEXT bitstreams (DSpace's text of the PDF)
and item pages. Answers are kept in `work.cache`, so a rerun gives the same evidence without the network; the key
carries the bitstream MD5, so a replaced file is read again.
"""
import time

import httpx
from sqlalchemy.orm import Session

from core.db.models import Cache

ITEM_FULL = "{base}/handle/{handle}?mode=full"


def transient(status: str) -> bool:
    return status.startswith("error:") or status.startswith("http_5")


class Tede:
    def __init__(self, session: Session, client: httpx.Client, base: str, pause: float = 0.2):
        self.session, self.client, self.base, self.pause = session, client, base.rstrip("/"), pause
        self.fetched = 0

    def _cached(self, key: str, kind: str, load) -> dict:
        row = self.session.get(Cache, key)
        if row is None:
            value = load()
            self.fetched += 1
            time.sleep(self.pause)
            if transient(value["status"]):  # a network error or 5xx is read again on the next run
                return dict(value)
            row = Cache(key=key, kind=kind, value=value)
            self.session.add(row)
            self.session.flush()
        return dict(row.value)

    def _get(self, url: str, headers: dict[str, str] | None = None) -> dict:
        try:
            response = self.client.get(url, headers=headers or {})
        except httpx.TransportError as error:
            return {"status": f"error:{type(error).__name__}", "text": None}
        if "login" in str(response.url):
            return {"status": "restricted", "text": None}
        if response.status_code not in (200, 206):
            return {"status": f"http_{response.status_code}", "text": None}
        response.encoding = "utf-8"
        return {"status": "ok", "text": response.text.replace("\x00", "")}  # jsonb cannot hold NUL

    def text(self, url: str, md5: str | None) -> dict:
        """The whole TEXT bitstream: {"status", "text"}."""
        return self._cached(f"text:{md5 or url}:{url}", "tede_text", lambda: self._get(url))

    def text_head(self, url: str, md5: str | None, size: int = 8000) -> dict:
        """The first bytes of the TEXT bitstream (the cover page), where the year is read."""
        return self._cached(f"head:{md5 or url}:{url}", "tede_text_head",
                            lambda: self._get(url, {"Range": f"bytes=0-{size}"}))

    def item_page(self, handle: str) -> dict:
        """The item page in full mode, which shows the catalogue values as the repository stores them."""
        url = ITEM_FULL.format(base=self.base, handle=handle)
        return self._cached(f"item:{handle}", "tede_item", lambda: self._get(url))
