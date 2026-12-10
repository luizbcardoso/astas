import json

import pytest

from core.config import get_settings
from core.log import daily_file, job_file, job_log, log_event, timed


@pytest.fixture(autouse=True)
def log_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("LOG_DIR", str(tmp_path))
    for name, value in {"POSTGRES_DB": "astas", "POSTGRES_USER": "astas", "POSTGRES_PASSWORD": "x",
                        "TEDE_OAI_URL": "http://tede.example"}.items():
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    yield tmp_path
    get_settings.cache_clear()


def lines(capsys):
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def test_one_json_line_with_the_three_fields(capsys):
    log_event("harvest.page", {"records": 100}, 1.23456, program="ppgnano")
    [record] = lines(capsys)
    assert record["action"] == "harvest.page"
    assert record["metric"] == {"records": 100}
    assert record["seconds"] == 1.235
    assert record["program"] == "ppgnano"
    assert record["time"].endswith("+00:00")


def test_the_line_is_also_appended_to_the_file(log_dir):
    path = job_file(7, "harvest")
    log_event("job.started", to=path)
    log_event("job.finished", seconds=2.0, to=path)
    assert path == log_dir / "jobs" / "7-harvest.jsonl"
    assert [json.loads(line)["action"] for line in path.read_text().splitlines()] == ["job.started", "job.finished"]


def test_inside_a_job_every_event_goes_to_its_file(log_dir):
    path = job_file(8, "embed")
    with job_log(path):
        log_event("llm.call", {"cost_usd": 0.001})
    log_event("outside")
    assert [json.loads(line)["action"] for line in path.read_text().splitlines()] == ["llm.call"]


def test_admin_actions_go_to_a_file_per_day(log_dir):
    log_event("admin.login", to=daily_file("admin"))
    [path] = log_dir.glob("admin-*.jsonl")
    assert path == daily_file("admin")


def test_timed_measures_and_keeps_metrics(capsys):
    with timed("extract.work", handle="1000") as metric:
        metric["pages"] = 120
    [record] = lines(capsys)
    assert record["status"] == "ok"
    assert record["metric"] == {"pages": 120}
    assert record["seconds"] >= 0


def test_timed_logs_errors_and_reraises(capsys):
    with pytest.raises(ValueError), timed("extract.work"):
        raise ValueError("broken PDF")
    [record] = lines(capsys)
    assert record["status"] == "error"
    assert record["error"] == "ValueError: broken PDF"


def test_secrets_are_redacted(capsys):
    log_event("admin.setup", password="hunter2hunter2", setup_token="abc", email="a@b.c", prompt_tokens=900)
    [record] = lines(capsys)
    assert record["password"] == "***" and record["setup_token"] == "***"
    assert record["email"] == "a@b.c" and record["prompt_tokens"] == 900


def test_portuguese_text_stays_readable(capsys):
    line = log_event("label.saved", label="Nanopartículas")
    assert "Nanopartículas" in line
    assert lines(capsys)[0]["label"] == "Nanopartículas"
