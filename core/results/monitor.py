"""The machine's load while an execution runs, every 5 s, to logs/<run>/resources.csv: GPU use and memory
(nvidia-smi, when there is one) and the worker container's CPU and memory (docker stats). Standard library only:
it runs on the host, beside the containers (`make monitor RUN=<run>`), until it is stopped. The comparison crosses
these rows with each job's start and end.
"""
import csv
import subprocess  # noqa: S404 - fixed commands, no shell
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

COLUMNS = ("time", "gpu_percent", "gpu_memory_mb", "worker_cpu_percent", "worker_memory_mb")
EVERY = 5.0


def command(arguments: list[str]) -> str:
    try:
        return subprocess.run(arguments, capture_output=True, text=True, timeout=20, check=False).stdout.strip()  # noqa: S603
    except (OSError, subprocess.TimeoutExpired):
        return ""


def gpu() -> tuple[str, str]:
    found = command(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"])
    parts = [p.strip() for p in found.splitlines()[0].split(",")] if found else []
    return (parts[0], parts[1]) if len(parts) == 2 else ("", "")


def megabytes(text: str) -> str:
    """'1.5GiB' or '512MiB' -> megabytes, as docker stats writes memory use."""
    units = {"KiB": 1 / 1024, "MiB": 1.0, "GiB": 1024.0, "TiB": 1024.0 ** 2, "B": 1 / 1024 ** 2}
    for unit, factor in units.items():
        if text.endswith(unit):
            try:
                return f"{float(text[:-len(unit)]) * factor:.0f}"
            except ValueError:
                return ""
    return ""


def worker(container: str) -> tuple[str, str]:
    found = command(["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}};{{.MemUsage}}", container])
    if ";" not in found:
        return "", ""
    cpu, memory = found.split(";", 1)
    return cpu.rstrip("%"), megabytes(memory.split("/")[0].strip())


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        sys.exit("usage: python3 core/results/monitor.py logs/<run>/resources.csv <worker container>")
    path, container = Path(argv[0]), argv[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as file:
        out = csv.writer(file)
        if new:
            out.writerow(COLUMNS)
        while True:
            start = time.monotonic()
            out.writerow([datetime.now(UTC).isoformat(timespec="seconds"), *gpu(), *worker(container)])
            file.flush()
            time.sleep(max(0.0, EVERY - (time.monotonic() - start)))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
