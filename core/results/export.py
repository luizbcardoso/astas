"""Everything an execution produced, as CSV and JSON under data/results/<run>/, each row with where it came from.

`python -m core.results.export data/results/<run>` (`make results RUN=<run>`), inside the run's worker. Every CSV
carries the provenance columns of PROVENANCE: the job that made the row, its kind, when it finished, the machine and
device it ran on, the execution and the code's commit (from the job's `job.started` event in LOG_DIR). Tables read
straight from the database (works, sections, files, review) name the table in `source` and the jobs that wrote it.
Nothing here computes a measure: `core.results.compare` does, from these files only.
"""
import csv
import json
import sys
from collections.abc import Iterable
from importlib import metadata
from pathlib import Path
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from core.config import get_settings
from core.corpus import embeddings, tokens
from core.db.models import (
    Authorship,
    Job,
    Metric,
    ModelRun,
    OpenAlexTopic,
    Paper,
    PaperFile,
    PaperLine,
    PaperProfile,
    PaperSection,
    PaperTopic,
    ResearchLine,
    ReviewItem,
    Topic,
)
from core.db.session import get_engine
from core.model import grid, reassign
from core.openalex import classify, sdg

PROVENANCE = ("job_id", "kind", "finished_at", "machine", "device", "execution", "commit", "source")


def started_events(log_dir: Path) -> dict[int, dict[str, Any]]:
    """job id -> the machine of its `job.started` event."""
    found: dict[int, dict[str, Any]] = {}
    for path in sorted((log_dir / "jobs").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            if event.get("action") == "job.started" and event.get("job_id") is not None:
                found[int(event["job_id"])] = event.get("machine") or {}
                break
    return found


def provenance(session: Session, log_dir: Path) -> dict[int, dict[str, Any]]:
    machines = started_events(log_dir)
    found = {}
    for job in session.scalars(select(Job).order_by(Job.id)):
        machine = machines.get(job.id, {})
        found[job.id] = {"job_id": job.id, "kind": job.kind,
                         "finished_at": job.finished_at.isoformat() if job.finished_at else "",
                         "machine": machine.get("gpu") or machine.get("cpu") or "", "device": machine.get("device", ""),
                         "execution": machine.get("run") or "", "commit": machine.get("commit") or ""}
    return found


def write(path: Path, columns: Iterable[str], rows: Iterable[dict[str, Any]]) -> int:
    columns = list(columns)
    count = 0
    with path.open("w", newline="", encoding="utf-8") as file:
        out = csv.DictWriter(file, fieldnames=columns, extrasaction="raise")
        out.writeheader()
        for row in rows:
            out.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, dict | list) else v
                          for k, v in row.items()})
            count += 1
    return count


class Exporter:
    def __init__(self, session: Session, out: Path, log_dir: Path) -> None:
        self.session, self.out = session, out
        self.jobs = list(session.scalars(select(Job).where(Job.status == "done").order_by(Job.id)))
        self.origin = provenance(session, log_dir)
        self.counts: dict[str, int] = {}

    def of(self, job: Job, source: str) -> dict[str, Any]:
        return {**self.origin[job.id], "source": source}

    def last(self, kind: str) -> Job | None:
        found = [job for job in self.jobs if job.kind == kind]
        return found[-1] if found else None

    def table(self, kinds: tuple[str, ...], source: str) -> dict[str, Any]:
        """Provenance of a table written by jobs: the last job of the kinds that write it."""
        found = [job for job in self.jobs if job.kind in kinds]
        if not found:
            return {**dict.fromkeys(PROVENANCE, ""), "source": source}
        return self.of(found[-1], source)

    def save(self, name: str, columns: Iterable[str], rows: Iterable[dict[str, Any]]) -> None:
        self.counts[name] = write(self.out / name, [*PROVENANCE, *columns], rows)

    # ---------- the jobs ----------

    def jobs_file(self) -> None:
        every = list(self.session.scalars(select(Job).order_by(Job.id)))
        with (self.out / "jobs.jsonl").open("w", encoding="utf-8") as file:
            for job in every:
                seconds = (job.finished_at - job.started_at).total_seconds() if job.finished_at and job.started_at \
                    else None
                file.write(json.dumps({**self.origin[job.id], "status": job.status, "params": job.params,
                                       "started_at": job.started_at.isoformat() if job.started_at else None,
                                       "seconds": seconds, "error": job.error, "result": job.result},
                                      ensure_ascii=False, default=str) + "\n")
        self.counts["jobs.jsonl"] = len(every)

    # ---------- P1: the corpus ----------

    def works(self) -> None:
        papers = grid.program_works(self.session)
        ids = [p.id for p in papers]
        supervisor = dict(self.session.execute(select(Authorship.paper_id, Authorship.researcher_id).where(
            Authorship.role == "advisor", Authorship.position == 0, Authorship.paper_id.in_(ids))).all())
        catalogue = dict(self.session.execute(
            select(PaperLine.paper_id, ResearchLine.name).join(ResearchLine, ResearchLine.id == PaperLine.line_id)
            .where(PaperLine.source == "capes", PaperLine.paper_id.in_(ids))).all())
        origin = self.table(("clean", "extract", "capes_lines"), "work.paper")
        self.save("works.csv", ("handle", "title", "program", "degree", "year", "text_status", "embargo_until",
                                "has_abstract_en", "has_abstract_pt", "metadata_language", "first_supervisor",
                                "capes_line"),
                  ({**origin, "handle": p.handle, "title": " ".join(p.title.split()), "program": p.program_id,
                    "degree": p.degree, "year": p.year,
                    "text_status": p.text_status, "embargo_until": p.embargo_until,
                    "has_abstract_en": bool(p.abstract_en),
                    "has_abstract_pt": bool(p.abstract_pt), "metadata_language": embeddings.metadata_language(p),
                    "first_supervisor": supervisor.get(p.id, ""), "capes_line": catalogue.get(p.id, "")}
                   for p in papers))
        files = self.session.execute(select(Paper.handle, PaperFile.original_name, PaperFile.bundle,
                                            PaperFile.access_status, PaperFile.name_signal, PaperFile.is_chosen,
                                            PaperFile.choice_reason, PaperFile.page_count)
                                     .join(Paper, Paper.id == PaperFile.paper_id).where(Paper.id.in_(ids))).all()
        self.save("files.csv", ("handle", "name", "bundle", "access_status", "name_signal", "is_chosen",
                                "choice_reason", "pages"),
                  ({**self.table(("clean", "extract"), "work.paper_file"), "handle": f[0], "name": f[1],
                    "bundle": f[2], "access_status": f[3], "name_signal": f[4], "is_chosen": f[5],
                    "choice_reason": f[6], "pages": f[7]} for f in files))
        sections = self.session.execute(select(Paper.handle, PaperSection.kind, PaperSection.status,
                                               PaperSection.method, PaperSection.char_count, PaperSection.tokens)
                                        .join(Paper, Paper.id == PaperSection.paper_id)
                                        .where(Paper.id.in_(ids))).all()
        self.save("sections.csv", ("handle", "section", "status", "method", "characters", "tokens"),
                  ({**self.table(("extract", "tokens"), "work.paper_section"), "handle": s[0], "section": s[1],
                    "status": s[2], "method": s[3], "characters": s[4], "tokens": s[5]} for s in sections))
        handles = dict(self.session.execute(select(Paper.id, Paper.handle)).all())
        self.save("review.csv", ("item", "review_kind", "handle", "status", "detail", "resolution", "resolved_at"),
                  ({**self.table(("clean", "extract"), "work.review_item"), "item": r.id, "review_kind": r.kind,
                    "handle": handles.get(r.paper_id or 0, ""), "status": r.status, "detail": r.detail,
                    "resolution": r.resolution, "resolved_at": r.resolved_at}
                   for r in self.session.scalars(select(ReviewItem).order_by(ReviewItem.id))))

    def words(self) -> None:
        """Words the LLM read (resumo, introduction, conclusion of the works with a full version), for the human
        reading time of 06 (words / 238 per minute)."""
        count = self.session.execute(text(
            "SELECT count(DISTINCT p.id), sum(array_length(regexp_split_to_array(trim(s.text), '\\s+'), 1)) "
            "FROM work.paper_section s JOIN work.paper p ON p.id = s.paper_id "
            "JOIN work.program g ON g.id = p.program_id "
            "WHERE g.process_enabled AND p.text_status = 'full' AND s.kind IN ('resumo', 'introduction', 'conclusion') "
            "AND s.status <> 'omitted' AND s.text IS NOT NULL")).one()
        self.save("words.csv", ("works", "words"),
                  [{**self.table(("extract",), "work.paper_section"), "works": count[0], "words": count[1]}])

    # ---------- P2: topics ----------

    def topics(self) -> None:
        """Every run of every topic search, its measures and assignments; the topics of each run."""
        jobs = [job for job in self.jobs if job.kind == "topics"]

        def job_of(run: ModelRun) -> Job | None:
            for job in jobs:
                if job.started_at and job.finished_at and run.started_at and \
                        job.started_at <= run.started_at <= job.finished_at:
                    return job
            return None

        runs = list(self.session.scalars(select(ModelRun).order_by(ModelRun.id)))
        metrics = {(m.run_id, m.name): m.value for m in self.session.scalars(select(Metric).where(
            Metric.topic_id.is_(None)))}
        names = sorted({name for _, name in metrics})
        origin = {run.id: self.of(job, "work.model_run") if (job := job_of(run)) else
                  {**dict.fromkeys(PROVENANCE, ""), "source": "work.model_run"} for run in runs}
        self.save("runs.csv", ("run", "text", "method", "clustering", "embedding", "setting", "seed", "chosen",
                               *names),
                  ({**origin[r.id], "run": r.id, "text": r.params.get("text"), "method": r.params.get("method"),
                    "clustering": r.params.get("clustering", ""), "embedding": r.params.get("embedding", ""),
                    "setting": r.params.get("setting"), "seed": r.params.get("seed"),
                    "chosen": bool(r.params.get("chosen")), **{n: metrics.get((r.id, n), "") for n in names}}
                   for r in runs))
        assigned = self.session.execute(select(Topic.run_id, Paper.handle, Topic.code)
                                        .join(PaperTopic, PaperTopic.topic_id == Topic.id)
                                        .join(Paper, Paper.id == PaperTopic.paper_id)
                                        .where(PaperTopic.is_primary).order_by(Topic.run_id, Paper.handle)).all()
        self.save("assignments.csv", ("run", "handle", "topic"),
                  ({**origin[a[0]], "source": "work.paper_topic", "run": a[0], "handle": a[1], "topic": a[2]}
                   for a in assigned))
        self.save("topics.csv", ("run", "topic", "label_en", "label_pt", "label_source", "terms"),
                  ({**origin[t.run_id], "source": "work.topic", "run": t.run_id, "topic": t.code,
                    "label_en": t.label.get("en", ""), "label_pt": t.label.get("pt", ""),
                    "label_source": t.label.get("source", ""), "terms": t.terms}
                   for t in self.session.scalars(select(Topic).order_by(Topic.run_id, Topic.code))))
        for run in runs:
            if run.params.get("chosen"):
                method = run.params.get("method")
                name = run.params["text"] + ("" if method == "bertopic" else f"-{method}")
                payload = {**reassign.labels_of(self.session, run.id), "text": name,
                           "execution": origin[run.id].get("execution"), "commit": origin[run.id].get("commit")}
                (self.out / f"labels-{name}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                                              encoding="utf-8")

    def reassignments(self) -> None:
        rows = []
        for job in self.jobs:
            if job.kind != "reassign":
                continue
            cross = job.result.get("cross") or {}
            answers = job.result.get("answers", {})
            for handle, truth in answers.get("truth", {}).items():
                rows.append({**self.of(job, "job.result"), "run": job.result.get("run"),
                             "cross": bool(cross), "labels_from": cross.get("from_execution", ""),
                             "labels_text": cross.get("from_text", ""), "provider": job.result.get("provider", ""),
                             "model": job.result.get("model", ""), "handle": handle, "truth": truth,
                             "answer": answers["model"].get(handle, "")})
        self.save("reassign.csv", ("run", "cross", "labels_from", "labels_text", "provider", "model", "handle", "truth",
                                   "answer"), rows)

    def facets(self) -> None:
        origin = {}
        for source in ("pdf", "metadata"):
            found = [j for j in self.jobs if j.kind == "profiles" and j.params.get("input", "pdf") == source]
            origin[source] = self.of(found[-1], "work.paper_profile") if found else {
                **dict.fromkeys(PROVENANCE, ""), "source": "work.paper_profile"}
        rows = self.session.execute(select(Paper.handle, PaperProfile.input, PaperProfile.provider, PaperProfile.model,
                                           PaperProfile.profile, PaperProfile.evidence)
                                    .join(Paper, Paper.id == PaperProfile.paper_id).order_by(Paper.handle)).all()
        self.save("profiles.csv", ("handle", "input", "provider", "model", "nanosystem", "application", "evidence"),
                  ({**origin[r[1]], "handle": r[0], "input": r[1], "provider": r[2], "model": r[3],
                    "nanosystem": (r[4].get("nanosystem") or {}).get("value", ""),
                    "application": (r[4].get("application") or {}).get("value", ""), "evidence": r[5]}
                   for r in rows))

    # ---------- P3: lines, OpenAlex, SDGs ----------

    def lines(self) -> None:
        rows = []
        for job in self.jobs:
            if job.kind != "lines":
                continue
            for found in job.result.get("evaluation", []):
                answers = found.get("answers", {})
                for handle, truth in answers.get("truth", {}).items():
                    rows.append({**self.of(job, "job.result"), "program": found["program"], "input": found["input"],
                                 "handle": handle, "truth": truth, "answer": answers["model"].get(handle, "")})
        self.save("lines.csv", ("program", "input", "handle", "truth", "answer"), rows)

    def openalex(self) -> None:
        rows = []
        for job in self.jobs:
            if job.kind != "openalex_classify":
                continue
            for number, run in enumerate(job.result.get("runs", [])):
                for handle, (source, scored) in run.items():
                    rows += [{**self.of(job, "job.result"), "input": job.result.get("text", "abstract"),
                              "route": job.result.get("route"), "repetition": number, "handle": handle,
                              "rank": rank, "topic": topic, "score": score, "answered_by": source}
                             for rank, (topic, score) in enumerate(scored, start=1)]
        self.save("openalex.csv", ("input", "route", "repetition", "handle", "rank", "topic", "score", "answered_by"),
                  rows)
        taxonomy = self.table(("openalex_taxonomy",), "work.openalex_topic")
        self.save("taxonomy.csv", ("id", "level", "name", "parent"),
                  ({**taxonomy, "id": t.id, "level": t.level, "name": t.name, "parent": t.parent_id or ""}
                   for t in self.session.scalars(select(OpenAlexTopic).order_by(OpenAlexTopic.id))))
        matched = self.last("openalex_match")
        if matched is not None:
            job = matched
            self.save("match.csv", ("handle", "status", "reason", "openalex_id", "title_similarity", "year",
                                    "type", "primary_topic", "topics", "sdgs", "best_candidates"),
                      ({**self.of(job, "job.result"), "handle": handle, "status": w["status"],
                        "reason": w.get("reason", ""), "openalex_id": w.get("openalex_id", ""),
                        "title_similarity": w.get("title_similarity", ""), "year": w.get("year", ""),
                        "type": w.get("type", ""), "primary_topic": w.get("primary_topic", ""),
                        "topics": w.get("topics", []), "sdgs": w.get("sdgs", []),
                        "best_candidates": w.get("best_candidates", [])}
                       for handle, w in job.result.get("per_work", {}).items()))

    def sdgs(self) -> None:
        rows = []
        for job in self.jobs:
            if job.kind != "sdg":
                continue
            for handle, scores in job.result.get("scores", {}).items():
                rows += [{**self.of(job, "job.result"), "input": job.result.get("text", "abstract"),
                          "runs": job.result.get("runs"), "handle": handle, "goal": goal, "score": score}
                         for goal, score in enumerate(scores, start=1)]
        self.save("sdg.csv", ("input", "runs", "handle", "goal", "score"), rows)

    # ---------- reproducibility ----------

    def versions(self) -> None:
        packages = sorted((d.metadata["Name"], d.version) for d in metadata.distributions())
        models = {"bge-m3": (embeddings.REPOSITORY, embeddings.REVISION), "specter2": embeddings.SPECTER2,
                  "e5-instruct": embeddings.E5_INSTRUCT, "qwen3-tokenizer": ("Qwen/Qwen3-14B", tokens.REVISION),
                  "openalex-topic-classifier": ("ourresearch/openalex-topic-classification", classify.RELEASE_COMMIT),
                  "openalex-sdg-embedder": (sdg.EMBEDDER, "")}
        settings = get_settings()
        llm = {"provider": settings.llm_provider, "ollama_model": settings.ollama_model,
               "deepseek_model": settings.deepseek_model, "openalex_route": settings.openalex_route}
        (self.out / "versions.json").write_text(json.dumps(
            {"python_packages": dict(packages), "models": {k: {"repository": r, "revision": v}
                                                           for k, (r, v) in models.items()},
             "llm": llm}, indent=1), encoding="utf-8")

    def everything(self) -> dict[str, int]:
        for step in (self.jobs_file, self.works, self.words, self.topics, self.reassignments, self.facets, self.lines,
                     self.openalex, self.sdgs, self.versions):
            step()
        return self.counts


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        sys.exit("usage: python -m core.results.export data/results/<run>")
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    with Session(get_engine()) as session:
        counts = Exporter(session, out, Path(get_settings().log_dir)).everything()
    print(json.dumps({"action": "results.exported", "metric": {"folder": str(out), "rows": counts}}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
