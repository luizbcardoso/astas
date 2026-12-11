"""The machine a job runs on, written at the start of every job so its times can be compared across machines."""
import os
import platform
from pathlib import Path
from typing import Any


def cpu_model() -> str:
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def machine() -> dict[str, Any]:
    """The hardware, plus the execution (`ASTAS_RUN`, from config/run/<run>.env) and the code's commit
    (`ASTAS_COMMIT`, set by the Makefile when it builds), so every number can be traced to its run and code."""
    report: dict[str, Any] = {"cpu": cpu_model(), "threads": os.cpu_count(), "python": platform.python_version(),
                              "run": os.environ.get("ASTAS_RUN") or None,
                              "commit": os.environ.get("ASTAS_COMMIT") or None}
    try:
        import torch
    except ImportError:
        return report
    report["torch"] = torch.__version__
    report["device"] = "cuda" if torch.cuda.is_available() else "cpu"
    if report["device"] == "cuda":
        properties = torch.cuda.get_device_properties(0)
        report["gpu"] = properties.name
        report["gpu_memory_gb"] = round(properties.total_memory / 1024**3, 1)
    return report
