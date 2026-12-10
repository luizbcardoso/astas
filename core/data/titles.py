"""Sentence case for titles TEDE stores in capitals, with the terms of `config/title_case.yaml` restored."""
import re
from functools import cache
from pathlib import Path

import yaml

CONFIG = Path("config/title_case.yaml")


@cache
def load_terms(path: Path = CONFIG) -> tuple[str, ...]:
    terms: list[str] = yaml.safe_load(path.read_text(encoding="utf-8"))["terms"]
    return tuple(sorted(terms, key=len, reverse=True))


def sentence_case(title: str, terms: tuple[str, ...]) -> str:
    """A title wholly in capitals in sentence case; any other title unchanged."""
    if title != title.upper() or title == title.lower():
        return title
    text = title.lower()
    for term in terms:
        text = re.sub(rf"(?<!\w){re.escape(term.lower())}(?!\w)", term, text)
    first = re.search(r"\w", text)
    if first is None:
        return text
    return text[:first.start()] + text[first.start()].upper() + text[first.start() + 1:]
