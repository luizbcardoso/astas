"""SDG head, metrics and job with a simulated embedder and a two-goal-shaped head."""
import json

import numpy as np
from sqlalchemy import select

from core.db.models import PaperSdg, Sdg
from core.openalex import sdg
from tests.conftest import run_job
from worker import handlers


def head_file(tmp_path):
    goals = [{"id": g, "display_name": f"goal {g}", "threshold": 0.4, "iso_x": [0.0, 1.0], "iso_y": [0.0, 1.0]}
             for g in range(1, 18)]
    weights = np.zeros((17, 4))
    weights[2, 0] = 20.0  # goal 3 follows the first dimension
    weights[5, 1] = 20.0  # goal 6 follows the second
    path = tmp_path / "head.json"
    path.write_text(json.dumps({"model_version": "test", "input_dim": 4, "W": weights.tolist(), "b": [-10.0] * 17,
                                "goals": goals}))
    return path


def test_work_text_is_the_release_text():
    assert sdg.work_text("T", "A") == "Title: T\n\nAbstract: A"
    assert sdg.work_text("T", None, "V") == "Title: T\n\nVenue: V"
    assert len(sdg.work_text("T", "x" * 5000)) == sdg.MAX_CHARS


def test_head_scores_goals_and_metrics(tmp_path):
    head = sdg.Head.load(head_file(tmp_path))
    scores = head.scores(np.array([[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, 0]], np.float32))
    assert [sdg.tags(row) for row in scores] == [{3}, {6}, set()]
    shifted = scores.copy()
    shifted[1, 5] = 0.3
    found = sdg.consistency([scores, scores, shifted])
    assert found["same_set"] == 2 / 3 and found["mean_jaccard"] == 5 / 6 and found["max_score_difference"] > 0.6
    spread = sdg.diversity([{3}, {6}, {3, 6}, set()])
    assert spread["goals_present"] == 2 and spread["counts"] == {3: 2, 6: 2}
    assert abs(spread["evenness"] - np.log(2) / np.log(17)) < 1e-9


def test_sdg_job_stores_the_mean_of_three_runs(corpus, tmp_path, monkeypatch):
    db = corpus
    monkeypatch.setattr(sdg, "HEAD", head_file(tmp_path))
    calls = []

    def embed(texts):
        calls.append(len(texts))
        return np.array([[1.0, 0, 0, 0] if "Work 0" in t or "Work 2" in t else [0, 0, 1.0, 0] for t in texts],
                        np.float32)

    monkeypatch.setattr(sdg, "embed_in_process", embed)
    metric = run_job(db.get_bind(), handlers.sdg_classify, {"runs": 3})
    assert calls == [8, 8, 8] and metric["goals"] == 17 and metric["with_text"] == 8
    assert metric["consistency"]["same_set"] == 1.0 and metric["coverage"]["with_goal"] == 2 / 8
    assert metric["diversity"]["counts"] == {3: 2}
    assert len(db.scalars(select(Sdg)).all()) == 17
    assert len(db.scalars(select(PaperSdg)).all()) == 8 * 17


def test_one_run_on_a_cpu_by_default(corpus, tmp_path, monkeypatch):
    monkeypatch.setattr(sdg, "HEAD", head_file(tmp_path))
    monkeypatch.setattr(sdg, "embed_in_process", lambda texts: np.zeros((len(texts), 4), np.float32))
    monkeypatch.setattr(handlers.embeddings, "device", lambda: "cpu")
    assert run_job(corpus.get_bind(), handlers.sdg_classify)["runs"] == 1


def test_the_summary_scores_go_only_to_the_result(modeled, tmp_path, monkeypatch):
    db, _ = modeled
    monkeypatch.setattr(sdg, "HEAD", head_file(tmp_path))
    seen = []

    def embed(texts):
        seen.extend(texts)
        return np.zeros((len(texts), 4), np.float32)

    monkeypatch.setattr(sdg, "embed_in_process", embed)
    metric = run_job(db.get_bind(), handlers.sdg_classify, {"runs": 1, "text": "summary"})
    assert metric["text"] == "summary" and metric["with_text"] == 8 and len(metric["scores"]) == 8
    assert all(len(row) == 17 for row in metric["scores"].values()) and "stored_rows" not in metric
    assert all("Work " not in t for t in seen)
    assert not db.scalars(select(PaperSdg)).all()
