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
