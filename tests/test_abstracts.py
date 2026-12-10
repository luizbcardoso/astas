"""English abstract from the metadata, else from the PDF, else none."""
from core.corpus import abstracts
from core.data import load
from core.data.programs import by_collection, sync_programs
from core.db.models import Paper, PaperFile, PaperSection
from tests.test_load import record

ENGLISH = ("This work studies the synthesis of silver nanoparticles and their antimicrobial activity. The particles "
           "were characterized by microscopy and the results show that they are stable for months in water, which "
           "makes them useful in coatings.")
PORTUGUESE = ("Este trabalho estuda a síntese de nanopartículas de prata e sua atividade antimicrobiana. As partículas "
              "foram caracterizadas por microscopia e os resultados mostram que são estáveis por meses em água.")


def test_the_pdf_abstract_loses_its_keyword_line_and_must_be_english():
    assert abstracts.pdf_abstract(f"{ENGLISH}\nKeywords: silver; nanoparticles.") == ENGLISH
    assert abstracts.pdf_abstract(f"{ENGLISH}\nKey-words. silver") == ENGLISH
    assert abstracts.pdf_abstract(PORTUGUESE) is None
    assert abstracts.pdf_abstract("Too short.") is None
    assert abstracts.pdf_abstract(None) is None


def add_paper(db, program, number, abstract_en=None, pdf_abstract=None):
    paper = Paper(program_id=program.id, handle=f"UFN-BDTD/{number}", oai_identifier=f"oai:x:{number}", title="T",
                  abstract_en=abstract_en)
    db.add(paper)
    db.flush()
    if pdf_abstract:
        pdf = PaperFile(paper_id=paper.id, original_name="x.pdf", access_status="on_disk", name_signal="neutral")
        db.add(pdf)
        db.flush()
        db.add(PaperSection(paper_id=paper.id, file_id=pdf.id, kind="abstract", status="found", text=pdf_abstract))
    return paper


def test_sources_in_order_and_a_rerun_of_the_cleaning_keeps_the_pdf_abstract(db):
    sync_programs(db)
    program = by_collection(db)["280"]
    program.process_enabled = True
    metadata = add_paper(db, program, 1, abstract_en="From the metadata.", pdf_abstract=ENGLISH)
    pdf = add_paper(db, program, 2, pdf_abstract=ENGLISH)
    none = add_paper(db, program, 3, pdf_abstract=PORTUGUESE)
    db.flush()
    report = abstracts.run(db)
    assert report == {"sources": {"metadata": 1, "pdf": 1, "none": 1}, "without_english_abstract": ["UFN-BDTD/3"]}
    assert metadata.abstract_en == "From the metadata." and pdf.abstract_en == ENGLISH and none.abstract_en is None
    assert pdf.provenance["abstract_en"] == "pdf"
    db.commit()

    load.load_papers(db, [record("UFN-BDTD/2")], by_collection(db))
    assert pdf.abstract_en == ENGLISH and pdf.provenance == {"year": "metadata", "abstract_en": "pdf"}
    assert abstracts.run(db)["sources"] == {"pdf": 1}
