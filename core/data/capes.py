"""Each work's research line as the CAPES catalogue of theses and dissertations records it
(`NM_LINHA_PESQUISA`, open data under CC-BY, one CSV per year, `config/capes.yaml`).

Each year's file (about 500 MB, every Brazilian program) is downloaded once, only the institution's rows are kept
in `media/capes/<year>.csv` (outside git, mounted in the workers) and the large file is deleted. The rows are
matched to the program's works by title (the deduplication rule: similarity ≥ 0.90, year within one) or by the
author with a looser title (≥ 0.60, for titles retyped in the catalogue), and stored as `paper_line` with source
`capes`. The program's lines are stored as `research_line`, the catalogue's "NÃO INFORMADO" included, so that the
works without a line are counted.
"""
import csv
import io
import re
import time
from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import yaml
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.data.clean import fold
from core.data.dedup import title_similarity
from core.data.people import person_key
from core.db.models import Authorship, Paper, PaperLine, Program, Researcher, ResearchLine
from core.log import log_event

CONFIG = Path("config/capes.yaml")
CACHE = Path("media/capes")
TITLE = 0.90
TITLE_WITH_AUTHOR = 0.60
KEEP = ("AN_BASE", "CD_PROGRAMA", "NM_PROGRAMA", "NM_PRODUCAO", "NM_DISCENTE", "DT_TITULACAO", "NM_GRAU_ACADEMICO",
        "NM_LINHA_PESQUISA", "NM_AREA_CONCENTRACAO", "NM_ORIENTADOR")
ATTEMPTS = 5
NOT_INFORMED = "NÃO INFORMADO"
# the 1987-2012 files name the same columns differently
ALIASES = {"AnoBase": "AN_BASE", "CodigoPrograma": "CD_PROGRAMA", "NomePrograma": "NM_PROGRAMA",
           "TituloTese": "NM_PRODUCAO", "Autor": "NM_DISCENTE", "DataDefesa": "DT_TITULACAO",
           "Nivel": "NM_GRAU_ACADEMICO", "LinhaPesquisa": "NM_LINHA_PESQUISA", "Orientador_1": "NM_ORIENTADOR"}


def load_config(path: Path = CONFIG) -> dict[str, Any]:
    config: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return config


def institution_rows(lines: Iterator[str], institution: str) -> Iterator[dict[str, str]]:
    """Rows of the institution's programs: a program code starts with the institution's code (2013-2016 files have
    no institution column)."""
    csv.field_size_limit(1 << 30)
    for row in csv.DictReader(lines, delimiter=";"):
        row = {ALIASES.get(key, key): value for key, value in row.items()}
        if (row.get("CD_PROGRAMA") or "").startswith(institution):
            yield {key: (row.get(key) or "").strip() for key in KEEP}


def year_of(row: dict[str, str]) -> int:
    found = re.search(r"(19|20)\d\d", row["DT_TITULACAO"])
    return int(found.group()) if found else int(row["AN_BASE"])


def download(http: httpx.Client, url: str, target: Path) -> None:
    """The server answers slowly or not at all at times, and ignores ranges, so each try starts again."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with http.stream("GET", url, follow_redirects=True) as response:
                response.raise_for_status()
                with target.open("wb") as file:
                    for chunk in response.iter_bytes(1 << 20):
                        file.write(chunk)
            return
        except httpx.HTTPError as error:
            log_event("capes.retry", {"attempt": attempt, "error": type(error).__name__})
            if attempt == ATTEMPTS:
                raise
            time.sleep(30 * attempt)


def year_rows(http: httpx.Client, year: int, url: str, institution: str, cache: Path = CACHE) -> list[dict[str, str]]:
    kept = cache / f"{year}.csv"
    if not kept.exists():
        cache.mkdir(parents=True, exist_ok=True)
        full = cache / f"{year}.full.csv"
        started = time.monotonic()
        download(http, url, full)
        with full.open(encoding="latin-1", newline="") as source:
            rows = list(institution_rows(source, institution))
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=KEEP, delimiter=";")
        writer.writeheader()
        writer.writerows(rows)
        partial = cache / f"{year}.part.csv"
        partial.write_text(buffer.getvalue(), encoding="utf-8")
        partial.replace(kept)
        log_event("capes.year", {"year": year, "rows": len(rows), "bytes": full.stat().st_size},
                  time.monotonic() - started)
        full.unlink()
    with kept.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter=";"))


def line_key(name: str) -> str:
    """The same line is written in capitals in some years and in sentence case, with or without a final stop,
    in others."""
    return fold(name)


def authors(session: Session, paper_ids: list[int]) -> dict[int, set[str]]:
    found: dict[int, set[str]] = defaultdict(set)
    for paper_id, name in session.execute(select(Authorship.paper_id, Researcher.name)
                                          .join(Researcher, Researcher.id == Authorship.researcher_id)
                                          .where(Authorship.role == "author", Authorship.paper_id.in_(paper_ids))):
        found[paper_id].add(person_key(name))
    return found


def match(rows: list[dict[str, str]], papers: list[Paper], names: dict[int, set[str]]
          ) -> list[tuple[Paper, dict[str, str], str, float]]:
    """Each catalogue row to at most one work and each work to at most one row, best similarity first."""
    candidates = []
    for index, row in enumerate(rows):
        title, author = fold(row["NM_PRODUCAO"]), person_key(row["NM_DISCENTE"])
        year = year_of(row)
        for paper in papers:
            similarity = title_similarity(title, fold(paper.title))
            same_author = bool(author) and author in names.get(paper.id, set())
            if similarity >= TITLE and (paper.year is None or abs(paper.year - year) <= 1):
                candidates.append((similarity, index, paper, "title"))
            elif same_author and similarity >= TITLE_WITH_AUTHOR:
                candidates.append((similarity, index, paper, "author"))
    used_rows: set[int] = set()
    used_papers: set[int] = set()
    matched = []
    for similarity, index, paper, how in sorted(candidates, key=lambda c: -c[0]):
        if index in used_rows or paper.id in used_papers:
            continue
        used_rows.add(index)
        used_papers.add(paper.id)
        matched.append((paper, rows[index], how, similarity))
    return matched


def store(session: Session, program: Program, rows: list[dict[str, str]]) -> dict[str, Any]:
    papers = list(session.scalars(select(Paper).where(Paper.program_id == program.id)))
    session.execute(delete(PaperLine).where(PaperLine.source == "capes",
                                            PaperLine.paper_id.in_([p.id for p in papers])))
    existing = {line_key(line.name): line
                for line in session.scalars(select(ResearchLine).where(ResearchLine.program_id == program.id))}
    years: dict[str, list[int]] = defaultdict(list)
    spellings: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        name = row["NM_LINHA_PESQUISA"] or NOT_INFORMED
        years[line_key(name)].append(int(row["AN_BASE"]))
        spellings[line_key(name)][name] += 1
    lines = {}
    for key, seen in years.items():
        name = NOT_INFORMED if key == line_key(NOT_INFORMED) else spellings[key].most_common(1)[0][0].rstrip(" .")
        line = existing.pop(key, None) or ResearchLine(program_id=program.id)
        line.name, line.first_year, line.last_year, line.works = name, min(seen), max(seen), len(seen)
        lines[key] = line
        session.add(line)
    for stale in existing.values():
        session.delete(stale)
    session.flush()
    matched = match(rows, papers, authors(session, [p.id for p in papers]))
    for paper, row, how, similarity in matched:
        line = lines[line_key(row["NM_LINHA_PESQUISA"] or NOT_INFORMED)]
        session.add(PaperLine(paper_id=paper.id, source="capes", line_id=line.id, score=round(similarity, 4),
                              detail={"match": how, "year": int(row["AN_BASE"]), "title": row["NM_PRODUCAO"],
                                      "degree": row["NM_GRAU_ACADEMICO"], "program_code": row["CD_PROGRAMA"]}))
    session.flush()
    return {"program": program.slug, "catalogue_rows": len(rows), "works": len(papers), "matched": len(matched),
            "by": {how: sum(m[2] == how for m in matched) for how in ("title", "author")},
            "lines": {name: line.works for name, line in lines.items()}}


def run(session: Session, http: httpx.Client, cache: Path = CACHE, config: dict[str, Any] | None = None
        ) -> dict[str, Any]:
    config = config or load_config()
    institution = str(config["institution"])
    rows: list[dict[str, str]] = []
    for resource in config["resources"]:
        rows += year_rows(http, int(resource["year"]), resource["url"], institution, cache)
    by_code: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_code[row["CD_PROGRAMA"]].append(row)
    programs = {p.collection: p for p in session.scalars(select(Program))}
    report = []
    for collection, codes in config["programs"].items():
        if collection in programs:
            report.append(store(session, programs[collection], [r for c in codes for r in by_code.get(c, [])]))
    mapped = {code for codes in config["programs"].values() for code in codes}
    return {"years": sorted({int(r["AN_BASE"]) for r in rows}), "rows": len(rows), "programs": report,
            "unmapped_codes": {code: len(found) for code, found in by_code.items() if code not in mapped}}
