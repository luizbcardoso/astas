"""The report of a program and one of its runs, as plain data for the admin page, which prints it and
exports its tables as CSV. Labels and names come in Portuguese and English; the page picks the language (PT default).
Only stored results are read: nothing is computed by a model here.
"""
from collections import Counter, defaultdict
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.db import models
from core.openalex import analysis
from core.publication import active

SDG_CUT = 0.5  # the dashboard's cut (notes/sdg.md)
TERMS = 8
EXAMPLES = 3
LITERATURE = 3


def program_part(session: Session, program: models.Program) -> dict[str, Any]:
    papers = session.scalars(select(models.Paper).where(models.Paper.program_id == program.id)).all()
    supervisors = session.scalar(select(func.count(func.distinct(models.Authorship.researcher_id))).where(
        models.Authorship.role == "advisor", models.Authorship.paper_id.in_([p.id for p in papers]))) or 0
    years = [p.year for p in papers if p.year]
    by_period: dict[str, Counter] = defaultdict(Counter)
    for paper in papers:
        by_period[analysis.period_of(paper.year) or "unknown"][paper.degree or "unknown"] += 1
    return {"id": program.id, "acronym": program.acronym, "name": program.name, "slug": program.slug,
            "works": len(papers), "degree": dict(Counter(p.degree or "unknown" for p in papers)),
            "first_year": min(years, default=None), "last_year": max(years, default=None),
            "with_abstract_en": sum(bool(p.abstract_en) for p in papers),
            "text_status": dict(Counter(p.text_status or "unknown" for p in papers)),
            "supervisors": supervisors,
            "periods": [{"period": name, **dict(counts)} for name, counts in sorted(by_period.items())]}


def sdgs(session: Session, paper_ids: list[int]) -> list[dict[str, Any]]:
    rows = dict(session.execute(select(models.PaperSdg.sdg_id, func.count()).where(
        models.PaperSdg.paper_id.in_(paper_ids), models.PaperSdg.score >= SDG_CUT)
        .group_by(models.PaperSdg.sdg_id)).all())
    return [{"id": g.id, "name": g.short, "works": rows[g.id], "share": rows[g.id] / len(paper_ids)}
            for g in session.scalars(select(models.Sdg).order_by(models.Sdg.id)) if rows.get(g.id)]


def openalex_parents(session: Session) -> tuple[dict[str, str | None], dict[str, str]]:
    rows = session.execute(select(models.OpenAlexTopic.id, models.OpenAlexTopic.parent_id,
                                  models.OpenAlexTopic.name)).all()
    return {i: p for i, p, _ in rows}, {i: n for i, _, n in rows}


def run_part(session: Session, run: models.ModelRun) -> dict[str, Any]:
    topics = session.scalars(select(models.Topic).where(models.Topic.run_id == run.id)
                             .order_by(models.Topic.code)).all()
    links = session.execute(select(models.PaperTopic.topic_id, models.PaperTopic.weight, models.Paper)
                            .join(models.Paper, models.Paper.id == models.PaperTopic.paper_id)
                            .where(models.PaperTopic.topic_id.in_([t.id for t in topics]),
                                   models.PaperTopic.is_primary)).all()
    members: dict[int, list[tuple[float, models.Paper]]] = defaultdict(list)
    for topic_id, weight, paper in links:
        members[topic_id].append((weight, paper))
    total = sum(len(m) for m in members.values()) or 1
    ranked = models.PaperOpenAlexTopic
    primary = dict(session.execute(select(ranked.paper_id, ranked.openalex_topic_id).where(ranked.rank == 1)).all())
    parents, names = openalex_parents(session)
    scores = defaultdict(set)
    for paper_id, goal in session.execute(select(models.PaperSdg.paper_id, models.PaperSdg.sdg_id)
                                          .where(models.PaperSdg.score >= SDG_CUT)).all():
        scores[paper_id].add(goal)
    literature = defaultdict(list)
    for item in session.scalars(select(models.LiteratureItem).where(
            models.LiteratureItem.run_id == run.id, models.LiteratureItem.topic_id.is_not(None),
            models.LiteratureItem.rank <= LITERATURE).order_by(models.LiteratureItem.rank)):
        literature[item.topic_id].append({"title": item.title, "year": item.year, "doi": item.doi,
                                          "venue": item.venue})
    rows: list[dict[str, Any]] = []
    for topic in topics:
        works = sorted(members.get(topic.id, []), key=lambda m: -m[0])
        papers = [p for _, p in works]
        openalex = Counter(primary[p.id] for p in papers if p.id in primary)
        fields = Counter(parents.get(parents.get(t) or "") for t in openalex.elements())
        goals = Counter(g for p in papers for g in scores.get(p.id, ()))
        periods = Counter(analysis.period_of(p.year) or "unknown" for p in papers)
        top_topic, top_count = openalex.most_common(1)[0] if openalex else (None, 0)
        top_field = next((f for f, _ in fields.most_common() if f), None)
        rows.append({
            "code": topic.code, "label": {"pt": (topic.label or {}).get("pt"), "en": (topic.label or {}).get("en")},
            "label_source": (topic.label or {}).get("source"), "works": len(papers), "share": len(papers) / total,
            "terms": [t.replace("_", " ") for t in topic.terms[:TERMS]],
            "openalex_topic": names.get(top_topic or ""), "openalex_share": top_count / len(papers) if papers else 0,
            "openalex_field": names.get(top_field or ""),
            "sdgs": [g for g, _ in goals.most_common(3)], "periods": dict(periods),
            "examples": [{"title": " ".join(p.title.split()), "year": p.year, "handle": p.handle}
                         for p in papers[:EXAMPLES]],
            "literature": literature.get(topic.id, [])})
    metrics = dict(session.execute(select(models.Metric.name, models.Metric.value).where(
        models.Metric.run_id == run.id, models.Metric.topic_id.is_(None))).all())
    program_works = session.scalar(select(func.count()).select_from(models.Paper)
                                   .where(models.Paper.program_id == run.program_id)) or 0
    return {"id": run.id, "params": run.params, "metrics": metrics, "topics": rows,
            "unassigned": max(program_works - sum(r["works"] for r in rows), 0)}


def runs(session: Session, program_id: int) -> list[dict[str, Any]]:
    """Runs with topics that a report can be made of, the live one first."""
    live = active(session, program_id)
    labelled = session.execute(select(models.Topic.run_id, func.count()).join(
        models.ModelRun, models.ModelRun.id == models.Topic.run_id).where(models.ModelRun.program_id == program_id)
        .where(models.Topic.label["source"].astext.in_(("llm", "edited"))).group_by(models.Topic.run_id)).all()
    found = [{"id": run_id, "topics": count, "params": session.get(models.ModelRun, run_id).params,  # type: ignore[union-attr]
              "live": live is not None and live.run_id == run_id} for run_id, count in sorted(labelled)]
    return sorted(found, key=lambda r: (not r["live"], r["id"]))


def report(session: Session, program_id: int, run_id: int) -> dict[str, Any] | None:
    program = session.get(models.Program, program_id)
    run = session.get(models.ModelRun, run_id)
    if program is None or run is None or run.program_id != program_id:
        return None
    ids = list(session.scalars(select(models.Paper.id).where(models.Paper.program_id == program_id)))
    live = active(session, program_id)
    return {"program": program_part(session, program), "run": run_part(session, run),
            "sdgs": sdgs(session, ids) if ids else [], "sdg_cut": SDG_CUT,
            "snapshot": {"version": live.version, "run_id": live.run_id, "frozen": live.frozen_at is not None}
            if live else None}
