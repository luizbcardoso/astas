"""Which of a work's PDFs is its final version.

Rules, in order: an embargoed file is never used; a file named as partial is a fallback; the only non-partial file
wins; among several non-partial files, the one with introduction and conclusion found and the most text; with only
partial files, the most complete partial and the work is `partial_only`. If another non-partial file has 15% more
text than the chosen one, the choice goes to review.
"""
import re
from dataclasses import dataclass

PARTIAL_NAME = re.compile(r"parcial|incomplet|(^|[_\W])vp([_\W]|$)", re.IGNORECASE)
FULL_NAME = re.compile(r"complet|final|definitiv|integral|sem.?ass|(^|[_\W])via?([_\W]|$)", re.IGNORECASE)
REVIEW_MARGIN = 1.15


def name_signal(name: str) -> str:
    if PARTIAL_NAME.search(name):
        return "partial"
    return "full" if FULL_NAME.search(name) else "neutral"


@dataclass
class Candidate:
    file_id: int
    name: str
    access_status: str
    sections_found: int = 0
    chars: int = 0

    @property
    def readable(self) -> bool:
        return self.access_status == "on_disk"

    @property
    def partial(self) -> bool:
        return name_signal(self.name) == "partial"


@dataclass
class Choice:
    file_id: int | None
    reason: str
    text_status: str
    needs_review: bool = False


def most_complete(candidates: list[Candidate]) -> Candidate:
    return max(candidates, key=lambda c: (c.sections_found, c.chars))


def choose(candidates: list[Candidate]) -> Choice:
    readable = [c for c in candidates if c.readable]
    full = [c for c in readable if not c.partial]
    partial = [c for c in readable if c.partial]
    if len(full) == 1:
        chosen, reason, status = full[0], "only_non_partial", "full"
    elif full:
        chosen, reason, status = most_complete(full), "most_complete_non_partial", "full"
    elif partial:
        blocked = any(not c.readable and not c.partial for c in candidates)
        chosen, status = most_complete(partial), "partial_only"
        reason = "partial_only_full_embargoed" if blocked else "partial_only"
    else:
        return Choice(None, "no_readable_pdf", "none")
    others = [c.chars for c in full if c is not chosen]
    return Choice(chosen.file_id, reason, status, bool(others) and max(others) > chosen.chars * REVIEW_MARGIN)
