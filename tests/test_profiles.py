"""The profile: its schema and evidence check, the stored profiles and the text the topic models read."""
import json

from sqlalchemy import select

from core.data.programs import by_collection, sync_programs
from core.db.models import Paper, PaperFile, PaperProfile, PaperSection
from core.llm import client, profile, profiles

SOURCE = ("TITLE (Portuguese): Nanocápsulas de óleo de melaleuca\n"
          "ABSTRACT (English): Tea tree oil nanocapsules were prepared by interfacial deposition and showed "
          "antifungal activity against Candida albicans biofilms in vitro.")


def answer(nanosystem="polymeric nanocapsules or nanoparticles", application="antimicrobial and antiparasitic",
           evidence="Tea tree oil nanocapsules were prepared by interfacial deposition"):
    return json.dumps({
        "research_problem": {"evidence": evidence, "summary": "Antifungal nanocapsules."},
        "nanosystem": {"evidence": evidence, "value": nanosystem},
        "application": {"evidence": "showed antifungal activity against Candida albicans", "value": application},
        "methods": {"evidence": "prepared by interfacial deposition", **{key: key == "synthesis"
                                                                           for key in profile.METHODS}},
        "main_findings": {"evidence": "antifungal activity against Candida albicans biofilms", "summary": "Works."},
        "keywords_en": ["tea tree oil", "nanocapsules"],
    })


def test_evidence_is_found_without_accents_case_or_punctuation():
    assert profile.evidence_found("nanocapsulas de oleo de MELALEUCA", SOURCE)
    assert profile.evidence_found("Tea tree oil nanocapsules were prepared", SOURCE)
    assert not profile.evidence_found("Tea tree oil nanocapsules were sprayed", SOURCE)
    assert not profile.evidence_found("Tea tree", SOURCE)


def test_near_evidence_allows_a_dropped_word_but_not_a_translation():
    dropped = "Tea tree oil nanocapsules were prepared by interfacial deposition and showed antifungal activity Candida"
    assert not profile.evidence_found(dropped, SOURCE) and profile.evidence_near(dropped, SOURCE)
    assert not profile.evidence_near("Nanocapsules of melaleuca oil", SOURCE)


def test_parse_validates_the_closed_lists():
    parsed = profile.parse(answer())
    assert parsed is not None and profile.methods_used(parsed) == ["synthesis"]
    assert all(profile.checked(parsed, SOURCE).values())
    assert profile.parse(answer(nanosystem="quantum dots")) is None
    assert profile.parse("{not json") is None
    assert profile.SCHEMA["properties"]["nanosystem"]["properties"]["value"]["enum"] == profile.NANOSYSTEMS


def test_modeling_text_drops_fields_without_evidence():
    item = profile.parse(answer())
    text = profiles.modeling_text(item, {"research_problem": True, "main_findings": False})
    assert text.startswith("Antifungal nanocapsules.") and "Works." not in text
    assert "Nanosystem: polymeric nanocapsules or nanoparticles." in text and "synthesis or preparation" in text


def test_profiles_are_stored_for_works_with_a_full_version(db):
    sync_programs(db)
    program = by_collection(db)["280"]
    program.process_enabled = True
    for number, status in ((1, "full"), (2, "partial_only")):
        paper = Paper(program_id=program.id, handle=f"UFN-BDTD/{number}", oai_identifier=f"oai:x:{number}",
                      title="Nanocápsulas", text_status=status, abstract_en="Abstract.")
        db.add(paper)
        db.flush()
        pdf = PaperFile(paper_id=paper.id, original_name="x.pdf", access_status="on_disk", name_signal="neutral")
        db.add(pdf)
        db.flush()
        db.add(PaperSection(paper_id=paper.id, file_id=pdf.id, kind="introduction", status="found", text=SOURCE))
    db.flush()
    asked = []

    def ask(work):
        asked.append(work)
        return client.Answer("ollama", "qwen3:14b", answer(), 1.0, done_reason="stop")

    report = profiles.run(db, ask)
    stored = db.scalars(select(PaperProfile)).all()
    assert report["works"] == 1 and report["valid_json"] == 1 and len(stored) == 1
    assert "INTRODUÇÃO:" in asked[0].context and stored[0].evidence["methods"] is True
    assert stored[0].text and stored[0].profile["nanosystem"]["value"].startswith("polymeric")


def test_the_metadata_profile_reads_only_the_metadata_of_every_work_and_keeps_the_pdf_one(db):
    test_profiles_are_stored_for_works_with_a_full_version(db)
    asked = []

    def ask(work):
        asked.append(work)
        return client.Answer("ollama", "qwen3:14b", answer(), 1.0, done_reason="stop")

    report = profiles.run(db, ask, source="metadata")
    assert report["input"] == "metadata" and report["works"] == 2
    assert all("INTRODUÇÃO" not in w.context and "ABSTRACT (English):\nAbstract." in w.context for w in asked)
    stored = db.scalars(select(PaperProfile).order_by(PaperProfile.input)).all()
    assert [p.input for p in stored] == ["metadata", "metadata", "pdf"]
    assert stored[0].evidence["methods"] is False  # its quote is in the introduction, not in the metadata
