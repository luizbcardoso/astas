"""The LLM's research line for the works the CAPES catalogue has none for, picked without seeing the catalogue."""
import io
import json

from sqlalchemy import select

from core.data import capes
from core.db.models import Paper, PaperLine
from core.llm import client
from core.model import lines
from tests.test_capes import NEW, OLD, program_with_papers


def test_the_llm_fills_only_the_works_without_a_catalogue_line(db):
    program, papers = program_with_papers(db)
    capes.store(db, program, [*capes.institution_rows(io.StringIO(NEW), "42039010"),
                              *capes.institution_rows(io.StringIO(OLD), "42039010")])
    prompts = []

    def ask(system, prompt, schema):
        prompts.append(prompt)
        quote = prompt.split("Resumo: ")[1][:20]
        return client.Answer("ollama", "qwen3:14b", json.dumps({"evidence": quote, "line": 0}), 1.0)

    report = lines.run(db, program, ask)
    assert report["works"] == 3 and report["asked"] == 1 and report["counts"] == {"none": 1}
    assert len(prompts) == 1 and "1. Linha um\n2. Linha dois" in prompts[0] and "Carla Dias" not in prompts[0]
    [answer] = db.scalars(select(PaperLine).where(PaperLine.source == "llm")).all()
    assert db.get(Paper, answer.paper_id).handle == "UFN-BDTD/3" and answer.line_id is None
    assert answer.detail["evidence_found"]
    lines.run(db, program, ask)
    assert len(db.scalars(select(PaperLine).where(PaperLine.source == "llm")).all()) == 1


def test_answers_outside_the_lines_are_not_read():
    assert lines.parse('{"evidence": "x", "line": 3}', 2) == (None, "x")
    assert lines.parse("not json", 2) == (None, "")
    assert lines.parse('{"evidence": "x", "line": 0}', 2) == (0, "x")


def catalogued(db):
    program, papers = program_with_papers(db)
    capes.store(db, program, [*capes.institution_rows(io.StringIO(NEW), "42039010"),
                              *capes.institution_rows(io.StringIO(OLD), "42039010")])
    return program, papers


def always(line, prompts):
    def ask(system, prompt, schema):
        prompts.append(prompt)
        quote = prompt.splitlines()[-1].split(": ", 1)[1][:15]
        return client.Answer("ollama", "qwen3:14b", json.dumps({"evidence": quote, "line": line}), 1.0)
    return ask


def test_the_blind_evaluation_asks_every_catalogued_work_and_stores_nothing(db):
    program, _ = catalogued(db)
    prompts = []
    found = lines.evaluate(db, program, always(1, prompts))
    assert found["works"] == 2 and found["catalogued"] == 2 and len(prompts) == 2
    assert found["answers"]["truth"] == {"UFN-BDTD/1": "LINHA UM", "UFN-BDTD/2": "LINHA DOIS"}
    assert found["answers"]["model"] == {"UFN-BDTD/1": "LINHA UM", "UFN-BDTD/2": "LINHA UM"}
    assert found["accuracy"] == 0.5 and found["kappa"] == 0.0 and found["evidence_found"] == 1.0
    assert found["per_line"]["LINHA UM"] == {"precision": 0.5, "recall": 1.0, "f1": 2 / 3, "support": 1}
    assert found["confusion"]["counts"] == [[1, 0, 0, 0], [1, 0, 0, 0]]
    assert found["baseline"]["accuracy"] == 0.5
    assert not db.scalars(select(PaperLine).where(PaperLine.source == "llm")).all()


def test_the_summary_replaces_only_the_abstract(db):
    program, papers = catalogued(db)
    prompts = []
    found = lines.evaluate(db, program, always(0, prompts), {papers[0].id: "Polymeric nanocapsules of an oil."})
    assert found["input"] == "summary" and found["works"] == 1 and found["without_summary"] == 1
    assert "Resumo da IA: Polymeric nanocapsules of an oil." in prompts[0] and "Resumo sobre" not in prompts[0]
    assert found["answers"]["model"] == {"UFN-BDTD/1": "(none)"} and found["none"] == 1
