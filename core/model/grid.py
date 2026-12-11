"""The number of topics, chosen over a range of settings and seeds for the configured text and model.

Each setting (the number of topics K, or the smallest group size for HDBSCAN) runs with every seed, and every run is
stored with its measures. The setting is chosen by a fixed rule: among the settings whose mean diversity is at least
0.7 with at least 5 effective topics, the one with the highest mean NPMI (the most diverse one if none qualifies);
its chosen run is the medoid seed. Coverage, silhouette and supervisor agreement count every work of the program,
those without the text as one group.
"""
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import numpy as np
from sklearn.metrics import adjusted_rand_score
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.config import get_settings
from core.corpus.embeddings import abstract_text, metadata_language, metadata_text
from core.db.models import (
    Authorship,
    Embedding,
    Facet,
    LiteratureItem,
    Metric,
    ModelRun,
    Paper,
    PaperProfile,
    PaperProjection,
    PaperTopic,
    Program,
    RelatedWork,
    Snapshot,
    Topic,
)
from core.model import metrics, nmf, tokens, topics

TOPIC_NUMBERS = (5, 8, 10, 12, 15, 20, 25, 30)
MIN_SIZES = (4, 6, 8, 10, 12, 15)
SEEDS = (0, 1, 2, 3, 4)
MIN_DIVERSITY, MIN_EFFECTIVE = 0.7, 5
RUN_MEASURES = ("n_topics", "effective_topics", "coverage", "npmi", "c_v", "diversity", "silhouette_all",
                "supervisor_ami_all")


@dataclass(frozen=True)
class Model:
    """What is modeled and how: `text` is `profile` (the LLM profile), `abstract` (English title, abstract and
    keywords; the works without an English abstract are left out), `metadata` (the same in Portuguese for those) or
    `profile_metadata` (the LLM profile written from the metadata only, the ablation)."""

    text: str
    method: str
    clustering: str
    embedding: str

    @classmethod
    def configured(cls, **overrides: str) -> "Model":
        config = get_settings()
        values = {"text": config.topic_text, "method": config.topic_method, "clustering": config.topic_clustering,
                  "embedding": config.topic_embedding}
        return cls(**{**values, **{name: value for name, value in overrides.items() if value}})

    def params(self) -> dict[str, str]:
        if self.method != "bertopic":
            return {"text": self.text, "method": self.method}
        return {"text": self.text, "method": self.method, "clustering": self.clustering, "embedding": self.embedding}

    def settings(self) -> tuple[int, ...]:
        return MIN_SIZES if topics.by_min_size(self.method, self.clustering) else TOPIC_NUMBERS


@dataclass
class Text:
    handles: list[str]
    token_lists: list[list[str]]
    data: nmf.Matrix
    vectors: np.ndarray | None


def program_works(session: Session) -> list[Paper]:
    return list(session.scalars(select(Paper).join(Program, Program.id == Paper.program_id)
                                .where(Program.process_enabled).order_by(Paper.id)))


def first_supervisors(session: Session, papers: list[Paper]) -> list[str]:
    rows = session.execute(select(Authorship.paper_id, Authorship.researcher_id)
                           .where(Authorship.role == "advisor", Authorship.position == 0)).all()
    first = {paper_id: researcher for paper_id, researcher in rows}
    return [str(first.get(paper.id, "unknown")) for paper in papers]


def vectors_of(session: Session, papers: list[Paper], model: str, input_name: str) -> np.ndarray | None:
    found = dict(session.execute(select(Embedding.paper_id, Embedding.vector)
                                 .where(Embedding.model == model, Embedding.input == input_name)).all())
    if any(paper.id not in found for paper in papers):
        return None
    return np.array([found[paper.id] for paper in papers], dtype=float)


def texts_of(session: Session, text: str, papers: list[Paper]) -> dict[int, str | None]:
    if text == "abstract":
        return {p.id: abstract_text(p) for p in papers}
    if text == "metadata":
        return {p.id: metadata_text(p) for p in papers}
    source = "metadata" if text == "profile_metadata" else "pdf"
    profiles = dict(session.execute(select(PaperProfile.paper_id, PaperProfile.text)
                                    .where(PaperProfile.input == source)).all())
    return {p.id: profiles.get(p.id) for p in papers}


def tokenized_by_language(texts: list[str], languages: list[str]) -> list[list[str]]:
    """Each language through its own spaCy model, plural map and phrases, back in the input order; works with no
    abstract (title and keywords only) are read as Portuguese, the language of the title."""
    found: list[list[str]] = [[] for _ in texts]
    for language in ("en", "pt"):
        indexes = [i for i, lang in enumerate(languages) if (lang == "en") == (language == "en")]
        if indexes:
            for i, token_list in zip(indexes, tokens.tokenize([texts[i] for i in indexes], language).tokens,
                                     strict=True):
                found[i] = token_list
    return found


def build_text(session: Session, model: Model, papers: list[Paper]) -> Text:
    texts = texts_of(session, model.text, papers)
    chosen = [p for p in papers if texts[p.id]]
    if model.text == "metadata":
        token_lists = tokenized_by_language([texts[p.id] or "" for p in chosen], [metadata_language(p) for p in chosen])
    else:
        token_lists = tokens.tokenize([texts[p.id] or "" for p in chosen], "en").tokens
    vectors = vectors_of(session, chosen, model.embedding, model.text) if model.method == "bertopic" else None
    if model.method == "bertopic" and vectors is None:
        raise ValueError(f"no {model.embedding} vectors of the {model.text} text: run the jobs that make them first")
    return Text([p.handle for p in chosen], token_lists, nmf.matrix(token_lists), vectors)


def aligned(labels: list[int], handles: list[str], all_handles: list[str]) -> list[int]:
    by_handle = dict(zip(handles, labels, strict=True))
    return [by_handle.get(handle, metrics.LEFT_OUT) for handle in all_handles]


def store(session: Session, program_id: int, params: dict[str, Any], run: Any, handles: list[str],
          ids: dict[str, int], measures: dict[str, float]) -> int:
    started = datetime.now().astimezone()
    row = ModelRun(program_id=program_id, params={**params, "n_topics": len(run.topics)}, status="done",
                   started_at=started, finished_at=started)
    session.add(row)
    session.flush()
    topic_ids = {}
    for number, words in run.topics.items():
        topic = Topic(run_id=row.id, code=f"T{int(number) + 1:02d}", terms=words)
        session.add(topic)
        session.flush()
        topic_ids[number] = topic.id
    for handle, label in zip(handles, run.labels, strict=True):
        if label != metrics.LEFT_OUT:
            session.add(PaperTopic(paper_id=ids[handle], topic_id=topic_ids[label], weight=1.0, is_primary=True))
    for name, value in measures.items():
        if value is not None and not np.isnan(value):
            session.add(Metric(run_id=row.id, name=name, value=float(value)))
    return row.id


def protected(session: Session, run_ids: list[int]) -> set[int]:
    """Runs that later steps built on (labels, facets, similar works, projection, literature, a snapshot): a new
    search keeps them instead of deleting them with what hangs on them."""
    kept: set[int] = set()
    for table in (Facet, RelatedWork, PaperProjection, LiteratureItem, Snapshot):
        kept |= set(session.scalars(select(table.run_id).where(table.run_id.in_(run_ids)).distinct()))
    labelled = select(Topic.run_id).where(Topic.run_id.in_(run_ids),
                                          Topic.label["source"].astext.in_(("llm", "edited"))).distinct()
    return kept | set(session.scalars(labelled))


def key(params: dict[str, Any]) -> tuple:
    return tuple(sorted((name, value) for name, value in params.items()
                        if name in ("text", "method", "clustering", "embedding", "setting", "seed")))


def clear(session: Session, model: Model) -> dict[tuple, int]:
    """Deletes the earlier runs of `model` except the protected ones, which are returned by their key."""
    wanted = model.params()
    runs = [run for run in session.scalars(select(ModelRun))
            if all(run.params.get(name) == value for name, value in wanted.items())]
    keep = protected(session, [run.id for run in runs])
    old = [run.id for run in runs if run.id not in keep]
    if old:
        topic_ids = select(Topic.id).where(Topic.run_id.in_(old))
        session.execute(delete(PaperTopic).where(PaperTopic.topic_id.in_(topic_ids)))
        session.execute(delete(Metric).where(Metric.run_id.in_(old)))
        session.execute(delete(Topic).where(Topic.run_id.in_(old)))
        session.execute(delete(ModelRun).where(ModelRun.id.in_(old)))
    return {key(run.params): run.id for run in runs if run.id in keep}


def refresh(session: Session, run_id: int, labels: list[int], measures: dict[str, float],
            all_handles: list[str]) -> bool:
    """A kept run met again: its measures are replaced and whether the new run gave the same partition is returned."""
    stored = dict(session.execute(select(Paper.handle, Topic.code).join(PaperTopic, PaperTopic.paper_id == Paper.id)
                                  .join(Topic, Topic.id == PaperTopic.topic_id)
                                  .where(Topic.run_id == run_id, PaperTopic.is_primary)).all())
    before = [int(stored[h][1:]) - 1 if h in stored else metrics.LEFT_OUT for h in all_handles]
    session.execute(delete(Metric).where(Metric.run_id == run_id))
    for name, value in measures.items():
        if value is not None and not np.isnan(value):
            session.add(Metric(run_id=run_id, name=name, value=float(value)))
    return float(adjusted_rand_score(before, labels)) == 1.0  # codes may have been renamed by size


def evaluate(runs: list[Any], text: Text, all_handles: list[str], supervisors: list[str],
             evaluation: np.ndarray | None) -> list[tuple[list[int], dict[str, float]]]:
    """The measures of each run (labels aligned to all works, measures); coherence is computed once per topic."""
    keys = list({key for run in runs for key in metrics.topic_keys(run.topics)})
    npmi = metrics.coherence(keys, text.token_lists, "c_npmi")
    c_v = metrics.coherence(keys, text.token_lists, "c_v")
    scored = []
    for run in runs:
        labels = aligned(run.labels, text.handles, all_handles)
        scored.append((labels, {
            "n_topics": float(len(run.topics)),
            "effective_topics": metrics.effective_topics(labels),
            "coverage": metrics.coverage(labels, len(all_handles)),
            "npmi": metrics.mean_of_topics(run.topics, npmi),
            "c_v": metrics.mean_of_topics(run.topics, c_v),
            "diversity": metrics.diversity(run.topics),
            "silhouette_all": metrics.silhouette(labels, evaluation, all_works=True)
            if evaluation is not None else float("nan"),
            "supervisor_ami_all": metrics.supervisor_agreement(labels, supervisors, all_works=True),
        }))
    return scored


def choose(settings: list[dict[str, Any]]) -> tuple[dict[str, Any], str]:
    eligible = [s for s in settings if s["diversity"] >= MIN_DIVERSITY and s["effective_topics"] >= MIN_EFFECTIVE]
    if eligible:
        return max(eligible, key=lambda s: s["npmi"]), "highest NPMI among diversity >= 0.7 and effective >= 5"
    return max(settings, key=lambda s: s["diversity"]), "most diverse (none reached the thresholds)"


def run(session: Session, model: Model, settings: tuple[int, ...] | None = None, seeds: tuple[int, ...] = SEEDS,
        check: Callable[[], None] = lambda: None,
        log: Callable[..., None] = lambda *args, **kwargs: None) -> dict[str, Any]:
    papers = program_works(session)
    all_handles = [paper.handle for paper in papers]
    ids = {paper.handle: paper.id for paper in papers}
    supervisors = first_supervisors(session, papers)
    evaluation = vectors_of(session, papers, "specter2", "abstract")
    kept = clear(session, model)
    text = build_text(session, model, papers)
    log("topics.text", works=len(text.handles), vocabulary=len(text.data.vocabulary),
        occurrences=int(text.data.counts.sum()))
    runs = []
    for setting in settings or model.settings():
        for seed in seeds:
            check()
            start = time.perf_counter()
            result = topics.run(model.method, model.clustering, text.data, [" ".join(t) for t in text.token_lists],
                                text.vectors, setting, seed)
            runs.append((setting, seed, result, round(time.perf_counter() - start, 2)))
        log("topics.setting", setting=setting, seeds=len(seeds))
    scored = evaluate([result for _, _, result, _ in runs], text, all_handles, supervisors, evaluation)
    by_setting: dict[int, list[dict[str, Any]]] = defaultdict(list)
    run_ids: dict[tuple[int, int], int] = {}
    reproduced = {}
    for (setting, seed, result, seconds), (labels, measures) in zip(runs, scored, strict=True):
        params = {**model.params(), "setting": setting, "seed": seed, "seconds": seconds}
        if key(params) in kept:
            run_ids[(setting, seed)] = kept[key(params)]
            reproduced[str(kept[key(params)])] = refresh(session, kept[key(params)], labels, measures, all_handles)
        else:
            run_ids[(setting, seed)] = store(session, papers[0].program_id, params, result, text.handles, ids,
                                             measures)
        by_setting[setting].append({"seed": seed, "labels": labels, **measures})
    summaries = []
    for setting, per_seed in by_setting.items():
        summary = {m: float(np.nanmean([s[m] for s in per_seed])) for m in RUN_MEASURES}
        summaries.append({"setting": setting, **summary,
                          "stability": metrics.stability([s["labels"] for s in per_seed]) if len(per_seed) > 1
                          else float("nan")})
    chosen, reason = choose(summaries)
    seed, agreement = metrics.medoid_seed({s["seed"]: s["labels"] for s in by_setting[chosen["setting"]]})
    chosen_id = run_ids[(chosen["setting"], seed)]
    for run_id in run_ids.values():
        row = session.get(ModelRun, run_id)
        if row is not None:
            row.params = {**row.params, "chosen": run_id == chosen_id}
    session.flush()
    return {"model": model.params(), "works": len(text.handles), "vocabulary": len(text.data.vocabulary),
            "settings": summaries, "chosen": {"run": chosen_id, "setting": chosen["setting"], "seed": seed,
                                              "seed_agreement": agreement, "reason": reason},
            "kept_runs": sorted(kept.values()), "reproduced": reproduced}


def latest_chosen(session: Session) -> int | None:
    """The chosen run of the latest search: the default run of the steps built on a run."""
    runs = [run for run in session.scalars(select(ModelRun).order_by(ModelRun.id.desc())) if run.params.get("chosen")]
    return runs[0].id if runs else None
