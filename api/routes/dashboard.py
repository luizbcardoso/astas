"""Public dashboard data per program, read from the live snapshot in `pub`.

Same rules as `public.py`: no session, no cookies, `no-cache` with an ETag tied to the snapshot, anonymous logs.
Every number shown on the dashboard is computed here from `pub`; nothing runs a model at visit time.
"""
import copy
import hashlib
import re
import threading
import time
from collections import Counter, OrderedDict, defaultdict
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import Field
from sqlalchemy import Select, and_, case, func, literal, or_, select, text

from api.deps import Db
from api.routes.public import live_programs, not_modified, one_per_slug
from core.db.models import (
    PubAuthorship,
    PubFacet,
    PubLiteratureItem,
    PubMetric,
    PubOpenAlexTopic,
    PubOpenAlexTrend,
    PubPaper,
    PubPaperLine,
    PubPaperOpenAlexTopic,
    PubPaperProjection,
    PubPaperSdg,
    PubPaperTopic,
    PubProgram,
    PubRelatedWork,
    PubResearcher,
    PubResearchLine,
    PubSdg,
    PubSnapshot,
    PubTopic,
)
from core.log import log_event

routes = APIRouter(prefix="/api/public/programs/{slug}")
PAGE_SIZE = 10
KEYWORDS = 45
LITERATURE = 5
SHORT_STOP = {"the", "and", "for", "with", "from", "das", "dos", "que", "com", "para", "por", "uma", "nas", "nos"}
# Three periods of the program's history, about six years each
PERIODS = (("2008–2014", 2008, 2014), ("2015–2020", 2015, 2020), ("2021–2026", 2021, 2026))
SDG_MIN = 0.5  # only scores of at least 0.5 are shown
AREAS = {"Physical Sciences": "physical_sciences", "Life Sciences": "life_sciences",
         "Health Sciences": "health_sciences", "Social Sciences": "social_sciences"}


class Live:
    """The live snapshot of one program; every query below is filtered by it."""

    def __init__(self, db, slug: str):
        rows = one_per_slug(list(db.execute(live_programs().where(PubProgram.slug == slug)).mappings()))
        if not rows:
            raise HTTPException(404, detail="program_not_found")
        self.db = db
        self.program_id = rows[0]["id"]
        self.snapshot = rows[0]["snapshot_id"]

    def all(self, query: Select) -> list[dict[str, Any]]:
        return [dict(row) for row in self.db.execute(query).mappings()]


def public_id(handle: str) -> int:
    """A work's public id is the last number of its handle (`1000` of `UFN-BDTD/1000`)."""
    return int(handle.rsplit("/", 1)[-1])


def by_public_id(number: int):
    """The same rule as `public_id`: the handle ends in `/<number>`."""
    return PubPaper.handle.endswith(f"/{number}", autoescape=True)


AI_LABELS = ("llm",)  # labels written by the LLM and not edited by a person


def public_label(label: dict[str, Any] | None) -> dict[str, Any]:
    """Only the two languages and whether the text is the LLM's (the "gerado por IA" badge); the rest is internal."""
    label = label or {}
    return {"pt": label.get("pt"), "en": label.get("en"), "ai": label.get("source", "llm") in AI_LABELS}


def period_of(year: int | None) -> str | None:
    if year is None:
        return None
    return next((name for name, first, last in PERIODS if first <= year <= last), None)


CACHE_SIZE = 2048
_cache: OrderedDict[str, Any] = OrderedDict()
_lock = threading.Lock()


def cached(key: str, build) -> Any:
    """A published snapshot never changes, so an answer keyed by its snapshot id stays valid; a new snapshot gets new
    keys and the old ones age out (160 visitors at p95 under 1 s)."""
    with _lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    value = build()
    with _lock:
        _cache[key] = value
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    return value


def respond(live: Live, request: Request, response: Response, action: str, build, **metric) -> Any:
    start = time.perf_counter()
    tag = f"{action}-{live.snapshot}-{request.url.path}?{request.url.query}"
    if not_modified(request, response, hashlib.sha256(tag.encode()).hexdigest()[:32]):
        log_event(f"public.{action}", {**metric, "not_modified": 1}, time.perf_counter() - start)
        return Response(status_code=304, headers=dict(response.headers))
    body = cached(tag, build)
    log_event(f"public.{action}", metric, time.perf_counter() - start)
    return body


# ---------- shared pieces ----------

def topics_with_counts(live: Live) -> list[dict[str, Any]]:
    """Topics with size, doctorate count, area (most frequent OpenAlex domain) and series by period."""
    return copy.deepcopy(cached(f"topics-{live.snapshot}", lambda: count_topics(live)))


def count_topics(live: Live) -> list[dict[str, Any]]:
    s = live.snapshot
    topics = live.all(select(PubTopic.id, PubTopic.code, PubTopic.label, PubTopic.terms)
                      .where(PubTopic.snapshot_id == s).order_by(PubTopic.code))
    papers = live.all(
        select(PubPaperTopic.topic_id, PubPaper.year, PubPaper.degree, PubOpenAlexTopic.parent_id.label("subfield"))
        .join(PubPaper, and_(PubPaper.id == PubPaperTopic.paper_id, PubPaper.snapshot_id == s))
        .outerjoin(PubPaperOpenAlexTopic, and_(PubPaperOpenAlexTopic.paper_id == PubPaper.id,
                                               PubPaperOpenAlexTopic.snapshot_id == s,
                                               PubPaperOpenAlexTopic.rank == 1))
        .outerjoin(PubOpenAlexTopic, and_(PubOpenAlexTopic.id == PubPaperOpenAlexTopic.openalex_topic_id,
                                          PubOpenAlexTopic.snapshot_id == s))
        .where(PubPaperTopic.snapshot_id == s, PubPaperTopic.is_primary)
    )
    domains = domain_of_subfields(live)
    per_period = Counter(period_of(row["year"]) for row in papers)
    grouped: dict[int, list[dict]] = defaultdict(list)
    for row in papers:
        grouped[row["topic_id"]].append(row)
    result = []
    for topic in topics:
        rows = grouped[topic["id"]]
        counts = Counter(period_of(row["year"]) for row in rows)
        area = Counter(domains.get(row["subfield"]) for row in rows if row["subfield"]).most_common(1)
        result.append({
            "code": topic["code"],
            "label": public_label(topic["label"]),
            "terms": topic["terms"][:10],
            "works": len(rows),
            "doctorate": sum(row["degree"] == "doctorate" for row in rows),
            "area": AREAS.get(area[0][0] or "") if area else None,
            "periods": [{"period": name, "works": counts[name],
                         "share": round(counts[name] / per_period[name], 4) if per_period[name] else 0.0}
                        for name, *_ in PERIODS],
        })
    return sorted(result, key=lambda topic: (-topic["works"], topic["code"]))


def domain_of_subfields(live: Live) -> dict[str, str]:
    """Subfield id -> domain name, walking the stored OpenAlex hierarchy."""
    nodes = {row["id"]: row for row in live.all(
        select(PubOpenAlexTopic.id, PubOpenAlexTopic.level, PubOpenAlexTopic.name, PubOpenAlexTopic.parent_id)
        .where(PubOpenAlexTopic.snapshot_id == live.snapshot))}
    result = {}
    for node in nodes.values():
        if node["level"] != "subfield":
            continue
        current = node
        while current["parent_id"]:
            current = nodes[current["parent_id"]]
        result[node["id"]] = current["name"]
    return result


def openalex_paths(live: Live, paper_ids: list[int] | None = None) -> dict[int, list[str]]:
    """Paper id -> [domain, field, subfield, topic] names of its first OpenAlex topic."""
    s = live.snapshot
    nodes = {row["id"]: row for row in live.all(
        select(PubOpenAlexTopic.id, PubOpenAlexTopic.name, PubOpenAlexTopic.parent_id)
        .where(PubOpenAlexTopic.snapshot_id == s))}
    query = select(PubPaperOpenAlexTopic.paper_id, PubPaperOpenAlexTopic.openalex_topic_id).where(
        PubPaperOpenAlexTopic.snapshot_id == s, PubPaperOpenAlexTopic.rank == 1)
    if paper_ids is not None:
        query = query.where(PubPaperOpenAlexTopic.paper_id.in_(paper_ids))
    paths = {}
    for row in live.all(query):
        path: list[str] = []
        current = nodes.get(row["openalex_topic_id"])
        while current:
            path.insert(0, current["name"])
            current = nodes.get(current["parent_id"]) if current["parent_id"] else None
        paths[row["paper_id"]] = path
    return paths


def people(live: Live, paper_ids: list[int], roles: tuple[str, ...] = ("author",)) -> dict[int, dict[str, list]]:
    s = live.snapshot
    rows = live.all(
        select(PubAuthorship.paper_id, PubAuthorship.role, PubResearcher.name)
        .join(PubResearcher, and_(PubResearcher.id == PubAuthorship.researcher_id, PubResearcher.snapshot_id == s))
        .where(PubAuthorship.snapshot_id == s, PubAuthorship.paper_id.in_(paper_ids), PubAuthorship.role.in_(roles))
        .order_by(PubAuthorship.paper_id, PubAuthorship.role, PubAuthorship.position)
    )
    result: dict[int, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        result[row["paper_id"]][row["role"]].append(row["name"])
    return result


# sentence case for titles stored in capitals
SHOWN_TITLE = func.coalesce(PubPaper.title_display, PubPaper.title).label("title")


def card_query(live: Live) -> Select:
    s = live.snapshot
    return (
        select(PubPaper.id, PubPaper.handle, SHOWN_TITLE, PubPaper.title_en, PubPaper.year, PubPaper.degree,
               PubTopic.code.label("topic_code"), PubTopic.label.label("topic_label"))
        .outerjoin(PubPaperTopic, and_(PubPaperTopic.paper_id == PubPaper.id, PubPaperTopic.snapshot_id == s,
                                       PubPaperTopic.is_primary))
        .outerjoin(PubTopic, and_(PubTopic.id == PubPaperTopic.topic_id, PubTopic.snapshot_id == s))
        .where(PubPaper.snapshot_id == s)
    )


def cards(live: Live, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A work in a list; its topic carries the topic's area, the colour cue every topic mention uses."""
    authors = people(live, [row["id"] for row in rows])
    areas = {topic["code"]: topic["area"] for topic in topics_with_counts(live)}
    return [{
        "id": public_id(row["handle"]), "title": row["title"], "title_en": row["title_en"], "year": row["year"],
        "degree": row["degree"], "author": ", ".join(authors[row["id"]]["author"]),
        "topic": {"code": row["topic_code"], "label": public_label(row["topic_label"]),
                  "area": areas.get(row["topic_code"])} if row["topic_code"] else None,
    } for row in rows]


WORD = ("asciiword", "word", "numword", "asciihword", "hword", "numhword", "hword_asciipart", "hword_part",
        "int", "uint", "float")
STEM_MIN = 5  # a shorter stem ("prat" of "prata") would also match unrelated words ("prática")


def search_terms(db, q: str) -> list[tuple[str, list[str]]]:
    """The words of `q` that are not stop words in Portuguese or English (PostgreSQL's own lists, through
    `ts_debug`), each with the forms it may match: the word itself and its Portuguese and English stems when long."""
    found: dict[int, dict[str, Any]] = {}
    for config in ("portuguese", "english"):
        rows = db.execute(text("SELECT alias, token, lexemes FROM ts_debug(CAST(:config AS regconfig), :q)"),
                          {"config": config, "q": q}).all()
        for position, (alias, token, lexemes) in enumerate(rows):
            if alias not in WORD:
                continue
            entry = found.setdefault(position, {"token": token.lower(), "stop": False, "stems": set()})
            entry["stop"] = entry["stop"] or lexemes == []
            entry["stems"].update(stem for stem in lexemes or [] if len(stem) >= STEM_MIN)
    terms = [(entry["token"], sorted({entry["token"], *entry["stems"]})) for _, entry in sorted(found.items())
             if not entry["stop"] and len(entry["token"]) >= 2]
    return terms or ([(q.strip().lower(), [q.strip().lower()])] if q.strip() else [])


def text_match(forms: list[str]):
    """Accent- and case-insensitive match of any form on titles, abstracts, keywords (PT and EN) and names."""
    s = PubPaper.snapshot_id
    names = (select(func.string_agg(PubResearcher.name, " "))
             .join(PubAuthorship, and_(PubAuthorship.researcher_id == PubResearcher.id,
                                       PubAuthorship.snapshot_id == PubResearcher.snapshot_id))
             .where(PubAuthorship.paper_id == PubPaper.id, PubAuthorship.snapshot_id == s)
             .scalar_subquery())
    keywords = func.array_to_string(PubPaper.keywords_pt, " ") + " " + func.array_to_string(PubPaper.keywords_en, " ")
    columns = (PubPaper.title, PubPaper.title_en, PubPaper.abstract_pt, PubPaper.abstract_en, keywords, names)
    patterns = [func.unaccent(f"%{like_escape(form)}%") for form in forms]
    return or_(*(func.unaccent(func.coalesce(column, "")).ilike(pattern, escape="\\")
                 for pattern in patterns for column in columns))


def like_escape(value: str) -> str:
    """`%` and `_` typed by a visitor are letters, not wildcards."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def sdg_names(live: Live) -> dict[int, dict[str, Any]]:
    return {row["id"]: row for row in live.all(select(PubSdg.id, PubSdg.name, PubSdg.short, PubSdg.color)
                                               .where(PubSdg.snapshot_id == live.snapshot))}


def sdg_counts(live: Live, paper_ids: list[int] | None = None) -> list[dict[str, Any]]:
    """Works per SDG with a score of at least SDG_MIN, most works first."""
    query = select(PubPaperSdg.sdg_id, func.count()).where(
        PubPaperSdg.snapshot_id == live.snapshot, PubPaperSdg.score >= SDG_MIN).group_by(PubPaperSdg.sdg_id)
    if paper_ids is not None:
        query = query.where(PubPaperSdg.paper_id.in_(paper_ids))
    names = sdg_names(live)
    counts = live.db.execute(query).all()
    return [{**names[sdg], "works": count} for sdg, count in sorted(counts, key=lambda row: (-row[1], row[0]))
            if sdg in names]


def sdgs_of(live: Live, paper_id: int) -> list[dict[str, Any]]:
    names = sdg_names(live)
    rows = live.all(select(PubPaperSdg.sdg_id, PubPaperSdg.score).where(
        PubPaperSdg.snapshot_id == live.snapshot, PubPaperSdg.paper_id == paper_id, PubPaperSdg.score >= SDG_MIN)
        .order_by(PubPaperSdg.score.desc()))
    return [{**names[row["sdg_id"]], "score": round(row["score"], 2)} for row in rows if row["sdg_id"] in names]


def literature(live: Live, topic_id: int | None = None, paper_id: int | None = None) -> list[dict[str, Any]]:
    """Up to 5 related OpenAlex articles, chosen at generation; the reason keeps only what a reader needs."""
    column = PubLiteratureItem.topic_id if topic_id is not None else PubLiteratureItem.paper_id
    rows = live.all(select(PubLiteratureItem.openalex_work_id, PubLiteratureItem.title, PubLiteratureItem.year,
                           PubLiteratureItem.doi, PubLiteratureItem.venue, PubLiteratureItem.reason)
                    .where(PubLiteratureItem.snapshot_id == live.snapshot, column == (topic_id or paper_id))
                    .order_by(PubLiteratureItem.rank).limit(LITERATURE))
    return [{"id": row["openalex_work_id"], "title": row["title"].replace("\u2010", "-").replace("\u2011", "-"),
             "year": row["year"], "venue": row["venue"],
             "url": f"https://doi.org/{row['doi'].removeprefix('https://doi.org/')}" if row["doi"]
             else f"https://openalex.org/{row['openalex_work_id']}",
             "terms": [term for term in (row["reason"] or {}).get("shared_terms", [])
                       if len(term) > 2 and term not in SHORT_STOP][:4]}
            for row in rows]


def research_lines(live: Live) -> list[dict[str, Any]]:
    return live.all(select(PubResearchLine.id, PubResearchLine.label).where(
        PubResearchLine.snapshot_id == live.snapshot, PubResearchLine.program_id == live.program_id)
        .order_by(PubResearchLine.position))


def line_counts(live: Live, paper_ids: list[int] | None = None) -> dict[str, Any]:
    """Works per research line, the catalogue's line or else the LLM's (counted apart as `ai`), with each
    period's count; `none` the works the LLM placed in no line, `unknown` those with neither."""
    query = (select(PubPaper.id, PubPaper.year, PubPaperLine.line_id, PubPaperLine.source)
             .outerjoin(PubPaperLine, and_(PubPaperLine.paper_id == PubPaper.id,
                                           PubPaperLine.snapshot_id == live.snapshot))
             .where(PubPaper.snapshot_id == live.snapshot))
    if paper_ids is not None:
        query = query.where(PubPaper.id.in_(paper_ids))
    rows = live.all(query)
    periods = [name for name, *_ in PERIODS]

    def count(selected: list[dict[str, Any]]) -> dict[str, Any]:
        by_period = Counter(period_of(row["year"]) for row in selected)
        by_ai = Counter(period_of(row["year"]) for row in selected if row["source"] == "llm")
        return {"works": len(selected), "ai": sum(row["source"] == "llm" for row in selected),
                "periods": [by_period[name] for name in periods], "ai_periods": [by_ai[name] for name in periods]}

    lines = [{"id": line["id"], "label": line["label"], **count([r for r in rows if r["line_id"] == line["id"]])}
             for line in research_lines(live)]
    return {"lines": [line for line in lines if line["works"] or paper_ids is None],
            "none": count([r for r in rows if r["source"] == "llm" and r["line_id"] is None]),
            "unknown": sum(r["source"] is None for r in rows)}


def line_of(live: Live, paper_id: int) -> dict[str, Any] | None:
    row = live.db.execute(select(PubPaperLine.line_id, PubPaperLine.source).where(
        PubPaperLine.snapshot_id == live.snapshot, PubPaperLine.paper_id == paper_id)).one_or_none()
    if row is None:
        return None
    label = next((line["label"] for line in research_lines(live) if line["id"] == row.line_id), None)
    return {"id": row.line_id, "label": label, "ai": row.source == "llm"}


def slug_of(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def facet_counts(live: Live, paper_ids: list[int]) -> dict[str, list[dict[str, Any]]]:
    """"Do que tratam os trabalhos": works per main nanosystem and main application, the profile's classes."""
    rows = live.all(select(PubFacet.kind, PubFacet.value).where(
        PubFacet.snapshot_id == live.snapshot, PubFacet.paper_id.in_(paper_ids),
        PubFacet.kind.in_(("nanosystem", "application"))))
    counts: dict[str, Counter] = {"nanosystem": Counter(), "application": Counter()}
    for row in rows:
        counts[row["kind"]][row["value"].get("value")] += 1
    return {kind: [{"key": slug_of(value), "value": value, "works": n} for value, n in counter.most_common()
                   if value] for kind, counter in counts.items()}


def keyword_counts(live: Live, paper_ids: list[int]) -> dict[str, list[dict[str, Any]]]:
    rows = live.all(select(PubPaper.keywords_pt, PubPaper.keywords_en).where(
        PubPaper.snapshot_id == live.snapshot, PubPaper.id.in_(paper_ids)).order_by(PubPaper.id))
    result = {}
    for language in ("pt", "en"):
        counts: Counter = Counter()
        spellings: dict[str, Counter] = defaultdict(Counter)
        for row in rows:
            words = {word.casefold(): word for word in row[f"keywords_{language}"]}
            counts.update(words.keys())
            for key, word in words.items():
                spellings[key][word] += 1
        result[language] = [{"word": spellings[key].most_common(1)[0][0], "works": n}
                            for key, n in counts.most_common(KEYWORDS)]
    return result


def keywords_by_ai(live: Live, paper_ids: list[int]) -> dict[str, int]:
    """How many of the works have English keywords written by the AI (the word cloud in English says so)."""
    rows = live.all(select(PubPaper.provenance).where(PubPaper.snapshot_id == live.snapshot,
                                                      PubPaper.id.in_(paper_ids)))
    return {"en": sum(row["provenance"].get("keywords_en") == "ia" for row in rows)}


def footprint(live: Live, paper_ids: list[int]) -> list[str]:
    """The OpenAlex topics (rank 1) of at least 2 of the works, or the most frequent one (the trends' footprint)."""
    rows = live.db.scalars(select(PubPaperOpenAlexTopic.openalex_topic_id).where(
        PubPaperOpenAlexTopic.snapshot_id == live.snapshot, PubPaperOpenAlexTopic.rank == 1,
        PubPaperOpenAlexTopic.paper_id.in_(paper_ids)))
    counts = Counter(rows)
    return sorted(t for t, n in counts.items() if n >= 2) or [t for t, _ in counts.most_common(1)]


def topic_trend(live: Live, paper_ids: list[int], periods: list[dict[str, Any]]) -> dict[str, Any]:
    """The topic's share of the program's works per period against the share of its OpenAlex
    footprint among all articles and reviews of the world and of Brazil (the yearly series, 2008-2025)."""
    topics = footprint(live, paper_ids)
    rows = live.all(select(PubOpenAlexTrend.openalex_topic_id, PubOpenAlexTrend.scope, PubOpenAlexTrend.year,
                           PubOpenAlexTrend.count, PubOpenAlexTrend.share)
                    .where(PubOpenAlexTrend.snapshot_id == live.snapshot))
    totals: dict[tuple[str, int], float] = {}
    inside: Counter = Counter()
    for row in rows:
        if row["share"] > 0:
            totals[(row["scope"], row["year"])] = row["count"] / row["share"]
        if row["openalex_topic_id"] in topics:
            inside[(row["scope"], row["year"])] += row["count"]
    names = dict(live.db.execute(select(PubOpenAlexTopic.id, PubOpenAlexTopic.name).where(
        PubOpenAlexTopic.snapshot_id == live.snapshot, PubOpenAlexTopic.id.in_(topics))).all())
    result = []
    for local, (name, first, last) in zip(periods, PERIODS, strict=True):
        entry: dict[str, Any] = {"period": name, "program": local["share"]}
        for scope in ("world", "brazil"):
            years = range(first, last + 1)
            total = sum(totals.get((scope, y), 0) for y in years)
            entry[scope] = round(sum(inside[(scope, y)] for y in years) / total, 6) if total else None
        result.append(entry)
    return {"footprint": [{"id": t, "name": names.get(t, t)} for t in topics], "periods": result,
            "last_year": max((y for _, y in totals), default=None)}


# ---------- routes ----------

@routes.get("/overview", response_model=None)
def overview(slug: str, db: Db, request: Request, response: Response) -> Any:
    live = Live(db, slug)

    def build() -> dict[str, Any]:
        s = live.snapshot
        papers = live.all(select(PubPaper.id, PubPaper.year, PubPaper.degree, PubPaper.access_rights)
                          .where(PubPaper.snapshot_id == s))
        years = sorted(row["year"] for row in papers if row["year"] is not None)
        advisors = db.scalar(select(func.count(func.distinct(PubAuthorship.researcher_id)))
                             .where(PubAuthorship.snapshot_id == s, PubAuthorship.role == "advisor"))
        co_supervised = db.scalar(select(func.count(func.distinct(PubAuthorship.paper_id)))
                                  .where(PubAuthorship.snapshot_id == s, PubAuthorship.role == "co_advisor"))
        sdgs = sdg_counts(live)
        with_sdg = db.scalar(select(func.count(func.distinct(PubPaperSdg.paper_id))).where(
            PubPaperSdg.snapshot_id == s, PubPaperSdg.score >= SDG_MIN))
        per_year: dict[int, Counter] = defaultdict(Counter)
        for row in papers:
            if row["year"] is not None:
                per_year[row["year"]][row["degree"]] += 1
        topics = topics_with_counts(live)
        changes = sorted(({"code": t["code"], "label": t["label"], "area": t["area"],
                           "first": t["periods"][0]["share"], "last": t["periods"][-1]["share"]} for t in topics),
                         key=lambda t: t["last"] - t["first"])
        return {
            "stats": {"works": len(papers), "master": sum(r["degree"] == "master" for r in papers),
                      "doctorate": sum(r["degree"] == "doctorate" for r in papers),
                      "first_year": years[0] if years else None, "last_year": years[-1] if years else None,
                      "advisors": advisors, "without_year": len(papers) - len(years),
                      "co_supervised": co_supervised, "open_access": sum(r["access_rights"] == "open" for r in papers),
                      "with_sdg": with_sdg},
            "per_year": [{"year": year, "master": per_year[year]["master"],
                          "doctorate": per_year[year]["doctorate"]}
                         for year in range(years[0], years[-1] + 1)] if years else [],
            "periods": [name for name, *_ in PERIODS],
            "topics": topics,
            "grew": list(reversed(changes[-2:])),
            "shrank": changes[:2],
            "sdgs": sdgs,
            "lines": line_counts(live),
        }

    return respond(live, request, response, "overview", build)


@routes.get("/topics", response_model=None)
def topics(slug: str, db: Db, request: Request, response: Response) -> Any:
    live = Live(db, slug)
    return respond(live, request, response, "topics",
                   lambda: {"periods": [name for name, *_ in PERIODS], "topics": topics_with_counts(live)})


@routes.get("/map", response_model=None)
def work_map(slug: str, db: Db, request: Request, response: Response) -> Any:
    """The run's 2D map of the works, each with its primary topic and its own OpenAlex domain."""
    live = Live(db, slug)

    def build() -> dict[str, Any]:
        s = live.snapshot
        rows = live.all(
            select(PubPaper.id, PubPaper.handle, PubPaperProjection.x, PubPaperProjection.y,
                   PubTopic.code.label("code"))
            .join(PubPaperProjection, and_(PubPaperProjection.paper_id == PubPaper.id,
                                           PubPaperProjection.snapshot_id == s))
            .outerjoin(PubPaperTopic, and_(PubPaperTopic.paper_id == PubPaper.id, PubPaperTopic.snapshot_id == s,
                                           PubPaperTopic.is_primary))
            .outerjoin(PubTopic, and_(PubTopic.id == PubPaperTopic.topic_id, PubTopic.snapshot_id == s))
            .where(PubPaper.snapshot_id == s).order_by(PubPaper.id))
        paths = openalex_paths(live, [row["id"] for row in rows])
        return {"works": live.db.scalar(select(func.count()).select_from(PubPaper).where(PubPaper.snapshot_id == s)),
                "points": [{"id": public_id(row["handle"]), "x": round(row["x"], 4), "y": round(row["y"], 4),
                            "code": row["code"], "area": AREAS.get(paths[row["id"]][0]) if row["id"] in paths else None}
                           for row in rows]}

    return respond(live, request, response, "map", build)


@routes.get("/topics/{code}", response_model=None)
def topic(slug: str, code: str, db: Db, request: Request, response: Response,
          page: Annotated[int, Query(ge=1)] = 1) -> Any:
    live = Live(db, slug)
    found = next((t for t in topics_with_counts(live) if t["code"] == code.upper()), None)
    if not found:
        raise HTTPException(404, detail="topic_not_found")

    def build() -> dict[str, Any]:
        s = live.snapshot
        topic_id, terms = db.execute(select(PubTopic.id, PubTopic.terms).where(
            PubTopic.snapshot_id == s, PubTopic.code == found["code"])).one()
        query = (card_query(live).where(PubTopic.code == found["code"])
                 .order_by(PubPaper.year.desc().nulls_last(), PubPaper.title))
        rows = live.all(query)
        ids = [row["id"] for row in rows]
        paths = openalex_paths(live, ids)
        openalex = Counter(" › ".join(paths[i]) for i in ids if i in paths).most_common(3)
        return {
            **found,
            "terms": terms,
            "keywords": keyword_counts(live, ids),
            "keywords_ai": keywords_by_ai(live, ids),
            "openalex": [{"path": path.split(" › "), "works": works} for path, works in openalex],
            "facets": facet_counts(live, ids),
            "lines": line_counts(live, ids),
            "sdgs": sdg_counts(live, ids),
            "trend": topic_trend(live, ids, found["periods"]),
            "literature": literature(live, topic_id=topic_id),
            "total": len(rows),
            "page": page,
            "page_size": PAGE_SIZE,
            "items": cards(live, rows[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]),
        }

    return respond(live, request, response, "topic", build)


@routes.get("/works", response_model=None)
def works(slug: str, db: Db, request: Request, response: Response,
          topic: Annotated[list[str], Query(max_length=50, default_factory=list)],
          degree: Annotated[list[str], Query(max_length=2, default_factory=list)],
          sdg: Annotated[list[Annotated[int, Field(ge=1, le=17)]], Query(max_length=17, default_factory=list)],
          line: Annotated[list[int], Query(max_length=50, default_factory=list)],
          q: Annotated[str, Query(max_length=100)] = "",
          year_from: int | None = None, year_to: int | None = None,
          page: Annotated[int, Query(ge=1)] = 1) -> Any:
    """Works with any of the search words (partial matches), those with more words first. A filter takes several
    values, any of which will do. `facets` counts the works of each value under the search and the other filters."""
    live = Live(db, slug)

    def build() -> dict[str, Any]:
        terms = search_terms(db, q)
        matches = [text_match(forms) for _, forms in terms]
        flags = [case((match, 1), else_=0) for match in matches]
        hits = sum(flags, literal(0)) if flags else literal(0)
        query = card_query(live).add_columns(hits.label("hits"), *(flag.label(f"t{i}") for i, flag in enumerate(flags)))
        if matches:
            query = query.where(or_(*matches))
        found = live.all(query.order_by(hits.desc(), PubPaper.year.desc().nulls_last(), PubPaper.title))
        sdgs, lines = defaultdict(set), {}
        for paper, goal in db.execute(select(PubPaperSdg.paper_id, PubPaperSdg.sdg_id).where(
                PubPaperSdg.snapshot_id == live.snapshot, PubPaperSdg.score >= SDG_MIN)):
            sdgs[paper].add(goal)
        for paper, paper_line in db.execute(select(PubPaperLine.paper_id, PubPaperLine.line_id).where(
                PubPaperLine.snapshot_id == live.snapshot)):
            lines[paper] = paper_line
        values: dict[str, Any] = {
            "topic": lambda row: {row["topic_code"]}, "degree": lambda row: {row["degree"]},
            "sdg": lambda row: sdgs[row["id"]], "line": lambda row: {lines.get(row["id"])},
            "year": lambda row: {row["year"]}}
        chosen = {"topic": {code.upper() for code in topic if code}, "degree": {d for d in degree if d},
                  "sdg": set(sdg), "line": set(line)}

        def passes(row: dict[str, Any], skip: str = "") -> bool:
            in_years = row["year"] is not None and (year_from or 0) <= row["year"] <= (year_to or 9999)
            return (skip == "year" or (year_from is None and year_to is None) or in_years) and all(
                key == skip or not wanted or wanted & values[key](row) for key, wanted in chosen.items())

        facets = {key: Counter(value for row in found if passes(row, key) for value in of(row) if value is not None)
                  for key, of in values.items()}
        rows = [row for row in found if passes(row)]
        complete = len(terms)
        in_topics: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
        for row in rows:
            if row["topic_code"]:
                counts = in_topics[(row["topic_code"], row["topic_label"]["pt"], row["topic_label"]["en"])]
                counts[0] += 1
                counts[1] += row["hits"] == complete
        shown = rows[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
        return {
            "total": len(rows), "page": page, "page_size": PAGE_SIZE,
            "terms": [token for token, _ in terms],
            "all_terms": sum(row["hits"] == complete for row in rows) if terms else len(rows),
            "facets": facets,
            "items": [{**card, "matched": row["hits"],
                       "missing": [token for i, (token, _) in enumerate(terms) if not row[f"t{i}"]]}
                      for card, row in zip(cards(live, shown), shown, strict=True)],
            "topics": [{"code": code, "label": {"pt": pt, "en": en}, "works": works, "all_terms": full}
                       for (code, pt, en), (works, full) in sorted(
                           in_topics.items(), key=lambda item: (-item[1][1], -item[1][0], item[0]))],
        }

    return respond(live, request, response, "works", build, searched=int(bool(q.strip())))


@routes.get("/works/{number}", response_model=None)
def work(slug: str, number: int, db: Db, request: Request, response: Response) -> Any:
    live = Live(db, slug)
    s = live.snapshot
    paper = db.execute(select(PubPaper).where(PubPaper.snapshot_id == s, by_public_id(number))
                       .order_by(PubPaper.id).limit(1)).scalar_one_or_none()
    if paper is None:
        raise HTTPException(404, detail="work_not_found")
    paper_id = paper.id

    def build() -> dict[str, Any]:
        names = people(live, [paper_id], ("author", "advisor", "co_advisor"))[paper_id]
        topics = live.all(
            select(PubTopic.code, PubTopic.label, PubPaperTopic.is_primary)
            .join(PubTopic, and_(PubTopic.id == PubPaperTopic.topic_id, PubTopic.snapshot_id == s))
            .where(PubPaperTopic.snapshot_id == s, PubPaperTopic.paper_id == paper_id)
            .order_by(PubPaperTopic.is_primary.desc(), PubTopic.code))
        related = live.all(select(PubRelatedWork.related_paper_id, PubRelatedWork.similarity)
                           .where(PubRelatedWork.snapshot_id == s, PubRelatedWork.paper_id == paper_id)
                           .order_by(PubRelatedWork.rank).limit(5))
        rows = {row["id"]: row for row in live.all(
            card_query(live).where(PubPaper.id.in_([row["related_paper_id"] for row in related])))}
        similar = [(rows[row["related_paper_id"]], row["similarity"]) for row in related
                   if row["related_paper_id"] in rows]
        sizes = {topic["code"]: topic for topic in topics_with_counts(live)}
        return {
            "id": number, "title": paper.title_display or paper.title, "title_en": paper.title_en,
            "degree": paper.degree,
            "year": paper.year,
            # TEDE labels dc.date.issued "Data de defesa"; a date taken from a merged duplicate is not this record's
            "defended_on": paper.defended_on if paper.year_source == "metadata" else None,
            "abstract_pt": paper.abstract_pt, "abstract_en": paper.abstract_en,
            "keywords_pt": paper.keywords_pt, "keywords_en": paper.keywords_en,
            "access": paper.access_rights, "source_url": paper.source_url, "pdf_url": paper.pdf_url,
            "ai": {key: value == "ia" for key, value in paper.provenance.items()
                   if key in ("title_en", "abstract_en", "keywords_en")},
            "authors": names["author"], "advisors": names["advisor"], "co_advisors": names["co_advisor"],
            "committee": paper.committee,
            "topics": [{"code": t["code"], "label": public_label(t["label"]), "area": sizes[t["code"]]["area"],
                        "works": sizes[t["code"]]["works"], "primary": t["is_primary"]} for t in topics],
            "sdgs": sdgs_of(live, paper_id),
            "line": line_of(live, paper_id),
            "openalex": openalex_paths(live, [paper_id]).get(paper_id, []),
            "similar": [{**card, "similarity": round(score, 2)}
                        for card, (_, score) in zip(cards(live, [row for row, _ in similar]), similar, strict=True)],
            "literature": literature(live, paper_id=paper_id),
        }

    return respond(live, request, response, "work", build)


METHOD_METRICS = ("coverage", "npmi", "c_v", "supervisor_ami_all")


@routes.get("/method", response_model=None)
def method(slug: str, db: Db, request: Request, response: Response) -> Any:
    """The published run's model in a few words and the run-level metrics "Como foi feito" explains."""
    live = Live(db, slug)

    def build() -> dict[str, Any]:
        manifest = db.scalar(select(PubSnapshot.manifest).where(PubSnapshot.id == live.snapshot)) or {}
        params = manifest.get("params", {})
        metrics = dict(db.execute(select(PubMetric.name, PubMetric.value).where(
            PubMetric.snapshot_id == live.snapshot, PubMetric.topic_id.is_(None),
            PubMetric.name.in_(METHOD_METRICS))).all())
        topics = db.scalar(select(func.count()).select_from(PubTopic).where(PubTopic.snapshot_id == live.snapshot))
        return {"model": {"text": params.get("text"), "method": params.get("method"),
                          "clustering": params.get("clustering"), "embedding": params.get("embedding"),
                          "topics": topics, "seed": params.get("seed")},
                "metrics": {name: round(metrics[name], 3) for name in METHOD_METRICS if name in metrics}}

    return respond(live, request, response, "method", build)


SPARSE = 250  # world articles and reviews of a work's OpenAlex topic in its year and the two before
SPARSE_WINDOW = 3


def sparse_works(live: Live) -> dict[str, Any]:
    """Works whose primary OpenAlex topic had few world articles and reviews around their year. An
    indication, not proof: a broad OpenAlex topic is rarely empty."""
    s = live.snapshot
    counts: dict[str, dict[int, int]] = defaultdict(dict)
    for row in live.all(select(PubOpenAlexTrend.openalex_topic_id, PubOpenAlexTrend.year, PubOpenAlexTrend.count)
                        .where(PubOpenAlexTrend.snapshot_id == s, PubOpenAlexTrend.scope == "world")):
        counts[row["openalex_topic_id"]][row["year"]] = row["count"]
    last = max((y for series in counts.values() for y in series), default=None)
    rows = live.all(select(PubPaper.handle, PubPaper.year, SHOWN_TITLE, PubPaperOpenAlexTopic.openalex_topic_id,
                           PubOpenAlexTopic.name)
                    .join(PubPaperOpenAlexTopic, and_(PubPaperOpenAlexTopic.paper_id == PubPaper.id,
                                                      PubPaperOpenAlexTopic.snapshot_id == s,
                                                      PubPaperOpenAlexTopic.rank == 1))
                    .join(PubOpenAlexTopic, and_(PubOpenAlexTopic.id == PubPaperOpenAlexTopic.openalex_topic_id,
                                                 PubOpenAlexTopic.snapshot_id == s))
                    .where(PubPaper.snapshot_id == s, PubPaper.year.is_not(None)))
    checked, sparse = 0, []
    for row in rows:
        series = counts.get(row["openalex_topic_id"])
        if not series or last is None or row["year"] > last:
            continue
        checked += 1
        world = sum(series.get(y, 0) for y in range(row["year"] - SPARSE_WINDOW + 1, row["year"] + 1))
        if world < SPARSE:
            sparse.append({"id": public_id(row["handle"]), "title": row["title"], "year": row["year"],
                           "topic": row["name"], "world": world})
    return {"threshold": SPARSE, "window": SPARSE_WINDOW, "checked": checked, "last_year": last,
            "works": sorted(sparse, key=lambda w: (w["year"], w["id"]))}


@routes.get("/world", response_model=None)
def world(slug: str, db: Db, request: Request, response: Response) -> Any:
    live = Live(db, slug)

    def build() -> dict[str, Any]:
        paths = openalex_paths(live)
        topic_of = {row["paper_id"]: row["code"] for row in live.all(
            select(PubPaperTopic.paper_id, PubTopic.code)
            .join(PubTopic, and_(PubTopic.id == PubPaperTopic.topic_id, PubTopic.snapshot_id == live.snapshot))
            .where(PubPaperTopic.snapshot_id == live.snapshot, PubPaperTopic.is_primary))}
        domains = Counter(path[0] for path in paths.values())
        fields = Counter((path[0], path[1]) for path in paths.values())
        subfields = Counter(path[2] for path in paths.values())
        members: dict[str, list[int]] = defaultdict(list)
        for paper_id, code in topic_of.items():
            members[code].append(paper_id)
        local = {t["code"]: t["periods"] for t in topics_with_counts(live)}
        trends = {code: topic_trend(live, ids, local[code])["periods"] for code, ids in members.items()}
        by_topic: dict[str, Counter] = defaultdict(Counter)
        for paper_id, path in paths.items():
            if paper_id in topic_of:
                by_topic[topic_of[paper_id]][path[2]] += 1
        return {
            "classified": len(paths),
            "domains": [{"name": name, "area": AREAS.get(name), "works": count}
                        for name, count in domains.most_common()],
            "fields": [{"name": field, "area": AREAS.get(domain), "works": count}
                       for (domain, field), count in fields.most_common()],
            "subfields": [{"name": name, "works": count} for name, count in subfields.most_common(10)],
            "topics": [{"code": code, "subfields": [{"name": name, "works": count} for name, count in
                                                    counter.most_common(3)], "works": sum(counter.values()),
                        "trend": trends[code]}
                       for code, counter in sorted(by_topic.items())],
            "sparse": sparse_works(live),
        }

    return respond(live, request, response, "world", build)
