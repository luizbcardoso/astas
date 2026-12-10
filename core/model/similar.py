"""Per run, the 5 most similar works of each work and a 2D projection of the works.

Both use the BGE-M3 vectors of the run's text (the profile or the abstract), so the map and the "similar works"
list agree with what the model saw. Works without a vector of that text are left out of both. The projection is UMAP
with a fixed seed; its settings are recorded in the run's params (`projection`).
"""
from typing import Any

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.db.models import Embedding, ModelRun, Paper, PaperProjection, RelatedWork

MODEL = "bge-m3"
TOP = 5
UMAP = {"n_neighbors": 15, "min_dist": 0.1, "metric": "cosine", "random_state": 0, "compatibility_layout": True}


def neighbours(vectors: np.ndarray, top: int = TOP) -> list[list[tuple[int, float]]]:
    """For each row, the `top` other rows by cosine similarity, highest first."""
    unit = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    similarity = unit @ unit.T
    np.fill_diagonal(similarity, -np.inf)
    order = np.argsort(-similarity, axis=1, kind="stable")[:, :top]
    return [[(int(j), float(similarity[i, j])) for j in row] for i, row in enumerate(order)]


def project(vectors: np.ndarray, settings: dict[str, Any] | None = None) -> np.ndarray:
    """UMAP to 2D, scaled to [0, 1] on each axis so the map does not depend on UMAP's arbitrary units."""
    import umap

    settings = {**UMAP, **(settings or {})}
    settings["n_neighbors"] = min(settings["n_neighbors"], len(vectors) - 1)
    points: np.ndarray = umap.UMAP(n_components=2, **settings).fit_transform(vectors)
    low, high = points.min(axis=0), points.max(axis=0)
    scaled: np.ndarray = (points - low) / np.where(high > low, high - low, 1.0)
    return scaled


def run(session: Session, run_id: int) -> dict[str, Any]:
    model_run = session.get(ModelRun, run_id)
    if model_run is None:
        raise ValueError(f"run {run_id} not found")
    input_name = str(model_run.params.get("text", "abstract"))
    paper_ids = list(session.scalars(select(Paper.id).where(Paper.program_id == model_run.program_id)
                                     .order_by(Paper.id)))
    found = dict(session.execute(select(Embedding.paper_id, Embedding.vector).where(
        Embedding.model == MODEL, Embedding.input == input_name, Embedding.paper_id.in_(paper_ids))).all())
    ids = [paper_id for paper_id in paper_ids if paper_id in found]
    if len(ids) <= TOP:
        raise ValueError(f"run {run_id}: only {len(ids)} works have {MODEL} vectors of the {input_name} text")
    vectors = np.array([found[paper_id] for paper_id in ids], dtype=float)

    session.execute(delete(RelatedWork).where(RelatedWork.run_id == run_id))
    session.execute(delete(PaperProjection).where(PaperProjection.run_id == run_id))
    session.add_all(RelatedWork(run_id=run_id, paper_id=ids[i], rank=rank, related_paper_id=ids[j], similarity=score)
                    for i, row in enumerate(neighbours(vectors)) for rank, (j, score) in enumerate(row, start=1))
    session.add_all(PaperProjection(run_id=run_id, paper_id=paper_id, x=float(x), y=float(y))
                    for paper_id, (x, y) in zip(ids, project(vectors), strict=True))
    model_run.params = {**model_run.params, "projection": {"method": "UMAP 0.6.0", "embedding": MODEL,
                                                           "input": input_name, **UMAP}}
    return {"run": run_id, "input": input_name, "works": len(ids), "left_out": len(paper_ids) - len(ids)}
