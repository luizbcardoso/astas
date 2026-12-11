"""The comparison of executions, on hand-written results with known answers."""
import csv
import json

import pytest

from core.results import compare, stats

PROV = {"job_id": "", "kind": "", "finished_at": "2026-12-11T10:00:00", "machine": "", "device": "",
        "execution": "", "commit": "abc", "source": ""}
HANDLES = [f"h{i}" for i in range(20)]


def table(folder, name, rows):
    with (folder / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def jobs(folder, items):
    (folder / "jobs.jsonl").write_text("\n".join(json.dumps(j) for j in items), encoding="utf-8")


def execution(base, name, device, job_ids, permute=False, kappa_noise=0):
    folder = base / name
    folder.mkdir()
    machine = "NVIDIA RTX A4000" if device == "cuda" else "i7"
    prov = {**PROV, "machine": machine, "device": device, "execution": name}
    jobs(folder, [{**prov, "job_id": j, "kind": k, "status": "done", "result": {}} for j, k in job_ids])
    topic = {h: f"T0{1 + i % 2}" for i, h in enumerate(HANDLES)}
    if permute:  # the same partition under swapped codes: AMI 1
        topic = {h: {"T01": "T02", "T02": "T01"}[t] for h, t in topic.items()}
    runs, assignments = [], []
    for text_index, text in enumerate(("metadata", "profile")):
        for seed in range(5):
            run = str(100 * (text_index + 1) + seed)
            runs.append({**prov, "job_id": "10", "run": run, "text": text, "method": "bertopic", "clustering": "kmeans",
                         "embedding": "e5-instruct", "setting": "2", "seed": str(seed), "chosen": str(seed == 0),
                         **{m: "0.5" for m in compare.SEED_MEASURES}})
            assignments += [{**prov, "job_id": "10", "run": run, "handle": h, "topic": t} for h, t in topic.items()]
    table(folder, "runs.csv", runs)
    table(folder, "assignments.csv", assignments)
    table(folder, "works.csv", [{**prov, "handle": h, "title": f"Work {h}", "first_supervisor": topic[h],
                                 "capes_line": "A" if i % 4 else "B"} for i, h in enumerate(HANDLES)])
    lines = [{**prov, "job_id": "20", "program": "ppgnano", "input": "abstract", "handle": h,
              "truth": "A" if i % 4 else "B", "answer": ("A" if i % 4 else "B") if i >= kappa_noise else "A"}
             for i, h in enumerate(HANDLES)]
    table(folder, "lines.csv", lines)
    table(folder, "openalex.csv", [{**prov, "job_id": "30", "input": "abstract", "route": "gpu", "repetition": r,
                                    "handle": h, "rank": 1, "topic": "T1", "score": 0.9, "answered_by": "local"}
                                   for r in ("0", "1") for h in HANDLES])
    levels = (("T1", "topic", "subfields/1"), ("subfields/1", "subfield", "fields/1"),
              ("fields/1", "field", "domains/1"), ("domains/1", "domain", ""))
    table(folder, "taxonomy.csv", [{**prov, "id": i, "level": lv, "name": lv, "parent": p} for i, lv, p in levels])
    table(folder, "sdg.csv", [{**prov, "job_id": "40", "input": "abstract", "runs": 1, "handle": h, "goal": g,
                               "score": 0.6 if g == 3 else 0.1} for h in HANDLES for g in range(1, 18)])
    table(folder, "reassign.csv", [{**prov, "job_id": "50", "run": "100", "cross": "False", "labels_from": "",
                                    "labels_text": "", "provider": "", "model": "", "handle": h, "truth": t,
                                    "answer": t} for h, t in topic.items()])
    table(folder, "topics.csv", [{**prov, "run": "200", "topic": t, "label_en": t, "label_pt": t,
                                  "label_source": "llm", "terms": json.dumps(["a", "b"])} for t in ("T01", "T02")])
    table(folder, "report.csv", [{"job": "10", "kind": "topics", "machine": machine, "status": "done",
                                  "seconds": "60" if device == "cuda" else "120", "llm_calls": 0, "llm_cached": 0,
                                  "prompt_tokens": 0, "output_tokens": 0, "llm_usd": "0" if device == "cuda" else "0.5",
                                  "openalex_usd": "0"},
                                 {"job": "", "kind": "total", "machine": machine, "status": "",
                                  "seconds": "60" if device == "cuda" else "120", "llm_calls": 0, "llm_cached": 0,
                                  "prompt_tokens": 0, "output_tokens": 0, "llm_usd": "0" if device == "cuda" else "0.5",
                                  "openalex_usd": "0"}])
    return folder


@pytest.fixture
def results(tmp_path):
    common = tmp_path / "common"
    common.mkdir()
    jobs(common, [{**PROV, "job_id": 1, "kind": "harvest", "status": "done", "result": {"received": 30}},
                  {**PROV, "job_id": 2, "kind": "web_check", "status": "done",
                   "result": {"collections": {"280": {"oai": 22, "web": 22}}}},
                  {**PROV, "job_id": 3, "kind": "clean", "status": "done",
                   "result": {"dedup": {"by_collection": {"280": {"unique": 20, "pairs": 2}}}}},
                  {**PROV, "job_id": 4, "kind": "extract", "status": "done", "result": {}}])
    table(common, "works.csv", [{**PROV, "handle": h, "year": "2020", "degree": "master",
                                 "text_status": "full" if i < 19 else "partial_only",
                                 "embargo_until": "" if i < 19 else "2027-01-01"} for i, h in enumerate(HANDLES)])
    table(common, "files.csv", [{**PROV, "handle": h, "bundle": "ORIGINAL",
                                 "access_status": "on_disk" if i < 19 else "embargoed"}
                                for i, h in enumerate(HANDLES)])
    table(common, "sections.csv", [{**PROV, "handle": h, "section": s, "status": "found"}
                                   for h in HANDLES[:19] for s in ("introduction", "conclusion")])
    table(common, "review.csv", [{**PROV, "item": "1", "review_kind": "name_near_miss", "status": "resolved"},
                                 {**PROV, "item": "2", "review_kind": "no_year", "status": "open"}])
    table(common, "review-author.csv", [{"item": "2", "review_kind": "no_year", "key": "h", "ppgnano": "sim",
                                         "what_it_means": "sem ano", "author_decision": "conferida pelo autor"}])
    table(common, "report.csv", [{"job": "1", "kind": "harvest", "seconds": "10", "openalex_usd": "0"}])
    table(common, "words.csv", [{**PROV, "works": 19, "words": 23800}])
    table(common, "match.csv", [{**PROV, "handle": "h0", "status": "matched", "primary_topic": "T1",
                                 "sdgs": json.dumps([{"id": 3, "score": 0.7}])}])
    execution(tmp_path, "r1", "cuda", [(10, "topics"), (20, "lines")])
    execution(tmp_path, "cpu", "cpu", [(10, "topics"), (20, "lines")], permute=True, kappa_noise=4)
    return tmp_path


def test_the_statistics_on_known_cases():
    assert stats.ami(["a", "a", "b", "b"], ["x", "x", "y", "y"]) == 1.0
    found = stats.mcnemar([True, True, True, False], [False, False, True, True])
    assert (found["only_first"], found["only_second"], found["discordant"]) == (2, 1, 3)
    assert stats.permutation(list("aabb" * 10), list("aabb" * 10), stats.kappa)["p"] < 0.01
    interval = stats.bootstrap(["a", "b"] * 20, ["a", "b"] * 20, stats.accuracy)
    assert interval["value"] == interval["low"] == interval["high"] == 1.0
    assert stats.hungarian({"1": "A", "2": "A", "3": "B"}, {"1": "Y", "2": "Y", "3": "Z"}) == [("A", "Y", 2),
                                                                                              ("B", "Z", 1)]
    assert stats.micro_f1([{3}, {3, 6}], [{3}, {3}]) == 2 * 2 / (2 * 2 + 0 + 1)


def test_the_comparison_writes_every_table_with_its_sources(results, tmp_path):
    out = tmp_path / "out"
    comparison = compare.Comparison(results, ["r1", "cpu"])
    summary = comparison.run()
    compare.write(comparison, out, summary)
    ids = {t.id for t in comparison.tables}
    assert {"T-P1-01", "T-P2-01", "T-P2-05", "T-P3-01", "T-P3-07", "T-P4-02", "T-P4-04", "T-QUAL-01"} <= ids
    funnel = comparison.tables_by_id("T-P1-01")
    assert [row[1] for row in funnel[:6]] == [30, 22, 20, 19, 1, 19]
    assert summary["decisions"]["P1"]["passes"] is True  # the open item counts as resolved: the author checked it
    assert ["no_year", "conferida pelo autor", 1] in comparison.tables_by_id("T-P1-04")
    assert comparison.tables_by_id("T-P1-05")[1][-1] == "conferida pelo autor"
    machine = {row[0]: row[4] for row in comparison.tables_by_id("T-P4-04")}
    assert machine == {"metadata": 1.0, "profile": 1.0}  # permuted codes, same partition
    lines = {row[0]: row for row in comparison.tables_by_id("T-P3-01")}
    assert lines["r1"][3].startswith("1.000") and lines["cpu"][3].startswith("0.950")  # only h0 (line B) turns to A
    sdg = comparison.tables_by_id("T-P3-07")[0]
    assert sdg[4] == 0.0 and sdg[7] == 1.0
    with (out / "sources.csv").open(encoding="utf-8") as file:
        sources = {row["id"]: row for row in csv.DictReader(file)}
    assert set(sources) >= ids and sources["T-P3-01"]["commits"] == "abc"
    assert (out / "tables" / "T-P1-01.md").read_text(encoding="utf-8").startswith("**T-P1-01.**")
    assert (out / "figures" / "F-P1-01.svg").exists() and (out / "figures" / "F-P1-01.csv").exists()


def test_a_gpu_execution_that_ran_on_the_cpu_is_refused(results):
    rows = [json.loads(line) for line in (results / "r1" / "jobs.jsonl").read_text().splitlines()]
    jobs(results / "r1", [{**row, "device": "cpu"} for row in rows])
    with pytest.raises(ValueError, match="did not run on cuda"):
        compare.Comparison(results, ["r1", "cpu"]).check_devices()


def test_the_monitor_reads_docker_memory_units():
    from core.results import monitor

    assert monitor.megabytes("1.5GiB") == "1536" and monitor.megabytes("512MiB") == "512"
    assert monitor.megabytes("bad") == ""


def test_markdown_tables_use_plain_names_and_the_decimal_comma():
    table = compare.Table("T-X", "ODS, execução r1", ["execução", "texto", "acerto", "código"],
                          [["r1", "profile_metadata", "0.819 [0.769; 0.866]", "T10476"],
                           ["cpu", "summary", "nan", "-0.05"]], [])
    text = compare.markdown(table)
    assert "ODS, execução GPU 1" in text
    assert "| GPU 1 | perfil dos metadados | 0,819 [0,769; 0,866] | T10476 |" in text
    assert "| CPU | resumo da IA | — | -0,05 |" in text
