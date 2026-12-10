"""The facets of each work, read from its profile, and how they cut across the topics."""
from sqlalchemy import func, select

from core.db.models import Facet
from core.model import facets
from tests.conftest import run_job
from worker import handlers


def test_facets_come_from_the_profiles_and_follow_the_two_themes(modeled):
    db, run_id = modeled
    report = run_job(db.get_bind(), handlers.facet_works, {"run": run_id})
    assert report["works"] == 8 and report["evidence_found"]["methods"] == 1
    assert report["ami_with_topics"]["nanosystem"] == 1
    assert db.scalar(select(func.count()).select_from(Facet).where(Facet.run_id == run_id)) == 24
    assert len(facets.topics_of(db, run_id)) == 8
    again = run_job(db.get_bind(), handlers.facet_works)
    assert again["run"] == run_id and db.scalar(select(func.count()).select_from(Facet)) == 24
