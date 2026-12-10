"""Trend: how each local topic's share changed from the first period to the last, against the share of its OpenAlex
footprint in the world and in Brazil (log2 of the ratio, half a work added to the local counts). Absence: works
whose primary OpenAlex topic, or its subfield, had few world articles and reviews in the work's year and the two
before, tested at several thresholds.
"""
import math
from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.db.models import OpenAlexTopic, OpenAlexTrend, Paper, PaperOpenAlexTopic, PaperTopic, Topic
from core.openalex import trends

PERIODS = {"2008-2014": range(2008, 2015), "2015-2020": range(2015, 2021), "2021-2026": range(2021, 2027)}
FIRST, LAST = "2008-2014", "2021-2026"
THRESHOLDS = (5, 10, 25, 50, 100, 250)  # world works in the window below which a work's theme counts as sparse
WINDOW = 3  # the work's year and the two before


def period_of(year: int | None) -> str | None:
    return next((name for name, years in PERIODS.items() if year in years), None)


def series(session: Session) -> dict[tuple[str, str], dict[int, int]]:
    found: dict[tuple[str, str], dict[int, int]] = {}
    for row in session.scalars(select(OpenAlexTrend)):
        found.setdefault((row.scope, row.openalex_topic_id), {})[row.year] = row.count
    return found


def growth(first: float, last: float) -> float:
    return math.log2(last / first) if first > 0 and last > 0 else float("nan")


def trend(session: Session, run_id: int, footprints: dict[str, list[str]],
          totals: dict[str, dict[int, int]]) -> dict:
    counts = series(session)
    rows = session.execute(select(Topic.code, Paper.year).join(PaperTopic, PaperTopic.topic_id == Topic.id)
                           .join(Paper, Paper.id == PaperTopic.paper_id)
                           .where(Topic.run_id == run_id, PaperTopic.is_primary)).all()
    local = Counter((code, period_of(year)) for code, year in rows)
    per_period = Counter(period_of(year) for _, year in rows)
    topics: dict[str, dict[str, Any]] = {}
    for code, footprint in footprints.items():
        entry: dict[str, Any] = {"works": {p: local[(code, p)] for p in PERIODS},
                 "local_growth": growth((local[(code, FIRST)] + 0.5) / (per_period[FIRST] + 0.5),
                                        (local[(code, LAST)] + 0.5) / (per_period[LAST] + 0.5))}
        for scope in ("world", "brazil"):
            share = {}
            for name, years in PERIODS.items():
                inside = sum(counts.get((scope, t), {}).get(y, 0) for t in footprint for y in years)
                share[name] = inside / max(sum(totals[scope].get(y, 0) for y in years), 1)
            entry[f"{scope}_growth"] = growth(share[FIRST], share[LAST])
            entry[f"{scope}_share_last"] = share[LAST]
        topics[code] = entry

    def correlate(a: str, b: str) -> dict:
        from scipy.stats import spearmanr  # the API image has no scipy; only jobs and scripts call trend()

        pairs = [(t[a], t[b]) for t in topics.values() if not (math.isnan(t[a]) or math.isnan(t[b]))]
        rho, p_value = spearmanr([x for x, _ in pairs], [y for _, y in pairs])
        same = sum((x > 0) == (y > 0) for x, y in pairs)
        return {"spearman": float(rho), "p": float(p_value), "same_direction": same, "topics": len(pairs)}

    return {"topics": topics, "local_vs_world": correlate("local_growth", "world_growth"),
            "brazil_vs_world": correlate("brazil_growth", "world_growth")}


def absence(session: Session, paper_ids: list[int]) -> dict:
    """Per work, the world count of its primary topic and subfield in the window; per threshold, the sparse works."""
    counts = series(session)
    parent = dict(session.execute(select(OpenAlexTopic.id, OpenAlexTopic.parent_id)
                                  .where(OpenAlexTopic.level == "topic")).all())
    rows = session.execute(select(Paper.handle, Paper.year, PaperOpenAlexTopic.openalex_topic_id)
                           .join(PaperOpenAlexTopic, PaperOpenAlexTopic.paper_id == Paper.id)
                           .where(Paper.id.in_(paper_ids), PaperOpenAlexTopic.rank == 1)).all()
    works: list[dict[str, Any]] = []
    for handle, year, topic in rows:
        if year is None or year > trends.LAST:  # OpenAlex's series stop at its last complete year
            continue
        years = range(year - WINDOW + 1, year + 1)
        works.append({"handle": handle, "year": year, "topic": topic, "subfield": parent.get(topic),
                      "topic_world": sum(counts.get(("world", topic), {}).get(y, 0) for y in years),
                      "subfield_world": sum(counts.get(("world", parent.get(topic) or ""), {}).get(y, 0)
                                            for y in years)})
    by_threshold = {}
    for limit in THRESHOLDS:
        by_threshold[str(limit)] = {"topic": sorted(w["handle"] for w in works if w["topic_world"] < limit),
                                    "subfield": sorted(w["handle"] for w in works if w["subfield_world"] < limit)}
    return {"works": works, "window_years": WINDOW, "by_threshold": by_threshold}
