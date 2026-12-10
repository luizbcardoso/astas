"""Time and cost of every job, read from the job logs under LOG_DIR: one row per job with its machine, duration,
items, LLM tokens and price, and OpenAlex calls and price, then the totals per machine. Written as Markdown and CSV
next to the logs (`report.md`, `report.csv`) by `make report-run`; the logs are the only source, so anyone can rebuild
the table from their own run.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from core.config import get_settings

COLUMNS = ("job", "kind", "machine", "status", "seconds", "llm_calls", "llm_cached", "prompt_tokens",
           "output_tokens", "llm_usd", "openalex_calls", "openalex_usd")


def machine_name(machine: dict[str, Any]) -> str:
    return machine.get("gpu") or f"{machine.get('cpu', '?')} ({machine.get('threads', '?')} threads)"


def job_row(path: Path) -> dict[str, Any]:
    row: dict[str, Any] = dict.fromkeys(COLUMNS, 0)
    row.update({"job": int(path.stem.split("-", 1)[0]), "kind": path.stem.split("-", 1)[1], "machine": "",
                "status": "running", "llm_usd": 0.0, "openalex_usd": 0.0})
    for line in path.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        metric = event.get("metric") or {}
        if event["action"] == "job.started":
            row["machine"] = machine_name(event.get("machine") or {})
        elif event["action"] == "job.finished":
            row["status"], row["seconds"] = event.get("status"), event.get("seconds") or 0
        elif event["action"] == "llm.call":
            row["llm_calls"] += 1
            row["llm_cached"] += bool(metric.get("cached"))
            row["prompt_tokens"] += 0 if metric.get("cached") else metric.get("prompt_tokens") or 0
            row["output_tokens"] += 0 if metric.get("cached") else metric.get("output_tokens") or 0
            row["llm_usd"] += metric.get("cost_usd") or 0.0
        elif event["action"] == "openalex.call":
            row["openalex_calls"] += 1
            row["openalex_usd"] += metric.get("cost_usd") or 0.0
    return row


def rows(log_dir: Path) -> list[dict[str, Any]]:
    return sorted((job_row(path) for path in (log_dir / "jobs").glob("*.jsonl")), key=lambda row: row["job"])


def totals(found: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_machine: dict[str, dict[str, Any]] = defaultdict(lambda: dict.fromkeys(COLUMNS[4:], 0))
    for row in found:
        for column in COLUMNS[4:]:
            by_machine[row["machine"]][column] += row[column]
    return [{"job": "", "kind": "total", "machine": machine, "status": "", **values}
            for machine, values in by_machine.items()]


def cell(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.4f}" if value < 10 else f"{value:.1f}"
    return str(value)


def markdown(table: list[dict[str, Any]]) -> str:
    lines = ["| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    lines += ["| " + " | ".join(cell(row[c]) for c in COLUMNS) + " |" for row in table]
    return "\n".join(lines) + "\n"


def write(log_dir: Path) -> list[dict[str, Any]]:
    found = rows(log_dir)
    table = found + totals(found)
    (log_dir / "report.md").write_text(markdown(table), encoding="utf-8")
    with (log_dir / "report.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(table)
    return table


if __name__ == "__main__":
    sys.stdout.write(markdown(write(Path(get_settings().log_dir))))
