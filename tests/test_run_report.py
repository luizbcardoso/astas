"""The time and cost table, rebuilt from job logs alone."""
import csv
import json

from core import run_report


def write_log(folder, name, events):
    (folder / "jobs").mkdir(exist_ok=True)
    (folder / "jobs" / name).write_text("\n".join(json.dumps(e) for e in events) + "\n")


def test_each_job_gets_its_time_tokens_and_prices_and_each_machine_a_total(tmp_path):
    cpu = {"cpu": "Intel i7", "threads": 24}
    write_log(tmp_path, "3-profiles.jsonl", [
        {"action": "job.started", "machine": cpu},
        {"action": "llm.call", "metric": {"cached": False, "prompt_tokens": 1000, "output_tokens": 200,
                                          "cost_usd": 0.002}},
        {"action": "llm.call", "metric": {"cached": True, "prompt_tokens": 1000, "output_tokens": 200,
                                          "cost_usd": 0.0}},
        {"action": "job.finished", "status": "done", "seconds": 120.5}])
    write_log(tmp_path, "4-literature.jsonl", [
        {"action": "job.started", "machine": cpu},
        {"action": "openalex.call", "metric": {"kind": "search", "cost_usd": 0.001}},
        {"action": "openalex.call", "metric": {"kind": "list", "cost_usd": 0.0001}},
        {"action": "job.finished", "status": "done", "seconds": 60.0}])
    table = run_report.write(tmp_path)
    profiles, literature, total = table
    assert (profiles["kind"], profiles["llm_calls"], profiles["llm_cached"], profiles["prompt_tokens"]) == (
        "profiles", 2, 1, 1000)
    assert literature["openalex_calls"] == 2 and round(literature["openalex_usd"], 4) == 0.0011
    assert total["machine"] == "Intel i7 (24 threads)" and total["seconds"] == 180.5
    assert "| profiles | Intel i7 (24 threads) | done | 120.5 |" in (tmp_path / "report.md").read_text()
    assert len(list(csv.DictReader((tmp_path / "report.csv").open()))) == 3
