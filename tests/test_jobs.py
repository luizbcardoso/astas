import json
import threading
import time
from collections import Counter

import pytest
from sqlalchemy import text

from core.config import get_settings
from core.jobs import JobContext, claim, enqueue, execute, request_cancel, requeue_stalled, run_once
from core.log import job_file
from worker import __main__ as worker_cli

FAST = {"items": 3, "seconds": 0}


def sample(context: JobContext) -> None:
    """`items` steps of `seconds` each, with progress, log and cancellation between them."""
    items = int(context.params.get("items", 5))
    for item in range(1, items + 1):
        context.check_cancel()
        time.sleep(float(context.params.get("seconds", 0)))
        context.progress(item / items)
        context.log("sample.item", item=item, of=items)
    context.metric["items"] = items


HANDLERS = {"sample": sample}


def job(engine, job_id):
    with engine.connect() as connection:
        return connection.execute(text("SELECT * FROM work.job WHERE id = :id"), {"id": job_id}).mappings().one()


def test_sample_job_goes_from_queued_to_done(db):
    engine = db.get_bind()
    job_id = enqueue(engine, "sample", FAST)
    assert job(engine, job_id)["status"] == "queued"
    assert run_once(engine, "w1", HANDLERS) == "done"
    row = job(engine, job_id)
    assert row["status"] == "done" and row["progress"] == 1 and row["attempts"] == 1
    assert row["log"].count('"action": "sample.item"') == 3
    assert '"action": "job.finished"' in row["log"]
    assert row["started_at"] <= row["finished_at"]


@pytest.fixture
def own_log_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("LOG_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield tmp_path
    get_settings.cache_clear()


def test_a_job_writes_its_own_log_file_with_the_machine(db, own_log_dir):
    engine = db.get_bind()
    job_id = enqueue(engine, "sample", FAST)
    run_once(engine, "w1", HANDLERS)
    events = [json.loads(line) for line in job_file(job_id, "sample").read_text().splitlines()]
    assert [e["action"] for e in events] == ["job.started"] + ["sample.item"] * 3 + ["job.finished"]
    assert events[0]["params"] == FAST and events[0]["machine"]["threads"] > 0
    assert events[-1]["status"] == "done" and events[-1]["seconds"] >= 0 and events[-1]["metric"] == {"items": 3}


def test_a_locked_job_is_skipped_not_shared(db):
    engine = db.get_bind()
    first, second = enqueue(engine, "sample", FAST), enqueue(engine, "sample", FAST)
    with engine.connect() as holder, holder.begin():
        holder.execute(text("SELECT id FROM work.job WHERE id = :id FOR UPDATE"), {"id": first})
        assert claim(engine, "w2") == second


def test_two_workers_never_take_the_same_job(db):
    engine = db.get_bind()
    jobs = [enqueue(engine, "sample", {"items": 1, "seconds": 0.01}) for _ in range(12)]
    executed: Counter = Counter()
    lock = threading.Lock()

    def counting(context):
        with lock:
            executed[context.id] += 1
        HANDLERS["sample"](context)

    def work(name):
        idle = 0
        while idle < 20:
            if run_once(engine, name, {"sample": counting}) is None:
                idle += 1
                threading.Event().wait(0.02)

    workers = [threading.Thread(target=work, args=(f"w{n}",)) for n in range(4)]
    for thread in workers:
        thread.start()
    for thread in workers:
        thread.join()
    assert set(executed) == set(jobs)
    assert all(count == 1 for count in executed.values())
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM work.job WHERE status = 'done'")).scalar_one() == 12


def test_only_one_job_runs_at_a_time(db):
    engine = db.get_bind()
    enqueue(engine, "sample", FAST)
    enqueue(engine, "sample", FAST)
    assert claim(engine, "w1") is not None
    assert claim(engine, "w2") is None


def test_stalled_job_returns_to_the_queue_then_fails(db):
    engine = db.get_bind()
    job_id = enqueue(engine, "sample", FAST)
    for attempt in range(1, 4):
        assert claim(engine, "w1") == job_id
        with engine.begin() as connection:
            connection.execute(text("UPDATE work.job SET heartbeat_at = now() - interval '10 minutes'"))
        assert requeue_stalled(engine, stall_seconds=60) == [job_id]
        expected = "queued" if attempt < 3 else "failed"
        assert job(engine, job_id)["status"] == expected
    assert job(engine, job_id)["error"] == "stalled too many times"


def test_heartbeat_keeps_a_long_job_alive(db):
    engine = db.get_bind()
    job_id = enqueue(engine, "sample", {"items": 1, "seconds": 0.6})
    claim(engine, "w1")
    with engine.begin() as connection:
        connection.execute(text("UPDATE work.job SET heartbeat_at = now() - interval '1 hour'"))
    execute(engine, job_id, HANDLERS, heartbeat_seconds=0.1)
    row = job(engine, job_id)
    assert row["status"] == "done" and row["heartbeat_at"] > row["started_at"]


def test_cancellation_is_checked_between_items(db):
    engine = db.get_bind()
    job_id = enqueue(engine, "sample", {"items": 50, "seconds": 0.02})
    claim(engine, "w1")
    runner = threading.Thread(target=execute, args=(engine, job_id, HANDLERS))
    runner.start()
    threading.Event().wait(0.2)
    assert request_cancel(engine, job_id) == "running"
    runner.join()
    row = job(engine, job_id)
    assert row["status"] == "cancelled" and 0 < row["progress"] < 1


def test_a_queued_job_is_cancelled_at_once(db):
    engine = db.get_bind()
    job_id = enqueue(engine, "sample", FAST)
    assert request_cancel(engine, job_id) == "cancelled"
    assert claim(engine, "w1") is None


def test_failure_and_unknown_kind_are_recorded(db):
    engine = db.get_bind()

    def broken(context):
        raise RuntimeError("disk full")

    failing = enqueue(engine, "broken")
    assert run_once(engine, "w1", {"broken": broken}) == "failed"
    assert job(engine, failing)["error"] == "RuntimeError: disk full"
    unknown = enqueue(engine, "mystery")
    assert run_once(engine, "w1", HANDLERS) == "failed"
    assert "unknown job kind 'mystery'" in job(engine, unknown)["error"]


def test_a_result_with_nan_or_infinity_is_stored_with_nulls(db):
    engine = db.get_bind()

    def grid(context):
        context.metric.update({"npmi": float("nan"), "runs": [{"silhouette": float("inf"), "k": 12}]})

    job_id = enqueue(engine, "grid")
    assert run_once(engine, "w1", {"grid": grid}) == "done"
    assert job(engine, job_id)["result"] == {"npmi": None, "runs": [{"silhouette": None, "k": 12}]}


def test_cli_enqueues_into_the_same_queue(db, capsys, monkeypatch):
    monkeypatch.setattr(worker_cli, "HANDLERS", HANDLERS)
    assert worker_cli.main(["enqueue", "sample", "--params", '{"items": 2, "seconds": 0}']) == 0
    job_id = int(capsys.readouterr().out.strip().splitlines()[-1])
    assert job(db.get_bind(), job_id)["params"] == {"items": 2, "seconds": 0}


def test_cli_waits_for_a_job_and_fails_when_it_fails(db, capsys, monkeypatch):
    engine = db.get_bind()
    good, bad = enqueue(engine, "sample", FAST), enqueue(engine, "missing-kind")
    run_once(engine, "w1", HANDLERS)
    run_once(engine, "w1", HANDLERS)
    assert worker_cli.main(["wait", str(good), "--every", "0"]) == 0
    assert worker_cli.main(["wait", str(bad), "--every", "0"]) == 1
    assert capsys.readouterr().out.splitlines()[-1].startswith("failed: LookupError")


def test_every_job_records_its_run_and_commit(db, own_log_dir, monkeypatch):
    monkeypatch.setenv("ASTAS_RUN", "r1")
    monkeypatch.setenv("ASTAS_COMMIT", "abc123def456")
    engine = db.get_bind()
    job_id = enqueue(engine, "sample", FAST)
    run_once(engine, "w1", HANDLERS)
    started = json.loads(job_file(job_id, "sample").read_text().splitlines()[0])
    assert started["machine"]["run"] == "r1" and started["machine"]["commit"] == "abc123def456"
