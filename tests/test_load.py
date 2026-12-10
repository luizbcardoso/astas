import hashlib
from datetime import date

import httpx
import pytest
from sqlalchemy import func, select

from core.data import clean, files, load
from core.data.dedup import Dedup
from core.data.people import People
from core.data.programs import by_collection, sync_programs
from core.db.models import AuditEvent, Authorship, Paper, PaperFile, Researcher, ReviewItem

PDF = b"%PDF-1.4 hand-written test file"
MD5 = hashlib.md5(PDF, usedforsecurity=False).hexdigest()


def record(handle, **extra):
    base = {"identifier": f"oai:x:{handle}", "handle": handle, "collection": "280", "degree": "master",
            "issue_date": date(2020, 5, 4), "date_source": "metadata", "date_precision": "day", "language": "por",
            "title": "Título", "title_en": None, "abstract_pt": "Resumo", "abstract_en": None, "keywords_pt": ["a"],
            "keywords_en": [], "referees": ["Banca Um"], "access_rights": "Acesso Aberto", "embargo_until": None,
            "funding": ["CAPES"], "research_line": None, "program_name": "Mestrado Acadêmico em Nanociências",
            "merged_handles": [], "source_url": f"http://tede.example/handle/{handle}",
            "authors": ["Ana Lima"], "supervisors": ["Carlos Souza"], "co_supervisors": [],
            "files": [{"bundle": "ORIGINAL", "name": "Tese Ana.pdf", "format": "application/pdf",
                       "url": f"http://tede.example/bitstream/{handle}/Tese%20Ana.pdf", "md5": MD5}]}
    return {**base, **extra}


@pytest.fixture
def loaded(db):
    sync_programs(db)
    unique = [record("UFN-BDTD/1"), record("UFN-BDTD/2", authors=["Bia Souza"], degree=None, date_source="cover",
                                          date_precision="year", issue_date=date(2010, 1, 1))]
    found = People(canonical={"Ana Lima": "Ana Lima", "Ana  Lima": "Ana Lima"})
    papers, ids = load.load_papers(db, unique, by_collection(db))
    load.load_people(db, unique, found, ids)
    load.load_files(db, unique, ids)
    db.commit()
    return unique, found, ids, papers


def test_papers_people_and_files_are_loaded(db, loaded):
    _, _, ids, papers = loaded
    assert papers == {"loaded": 2, "removed": 0}
    second = db.get(Paper, ids["UFN-BDTD/2"])
    assert second.degree is None and second.year == 2010 and second.defended_on is None
    assert second.year_source == "cover" and second.access_rights == "open"
    assert db.scalar(select(func.count()).select_from(Authorship)) == 4
    assert db.scalar(select(Researcher.aliases).where(Researcher.name == "Ana Lima")) == ["Ana  Lima"]
    assert db.scalar(select(func.count()).select_from(PaperFile)) == 2


def test_rerun_keeps_ids_and_removes_what_is_gone(db, loaded):
    unique, found, ids, _ = loaded
    papers, again = load.load_papers(db, unique[:1], by_collection(db))
    db.commit()
    assert again["UFN-BDTD/1"] == ids["UFN-BDTD/1"] and papers["removed"] == 1


def test_review_items_keep_decisions_and_audit_is_written(db, loaded):
    _, found, ids, _ = loaded
    items = [{"kind": "program_mismatch", "key": "UFN-BDTD/1", "handle": "UFN-BDTD/1", "detail": {"x": 1}},
             {"kind": "no_year", "key": "UFN-BDTD/2", "handle": "UFN-BDTD/2", "detail": {"y": 2}}]
    load.load_review(db, items, ids)
    db.scalars(select(ReviewItem).where(ReviewItem.kind == "no_year")).one().status = "dismissed"
    assert load.load_review(db, items[:1], ids)["open"] == 1
    assert db.scalar(select(func.count()).select_from(ReviewItem)) == 2
    db.add(ReviewItem(kind="version_review", detail={"key": "UFN-BDTD/1"}))
    load.load_review(db, items[:1], ids)
    assert db.scalar(select(func.count()).where(ReviewItem.kind == "version_review")) == 1
    audit = clean.Audit()
    audit.add("year_from_cover", "UFN-BDTD/2", year=2010)
    assert load.load_audit(db, audit, 7) == 1
    event = db.scalars(select(AuditEvent)).one()
    assert event.action == "clean.year_from_cover" and event.detail == {"year": 2010, "job_id": 7}


def test_review_items_from_the_pipeline():
    found = People(ambiguous=[{"short": ["Helmoz Appelt"], "fits": [["A"], ["B"]]}],
                   typo_review=[{"given": "Alexandra Nava", "other": "Alexandre Nava", "decision": "keep"}])
    duplicates = Dedup(candidates=[{"a": "1", "b": "2", "reason": "same_pdf_unrelated_titles", "decision": "distinct"}])
    dates = {"program_mismatches": [{"handle": "763"}], "cover_recovery": [{"handle": "292", "year": None}]}
    kinds = [item["kind"] for item in load.review_items(found, duplicates, dates, clean.Audit())]
    assert kinds == ["name_ambiguous", "name_near_miss", "duplicate_same_pdf_unrelated_titles",
                     "program_mismatch", "no_year"]


def test_pdf_sync_downloads_keeps_and_records_embargo(db, loaded, tmp_path, monkeypatch):
    monkeypatch.setattr(files, "MEDIA", tmp_path)
    calls = []

    def tede(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if "/2/" in request.url.path:
            return httpx.Response(200, text="<html>login</html>", headers={"content-type": "text/html"})
        return httpx.Response(200, content=PDF, headers={"content-type": "application/pdf"})

    client = httpx.Client(transport=httpx.MockTransport(tede))
    assert files.sync(db, client, pause=0) == {"downloaded": 1, "embargoed": 1, "files": 2}
    stored = db.scalars(select(PaperFile).where(PaperFile.access_status == "on_disk")).one()
    assert (tmp_path / stored.path).read_bytes() == PDF and stored.sha256 == hashlib.sha256(PDF).hexdigest()
    assert files.sync(db, client, pause=0) == {"kept": 1, "embargoed": 1, "files": 2}
    stored.md5 = "0" * 32
    assert files.sync(db, client, pause=0)["md5_mismatch"] == 1
    assert (tmp_path / stored.path).read_bytes() == PDF
