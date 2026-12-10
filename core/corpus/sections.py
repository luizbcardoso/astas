"""The sections of a work, from its own structure.

Sources, most reliable first: the PDF outline, the printed table of contents, heading patterns; resumo and abstract
from the pages before the table of contents. Pages are 0-based inside this module and 1-based in its output.
"""
import re
from dataclasses import dataclass
from typing import NamedTuple

from core.corpus.text import (
    NUMBERING,
    PAGE_NUMBER,
    compact,
    kind_of,
    level_of,
    normalize,
    split_lines,
    strip_numbering,
)

MIN_OUTLINE_ENTRIES = 3
TOC_SEARCH_PAGES = 30  # the table of contents starts within the first 30 pages
TOC_MAX_PAGES = 6
TOC_MIN_LEADER_LINES = 2
TOC_MIN_ENTRIES = 3
TOC_MIN_ENTRY_SHARE = 0.4
TOC_MIN_BARE_NUMBERS = 5
FRONT_PAGES = 25  # resumo and abstract sit within the first 25 pages
FRONT_TOP_LINES = 6  # ... at the top of their page
PATTERN_MAX_CHARS = 80
CHAPTER_LINE = re.compile(r"^\s*[0-9]{1,2}\s*[.)\-–]?\s*[A-ZÀ-Ý][A-ZÀ-Ý ,:;()\-–/]{3,}$")
LEADER = re.compile(r"(\.{3,}|…{2,}|_{3,}|(\. ){3,})")
LETTERS = re.compile(r"[A-Za-zÀ-ÿ]")
TOC_TITLE = re.compile(r"^\s*(SUMARIO|INDICE|CONTENTS|TABLE OF CONTENTS)\s*$")
TOC_ENTRY = re.compile(r"^(?P<title>.+?)\s*(\.{2,}|…+|_{2,}|(\. ){2,}|\s{2,}|\s)\s*(?P<page>[0-9]{1,3})\s*$")
FRONT_ENTRY = re.compile(r"(\.{2,}|…+|_{2,}|(\. ){2,})\s*[ivxlc]{1,6}\s*$", re.IGNORECASE)  # "RESUMO ...... ix"
ROMAN_LINE = re.compile(r"^\s*[ivxlc]{1,6}\s*$", re.IGNORECASE)  # a front-matter page number on its own line
TOC_ENTRY_GLUED = re.compile(r"^(?P<title>.*[A-Za-zÀ-ÿ)])(?P<page>[0-9]{1,3})\s*$")  # "1.1 JUSTIFICATIVA23"
SPLIT_LABEL = re.compile(r"^\s*((CAP[IÍ]TULO|CHAPTER)\s+[0-9IVX]+|[0-9]{1,2}\.?)\s*$", re.IGNORECASE)
COVER_PAGE_CHARS = 150  # a page this short holding only a title is a chapter cover
HEADING_MAX_CHARS = 120
CLOSING_HEADING_MAX_CHARS = 60
CLOSING_KINDS = ("references", "appendix")
CHAPTER_KINDS = ("introduction", "methods", "results", "articles", "conclusion", "references")
ENDING_KINDS = ("references", "conclusion", "methods", "results", "articles")
UNPLACED_KINDS = ("resumo", "abstract", "introduction", "objectives", "conclusion")  # never placed by page alone
SECTION_KINDS = ("resumo", "abstract", "introduction", "objectives", "methods", "results", "articles", "conclusion",
                 "references")


# Automatic size check (characters): outside the range a section goes to review as `out_of_range`.
SIZE_RANGES = {"introduction": (1_500, 40_000), "conclusion": (300, 20_000)}
OMITTED_MAX_CHARS = 200  # a heading with (almost) no text after it: the pages were left blank, as in partial versions


class Heading(NamedTuple):
    title: str
    page: int
    line: int


@dataclass
class Section:
    kind: str
    title: str
    first_page: int
    last_page: int
    method: str
    text: str
    start_line: int = 0

    @property
    def status(self) -> str:
        if len(self.text) < OMITTED_MAX_CHARS:
            return "omitted"
        low, high = SIZE_RANGES.get(self.kind, (0, None))
        return "out_of_range" if len(self.text) < low or (high is not None and len(self.text) > high) else "found"


def heading_matches(candidate: str, title: str) -> bool:
    if LEADER.search(candidate):
        return False
    target, clean = strip_numbering(normalize(title)), strip_numbering(normalize(candidate))
    if compact(candidate) == compact(title) or clean == target:
        return True
    return clean.startswith(target + " ") and len(candidate) < len(target) + 12


def find_heading(texts: list[str], title: str, first_page: int, expected: int | None = None) -> tuple[int, int] | None:
    """(page, line) where the heading ends, searching near `expected` first. A heading split over two lines
    ("CAPÍTULO 1" / "Introdução") ends on the second; a chapter cover page is used only if nothing else is found."""
    if len(strip_numbering(normalize(title))) < 4:
        return None
    pages = sorted(range(first_page, len(texts)), key=lambda page: abs(page - expected) if expected is not None else 0)
    cover = None
    for page in pages:
        lines = split_lines(texts[page])
        if len(texts[page].strip()) < COVER_PAGE_CHARS:
            if cover is None and any(compact(line) == compact(title) for line in lines):
                cover = (page, 0)
            continue
        for position, line in enumerate(lines):
            if len(line) > HEADING_MAX_CHARS:
                continue
            if heading_matches(line, title):
                return page, position
            if SPLIT_LABEL.match(line) and position + 1 < len(lines) \
                    and heading_matches(f"{line} {lines[position + 1]}", title):
                return page, position + 1
    return cover


def body(texts: list[str], start: tuple[int, int], end: tuple[int, int | None]) -> list[tuple[int, str]]:
    """(page, line) pairs after the heading at `start` and before `end`, without bare page numbers."""
    tagged: list[tuple[int, str]] = []
    for page in range(start[0], end[0] + 1):
        lines = split_lines(texts[page])
        begin = start[1] + 1 if page == start[0] else 0
        stop = end[1] if page == end[0] and end[1] is not None else len(lines)
        tagged.extend((page, line) for line in lines[begin:stop] if not PAGE_NUMBER.match(line))
    return tagged


def closed_early(tagged: list[tuple[int, str]], kind: str) -> list[tuple[int, str]]:
    """A references or appendix heading inside a section closes it, even when the structure missed it."""
    if kind in CLOSING_KINDS:
        return tagged
    for index in range(3, len(tagged)):
        line = tagged[index][1]
        if len(line) < CLOSING_HEADING_MAX_CHARS and kind_of(line) in CLOSING_KINDS:
            return tagged[:index]
    return tagged


def general_conclusion(located: list[Heading]) -> int | None:
    """The top-level conclusion wins: "5 CONCLUSÕES" over "5.10 Conclusões específicas"."""
    chosen = None
    for index, heading in enumerate(located):
        if kind_of(heading.title) == "conclusion" and (
                chosen is None or level_of(heading.title) <= level_of(located[chosen].title)):
            chosen = index
    return chosen


def cut(texts: list[str], located: list[Heading], method: str) -> dict[str, Section]:
    """Each kind's first heading runs to the next heading of the same or a higher level, or of an ending kind."""
    located = sorted(located, key=lambda heading: (heading.page, heading.line))
    conclusion = general_conclusion(located)
    sections: dict[str, Section] = {}
    for index, heading in enumerate(located):
        kind = kind_of(heading.title)
        if not kind or kind in sections or (kind == "conclusion" and index != conclusion):
            continue
        level = level_of(heading.title)
        end: tuple[int, int | None] = (len(texts) - 1, None)
        for following in located[index + 1:]:
            if following.page == heading.page and following.line <= heading.line:
                continue
            if level_of(following.title) <= level or kind_of(following.title) in ENDING_KINDS:
                end = (following.page, following.line)
                break
        tagged = closed_early(body(texts, (heading.page, heading.line), end), kind)
        sections[kind] = Section(kind, heading.title, heading.page + 1, (tagged[-1][0] if tagged else heading.page) + 1,
                                 method, "\n".join(line for _, line in tagged).strip(), heading.line)
    return sections


def from_outline(texts: list[str], outline: list[list]) -> dict[str, Section]:
    """PDF bookmarks give each title and its page; the heading line is searched from one page before."""
    located = []
    for _level, title, page in outline:
        if page <= 0:
            continue
        hit = find_heading(texts, title, max(page - 2, 0), page - 1)
        located.append(Heading(title, *hit) if hit else Heading(title, page - 1, 0))
    return cut(texts, located, "outline")


# ---------- printed table of contents ----------

def parse_toc_page(lines: list[str]) -> list[tuple[str, int]]:
    """(title, printed page) entries; a title whose page number sits on the next line is joined to it."""
    entries = []
    buffer = ""
    for line in lines:
        if FRONT_ENTRY.search(line) or (buffer and ROMAN_LINE.match(line)):
            buffer = ""  # a complete front-matter entry with a roman page: never a title to continue
            continue
        if buffer and (PAGE_NUMBER.match(line) or not re.search(r"\d\s*$", buffer)):
            candidate = f"{buffer} {line}"
        else:
            candidate = line
        buffer = ""
        match = TOC_ENTRY.match(candidate) or TOC_ENTRY_GLUED.match(candidate)
        if match and LETTERS.search(match.group("title")):
            entries.append((LEADER.sub("", match.group("title")).strip(" .…_"), int(match.group("page"))))
        elif not PAGE_NUMBER.match(line) and (LEADER.search(line) or NUMBERING.match(line)):
            buffer = line
    return entries


def looks_like_toc_page(lines: list[str]) -> bool:
    leaders = sum(1 for line in lines if LEADER.search(line))
    bare_numbers = sum(1 for line in lines if PAGE_NUMBER.match(line))
    return leaders >= TOC_MIN_LEADER_LINES or bare_numbers >= TOC_MIN_BARE_NUMBERS


def toc_entries(texts: list[str]) -> tuple[list[tuple[str, int]], int | None]:
    """Entries of the printed table of contents ("SUMÁRIO", "ÍNDICE", "CONTENTS") and the index of its last page."""
    start = next((index for index, text in enumerate(texts[:TOC_SEARCH_PAGES])
                  if any(TOC_TITLE.match(normalize(line)) for line in split_lines(text))), None)
    if start is None:
        return [], None
    entries: list[tuple[str, int]] = []
    end = start
    for index in range(start, min(start + TOC_MAX_PAGES, len(texts))):
        lines = split_lines(texts[index])
        found = parse_toc_page(lines)
        leaders = sum(1 for line in lines if LEADER.search(line))
        continues = leaders >= TOC_MIN_LEADER_LINES or (
            len(found) >= TOC_MIN_ENTRIES and len(found) / max(len(lines), 1) >= TOC_MIN_ENTRY_SHARE)
        if index > start and not continues:
            break
        entries.extend(found)
        end = index
    return entries, end


def from_toc(texts: list[str], entries: list[tuple[str, int]], toc_end: int) -> dict[str, Section]:
    """Each title is searched in the body near its printed page plus the offset learnt so far. Titles not found
    still close the previous section, at their printed page plus the median offset."""
    located: list[Heading] = []
    offsets: list[int] = []
    missing: list[tuple[str, int]] = []
    for title, printed in entries:
        hit = find_heading(texts, title, toc_end + 1, printed + offsets[-1] if offsets else None)
        if hit:
            offsets.append(hit[0] - printed)
            located.append(Heading(title, *hit))
        else:
            missing.append((title, printed))
    if offsets:
        offset = sorted(offsets)[len(offsets) // 2]
        for title, printed in missing:
            target = printed + offset
            if toc_end < target < len(texts) and kind_of(title) not in UNPLACED_KINDS:
                located.append(Heading(title, target, 0))
    return cut(texts, located, "toc")


# ---------- heading patterns and front matter ----------

def chapter_headings(texts: list[str], first_page: int) -> list[Heading]:
    """Short, uppercase, top-level numbered lines ("2 REVISÃO BIBLIOGRÁFICA"): chapter limits of any kind."""
    found = []
    for page in range(first_page, len(texts)):
        lines = split_lines(texts[page])
        if looks_like_toc_page(lines):
            continue
        found += [Heading(line, page, position) for position, line in enumerate(lines)
                  if len(line) <= PATTERN_MAX_CHARS and CHAPTER_LINE.match(line) and not LEADER.search(line)]
    return found


def from_patterns(texts: list[str], first_page: int) -> dict[str, Section]:
    """Short lines naming a section kind that are numbered, uppercase or alone at the top of a page."""
    located = []
    seen = set()
    for page in range(first_page, len(texts)):
        lines = split_lines(texts[page])
        if looks_like_toc_page(lines):
            continue
        for position, line in enumerate(lines):
            if LEADER.search(line) or len(line) > PATTERN_MAX_CHARS:
                continue
            kind = kind_of(line)
            numbered = NUMBERING.match(normalize(line)) is not None
            alone = position < FRONT_TOP_LINES and normalize(line) == strip_numbering(normalize(line))
            if kind and (numbered or alone or line.isupper()) and (kind not in seen or kind == "articles"):
                seen.add(kind)
                located.append(Heading(line, page, position))
    known = {(heading.page, heading.line) for heading in located}
    limits = [heading for heading in chapter_headings(texts, first_page) if (heading.page, heading.line) not in known]
    return cut(texts, located + limits, "pattern")


def front_matter(texts: list[str]) -> dict[str, Section]:
    """Resumo and abstract come before the table of contents and are usually not listed in it."""
    found: dict[str, Section] = {}
    for page, text in enumerate(texts[:FRONT_PAGES]):
        lines = split_lines(text)
        for position, line in enumerate(lines[:FRONT_TOP_LINES]):
            kind = kind_of(line)
            if kind in ("resumo", "abstract") and kind not in found and compact(line) in ("RESUMO", "ABSTRACT"):
                found[kind] = Section(kind, line, page + 1, page + 1, "front", "\n".join(lines[position + 1:]),
                                      position)
    return found


def trim_by_neighbours(sections: dict[str, Section], texts: list[str], limits: list[Heading]) -> None:
    """A chapter never runs past the next chapter heading, whatever method found it."""
    marks = sorted({(s.first_page - 1, s.start_line) for s in sections.values() if s.kind in CHAPTER_KINDS}
                   | {(heading.page, heading.line) for heading in limits})
    for section in sections.values():
        if section.kind not in CHAPTER_KINDS:
            continue
        start = (section.first_page - 1, section.start_line)
        later = [mark for mark in marks if mark > start]
        if not later or later[0][0] > section.last_page - 1:
            continue
        tagged = body(texts, start, later[0])
        trimmed = "\n".join(line for _, line in tagged).strip()
        if len(trimmed) < len(section.text):
            section.text, section.last_page = trimmed, (tagged[-1][0] if tagged else start[0]) + 1


def extract(texts: list[str], outline: list[list]) -> dict[str, Section]:
    sections = front_matter(texts)
    if len(outline) >= MIN_OUTLINE_ENTRIES:
        for kind, section in from_outline(texts, outline).items():
            sections.setdefault(kind, section)
    entries, toc_end = toc_entries(texts)
    if entries and toc_end is not None:
        for kind, section in from_toc(texts, entries, toc_end).items():
            sections.setdefault(kind, section)
    first_body = toc_end + 1 if toc_end is not None else 0
    for kind, section in from_patterns(texts, first_body).items():
        sections.setdefault(kind, section)
    trim_by_neighbours(sections, texts, chapter_headings(texts, first_body))
    return {kind: section for kind, section in sections.items() if kind in SECTION_KINDS}
