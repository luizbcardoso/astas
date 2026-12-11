"""Label quality by reassignment: every work goes back to the topic whose label the LLM picks."""
from core.model import reassign
from tests.conftest import run_job
from worker import handlers


def test_reassignment_measures():
    found = reassign.measures({"a": "T01", "b": "T01", "c": "T02"}, {"a": "T01", "b": "T02", "c": "T02"})
    assert found["accuracy"] == 2 / 3 and found["recall"] == {"T01": 0.5, "T02": 1.0} and found["unparsed"] == 0
    assert reassign.parse('{"topic": 3}', 2) is None and reassign.parse('{"topic": 2}', 2) == 2
    assert reassign.parse("x", 2) is None


def test_every_work_goes_back_to_its_topic_when_the_labels_describe_them(modeled):
    db, run_id = modeled
    run_job(db.get_bind(), handlers.label_topics, {"run": run_id})
    report = run_job(db.get_bind(), handlers.reassign_works)
    assert report["run"] == run_id and report["works"] == 8
    assert report["accuracy"] == 1 and report["kappa"] == 1 and report["unparsed"] == 0
    assert report["answers"]["model"] == report["answers"]["truth"]


def test_the_cross_reassignment_reads_another_executions_labels(modeled, tmp_path):
    import json

    db, run_id = modeled
    run_job(db.get_bind(), handlers.label_topics, {"run": run_id})
    given = {**reassign.labels_of(db, run_id), "execution": "r1", "text": "abstract"}
    swapped = {"T01": "T02", "T02": "T01"}
    given["members"] = {handle: swapped[code] for handle, code in given["members"].items()}
    path = tmp_path / "labels-abstract.json"
    path.write_text(json.dumps(given), encoding="utf-8")
    report = run_job(db.get_bind(), handlers.reassign_works, {"labels_file": str(path)})
    assert report["cross"] == {"labels_file": str(path), "from_execution": "r1", "from_text": "abstract",
                               "from_run": run_id}
    assert report["works"] == 8 and report["accuracy"] == 0 and report["answers"]["truth"] == given["members"]


def test_labels_of_works_missing_here_are_refused(modeled):
    import pytest

    db, run_id = modeled
    given = reassign.labels_of(db, run_id)
    given["members"]["UFN-BDTD/999"] = "T01"
    with pytest.raises(ValueError, match="not in this database"):
        reassign.reassign(db, given, lambda *args: None)
