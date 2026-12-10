from fastapi.testclient import TestClient
from sqlalchemy import select

from api.main import app
from core import publication, report
from core.db.models import (
    AuditEvent,
    Job,
    ModelRun,
    OpenAlexTopic,
    Paper,
    PaperFile,
    PaperOpenAlexTopic,
    PaperSdg,
    PaperSection,
    PaperTopic,
    Program,
    ReviewItem,
    Sdg,
    SurveyLink,
    Topic,
)
from tests.admin_client import ORIGIN
from tests.test_publication import enable, make_run


def test_screens_need_a_session(db):
    anonymous = TestClient(app, base_url="https://testserver", headers=ORIGIN)
    for path in ("/api/admin/programs", "/api/admin/harvest", "/api/admin/cleaning", "/api/admin/review",
                 "/api/admin/texts", "/api/admin/openalex"):
        assert anonymous.get(path).status_code == 401


def test_programs_listed_from_config_and_changed_with_audit(admin, db):
    programs = admin.get("/api/admin/programs").json()
    assert [p["acronym"] for p in programs] == ["PPGNano", "PPGECIMAT", "PPGCSV", "PPGSMI", "PPGEHL"]
    nano = programs[0]
    assert nano["process_enabled"] is True and nano["papers"] == 0
    answer = admin.patch(f"/api/admin/programs/{nano['id']}",
                         json={"survey_url": "https://forms.example/x", "publish_enabled": True})
    assert answer.status_code == 200
    assert db.get(Program, nano["id"]).survey_url == "https://forms.example/x"
    assert db.get(SurveyLink, nano["id"]).url == "https://forms.example/x"
    assert admin.patch(f"/api/admin/programs/{nano['id']}", json={"survey_url": "javascript:x"}).status_code == 422
    assert db.scalars(select(AuditEvent).where(AuditEvent.action == "program_changed")).one()


def test_survey_link_changes_and_leaves_pub(admin, db):
    nano = admin.get("/api/admin/programs").json()[0]["id"]
    admin.patch(f"/api/admin/programs/{nano}", json={"survey_url": "https://forms.example/a"})
    admin.patch(f"/api/admin/programs/{nano}", json={"survey_url": "https://forms.example/b"})
    db.expire_all()
    assert db.get(SurveyLink, nano).url == "https://forms.example/b"
    admin.patch(f"/api/admin/programs/{nano}", json={"survey_url": ""})
    db.expire_all()
    assert db.get(SurveyLink, nano) is None and db.get(Program, nano).survey_url is None


def test_changes_need_the_origin(admin):
    other = {"Origin": "https://evil.example"}
    assert admin.post("/api/admin/jobs", json={"kind": "harvest"}, headers=other).status_code == 403


def test_jobs_start_once_and_cancel(admin, db):
    created = admin.post("/api/admin/jobs", json={"kind": "harvest", "mode": "full"})
    assert created.status_code == 201
    assert admin.post("/api/admin/jobs", json={"kind": "harvest"}).json()["detail"] == "job_already_queued"
    job_id = created.json()["id"]
    assert db.get(Job, job_id).params == {"mode": "full"}
    assert admin.get(f"/api/admin/jobs/{job_id}").json()["log"] == ""
    assert admin.post(f"/api/admin/jobs/{job_id}/cancel").json()["status"] == "cancelled"
    assert admin.post(f"/api/admin/jobs/{job_id}/cancel").status_code == 409
    assert admin.post("/api/admin/jobs", json={"kind": "rm -rf"}).status_code == 422


def test_harvest_and_cleaning_status_read_the_last_jobs(admin, db):
    db.add(Job(kind="clean", status="done", result={"dedup": {"unique": 1085, "duplicate_pairs": 31},
                                                     "people": {"people": 1915}}))
    db.commit()
    summary = admin.get("/api/admin/cleaning").json()["summary"]
    assert summary["unique"] == 1085 and summary["people"] == 1915
    assert admin.get("/api/admin/harvest").json()["records"] == 0


def test_review_decisions_are_kept_and_audited(admin, db):
    admin.get("/api/admin/programs")
    program = db.scalars(select(Program)).first()
    paper = Paper(program_id=program.id, handle="UFN-BDTD/763", oai_identifier="oai:x:763", degree="master",
                  title="Um trabalho")
    db.add(paper)
    db.flush()
    db.add(ReviewItem(kind="program_mismatch", paper_id=paper.id, detail={"key": "UFN-BDTD/763"}))
    db.commit()
    listed = admin.get("/api/admin/review").json()
    assert listed["kinds"] == {"program_mismatch": 1} and listed["items"][0]["handle"] == "UFN-BDTD/763"
    item_id = listed["items"][0]["id"]
    assert admin.post(f"/api/admin/review/{item_id}", json={"status": "dismissed", "note": "coleção decide"}).is_success
    assert admin.get("/api/admin/review").json()["items"] == []
    assert admin.get("/api/admin/review", params={"status": "dismissed"}).json()["items"][0]["resolution"]["note"]


def test_texts_status_counts_sections_and_lists_works_to_look_at(admin, db):
    admin.get("/api/admin/programs")
    program = db.scalars(select(Program).where(Program.process_enabled)).one()
    for number, status in ((1, "full"), (2, "partial_only")):
        paper = Paper(program_id=program.id, handle=f"UFN-BDTD/{number}", oai_identifier=f"oai:x:{number}",
                      title=f"Trabalho {number}", text_status=status, provenance={"abstract_en": "metadata"})
        db.add(paper)
        db.flush()
        pdf = PaperFile(paper_id=paper.id, original_name=f"{number}.pdf", access_status="on_disk",
                        name_signal="neutral", is_chosen=True)
        db.add(pdf)
        db.flush()
        db.add(PaperSection(paper_id=paper.id, file_id=pdf.id, kind="introduction", status="found", text="x",
                            first_page=10, last_page=20, method="toc", char_count=6000))
        if number == 1:
            db.add(PaperSection(paper_id=paper.id, file_id=pdf.id, kind="conclusion", status="found", text="y"))
    db.add(Job(kind="extract", status="done", result={"papers": 2}))
    db.commit()
    status = admin.get("/api/admin/texts").json()
    assert status["works"] == 2 and status["text_status"] == {"full": 1, "partial_only": 1}
    assert status["sections"]["introduction"]["found"] == 2 and status["sections"]["conclusion"]["missing"] == 1
    assert status["abstract_en"] == {"metadata": 2} and status["last_extract"]["result"] == {"papers": 2}
    assert [(w["handle"], w["issues"]) for w in status["attention"]] == [
        ("UFN-BDTD/2", ["text_partial_only", "conclusion_missing"])]
    assert admin.post("/api/admin/jobs", json={"kind": "extract"}).status_code == 201


def test_topic_labels_listed_and_edited_with_audit(admin, db):
    program = db.scalars(select(Program)).first() or Program(collection="280", slug="nano", acronym="N", name="N")
    db.add(program)
    db.flush()
    run = ModelRun(program_id=program.id)
    db.add(run)
    db.flush()
    topic = Topic(run_id=run.id, code="T01", terms=["oil"], label={"en": "Oils", "pt": "Óleos", "source": "llm",
                                                                   "llm": {"en": "Oils", "pt": "Óleos"}})
    db.add(topic)
    db.commit()
    assert admin.get(f"/api/admin/runs/{run.id}/topics").json()[0]["label"]["en"] == "Oils"
    answer = admin.patch(f"/api/admin/topics/{topic.id}/label", json={"en": "essential oils", "pt": "óleos essenciais"})
    assert answer.status_code == 200 and answer.json()["label"]["source"] == "edited"
    db.refresh(topic)
    assert topic.label["pt"] == "Óleos essenciais" and topic.label["llm"]["pt"] == "Óleos"
    assert admin.patch(f"/api/admin/topics/{topic.id}/label", json={"en": "", "pt": "x"}).status_code == 422
    assert admin.patch("/api/admin/topics/999999/label", json={"en": "a", "pt": "b"}).status_code == 404
    assert db.scalars(select(AuditEvent).where(AuditEvent.action == "label_changed")).one()


def test_openalex_status_counts_taxonomy_fields_and_sdgs(admin, db):
    admin.get("/api/admin/programs")
    program = db.scalars(select(Program).where(Program.process_enabled)).one()
    db.add_all([OpenAlexTopic(id="domains/3", level="domain", name="Physical Sciences"),
                OpenAlexTopic(id="fields/25", level="field", name="Materials Science", parent_id="domains/3"),
                OpenAlexTopic(id="subfields/2505", level="subfield", name="Materials Chemistry", parent_id="fields/25"),
                OpenAlexTopic(id="T1", level="topic", name="Graphene", parent_id="subfields/2505"),
                Sdg(id=3, name={"pt": "Saúde e Bem-estar", "en": "Good health"}, short={"pt": "Saúde", "en": "Health"},
                    color="#4C9F38")])
    for number, score in ((1, 0.45), (2, 0.9)):
        paper = Paper(program_id=program.id, handle=f"UFN-BDTD/{number}", oai_identifier=f"oai:x:{number}",
                      title=f"Trabalho {number}")
        db.add(paper)
        db.flush()
        db.add(PaperOpenAlexTopic(paper_id=paper.id, rank=1, openalex_topic_id="T1", score=0.9, source="local"))
        db.add(PaperSdg(paper_id=paper.id, sdg_id=3, score=score, source="local"))
    db.add(Job(kind="openalex_classify", status="done", result={"classified": 2, "runs": [{"x": 1}]}))
    db.commit()
    status = admin.get("/api/admin/openalex").json()
    assert status["works"] == 2 and status["taxonomy"]["topic"] == 1 and status["classified"] == {"local": 2}
    assert status["fields"] == [{"id": "fields/25", "name": "Materials Science", "works": 2}]
    assert status["sdgs"][0]["works"] == {"0.4": 2, "0.5": 1} and status["with_sdg"] == 1 and status["literature"] == 0
    assert status["last_openalex_classify"]["result"] == {"classified": 2}
    assert admin.post("/api/admin/jobs", json={"kind": "sdg"}).status_code == 201


def test_report_of_a_run_counts_topics_periods_and_literature(corpus):
    db = corpus
    run_id = make_run(db)
    program_id = db.scalars(select(Program.id).where(Program.process_enabled)).one()
    found = report.report(db, program_id, run_id)
    assert found["program"]["works"] == 8 and found["program"]["degree"] == {"master": 6, "doctorate": 2}
    assert found["program"]["first_year"] == 2010 and found["program"]["supervisors"] == 1
    topics = found["run"]["topics"]
    assert [t["works"] for t in topics] == [4, 4] and topics[0]["label"]["pt"] == "Rótulo T01"
    assert topics[0]["literature"][0]["title"] == "Silver nanoparticles" and topics[1]["literature"] == []
    assert topics[0]["periods"] == {"2008-2014": 3, "2015-2020": 1} and found["run"]["metrics"] == {"npmi": 0.12}
    assert found["run"]["unassigned"] == 0
    db.delete(db.scalars(select(PaperTopic)).first())
    db.commit()
    assert report.report(db, program_id, run_id)["run"]["unassigned"] == 1
    assert report.report(db, program_id + 1, run_id) is None
    assert [r["id"] for r in report.runs(db, program_id)] == [run_id]


def test_admin_routes_for_reports_publication_and_jobs(corpus, admin):
    db = corpus
    program_id = enable(db)
    run_id = make_run(db)
    assert admin.get("/api/admin/reports").json()["runs"][0]["id"] == run_id
    assert admin.get(f"/api/admin/reports/{run_id}").json()["run"]["topics"][0]["code"] == "T01"
    assert admin.get("/api/admin/reports/999999").status_code == 404
    assert admin.post("/api/admin/jobs", json={"kind": "publish"}).status_code == 422
    wrong = admin.post("/api/admin/jobs", json={"kind": "publish", "program_id": program_id + 1, "run": run_id})
    assert wrong.status_code == 404 and wrong.json()["detail"] == "run_not_found"
    db.get(Program, program_id).publish_enabled = False
    db.commit()
    off = admin.post("/api/admin/jobs", json={"kind": "publish", "program_id": program_id, "run": run_id})
    assert off.status_code == 409 and off.json()["detail"] == "publish_disabled"
    db.get(Program, program_id).publish_enabled = True
    db.commit()
    job = admin.post("/api/admin/jobs", json={"kind": "publish", "program_id": program_id, "run": run_id})
    assert job.status_code == 201
    status = admin.get("/api/admin/publication").json()
    assert status[0]["publishing"][0]["params"] == {"program_id": program_id, "run": run_id}
    assert admin.get("/api/admin/jobs", params={"kind": "publish", "status": "queued"}).json()[0]["kind"] == "publish"

    publication.publish(db, program_id, run_id)
    db.commit()
    assert admin.post(f"/api/admin/publication/{program_id}/freeze").json()["snapshots"][0]["frozen_at"]
    topic = db.scalars(select(Topic).where(Topic.run_id == run_id)).first()
    edit = admin.patch(f"/api/admin/topics/{topic.id}/label", json={"en": "New label", "pt": "Novo rótulo"})
    assert edit.status_code == 409 and edit.json()["detail"] == "labels_frozen"
    assert admin.post(f"/api/admin/publication/{program_id}/unpublish").json()["detail"] == "snapshot_frozen"
    assert admin.post("/api/admin/jobs", json={"kind": "publish", "program_id": program_id,
                                               "run": run_id}).status_code == 409
    admin.post(f"/api/admin/publication/{program_id}/unfreeze")
    assert admin.post(f"/api/admin/publication/{program_id}/unpublish").status_code == 200
    assert admin.post(f"/api/admin/publication/{program_id}/rollback",
                      json={"snapshot_id": 999}).json()["detail"] == "snapshot_not_found"
    actions = set(db.scalars(select(AuditEvent.action)))
    assert {"frozen", "unfrozen", "unpublished"} <= actions


def test_admin_actions_are_written_to_the_days_log(admin, db):
    from core.log import daily_file

    program = admin.get("/api/admin/programs").json()[0]
    admin.patch(f"/api/admin/programs/{program['id']}", json={"process_enabled": True})
    assert '"action": "admin.program_changed"' in daily_file("admin").read_text()
