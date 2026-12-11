"""The facets of every work of a run, from its LLM profile: the main nanosystem, the main application and the methods
used, each with the quote that supports it and whether the quote is in the work's text. The facets also cut across
the topics: the AMI of nanosystem and of application with the run's topics."""
from sklearn.metrics import adjusted_mutual_info_score
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.db.models import Facet, Paper, PaperProfile
from core.llm import profile
from core.model import labels

KINDS = ("nanosystem", "application", "methods")


def store(session: Session, run_id: int) -> dict[str, tuple[profile.Profile, dict[str, bool]]]:
    """Replaces the run's facets with those of the stored profiles; returns each work's profile and evidence."""
    session.execute(delete(Facet).where(Facet.run_id == run_id))
    found = {}
    for handle, paper_id, data, evidence in session.execute(
            select(Paper.handle, Paper.id, PaperProfile.profile, PaperProfile.evidence)
            .join(PaperProfile, PaperProfile.paper_id == Paper.id).where(PaperProfile.input == "pdf")):
        item = profile.Profile.model_validate(data)
        found[handle] = (item, evidence)
        for kind, value, quote in (
                ("nanosystem", {"value": item.nanosystem.value}, item.nanosystem.evidence),
                ("application", {"value": item.application.value}, item.application.evidence),
                ("methods", {"used": profile.methods_used(item)}, item.methods.evidence)):
            session.add(Facet(run_id=run_id, paper_id=paper_id, kind=kind,
                              value={**value, "evidence_found": bool(evidence.get(kind))}, evidence=quote))
    session.flush()
    return found


def topics_of(session: Session, run_id: int) -> dict[str, str]:
    codes = {}
    handles = dict(session.execute(select(Paper.id, Paper.handle)).all())
    for topic_id, papers in labels.members(session, run_id).items():
        for paper in papers:
            codes[handles[paper]] = str(topic_id)
    return codes


def run(session: Session, run_id: int) -> dict:
    found = store(session, run_id)
    topics = topics_of(session, run_id)
    shared = [h for h in found if h in topics]
    return {
        "run": run_id, "works": len(found),
        "evidence_found": {kind: sum(bool(evidence.get(kind)) for _, evidence in found.values()) / len(found)
                           for kind in KINDS} if found else {},
        "ami_with_topics": {name: float(adjusted_mutual_info_score(
            [topics[h] for h in shared], [getattr(found[h][0], name).value for h in shared]))
            for name in ("nanosystem", "application")} if shared else {}}
