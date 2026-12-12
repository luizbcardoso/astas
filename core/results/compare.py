"""The comparison of the executions, from the files of data/results/<run>/ only: tables (CSV and Markdown), figures
(core/results/figures.py) and sources.csv, which says where every table and figure came from.

`python -m core.results.compare data/results data/results/compare r1 r2 r3 cpu` (`make compare`). The common phase
is read from data/results/common. Every criterion is the one fixed in 00_protocolo.md, written here once (CRITERIA)
and applied to the numbers as they come; nothing is typed by hand. A GPU execution whose machine-dependent jobs did
not run on CUDA, or a CPU execution whose jobs did, is refused.
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from core.results import stats

CRITERIA = {
    "P1": {"mismatches_280": 0, "losses_explained": 1.0, "sections_found": 0.95, "review_resolved": 1.0},
    "P2": {"delta_kappa_ci_low": 0.0, "delta_supervisor_ami": -0.05},
    "P3": {"kappa": 0.40, "openalex_repeat": 0.95, "sdg_max_difference": 0.05, "min_matched": 30},
    "P4": {"ami_margin": 0.10, "lines_delta_kappa": 0.10, "openalex_local_api": 0.90, "sdg_same_set": 0.95,
           "sdg_max_difference": 0.05, "total_usd": 10.0},
    "worth": {"usd_per_work": 0.02, "minutes_per_work": 2.0},
    "qualitative": {"line_precision": 0.70, "sdg_f1": 0.60, "sdg_score": 0.5},
}
MACHINE_JOBS = {"embed", "profiles", "topics", "labels", "reassign", "facets", "lines", "openalex_classify", "sdg"}
SEED_MEASURES = ("n_topics", "effective_topics", "coverage", "npmi", "c_v", "diversity", "silhouette_all",
                 "supervisor_ami_all")
READING_WORDS_PER_MINUTE = 238  # Brysbaert (2019)
STEPS = ("metadata", "profile_metadata", "profile")
LEVELS = ("topic", "subfield", "field", "domain")


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def number(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


@dataclass
class Execution:
    name: str
    folder: Path
    cache: dict[str, list[dict[str, str]]] = field(default_factory=dict)

    def rows(self, name: str) -> list[dict[str, str]]:
        if name not in self.cache:
            self.cache[name] = read_csv(self.folder / name)
        return self.cache[name]

    def jobs(self) -> list[dict[str, Any]]:
        path = self.folder / "jobs.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def gpu(self) -> bool:
        return self.name.startswith("r")


@dataclass
class Table:
    id: str
    title: str
    columns: list[str]
    rows: list[list[Any]]
    sources: list[dict[str, Any]]
    note: str = ""


def provenance(execution: Execution, files: list[str], jobs: set[int] | None = None) -> dict[str, Any]:
    """Who made the rows of `files`: their jobs, machines, dates and commits."""
    found: dict[str, set[str]] = defaultdict(set)
    for name in files:
        for row in execution.rows(name):
            if jobs is not None and row.get("job_id") and int(row["job_id"]) not in jobs:
                continue
            for column in ("job_id", "machine", "finished_at", "commit"):
                if row.get(column):
                    found[column].add(row[column][:10] if column == "finished_at" else row[column])
    return {"execution": execution.name, "files": [f"data/results/{execution.name}/{f}" for f in files],
            **{k: sorted(v) for k, v in found.items()}}


class Comparison:
    def __init__(self, base: Path, names: list[str]) -> None:
        self.executions = {name: Execution(name, base / name) for name in names}
        self.common = Execution("common", base / "common")
        self.common_jobs = {job["job_id"] for job in self.common.jobs()}
        self.tables: list[Table] = []
        self.figures: list[dict[str, Any]] = []
        self.decisions: dict[str, Any] = {}

    @property
    def gpus(self) -> list[Execution]:
        return [e for e in self.executions.values() if e.gpu()]

    @property
    def cpu(self) -> Execution | None:
        return self.executions.get("cpu")

    def add(self, table: Table) -> Table:
        self.tables.append(table)
        return table

    # ---------- checks ----------

    def check_devices(self) -> dict[str, Any]:
        found = {}
        for execution in self.executions.values():
            wanted = "cuda" if execution.gpu() else "cpu"
            jobs = [j for j in execution.jobs() if j["job_id"] not in self.common_jobs and j["kind"] in MACHINE_JOBS
                    and j["status"] == "done"]
            wrong = [j["job_id"] for j in jobs if j.get("device") != wanted]
            if wrong:
                raise ValueError(f"{execution.name}: jobs {wrong} did not run on {wanted}")
            found[execution.name] = {"device": wanted, "jobs": len(jobs),
                                     "machines": sorted({j["machine"] for j in jobs}),
                                     "commits": sorted({j["commit"] for j in jobs})}
        return found

    # ---------- P1 ----------

    def p1(self) -> None:
        common = self.common
        jobs = {j["kind"]: j for j in common.jobs() if j["status"] == "done"}
        harvest, web, clean, extract = (jobs.get(k, {}).get("result", {}) for k in
                                        ("harvest", "web_check", "clean", "extract"))
        works = common.rows("works.csv")
        files = common.rows("files.csv")
        sections = common.rows("sections.csv")
        on_disk = {f["handle"] for f in files if f["access_status"] == "on_disk" and f["bundle"] == "ORIGINAL"}
        embargoed = sorted({(w["handle"], w["embargo_until"]) for w in works if w["handle"] not in on_disk})
        full = [w for w in works if w["text_status"] == "full"]
        partial = [w for w in works if w["text_status"] == "partial_only"]
        found = {kind: {s["handle"] for s in sections if s["section"] == kind and s["status"] == "found"}
                 for kind in ("introduction", "conclusion", "resumo")}
        full_handles = {w["handle"] for w in full}
        collection = (web.get("collections") or {}).get("280", {})
        dedup = (clean.get("dedup") or {}).get("by_collection", {}).get("280", {})
        steps = [
            ("Registros no TEDE (todos os programas)", harvest.get("received"), "harvest", "—"),
            ("Registros da coleção 280 (PPGNano), OAI-PMH", collection.get("oai"), "web_check",
             f"listagem web: {collection.get('web')}"),
            ("Únicos depois da deduplicação", dedup.get("unique"), "clean",
             f"{dedup.get('pairs')} pares de duplicatas unidos"),
            ("Com PDF aberto", len({w['handle'] for w in works} & on_disk), "clean",
             f"{len(embargoed)} sem PDF aberto (embargo)"),
            ("Só com versão parcial", len(partial), "extract", "fora das análises de texto do PDF"),
            ("Com versão completa (texto extraído)", len(full), "extract", "—"),
            ("Introdução encontrada (versão completa)", len(found["introduction"] & full_handles), "extract", "—"),
            ("Conclusão encontrada (versão completa)", len(found["conclusion"] & full_handles), "extract", "—"),
        ]
        self.add(Table("T-P1-01", "Funil do corpus do PPGNano, da coleta ao texto extraído",
                       ["etapa", "trabalhos", "job", "perda e motivo"], [list(s) for s in steps],
                       [provenance(common, ["works.csv", "files.csv", "sections.csv"]),
                        {"execution": "common", "files": ["data/results/common/jobs.jsonl"],
                         "job_id": sorted(str(jobs[k]["job_id"]) for k in ("harvest", "web_check", "clean", "extract")
                                          if k in jobs)}]))
        self.add(Table("T-P1-02", "Trabalhos sem PDF aberto e fim do embargo", ["trabalho", "embargo até"],
                       [[h, e or "—"] for h, e in embargoed], [provenance(common, ["works.csv", "files.csv"])]))
        by_year: dict[str, Counter] = defaultdict(Counter)
        for w in works:
            by_year[w["year"] or "sem ano"][w["degree"] or "sem nível"] += 1
        years = sorted(by_year)
        self.add(Table("T-P1-03", "Trabalhos do PPGNano por ano e nível", ["ano", "mestrado", "doutorado"],
                       [[y, by_year[y]["master"], by_year[y]["doctorate"]] for y in years],
                       [provenance(common, ["works.csv"])]))
        review = common.rows("review.csv")
        # the author's check, recorded apart from the system (review-author.csv, one row per item checked)
        checked = {r["item"]: r for r in common.rows("review-author.csv")}

        def situation(item: dict[str, str]) -> str:
            return "conferida pelo autor" if item["status"] == "open" and item["item"] in checked else item["status"]

        kinds = Counter((r["review_kind"], situation(r)) for r in review)
        self.add(Table("T-P1-04", "Fila de revisão manual por tipo e situação", ["tipo", "situação", "itens"],
                       [[k, s, n] for (k, s), n in sorted(kinds.items())],
                       [provenance(common, ["review.csv", "review-author.csv"])],
                       "Os itens conferidos pelo autor ficaram abertos no sistema; a conferência está registrada em "
                       "review-author.csv, com a data e a decisão."))
        self.add(Table("T-P1-05", "Cada item da fila de revisão: o que é, se toca o PPGNano e a decisão",
                       ["item", "tipo", "chave", "PPGNano", "o que significa", "decisão"],
                       [[r["item"], r["review_kind"], checked.get(r["item"], {}).get("key", ""),
                         checked.get(r["item"], {}).get("ppgnano", ""),
                         checked.get(r["item"], {}).get("what_it_means", ""),
                         checked[r["item"]]["author_decision"] if r["item"] in checked else r["status"]]
                        for r in sorted(review, key=lambda r: int(r["item"]))],
                       [provenance(common, ["review.csv", "review-author.csv"])]))
        intro = len(found["introduction"] & full_handles) / len(full) if full else float("nan")
        conclusion = len(found["conclusion"] & full_handles) / len(full) if full else float("nan")
        resolved = sum(situation(r) != "open" for r in review) / len(review) if review else 1.0
        criteria = CRITERIA["P1"]
        self.decisions["P1"] = {
            "mismatches_280": int(collection.get("oai", -1) != collection.get("web", -2)),
            "introduction_found": intro, "conclusion_found": conclusion, "review_resolved": resolved,
            "passes": (collection.get("oai") == collection.get("web") and intro >= criteria["sections_found"]
                       and conclusion >= criteria["sections_found"] and resolved >= criteria["review_resolved"])}
        self.figures.append({"id": "F-P1-01", "kind": "funnel", "title": "Funil do corpus do PPGNano",
                             "rows": [(s[0], s[1]) for s in steps[:6]], "table": "T-P1-01"})
        self.figures.append({"id": "F-P1-02", "kind": "years", "title": "Trabalhos do PPGNano por ano e nível",
                             "rows": [(y, by_year[y]["master"], by_year[y]["doctorate"]) for y in years
                                      if y != "sem ano"], "table": "T-P1-03"})

    # ---------- P2 ----------

    def chosen(self, execution: Execution) -> dict[str, dict[str, str]]:
        """text name -> its chosen run row (bertopic texts by name; other methods as text-method)."""
        found = {}
        for row in execution.rows("runs.csv"):
            if row["chosen"] == "True":
                name = row["text"] + ("" if row["method"] == "bertopic" else f"-{row['method']}")
                found[name] = row
        return found

    def partition(self, execution: Execution, run: str) -> dict[str, str]:
        return {a["handle"]: a["topic"] for a in execution.rows("assignments.csv") if a["run"] == run}

    def setting_runs(self, execution: Execution, chosen: dict[str, str]) -> list[dict[str, str]]:
        return [r for r in execution.rows("runs.csv") if r["text"] == chosen["text"]
                and r["method"] == chosen["method"] and r["setting"] == chosen["setting"]]

    def p2(self) -> None:
        rows: list[list[Any]] = []
        per_k: list[list[Any]] = []
        between: list[list[Any]] = []
        stability: dict[tuple[str, str], float] = {}
        for execution in self.executions.values():
            chosen = self.chosen(execution)
            for text, row in sorted(chosen.items()):
                seeds = self.setting_runs(execution, row)
                seed_ami = stats.pairwise_ami([self.partition(execution, r["run"]) for r in seeds])
                stability[(execution.name, text)] = seed_ami["mean"]
                summary = {m: stats.mean_sd([number(r[m]) for r in seeds]) for m in SEED_MEASURES}
                rows.append([execution.name, text, row["setting"], len(seeds),
                             *[f"{summary[m]['mean']:.3f} ± {summary[m]['sd']:.3f}" for m in SEED_MEASURES],
                             f"{seed_ami['mean']:.3f}"])
                for setting in sorted({r["setting"] for r in execution.rows("runs.csv")
                                       if r["text"] == row["text"] and r["method"] == row["method"]}, key=int):
                    group = [r for r in execution.rows("runs.csv") if r["text"] == row["text"]
                             and r["method"] == row["method"] and r["setting"] == setting]
                    group_ami = stats.pairwise_ami([self.partition(execution, r["run"]) for r in group])
                    per_k.append([execution.name, text, int(setting),
                                  *[round(stats.mean_sd([number(r[m]) for r in group])["mean"], 4)
                                    for m in SEED_MEASURES], round(group_ami["mean"], 4)])
            names = sorted(chosen)
            for i, first in enumerate(names):
                for second in names[i + 1:]:
                    a, b = (self.partition(execution, chosen[n]["run"]) for n in (first, second))
                    shared = sorted(set(a) & set(b))
                    between.append([execution.name, first, second, len(shared),
                                    round(stats.ami([a[h] for h in shared], [b[h] for h in shared]), 4)])
        files = ["runs.csv", "assignments.csv"]
        sources = [provenance(e, files) for e in self.executions.values()]
        self.add(Table("T-P2-01", "Medidas dos tópicos no K escolhido, média ± desvio nas 5 sementes, por execução e "
                       "texto", ["execução", "texto", "K", "sementes", *SEED_MEASURES, "AMI entre sementes"], rows,
                       sources, "A coerência (npmi, c_v) não se compara entre textos (00_protocolo.md)."))
        self.add(Table("T-P2-02", "Medidas por K, média nas 5 sementes", ["execução", "texto", "K", *SEED_MEASURES,
                                                                         "AMI entre sementes"], per_k, sources))
        self.add(Table("T-P2-03", "AMI entre os tópicos escolhidos de cada texto, na mesma execução",
                       ["execução", "texto A", "texto B", "trabalhos", "AMI"], between, sources))
        self.stability = stability
        self.figures.append({"id": "F-P2-02", "kind": "per_k", "title": "Medidas dos tópicos por K",
                             "rows": per_k, "columns": ["execução", "texto", "K", *SEED_MEASURES, "AMI entre sementes"],
                             "table": "T-P2-02"})
        self.p2_references()
        self.p2_reassignment()

    def p2_references(self) -> None:
        """AMI of each chosen run with the first supervisor and with the CAPES line, against chance (permutation)."""
        rows: list[list[Any]] = []
        for execution in self.executions.values():
            works = {w["handle"]: w for w in execution.rows("works.csv")}
            for text, row in sorted(self.chosen(execution).items()):
                labels = self.partition(execution, row["run"])
                for reference, column in (("orientador", "first_supervisor"), ("linha CAPES", "capes_line")):
                    shared = sorted(h for h in labels if works.get(h, {}).get(column)
                                    and works[h][column] != "NÃO INFORMADO")
                    if len(shared) < 2:
                        continue
                    test = stats.permutation([works[h][column] for h in shared], [labels[h] for h in shared],
                                             stats.ami)
                    rows.append([execution.name, text, reference, len(shared), round(test["value"], 4),
                                 round(test["chance"], 4), round(test["p"], 4)])
        self.add(Table("T-P2-04", "AMI dos tópicos escolhidos com o orientador e com a linha da CAPES, contra o acaso",
                       ["execução", "texto", "referência", "trabalhos", "AMI", "AMI ao acaso", "p (permutação)"], rows,
                       [provenance(e, ["runs.csv", "assignments.csv", "works.csv"]) for e in self.executions.values()],
                       "Permutação: 1.000 embaralhamentos, semente 0; a linha de base de tópicos é o NMF K=10 "
                       "(texto abstract-nmf)."))
        self.references: list[list[Any]] = rows

    def reassignment_groups(self) -> dict[tuple[str, str, str, str], dict[str, tuple[str, str]]]:
        """(labels' execution, text, reassigner execution, kind) -> handle -> (truth, answer)."""
        groups: dict[tuple[str, str, str, str], dict[str, tuple[str, str]]] = defaultdict(dict)
        for execution in self.executions.values():
            text_of = {row["run"]: name for name, row in self.chosen(execution).items()}
            for row in execution.rows("reassign.csv"):
                if row["cross"] == "True":
                    key = (row["labels_from"], row["labels_text"], execution.name, "cruzada")
                else:
                    key = (execution.name, text_of.get(row["run"], f"run {row['run']}"), execution.name, "própria")
                groups[key][row["handle"]] = (row["truth"], row["answer"])
        return groups

    def p2_reassignment(self) -> None:
        groups = self.reassignment_groups()
        rows: list[list[Any]] = []
        for (labels_from, text, by, kind), answers in sorted(groups.items()):
            handles = sorted(answers)
            truth, given = [answers[h][0] for h in handles], [answers[h][1] for h in handles]
            acc, kap = stats.bootstrap(truth, given, stats.accuracy), stats.bootstrap(truth, given, stats.kappa)
            chance = stats.permutation(truth, given, stats.kappa)
            rows.append([labels_from, text, by, kind, len(handles), f"{acc['value']:.3f} [{acc['low']:.3f}; "
                         f"{acc['high']:.3f}]", f"{kap['value']:.3f} [{kap['low']:.3f}; {kap['high']:.3f}]",
                         round(chance["chance"], 4), round(chance["p"], 4)])
        sources = [provenance(e, ["reassign.csv", "runs.csv"]) for e in self.executions.values()]
        self.add(Table("T-P2-05", "Reatribuição própria e cruzada: acerto e κ com IC 95%, e κ de rótulos embaralhados",
                       ["rótulos de", "texto", "reatribuído em", "tipo", "trabalhos", "acerto [IC 95%]",
                        "κ [IC 95%]", "κ embaralhado", "p (permutação)"], rows, sources))
        deltas: list[list[Any]] = []
        for labels_from, by in (("r1", "cpu"), ("cpu", "r1")):
            first = groups.get((labels_from, "metadata", by, "cruzada"))
            second = groups.get((labels_from, "profile", by, "cruzada"))
            if not first or not second:
                continue
            shared = sorted(set(first) & set(second))
            # each text has its own topics: the paired difference is of the agreement, per work, with its own truth
            right_first = [first[h][0] == first[h][1] for h in shared]
            right_second = [second[h][0] == second[h][1] for h in shared]
            kappa_delta = self.paired_kappa_delta(first, second, shared)
            deltas.append([labels_from, by, len(shared), f"{kappa_delta['value']:.3f} [{kappa_delta['low']:.3f}; "
                           f"{kappa_delta['high']:.3f}]", kappa_delta["low"],
                           sum(right_second) - sum(right_first)])
        self.add(Table("T-P2-06", "Efeito do perfil do PDF sobre os metadados: Δκ da reatribuição cruzada (perfil − "
                       "metadados), IC 95% pareado", ["rótulos de", "reatribuído em", "trabalhos em comum",
                                                      "Δκ [IC 95%]", "limite inferior", "Δ acertos"],
                       deltas, sources))
        supervisor: dict[tuple[str, str], float] = {(r[0], r[1]): float(r[4]) for r in self.references
                                                    if r[2] == "orientador"}
        ami_deltas = [supervisor[(e.name, "profile")] - supervisor[(e.name, "metadata")]
                      for e in self.gpus if (e.name, "profile") in supervisor and (e.name, "metadata") in supervisor]
        both = len(deltas) == 2 and all(float(d[4]) > CRITERIA["P2"]["delta_kappa_ci_low"] for d in deltas)
        self.decisions["P2"] = {"delta_kappa": [[d[0], d[1], d[3]] for d in deltas],
                                "delta_supervisor_ami_gpu": ami_deltas,
                                "passes": both and bool(ami_deltas) and min(ami_deltas) >= CRITERIA["P2"][
                                    "delta_supervisor_ami"]}

    @staticmethod
    def paired_kappa_delta(first: dict[str, tuple[str, str]], second: dict[str, tuple[str, str]],
                           shared: list[str]) -> dict[str, float]:
        """κ(second) − κ(first) on the same works, each text against its own topics, with the same resampled works."""
        rng = np.random.default_rng(stats.SEED)
        n = len(shared)

        def delta(index: list[int]) -> float:
            hs = [shared[i] for i in index]
            return (stats.kappa([second[h][0] for h in hs], [second[h][1] for h in hs])
                    - stats.kappa([first[h][0] for h in hs], [first[h][1] for h in hs]))

        values = [delta(list(rng.integers(0, n, n))) for _ in range(stats.BOOTSTRAP)]
        low, high = np.nanpercentile(values, [2.5, 97.5])
        return {"value": delta(list(range(n))), "low": float(low), "high": float(high), "n": n}

    # ---------- P3 ----------

    def p3(self) -> None:
        self.p3_lines()
        self.p3_openalex()
        self.p3_sdgs()

    def p3_lines(self) -> None:
        rows: list[list[Any]] = []
        per_line: list[list[Any]] = []
        confusion: list[list[Any]] = []
        figure: list[tuple[str, float, float, float]] = []
        passes = []
        for execution in self.executions.values():
            by_input: dict[str, dict[str, tuple[str, str]]] = defaultdict(dict)
            for row in execution.rows("lines.csv"):
                by_input[row["input"]][row["handle"]] = (row["truth"], row["answer"])
            for source, answers in sorted(by_input.items()):
                handles = sorted(answers)
                truth, given = [answers[h][0] for h in handles], [answers[h][1] for h in handles]
                acc, kap = stats.bootstrap(truth, given, stats.accuracy), stats.bootstrap(truth, given, stats.kappa)
                base = stats.majority(truth)
                ok = kap["value"] >= CRITERIA["P3"]["kappa"] and acc["low"] > base["accuracy"]
                if source == "abstract":
                    passes.append(ok)
                names = sorted(set(truth))
                macro = []
                for name in names:
                    found = stats.precision_recall_f1([{1} if t == name else set() for t in truth],
                                                      [{1} if g == name else set() for g in given], 1)
                    macro.append(found["f1"])
                    per_line.append([execution.name, source, name, round(found["precision"], 4),
                                     round(found["recall"], 4), round(found["f1"], 4), found["support"]])
                classes = [*names, *sorted(set(given) - set(names))]
                for t in names:
                    confusion.append([execution.name, source, t, *[sum(1 for a, b in zip(truth, given, strict=True)
                                                                     if a == t and b == g) for g in classes]])
                rows.append([execution.name, source, len(handles),
                             f"{acc['value']:.3f} [{acc['low']:.3f}; {acc['high']:.3f}]", round(base["accuracy"], 4),
                             f"{kap['value']:.3f} [{kap['low']:.3f}; {kap['high']:.3f}]",
                             round(float(np.nanmean(macro)), 4), "sim" if ok else "não"])
                figure.append((f"{execution.name} · {source}", kap["value"], kap["low"], kap["high"]))
        sources = [provenance(e, ["lines.csv"]) for e in self.executions.values()]
        self.add(Table("T-P3-01", "Linhas de pesquisa previstas às cegas contra o catálogo da CAPES",
                       ["execução", "entrada", "trabalhos", "acerto [IC 95%]", "acerto da classe mais comum",
                        "κ [IC 95%]", "F1 macro", "passa (κ ≥ 0,40 e IC acima da classe mais comum)"], rows, sources))
        self.add(Table("T-P3-02", "Precisão, revocação e F1 por linha de pesquisa",
                       ["execução", "entrada", "linha (CAPES)", "precisão", "revocação", "F1", "trabalhos"],
                       per_line, sources))
        self.add(Table("T-P3-03", "Matriz de confusão das linhas (linhas: CAPES; colunas: LLM, na ordem das linhas, "
                       "depois nenhuma e não lido)", ["execução", "entrada", "linha (CAPES)", "contagens…"],
                       confusion, sources))
        self.figures.append({"id": "F-P3-01", "kind": "intervals", "title": "κ das linhas de pesquisa contra a "
                             "CAPES, com IC 95%", "rows": figure, "threshold": CRITERIA["P3"]["kappa"],
                             "axis": "κ de Cohen", "table": "T-P3-01"})
        self.decisions["P3_lines"] = {"passes": bool(passes) and all(passes), "executions": len(passes)}
        self.lines_rows = rows

    def taxonomy(self) -> dict[str, dict[str, str]]:
        """topic id -> its subfield, field and domain."""
        rows = next((e.rows("taxonomy.csv") for e in self.executions.values() if e.rows("taxonomy.csv")), [])
        parent = {r["id"]: r["parent"] for r in rows}
        found = {}
        for row in rows:
            if row["level"] == "topic":
                subfield = parent.get(row["id"], "")
                field_ = parent.get(subfield, "")
                found[row["id"]] = {"topic": row["id"], "subfield": subfield, "field": field_,
                                    "domain": parent.get(field_, "")}
        return found

    def top(self, execution: Execution, source: str, repetition: str | None = None) -> dict[str, list[str]]:
        """handle -> its OpenAlex topics, best first, of the stored (last) repetition unless one is named."""
        rows = [r for r in execution.rows("openalex.csv") if r["input"] == source]
        if not rows:
            return {}
        last = repetition or max(r["repetition"] for r in rows)
        found: dict[str, list[tuple[int, str]]] = defaultdict(list)
        for r in rows:
            if r["repetition"] == last:
                found[r["handle"]].append((int(r["rank"]), r["topic"]))
        return {h: [t for _, t in sorted(v)] for h, v in found.items()}

    def p3_openalex(self) -> None:
        levels = self.taxonomy()
        by_level: list[tuple[str, dict[str, float]]] = []
        repeat: list[list[Any]] = []
        for execution in self.gpus:
            for source in ("abstract", "summary"):
                reps = sorted({r["repetition"] for r in execution.rows("openalex.csv") if r["input"] == source})
                runs = [self.top(execution, source, rep) for rep in reps]
                if len(runs) > 1:
                    shared = sorted(set.intersection(*(set(r) for r in runs)))
                    same = np.mean([len({r[h][0] for r in runs}) == 1 for h in shared]) if shared else float("nan")
                    repeat.append([execution.name, source, "repetições na mesma execução", len(runs), len(shared),
                                   round(float(same), 4)])
        for source in ("abstract", "summary"):
            tops = [self.top(e, source) for e in self.gpus]
            tops = [t for t in tops if t]
            if len(tops) > 1:
                shared = sorted(set.intersection(*(set(t) for t in tops)))
                same = np.mean([len({t[h][0] for t in tops}) == 1 for h in shared]) if shared else float("nan")
                compared = ", ".join(e.name for e in self.gpus)
                repeat.append([compared, source, "entre as execuções da GPU", len(tops), len(shared),
                               round(float(same), 4)])
        self.add(Table("T-P3-04", "Repetição do tópico principal do classificador local do OpenAlex",
                       ["execução", "entrada", "comparação", "execuções ou repetições", "trabalhos",
                        "mesmo tópico principal"], repeat,
                       [provenance(e, ["openalex.csv"]) for e in self.gpus]))
        openalex_repeat = [r[5] for r in repeat if r[2] == "entre as execuções da GPU" and r[1] == "abstract"]
        matched = {r["handle"]: r for r in self.common.rows("match.csv") if r["status"] == "matched"}
        api = self.top(self.cpu, "abstract") if self.cpu else {}
        local_api = []
        for execution in self.gpus:
            local = self.top(execution, "abstract")
            shared = sorted(set(local) & set(api))
            if not shared:
                continue
            agree = {lv: float(np.mean([levels.get(local[h][0], {}).get(lv) == levels.get(api[h][0], {}).get(lv)
                                        for h in shared])) for lv in LEVELS}
            in_top3 = float(np.mean([api[h][0] in local[h][:3] for h in shared]))
            with_reference = [h for h in shared if h in matched and matched[h]["primary_topic"]]
            test = stats.mcnemar([local[h][0] == matched[h]["primary_topic"] for h in with_reference],
                                 [api[h][0] == matched[h]["primary_topic"] for h in with_reference])
            descriptive = len(with_reference) < CRITERIA["P3"]["min_matched"]
            local_api.append([execution.name, len(shared), *[round(agree[lv], 4) for lv in LEVELS], round(in_top3, 4),
                              len(with_reference), test["only_first"], test["only_second"], round(test["p"], 4),
                              "descritivo (n < 30)" if descriptive else "teste"])
            by_level.append((execution.name, agree))
        self.add(Table("T-P3-05", "Classificador do OpenAlex: local (GPU) contra a API (CPU), por nível, e McNemar "
                       "contra a atribuição do próprio OpenAlex nas obras casadas",
                       ["execução local", "trabalhos", *[f"mesmo {lv}" for lv in LEVELS],
                        "principal da API entre os 3 locais", "casadas", "só o local acerta", "só a API acerta",
                        "p (McNemar exato)", "uso"], local_api,
                       [provenance(e, ["openalex.csv", "taxonomy.csv"]) for e in self.executions.values()]
                       + [provenance(self.common, ["match.csv"])],
                       "A atribuição do OpenAlex vem do mesmo classificador: mede a consistência da entrada, não a "
                       "validade (00_protocolo.md)."))
        self.figures.append({"id": "F-P3-02", "kind": "levels", "title": "Concordância do tópico principal do "
                             "OpenAlex, local contra API, por nível", "rows": by_level, "table": "T-P3-05"})
        own = []
        for execution in self.executions.values():
            for source in ("abstract", "summary"):
                found = self.top(execution, source)
                for text, row in sorted(self.chosen(execution).items()):
                    labels = self.partition(execution, row["run"])
                    shared = sorted(h for h in labels if h in found and found[h][0] in levels)
                    if len(shared) < 2:
                        continue
                    own.append([execution.name, source, text, len(shared),
                                *[round(stats.ami([labels[h] for h in shared],
                                                  [levels[found[h][0]][lv] for h in shared]), 4) for lv in LEVELS]])
        self.add(Table("T-P3-06", "AMI dos tópicos escolhidos com os quatro níveis do tópico principal do OpenAlex",
                       ["execução", "entrada do OpenAlex", "texto dos tópicos", "trabalhos",
                        *[f"AMI {lv}" for lv in LEVELS]], own,
                       [provenance(e, ["openalex.csv", "assignments.csv", "taxonomy.csv"])
                        for e in self.executions.values()]))
        self.matched = matched
        self.openalex_repeat = openalex_repeat
        self.local_api = local_api

    def scores(self, execution: Execution, source: str) -> dict[str, list[float]]:
        found: dict[str, list[float]] = defaultdict(lambda: [0.0] * 17)
        for r in execution.rows("sdg.csv"):
            if r["input"] == source:
                found[r["handle"]][int(r["goal"]) - 1] = float(r["score"])
        return dict(found)

    def p3_sdgs(self) -> None:
        rows: list[list[Any]] = []
        names = list(self.executions)
        for source in ("abstract", "summary"):
            for i, first in enumerate(names):
                for second in names[i + 1:]:
                    a, b = self.scores(self.executions[first], source), self.scores(self.executions[second], source)
                    shared = sorted(set(a) & set(b))
                    if not shared:
                        continue
                    gap = max(abs(x - y) for h in shared for x, y in zip(a[h], b[h], strict=True))
                    row = [source, first, second, len(shared), round(gap, 5)]
                    for cut in (0.4, 0.5):
                        sets = [({g for g, v in enumerate(a[h], 1) if v >= cut}, {g for g, v in enumerate(b[h], 1)
                                                                                    if v >= cut}) for h in shared]
                        row += [round(float(np.mean([x == y for x, y in sets])), 4),
                                round(float(np.mean([stats.jaccard([str(v) for v in x], [str(v) for v in y])
                                                     for x, y in sets])), 4)]
                    rows.append(row)
        self.add(Table("T-P3-07", "ODS: o mesmo modelo em execuções e máquinas diferentes",
                       ["entrada", "execução A", "execução B", "trabalhos", "maior diferença de escore",
                        "mesmo conjunto (0,4)", "Jaccard médio (0,4)", "mesmo conjunto (0,5)",
                        "Jaccard médio (0,5)"], rows, [provenance(e, ["sdg.csv"]) for e in self.executions.values()]))
        self.sdg_rows = rows
        versus = []
        micro: dict[tuple[str, str, float], float] = {}
        for execution in self.executions.values():
            for source in ("abstract", "summary"):
                found = self.scores(execution, source)
                shared = sorted(h for h in found if h in self.matched)
                if not shared:
                    continue
                truth = [{s["id"] for s in json.loads(self.matched[h]["sdgs"] or "[]")} for h in shared]
                for cut in (0.4, 0.5):
                    given = [{g for g, v in enumerate(found[h], 1) if v >= cut} for h in shared]
                    micro[(execution.name, source, cut)] = stats.micro_f1(truth, given)
                    for goal in range(1, 18):
                        m = stats.precision_recall_f1(truth, given, goal)
                        if m["support"] or any(goal in g for g in given):
                            versus.append([execution.name, source, cut, goal, len(shared), round(m["precision"], 4),
                                           round(m["recall"], 4), round(m["f1"], 4), m["support"]])
        self.add(Table("T-P3-08", "ODS contra os atribuídos pelo OpenAlex às obras casadas, por ODS e corte",
                       ["execução", "entrada", "corte", "ODS", "obras casadas", "precisão", "revocação", "F1",
                        "obras com o ODS no OpenAlex"], versus,
                       [provenance(e, ["sdg.csv"]) for e in self.executions.values()]
                       + [provenance(self.common, ["match.csv"])],
                       f"Com menos de {CRITERIA['P3']['min_matched']} obras casadas, só descritivo; o OpenAlex usa o "
                       "mesmo classificador de ODS."))
        self.sdg_micro = micro
        if self.gpus:
            reference = self.gpus[0]
            picked = self.chosen(reference).get("profile") or next(iter(self.chosen(reference).values()), None)
            if picked:
                labels = self.partition(reference, picked["run"])
                found = self.scores(reference, "abstract")
                per_topic: list[list[Any]] = []
                for topic in sorted(set(labels.values())):
                    members = [h for h, t in labels.items() if t == topic and h in found]
                    per_topic.append([reference.name, picked["text"], topic, len(members),
                                      *[round(float(np.mean([found[h][g] >= 0.5 for h in members])), 4)
                                        if members else 0.0 for g in range(17)]])
                self.add(Table("T-P3-09", f"Fração dos trabalhos de cada tópico com cada ODS (escore ≥ 0,5), "
                               f"execução {reference.name}", ["execução", "texto", "tópico", "trabalhos",
                                                              *[f"ODS {g}" for g in range(1, 18)]], per_topic,
                               [provenance(reference, ["sdg.csv", "assignments.csv"])]))

    # ---------- P4 ----------

    def report(self, execution: Execution) -> list[dict[str, str]]:
        # the last row of report.csv is the total, with no job id: the totals here are summed from the jobs
        return [r for r in execution.rows("report.csv") if r["job"] and int(r["job"]) not in self.common_jobs]

    def p4(self) -> None:
        kinds: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
        totals = []
        for execution in self.executions.values():
            per_kind: dict[str, float] = defaultdict(float)
            cost = 0.0
            for r in self.report(execution):
                per_kind[r["kind"]] += number(r["seconds"])
                cost += number(r["llm_usd"]) + number(r["openalex_usd"])
            for kind, seconds in per_kind.items():
                kinds[kind][execution.name].append(seconds)
            works = len(execution.rows("works.csv")) or 1
            seconds = sum(per_kind.values())
            totals.append([execution.name, round(seconds / 60, 1), round(cost, 4), round(cost / works, 5),
                           round(seconds / 60 / works, 3)])
        rows: list[list[Any]] = []
        for kind in sorted(kinds):
            gpu = [v for e in self.gpus for v in kinds[kind].get(e.name, [])]
            cpu = kinds[kind].get("cpu", [])
            gpu_mean = float(np.mean(gpu)) if gpu else float("nan")
            cpu_value = float(sum(cpu)) if cpu else float("nan")
            rows.append([kind, round(gpu_mean / 60, 2), round(cpu_value / 60, 2),
                         round(cpu_value / gpu_mean, 2) if gpu and cpu and gpu_mean else "—"])
        sources = [provenance(e, ["report.csv"]) for e in self.executions.values()]
        self.add(Table("T-P4-01", "Tempo por etapa: média das execuções da GPU e a execução da CPU",
                       ["job", "GPU (min, média)", "CPU (min)", "CPU ÷ GPU"], rows, sources,
                       "Sem os jobs da fase comum, que rodam uma vez (T-P4-03)."))
        common = [[r["kind"], round(number(r["seconds"]) / 60, 2), round(number(r["openalex_usd"]), 4)]
                  for r in self.common.rows("report.csv")]
        words = next((number(r["words"]) for r in self.common.rows("words.csv")), float("nan"))
        self.add(Table("T-P4-02", "Tempo e custo totais por execução, e por trabalho",
                       ["execução", "minutos", "US$", "US$ por trabalho", "minutos por trabalho"], totals, sources,
                       f"Leitura humana do mesmo texto: {words:.0f} palavras ÷ {READING_WORDS_PER_MINUTE} por minuto "
                       f"= {words / READING_WORDS_PER_MINUTE / 60:.1f} h (Brysbaert, 2019)."))
        self.add(Table("T-P4-03", "Fase comum: tempo e custo de cada job, uma vez", ["job", "minutos", "US$"],
                       common, [provenance(self.common, ["report.csv"])]))
        self.p4_resources()
        self.figures.append({"id": "F-P4-01", "kind": "times", "title": "Tempo por etapa, GPU (média) e CPU",
                             "rows": [r for r in rows if r[2] == r[2] and r[1] == r[1]], "table": "T-P4-01"})
        self.p4_effects(totals)

    def p4_resources(self) -> None:
        """Peak and mean of each job's GPU use and memory and worker CPU and memory, from resources.csv (the
        monitor's 5-second samples between the job's start and end)."""
        from datetime import datetime

        rows: list[list[Any]] = []
        for execution in self.executions.values():
            samples = [(datetime.fromisoformat(r["time"]), r) for r in execution.rows("resources.csv")]
            if not samples:
                continue
            for job in execution.jobs():
                if job["job_id"] in self.common_jobs or not job.get("started_at") or not job.get("seconds"):
                    continue
                start = datetime.fromisoformat(job["started_at"])
                end = start.timestamp() + float(job["seconds"])
                inside = [r for t, r in samples if start.timestamp() <= t.timestamp() <= end]
                if not inside:
                    continue
                values = {c: [number(r[c]) for r in inside if r[c] != ""] for c in
                          ("gpu_percent", "gpu_memory_mb", "worker_cpu_percent", "worker_memory_mb")}
                rows.append([execution.name, job["job_id"], job["kind"], len(inside),
                             *[round(max(v), 1) if v else "—" for v in values.values()],
                             *[round(float(np.mean(v)), 1) if v else "—" for v in values.values()]])
        self.add(Table("T-P4-05", "Recursos por job: pico e média das amostras de 5 s", [
            "execução", "job", "tipo", "amostras", "GPU pico (%)", "VRAM pico (MB)", "CPU do worker pico (%)",
            "RAM do worker pico (MB)", "GPU média (%)", "VRAM média (MB)", "CPU do worker média (%)",
            "RAM do worker média (MB)"], rows,
            [provenance(e, ["resources.csv", "jobs.jsonl"]) for e in self.executions.values()],
            "CPU do worker em % de um núcleo (docker stats): 2.400% = 24 threads cheias."))

    def p4_effects(self, totals: list[list[Any]]) -> None:
        rows: list[list[Any]] = []
        verdicts = []
        cpu = self.cpu
        if cpu is None:
            self.decisions["P4"] = {"passes": None, "reason": "no CPU execution"}
            return
        cpu_chosen = self.chosen(cpu)
        for text, effect in (("metadata", "só a máquina"), ("profile", "máquina e LLM")):
            ruler = stats.mean_sd([self.stability.get((e.name, text), float("nan")) for e in self.gpus])["mean"]
            if text not in cpu_chosen:
                continue
            cpu_labels = self.partition(cpu, cpu_chosen[text]["run"])
            for execution in self.gpus:
                chosen = self.chosen(execution).get(text)
                if not chosen:
                    continue
                labels = self.partition(execution, chosen["run"])
                shared = sorted(set(labels) & set(cpu_labels))
                value = stats.permutation([labels[h] for h in shared], [cpu_labels[h] for h in shared], stats.ami)
                ok = value["value"] >= ruler - CRITERIA["P4"]["ami_margin"]
                verdicts.append(ok)
                rows.append([text, effect, execution.name, len(shared), round(value["value"], 4),
                             round(ruler, 4), round(ruler - CRITERIA["P4"]["ami_margin"], 4), round(value["p"], 4),
                             "sim" if ok else "não"])
        self.add(Table("T-P4-04", "Tópicos GPU × CPU: AMI contra a régua (AMI média entre sementes da GPU − 0,10)",
                       ["texto", "efeito medido", "execução GPU", "trabalhos", "AMI GPU × CPU", "régua (média)",
                        "limiar", "p (permutação)", "passa"], rows,
                       [provenance(e, ["runs.csv", "assignments.csv"]) for e in self.executions.values()],
                       "A precisão dos codificadores (meia na GPU, completa na CPU) faz parte do efeito da máquina."))
        kappas = {(r[0], r[1]): number(r[5].split(" ")[0]) for r in self.lines_rows}
        line_deltas = [abs(kappas[(e.name, "abstract")] - kappas[("cpu", "abstract")]) for e in self.gpus
                       if (e.name, "abstract") in kappas and ("cpu", "abstract") in kappas]
        agreement = [r[2] for r in self.local_api]  # same topic level
        sdg_pairs = [r for r in self.sdg_rows if r[0] == "abstract" and "cpu" in (r[1], r[2])]
        total = next((float(r[2]) for r in totals if r[0] == "cpu"), float("nan"))
        criteria = CRITERIA["P4"]
        checks = {
            "topics_ami": bool(verdicts) and all(verdicts),
            "lines_delta_kappa": bool(line_deltas) and max(line_deltas) <= criteria["lines_delta_kappa"],
            "openalex_local_api": bool(agreement) and min(map(float, agreement)) >= criteria["openalex_local_api"],
            "sdg": bool(sdg_pairs) and all(float(r[4]) <= criteria["sdg_max_difference"]
                                           and float(r[7]) >= criteria["sdg_same_set"] for r in sdg_pairs),
            "cost": total <= criteria["total_usd"]}
        self.decisions["P4"] = {"checks": checks, "lines_delta_kappa": line_deltas, "passes": all(checks.values())}

    # ---------- summary and qualitative package ----------

    def qualitative(self) -> list[list[Any]]:
        rows: list[list[Any]] = []
        if not self.gpus:
            return rows
        reference = self.gpus[0]
        chosen = self.chosen(reference).get("profile")
        if chosen:
            topics = [t for t in reference.rows("topics.csv") if t["run"] == chosen["run"]]
            labels = self.partition(reference, chosen["run"])
            titles = {w["handle"]: w.get("title") or w["handle"] for w in reference.rows("works.csv")}
            for topic in topics:
                members = sorted(h for h, t in labels.items() if t == topic["topic"])
                rows.append(["tópico", topic["topic"], topic["label_pt"], topic["label_en"],
                             ", ".join(json.loads(topic["terms"])[:10]), len(members),
                             "; ".join(titles[h] for h in members[:5])])
        good_lines: dict[str, list[float]] = {}
        for r in self.tables_by_id("T-P3-02"):
            if r[1] == "abstract" and r[0] in {e.name for e in self.gpus}:
                good_lines.setdefault(r[2], []).append(r[3])
        for line, values in sorted(good_lines.items()):
            if values and min(values) >= CRITERIA["qualitative"]["line_precision"]:
                rows.append(["linha", line, "", "", f"precisão mínima nas execuções da GPU {min(values):.3f}", "", ""])
        f1: dict[int, list[tuple[int, float]]] = defaultdict(list)
        for r in self.tables_by_id("T-P3-08"):
            if r[1] == "abstract" and r[2] == 0.5:
                f1[int(r[3])].append((int(r[4]), float(r[7])))
        enough = any(n >= CRITERIA["P3"]["min_matched"] for pairs in f1.values() for n, _ in pairs)
        for goal, pairs in sorted(f1.items()):
            lowest = min(v for _, v in pairs)
            if enough and lowest >= CRITERIA["qualitative"]["sdg_f1"]:
                rows.append(["ODS", goal, "", "", f"F1 mínimo {lowest:.3f}", "", ""])
        if not enough:
            rows.append(["ODS", "todos com escore ≥ 0,5", "", "",
                         "menos de 30 obras casadas: sem filtro por F1 (aviso do 00_protocolo.md)", "", ""])
        return rows

    def tables_by_id(self, table_id: str) -> list[list[Any]]:
        return next((t.rows for t in self.tables if t.id == table_id), [])

    def run(self) -> dict[str, Any]:
        devices = self.check_devices()
        self.p1()
        self.p2()
        self.p3()
        self.p4()
        self.add(Table("T-QUAL-01", "Pacote para a avaliação qualitativa (só as categorias que passaram no critério de "
                       "precisão)", ["tipo", "código", "rótulo pt", "rótulo en", "detalhe", "trabalhos",
                                     "exemplos"], self.qualitative(),
                       [provenance(e, ["topics.csv", "lines.csv", "sdg.csv"]) for e in self.gpus]))
        return {"devices": devices, "decisions": self.decisions, "criteria": CRITERIA}


# How the Markdown tables, read in the documents, name what the CSVs keep under the code's names
NAMES = {"r1": "GPU 1", "r2": "GPU 2", "r3": "GPU 3", "cpu": "CPU", "metadata": "metadados",
         "profile_metadata": "perfil dos metadados", "profile": "perfil do PDF", "abstract-nmf": "NMF K=10 (abstract)",
         "summary": "resumo da IA", "nan": "—"}
DECIMAL = re.compile(r"(?<![\w.])(-?\d+)\.(\d+)(?![\w.])")
EXECUTION = re.compile(r"\b(r[123]|cpu)\b")


def readable(text: str) -> str:
    """A cell or title for a reader: plain names, the decimal comma; codes like T10476 and file names kept."""
    text = NAMES.get(text, text)
    return DECIMAL.sub(r"\1,\2", EXECUTION.sub(lambda m: NAMES[m.group(1)], text))


def markdown(table: Table) -> str:
    def cell(value: Any) -> str:
        return readable(str(value)).replace("|", "\\|") if value is not None else ""

    lines = [f"**{table.id}.** {readable(table.title)}", "", "| " + " | ".join(table.columns) + " |",
             "|" + "---|" * len(table.columns)]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in table.rows]
    files = sorted({f for s in table.sources for f in s.get("files", [])})
    lines += ["", f"Fonte: {', '.join(files)}." + (f" {readable(table.note)}" if table.note else "")]
    return "\n".join(lines) + "\n"


def write(comparison: Comparison, out: Path, summary: dict[str, Any]) -> None:
    from core.results import figures

    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    sources: list[dict[str, Any]] = []
    for table in comparison.tables:
        with (out / "tables" / f"{table.id}.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(table.columns)
            writer.writerows(table.rows)
        (out / "tables" / f"{table.id}.md").write_text(markdown(table), encoding="utf-8")
        sources.append({"id": table.id, "type": "tabela", "title": table.title, "sources": table.sources})
    for spec in comparison.figures:
        if figures.draw(spec, out / "figures"):
            table = next(t for t in comparison.tables if t.id == spec["table"])
            sources.append({"id": spec["id"], "type": "figura", "title": spec["title"],
                            "sources": table.sources + [{"table": table.id}]})
    with (out / "sources.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "tipo", "título", "execuções", "arquivos", "jobs", "máquinas", "datas", "commits"])
        for item in sources:
            s: list[dict[str, Any]] = [x for x in item["sources"] if "execution" in x]
            writer.writerow([item["id"], item["type"], item["title"],
                             ";".join(sorted({x["execution"] for x in s})),
                             ";".join(sorted({f for x in s for f in x.get("files", [])})),
                             ";".join(sorted({j for x in s for j in x.get("job_id", [])}, key=int)),
                             ";".join(sorted({m for x in s for m in x.get("machine", [])})),
                             ";".join(sorted({d for x in s for d in x.get("finished_at", [])})),
                             ";".join(sorted({c for x in s for c in x.get("commit", [])}))])
    (out / "decisions.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False, default=str),
                                        encoding="utf-8")


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        sys.exit("usage: python -m core.results.compare data/results data/results/compare r1 [r2 r3] cpu")
    base, out, names = Path(argv[0]), Path(argv[1]), argv[2:]
    missing = [n for n in [*names, "common"] if not (base / n).is_dir()]
    if missing:
        sys.exit(f"no results for {missing}: run make results RUN=<run> first")
    comparison = Comparison(base, names)
    summary = comparison.run()
    write(comparison, out, summary)
    print(json.dumps({"action": "results.compared", "metric": {"tables": len(comparison.tables),
                                                               "figures": len(comparison.figures),
                                                               "decisions": summary["decisions"]}}, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
