"""OpenAlex's SDG classifier v1.0.0 (github.com/ourresearch/openalex-sdgs, code MIT, weights CC0), run locally. A
Qwen3-Embedding-0.6B vector of the production text ("Title: ..." "Abstract: ...", cut
at 2,000 characters, embedded bare, no venue for the program's works) goes through the head: per goal a logistic
regression and an isotonic calibration to a 0-1 score (`classifier/head.py` of the release, reimplemented here with
the same arithmetic). All 17 scores are stored, the mean of the runs; analyses cut at 0.4, the dashboard at 0.5.
"""
import json
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from core.db.models import PaperSdg, Sdg

if TYPE_CHECKING:
    import numpy as np

REPO = Path("models/openalex-sdgs")
HEAD = REPO / "models/sdg_jev_head_v2.json"
EMBEDDER = "Qwen/Qwen3-Embedding-0.6B"
MAX_CHARS = 2000
ANALYSIS_CUT, DASHBOARD_CUT = 0.4, 0.5
CONFIG = Path("config/sdgs.yaml")


def work_text(title: str, abstract: str | None, venue: str | None = None) -> str:
    """The release's `classifier/embed.py` text, unchanged."""
    text = "Title: " + (title or "")
    if abstract:
        text += "\n\nAbstract: " + abstract
    if venue:
        text += "\n\nVenue: " + venue
    return text[:MAX_CHARS]


@dataclass
class Head:
    weights: "np.ndarray"
    bias: "np.ndarray"
    iso: list[tuple["np.ndarray", "np.ndarray"]]
    thresholds: list[float]
    version: str

    @classmethod
    def load(cls, path: Path | None = None) -> "Head":
        import numpy as np

        art = json.loads((path or HEAD).read_text(encoding="utf-8"))
        return cls(np.asarray(art["W"], np.float32), np.asarray(art["b"], np.float32),
                   [(np.asarray(g["iso_x"], np.float64), np.asarray(g["iso_y"], np.float64)) for g in art["goals"]],
                   [g["threshold"] for g in art["goals"]], art["model_version"])

    def scores(self, vectors: "np.ndarray") -> "np.ndarray":
        """(n, 1024) unit vectors -> (n, 17) calibrated scores, goal 1 first."""
        import numpy as np

        raw = 1.0 / (1.0 + np.exp(-(np.asarray(vectors, np.float32) @ self.weights.T + self.bias)))
        return np.stack([np.clip(np.interp(raw[:, j], *self.iso[j]), 0, 1) for j in range(17)], axis=1)


def embed(texts: list[str], batch: int = 16, device: str | None = None) -> "np.ndarray":
    import numpy as np
    from sentence_transformers import SentenceTransformer

    from core.corpus.embeddings import cpu_precision

    model = SentenceTransformer(EMBEDDER, device=device, model_kwargs=cpu_precision())
    vectors = model.encode(texts, batch_size=batch, normalize_embeddings=True, convert_to_numpy=True)
    del model
    return np.asarray(vectors, np.float32)


def load_goals(session: Session) -> int:
    goals = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["sdgs"]
    for goal in goals:
        statement = insert(Sdg).values(id=goal["id"], name={"pt": goal["name_pt"], "en": goal["name_en"]},
                                       short={"pt": goal["short_pt"], "en": goal["short_en"]}, color=goal["color"])
        session.execute(statement.on_conflict_do_update(index_elements=[Sdg.id], set_={
            "name": statement.excluded.name, "short": statement.excluded.short, "color": statement.excluded.color}))
    session.flush()
    return len(goals)


def store(session: Session, scores: dict[int, list[float]], source: str = "local") -> int:
    """Replaces the 17 scores of each paper id given."""
    session.execute(delete(PaperSdg).where(PaperSdg.paper_id.in_(list(scores))))
    session.add_all([PaperSdg(paper_id=paper, sdg_id=goal, score=round(float(value), 5), source=source)
                     for paper, row in scores.items() for goal, value in enumerate(row, start=1)])
    session.flush()
    return len(scores) * 17


def tags(row: list[float] | Any, cut: float = ANALYSIS_CUT) -> set[int]:
    return {goal for goal, value in enumerate(row, start=1) if value >= cut}


def embed_in_process(texts: list[str]) -> "np.ndarray":
    """One run in a fresh process: GPU kernels may differ between processes, which the repeated runs would show."""
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
        return pool.submit(embed, texts).result()


def consistency(runs: list["np.ndarray"], cut: float = ANALYSIS_CUT) -> dict[str, float]:
    """Share of works with the same goal set in every run, mean Jaccard of the sets against the first run's, and the
    largest score difference between runs."""
    import numpy as np

    sets = [[tags(row, cut) for row in run] for run in runs]
    same = [all(s[i] == sets[0][i] for s in sets) for i in range(len(sets[0]))]
    jaccard = [len(a & b) / len(a | b) if a | b else 1.0 for other in sets[1:] for a, b in zip(sets[0], other,
                                                                                               strict=True)]
    gap = max((float(np.abs(a - b).max()) for a in runs for b in runs), default=0.0)
    return {"same_set": float(np.mean(same)), "mean_jaccard": float(np.mean(jaccard)) if jaccard else 1.0,
            "max_score_difference": gap}


def diversity(goal_sets: list[set[int]]) -> dict[str, Any]:
    """Goals present and Pielou's evenness (Shannon entropy over ln 17) of the tag counts."""
    import math
    from collections import Counter

    counts = Counter(goal for goals in goal_sets for goal in goals)
    total = sum(counts.values())
    entropy = 0.0 - sum(n / total * math.log(n / total) for n in counts.values()) if total else 0.0
    return {"goals_present": len(counts), "evenness": entropy / math.log(17), "counts": dict(sorted(counts.items()))}
