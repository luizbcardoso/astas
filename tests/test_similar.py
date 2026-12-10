"""Similar works and the 2D map of a run."""
import numpy as np
from sqlalchemy import select

from core.db.models import ModelRun, PaperProjection, RelatedWork
from core.model import similar
from tests.conftest import run_job
from worker import handlers


def test_neighbours_rank_by_cosine_and_skip_the_work_itself():
    vectors = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0], [0.1, 0.9]])
    found = similar.neighbours(vectors, top=2)
    assert [j for j, _ in found[0]] == [1, 3] and [j for j, _ in found[2]] == [3, 1]
    assert round(found[0][0][1], 3) == 0.994


def test_similar_job_stores_five_neighbours_and_a_scaled_map(modeled):
    db, run_id = modeled
    metric = run_job(db.get_bind(), handlers.similar_works)
    assert metric["works"] == 8 and metric["left_out"] == 0
    rows = db.scalars(select(RelatedWork).where(RelatedWork.run_id == run_id)).all()
    assert len(rows) == 40 and all(row.paper_id != row.related_paper_id for row in rows)
    first = sorted((r for r in rows if r.paper_id == rows[0].paper_id), key=lambda r: r.rank)
    assert (first[0].related_paper_id - first[0].paper_id) % 2 == 0  # the same theme comes first
    points = db.scalars(select(PaperProjection).where(PaperProjection.run_id == run_id)).all()
    assert len(points) == 8 and min(p.x for p in points) == 0.0 and max(p.y for p in points) == 1.0
    assert db.get(ModelRun, run_id).params["projection"]["random_state"] == 0
