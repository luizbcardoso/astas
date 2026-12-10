"""Stage 9: publication with freeze, the run report and their admin routes."""

from sqlalchemy import func, select

from core import publication
from core.db.models import (
    ActiveSnapshot,
    LiteratureItem,
    Metric,
    ModelRun,
    Paper,
    PaperFile,
    PaperLine,
    PaperTopic,
    Program,
    PubPaper,
    PubPaperLine,
    PubResearchLine,
    PubSnapshot,
    PubTopic,
    ResearchLine,
    Snapshot,
    Topic,
)
from tests.conftest import run_job
from worker import handlers


def make_run(db, codes=("T01", "T02")) -> int:
    papers = db.scalars(select(Paper).order_by(Paper.id)).all()
    model_run = ModelRun(program_id=papers[0].program_id, params={"method": "NMF", "setting": len(codes)})
    db.add(model_run)
    db.flush()
    topics = [Topic(run_id=model_run.id, code=code, terms=["silver", "wound"],
                    label={"pt": f"Rótulo {code}", "en": f"Label {code}", "source": "llm"}) for code in codes]
    db.add_all(topics)
    db.flush()
    for i, paper in enumerate(papers):
        db.add(PaperTopic(paper_id=paper.id, topic_id=topics[i % len(topics)].id, weight=1.0, is_primary=True))
    db.add(Metric(run_id=model_run.id, name="npmi", value=0.12))
    db.add(LiteratureItem(run_id=model_run.id, topic_id=topics[0].id, rank=1, openalex_work_id="W2",
                          title="Silver nanoparticles", year=2018, score=0.9))
    db.commit()
    return model_run.id


def enable(db) -> int:
    program = db.scalars(select(Program).where(Program.process_enabled)).one()
    program.publish_enabled = True
    db.commit()
    return program.id


def live(db, program_id):
    return db.scalar(select(ActiveSnapshot.snapshot_id).where(ActiveSnapshot.program_id == program_id))


def test_publish_unpublish_roll_back_and_freeze(corpus):
    db = corpus
    program_id = enable(db)
    first, second = make_run(db), make_run(db, ("T01",))
    opened = db.scalars(select(Paper).order_by(Paper.id)).first()
    opened.access_rights = "open"
    opened.title = "NANOCÁPSULAS EM RATOS WISTAR"
    db.scalars(select(PaperFile).where(PaperFile.paper_id == opened.id)).one().source_url = "https://tede.example/a.pdf"
    db.commit()
    metric = run_job(db.get_bind(), handlers.publish_run, {"program_id": program_id, "run": first})
    assert metric["snapshot"] == 1 and metric["version"] == 1
    assert metric["counts"]["paper"] == 8 and metric["counts"]["topic"] == 2 and metric["counts"]["metric"] == 1
    assert metric["counts"]["literature_item"] == 1 and live(db, program_id) == 1
    assert db.scalar(select(func.count()).select_from(PubPaper).where(PubPaper.snapshot_id == 1)) == 8
    assert set(db.scalars(select(PubPaper.pdf_url).where(PubPaper.snapshot_id == 1))) == {"https://tede.example/a.pdf",
                                                                                          None}
    shown = db.scalars(select(PubPaper.title_display).where(PubPaper.snapshot_id == 1, PubPaper.id == opened.id))
    assert shown.one() == "Nanocápsulas em ratos Wistar"

    newer = publication.publish(db, program_id, second)
    db.commit()
    assert (newer.id, newer.version, live(db, program_id)) == (2, 2, 2)
    assert db.get(Snapshot, 1).status == "archived" and db.get(Snapshot, 2).status == "published"
    assert db.scalar(select(func.count()).select_from(PubTopic).where(PubTopic.snapshot_id == 2)) == 1

    publication.roll_back(db, program_id, 1)
    db.commit()
    assert live(db, program_id) == 1 and db.get(Snapshot, 2).status == "archived"
    publication.unpublish(db, program_id)
    db.commit()
    assert live(db, program_id) is None and db.get(Snapshot, 1).status == "archived"
    publication.roll_back(db, program_id, 2)

    publication.freeze(db, program_id)
    db.commit()
    assert db.get(PubSnapshot, 2).frozen_at is not None and publication.frozen_run(db, second)
    for action in (lambda: publication.unpublish(db, program_id), lambda: publication.roll_back(db, program_id, 1),
                   lambda: publication.publish(db, program_id, first)):
        try:
            action()
        except publication.PublicationError as error:
            assert error.code == "snapshot_frozen"
        else:
            raise AssertionError("a frozen snapshot was changed")
    for handler in (handlers.label_topics, handlers.similar_works):
        try:
            run_job(db.get_bind(), handler, {"run": second})
        except ValueError as error:
            assert "frozen" in str(error)
        else:
            raise AssertionError("a frozen run was changed")
    publication.freeze(db, program_id, frozen=False)
    publication.unpublish(db, program_id)
    db.commit()
    assert live(db, program_id) is None
    db.get(Program, program_id).publish_enabled = False
    try:
        publication.roll_back(db, program_id, 1)
    except publication.PublicationError as error:
        assert error.code == "publish_disabled"
    else:
        raise AssertionError("a program with publishing off went live")


def test_publish_needs_the_program_switch_and_its_own_run(corpus):
    db = corpus
    run_id = make_run(db)
    program_id = db.scalars(select(Program.id).where(Program.process_enabled)).one()
    for args, code in (((program_id, run_id), "publish_disabled"), ((program_id + 1, run_id), "run_not_found")):
        try:
            publication.publish(db, *args)
        except publication.PublicationError as error:
            assert error.code == code
        else:
            raise AssertionError(code)


def test_publication_shows_the_observed_line_first_then_the_llm_one(corpus):
    db = corpus
    program_id = enable(db)
    run_id = make_run(db)
    papers = db.scalars(select(Paper).order_by(Paper.id)).all()
    first, second, unknown = (ResearchLine(program_id=program_id, name=name, works=works) for name, works in (
        ("DESENVOLVIMENTO E CARACTERIZAÇÃO DE SISTEMAS BIOATIVOS E NANOESTRUTURADOS", 5),
        ("Modelagem e simulação de biossistemas e nanomateriais.", 9), ("NÃO INFORMADO", 1)))
    db.add_all([first, second, unknown])
    db.flush()
    rows = [(0, "capes", first.id), (0, "llm", second.id),  # the catalogue wins
            (1, "capes", unknown.id), (1, "llm", second.id),  # "not informed": the LLM's line
            (2, "llm", None)]  # not in the catalogue, no line fits
    db.add_all(PaperLine(paper_id=papers[i].id, source=source, line_id=line) for i, source, line in rows)
    db.commit()
    metric = run_job(db.get_bind(), handlers.publish_run, {"program_id": program_id, "run": run_id})
    assert metric["counts"]["research_line"] == 2 and metric["counts"]["paper_line"] == 3
    snapshot = metric["snapshot"]
    shown = {row.paper_id: (row.line_id, row.source)
             for row in db.scalars(select(PubPaperLine).where(PubPaperLine.snapshot_id == snapshot))}
    assert shown == {papers[0].id: (first.id, "capes"), papers[1].id: (second.id, "llm"), papers[2].id: (None, "llm")}
    published = db.scalars(select(PubResearchLine).where(PubResearchLine.snapshot_id == snapshot))
    lines = {line.id: line for line in published}
    assert lines[second.id].position == 1 and lines[second.id].label["en"].startswith("Modeling and simulation")
    assert lines[first.id].label["pt"] == "Desenvolvimento e caracterização de sistemas bioativos e nanoestruturados"
