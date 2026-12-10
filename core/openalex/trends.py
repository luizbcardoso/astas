"""Yearly counts of OpenAlex works in the footprint of each local topic, in the world and with an author from a
Brazilian institution: articles and reviews, 2008-2025 (OpenAlex's last complete year), by primary topic, one
`group_by=publication_year` call per topic and scope (US$ 0.0001 each,
https://docs.openalex.org/how-to-use-the-api/get-groups-of-entities). The share divides by every article and review of
the scope in that year.
"""
from collections import Counter, defaultdict

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from core.db.models import OpenAlexTopic, OpenAlexTrend, PaperOpenAlexTopic, PaperTopic, Topic
from core.openalex.api import Api

FIRST, LAST = 2008, 2025
BASE = f"publication_year:{FIRST}-{LAST},type:article|review"
SCOPES = {"world": "", "brazil": "institutions.country_code:br"}
MIN_WORKS = 2  # an OpenAlex topic joins the footprint with at least 2 works of the local topic


def footprint(session: Session, run_id: int) -> dict[str, list[str]]:
    """Local topic code -> the OpenAlex topics (rank 1) holding at least MIN_WORKS of its works, or its dominant one."""
    rows = session.execute(select(Topic.code, PaperOpenAlexTopic.openalex_topic_id)
                           .join(PaperTopic, PaperTopic.topic_id == Topic.id)
                           .join(PaperOpenAlexTopic, PaperOpenAlexTopic.paper_id == PaperTopic.paper_id)
                           .where(Topic.run_id == run_id, PaperTopic.is_primary, PaperOpenAlexTopic.rank == 1)).all()
    counts: dict[str, Counter] = defaultdict(Counter)
    for code, topic in rows:
        counts[code][topic] += 1
    return {code: sorted(t for t, n in c.items() if n >= MIN_WORKS) or [c.most_common(1)[0][0]]
            for code, c in sorted(counts.items())}


def primary(openalex_id: str) -> str:
    """The works filter for a topic ('T10017') or a subfield ('subfields/2505') as the primary topic."""
    return (f"primary_topic.subfield.id:{openalex_id}" if openalex_id.startswith("subfields/")
            else f"primary_topic.id:{openalex_id}")


def program_topics(session: Session, paper_ids: list[int]) -> list[str]:
    """The primary OpenAlex topic of each given work and its subfield."""
    rows = session.execute(select(PaperOpenAlexTopic.openalex_topic_id, OpenAlexTopic.parent_id)
                           .join(OpenAlexTopic, OpenAlexTopic.id == PaperOpenAlexTopic.openalex_topic_id)
                           .where(PaperOpenAlexTopic.paper_id.in_(paper_ids), PaperOpenAlexTopic.rank == 1)).all()
    return sorted({t for row in rows for t in row if t})


def by_year(api: Api, extra: str) -> dict[int, int]:
    data = api.get("works", {"filter": ",".join(p for p in (BASE, extra) if p), "group_by": "publication_year"})
    return {int(g["key"]): int(g["count"]) for g in data["group_by"]}


def fetch(session: Session, api: Api, topics: list[str]) -> dict[str, dict[int, int]]:
    """Upserts `openalex_trend` for `topics` (topics or subfields) in both scopes; returns the yearly totals."""
    totals = {}
    for scope, extra in SCOPES.items():
        totals[scope] = by_year(api, extra)
        for topic in topics:
            counts = by_year(api, ",".join(p for p in (extra, primary(topic)) if p))
            rows = [{"openalex_topic_id": topic, "year": year, "scope": scope, "count": counts.get(year, 0),
                     "share": counts.get(year, 0) / totals[scope][year] if totals[scope].get(year) else 0.0}
                    for year in range(FIRST, LAST + 1)]
            statement = insert(OpenAlexTrend).values(rows)
            session.execute(statement.on_conflict_do_update(
                index_elements=[OpenAlexTrend.openalex_topic_id, OpenAlexTrend.year, OpenAlexTrend.scope],
                set_={"count": statement.excluded.count, "share": statement.excluded.share}))
        session.flush()
    return totals
