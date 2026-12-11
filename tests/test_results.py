"""An execution's results as files: every row with the job, machine, execution and commit it came from."""
import csv
import json

from core.config import get_settings
from core.jobs import enqueue, run_once
from core.results.export import PROVENANCE, Exporter
from worker.handlers import HANDLERS


def run(engine, kind, params=None):
    job_id = enqueue(engine, kind, params or {})
    assert run_once(engine, "w1", HANDLERS) == "done"
    return job_id


def rows(path):
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def test_the_export_traces_every_row_to_its_job(corpus, tmp_path, monkeypatch):
    from pathlib import Path

    monkeypatch.setenv("ASTAS_RUN", "r1")
    monkeypatch.setenv("ASTAS_COMMIT", "abc123")
    engine = corpus.get_bind()
    run(engine, "profiles")
    topics = run(engine, "topics", {"text": "abstract", "method": "nmf", "settings": [2], "seeds": [0, 1]})
    run(engine, "labels")
    reassigned = run(engine, "reassign")
    out = tmp_path / "r1"
    out.mkdir()
    counts = Exporter(corpus, out, Path(get_settings().log_dir)).everything()
    assert counts["works.csv"] == 8 and counts["runs.csv"] == 2 and counts["assignments.csv"] == 16
    runs = rows(out / "runs.csv")
    assert list(runs[0])[:len(PROVENANCE)] == list(PROVENANCE)
    assert {r["job_id"] for r in runs} == {str(topics)} and {r["execution"] for r in runs} == {"r1"}
    assert {r["commit"] for r in runs} == {"abc123"} and sum(r["chosen"] == "True" for r in runs) == 1
    answers = rows(out / "reassign.csv")
    assert len(answers) == 8 and {a["job_id"] for a in answers} == {str(reassigned)}
    assert {a["cross"] for a in answers} == {"False"}
    labels = json.loads((out / "labels-abstract-nmf.json").read_text(encoding="utf-8"))
    assert labels["execution"] == "r1" and len(labels["members"]) == 8
    assert rows(out / "profiles.csv")[0]["nanosystem"]
    assert "scikit-learn" in json.loads((out / "versions.json").read_text())["python_packages"]
    assert [json.loads(line)["kind"] for line in (out / "jobs.jsonl").read_text().splitlines()] == [
        "profiles", "topics", "labels", "reassign"]
