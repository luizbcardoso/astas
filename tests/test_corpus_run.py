"""The extraction job: version choice and sections stored for works of programs marked to process."""
import pytest
from sqlalchemy import select

from core.corpus import dspace, run
from core.data import files
from core.data.programs import by_collection, sync_programs
from core.db.models import Paper, PaperFile, PaperSection, Program, ReviewItem
from tests.fixtures.xoai import bitstream, record
from tests.pdfs import draw as draw_pdf

LINE = "Linha de texto corrido da tese com palavras suficientes para uma página normal de leitura."


def draw(path, chapters, repeat=30):
    """A thesis with one page per chapter; each chapter holds `repeat` body lines."""
    draw_pdf(path, [[title, *[LINE] * repeat] for title in chapters], size=7)


@pytest.fixture
def work(db, tmp_path, monkeypatch):
    monkeypatch.setattr(files, "MEDIA", tmp_path)
    sync_programs(db)
    program = by_collection(db)["280"]
    program.process_enabled = True
    paper = Paper(program_id=program.id, handle="UFN-BDTD/1217", oai_identifier="oai:x:1217", title="T")
    db.add(paper)
    db.flush()

    def add(name, status, chapters=None, repeat=30):
        row = PaperFile(paper_id=paper.id, original_name=name, access_status=status, name_signal="neutral")
        db.add(row)
        db.flush()
        if chapters:
            row.path = f"280/1217/{row.id}.pdf"
            draw(tmp_path / row.path, chapters, repeat)
        return row

    return paper, add


FULL = ["Capa", "1 INTRODUÇÃO", "2 MÉTODOS", "3 CONCLUSÃO", "REFERÊNCIAS"]


def test_the_most_complete_non_partial_file_is_chosen_and_its_sections_stored(db, work):
    paper, add = work
    short = add("Dissertacao_TEDE.pdf", "on_disk", FULL, repeat=20)
    longer = add("Dissertacao_SemAssinaturas.pdf", "on_disk", FULL, repeat=40)
    report = run.run(db)
    assert report["choice_reasons"] == {"most_complete_non_partial": 1}
    assert (longer.is_chosen, short.is_chosen, longer.needs_review) == (True, False, False)
    assert longer.page_count == 5 and longer.page_sources["counts"] == {"pdfium": 5}
    assert paper.text_status == "full"
    stored = {s.kind: s for s in db.scalars(select(PaperSection).where(PaperSection.paper_id == paper.id))}
    assert set(stored) == {"introduction", "methods", "conclusion", "references"}
    assert stored["introduction"].file_id == longer.id and stored["introduction"].status == "found"
    assert report["sections"]["introduction"] == {"found": 1}


def test_partial_only_with_the_full_version_embargoed(db, work):
    paper, add = work
    add("x_vi.pdf", "embargoed")
    partial = add("x_vp.pdf", "on_disk", FULL)
    report = run.run(db)
    assert partial.is_chosen and partial.choice_reason == "partial_only_full_embargoed"
    assert paper.text_status == "partial_only" and report["partial_only"] == ["UFN-BDTD/1217"]


def test_a_missing_conclusion_goes_to_review_and_a_rerun_replaces_sections(db, work):
    paper, add = work
    add("x.pdf", "on_disk", ["Capa", "1 INTRODUÇÃO", "2 MÉTODOS", "REFERÊNCIAS"])
    run.run(db)
    item = db.scalars(select(ReviewItem)).one()
    assert (item.kind, item.detail["section"]) == ("section_missing", "conclusion")
    run.run(db)
    assert len(db.scalars(select(PaperSection)).all()) == 3
    assert len(db.scalars(select(ReviewItem)).all()) == 1


def test_programs_not_marked_to_process_are_skipped(db, work):
    paper, add = work
    add("x.pdf", "on_disk", FULL)
    db.get(Program, paper.program_id).process_enabled = False
    assert run.run(db)["papers"] == 0


def test_no_readable_pdf(db, work):
    paper, add = work
    add("x.pdf", "embargoed")
    report = run.run(db)
    assert paper.text_status == "none" and report["choice_reasons"] == {"no_readable_pdf": 1}


def test_dspace_text_is_compared_with_the_chosen_file(db, work):
    paper, add = work
    chosen = add("x.pdf", "on_disk", FULL)

    def dspace_text(_paper, row):
        return "palavra " * (100_000 if row.id == chosen.id else 1)

    report = run.run(db, dspace_text=dspace_text)
    assert chosen.page_sources["dspace_ratio"] < 0.8
    assert list(report["dspace"]["low"]) == ["UFN-BDTD/1217"]


def test_text_bitstream_is_found_by_the_pdf_name():
    xml = record(1, bitstreams=[bitstream("ORIGINAL", "Tese.pdf", "md5a"),
                                bitstream("TEXT", "Tese.pdf.txt", "md5b", fmt="text/plain")])
    assert dspace.text_bitstream(xml, "Tese.pdf") == ("http://tede.example/bitstream/tede/1/text/Tese.pdf.txt", "md5b")
    assert dspace.text_bitstream(xml, "Outro.pdf") == (None, None)
    assert dspace.ratio(80, "a b " * 50) == 0.8
    assert dspace.ratio(80, None) is None
