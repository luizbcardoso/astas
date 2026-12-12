"""The execution files of config/run: what each run changes over .env, never a secret."""
from pathlib import Path

RUNS = Path("config/run")
ALLOWED = {"ASTAS_RUN", "LOG_DIR", "COMPOSE_PROFILES", "LLM_PROVIDER", "OLLAMA_MODEL", "DEEPSEEK_MODEL", "LLM_FALLBACK",
           "OPENALEX_ROUTE", "TOPIC_TEXT", "TOPIC_METHOD", "TOPIC_CLUSTERING", "TOPIC_EMBEDDING"}


def values(path: Path) -> dict[str, str]:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
    return dict(line.split("=", 1) for line in lines)


def test_every_run_file_names_its_run_and_holds_no_secret():
    found = {path.stem: values(path) for path in RUNS.glob("*.env")}
    assert set(found) == {"common", "r1", "r2", "r3", "gpu", "cpu", "cpu-smoke", "pub"}
    for run, settings in found.items():
        assert set(settings) <= ALLOWED, run
        assert settings["ASTAS_RUN"] == run and settings["LOG_DIR"] == f"logs/{run}"


def test_the_gpu_runs_are_local_and_the_cpu_runs_use_the_apis():
    for run in ("common", "r1", "r2", "r3", "gpu", "pub"):
        settings = values(RUNS / f"{run}.env")
        assert (settings["COMPOSE_PROFILES"], settings["LLM_PROVIDER"], settings["OPENALEX_ROUTE"]) == (
            "gpu", "ollama", "gpu")
    for run in ("cpu", "cpu-smoke"):
        settings = values(RUNS / f"{run}.env")
        assert (settings["COMPOSE_PROFILES"], settings["LLM_PROVIDER"], settings["OPENALEX_ROUTE"]) == (
            "cpu", "deepseek", "api")


def test_the_gpu_runs_and_the_dashboard_copy_differ_only_in_their_name():
    base = {k: v for k, v in values(RUNS / "r1.env").items() if k not in ("ASTAS_RUN", "LOG_DIR")}
    for run in ("r2", "r3", "pub"):  # pub: the copy of r1 that only feeds the dashboard
        assert {k: v for k, v in values(RUNS / f"{run}.env").items() if k not in ("ASTAS_RUN", "LOG_DIR")} == base
