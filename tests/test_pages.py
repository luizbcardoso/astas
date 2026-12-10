"""Page readers and text repairs, one test per kind of PDF problem found in the corpus.

PDFs are drawn by `tests/pdfs.py`; no real thesis enters the repository.
"""
import pytest

from core.corpus import pages
from core.corpus.text import NUMBERING, PAGE_NUMBER, kind_of, latex_accents, repair, strip_numbering
from tests.pdfs import INK, draw, encrypt

BODY = "Texto corrido da página com conteúdo suficiente para não precisar de outro leitor."


def pdf(tmp_path, *contents):
    return draw(tmp_path / "work.pdf", list(contents))


def test_text_pages_are_read_by_pdfium(tmp_path):
    result = pages.read(pdf(tmp_path, BODY, BODY))
    assert result.sources == ["pdfium", "pdfium"]
    assert "conteúdo suficiente" in result.texts[0]
    assert result.source_summary() == {"counts": {"pdfium": 2}, "pages": {}}


def test_image_only_page_is_ocr_needed_and_an_empty_one_blank(tmp_path):
    """Group "image-only pages" (281, 327, 477): no text enters, the page is marked for OCR."""
    result = pages.read(pdf(tmp_path, BODY, INK, ""))
    assert result.sources == ["pdfium", "ocr_needed", "blank"]
    assert result.texts[1:] == ["", ""]
    assert result.source_summary()["pages"] == {"2": "ocr_needed", "3": "blank"}


def test_text_pdfium_cannot_read_is_taken_from_pypdf():
    """Group "text PyMuPDF (now PDFium) cannot read but that exists" (1202)."""
    assert pages.layer("", lambda: BODY, lambda: True) == (BODY, "pypdf")
    assert pages.layer("�" * 40, lambda: "", lambda: False) == ("", "blank")


def test_a_page_with_only_a_title_keeps_it():
    """Partial versions (1447, 1456) and chapter covers (323) hold just "5 CONCLUSÃO": a blank page, but the title
    must stay, or the section is lost. Job 51 lost 3 sections this way."""
    assert pages.layer("5 CONCLUSÃO\n", lambda: "", lambda: False) == ("5 CONCLUSÃO\n", "blank")
    assert pages.layer("12 \x01\x02", lambda: "", lambda: True) == ("", "ocr_needed")


def test_the_second_reader_runs_only_when_needed():
    def fail() -> str:
        raise AssertionError("pypdf should not run")

    assert pages.layer(BODY, fail, fail) == (BODY, "pdfium")


def test_garbled_text_needs_help():
    assert pages.needs_help("abc")
    assert pages.needs_help(BODY[:60] + "\x01\x02")
    assert not pages.needs_help(BODY)


def test_ligatures_and_invisible_characters():
    """Groups "ligatures" (292) and "invisible characters in titles" (1470)."""
    assert repair("ﬁlme e ﬂuxo", False) == "filme e fluxo"
    assert repair("INTRO​DUÇÃO­", False) == "INTRODUÇÃO"


def test_control_characters_are_removed():
    """Job 49 stopped on a page with NUL bytes, which PostgreSQL text cannot store."""
    assert repair("Nano\x00partículas\x07\nlinha\ttab", False) == "Nanopartículas\nlinha\ttab"


def test_loose_latex_accents_are_repaired_before_nfkc():
    """Group "loose LaTeX accents" (292, 320, 353, 570)."""
    assert repair("Introdu¸c˜ao e conclus˜oes", True) == "Introdução e conclusões"
    assert repair("caracteriza¸c˜ao f´ısica", True) == "caracterização física"


def test_latex_repair_needs_many_loose_accents():
    assert not latex_accents(["Introdu¸c˜ao " * 20])
    assert latex_accents(["Introdu¸c˜ao " * 21])


@pytest.mark.parametrize(("line", "title"), [
    ("1 INTRODUÇÃO", "INTRODUÇÃO"),
    ("1- INTRODUÇÃO", "INTRODUÇÃO"),
    ("1. Introdução", "Introdução"),
    ("1) Introdução", "Introdução"),
    ("1– INTRODUÇÃO", "INTRODUÇÃO"),
    ("1INTRODUÇÃO", "INTRODUÇÃO"),
    ("Capítulo 1: Introdução", "Introdução"),
    ("CAPÍTULO 2 - REVISÃO", "REVISÃO"),
    ("2.1 Nanopartículas", "Nanopartículas"),
    ("IV - CONCLUSÕES", "CONCLUSÕES"),
    ("2D materials", "2D materials"),
    ("3D printing of scaffolds", "3D printing of scaffolds"),
])
def test_varied_numbering(line, title):
    """Group "varied numbering" (306, 308, 332, 945, 321); "2D materials" is a title, not a number."""
    assert strip_numbering(line) == title


def test_page_numbers_are_digits_only():
    assert PAGE_NUMBER.match("23")
    assert not PAGE_NUMBER.match("I")
    assert not PAGE_NUMBER.match("V")


@pytest.mark.parametrize(("title", "kind"), [
    ("1 INTRODUÇÃO", "introduction"), ("INTRODUÇ ÃO", "introduction"), ("Introduction", "introduction"),
    ("5 CONCLUSÕES", "conclusion"), ("CONSIDERAÇÕES FINAIS", "conclusion"), ("RESUMO", "resumo"),
    ("REFERÊNCIAS", "references"), ("CAPÍTULO 3 - ARTIGO 1", "articles"), ("2 REVISÃO BIBLIOGRÁFICA", None),
])
def test_section_kinds(title, kind):
    """Groups "work in English" (1165) and "thesis by articles" (1105, 1394)."""
    assert kind_of(title) == kind


def test_numbering_ignores_lowercase_after_a_number():
    assert NUMBERING.match("2D materials") is None


def test_an_encrypted_pdf_is_read_by_both_layers(tmp_path):
    """AES-encrypted files exist on TEDE; pypdf needs `cryptography` to open them (job 48 failed without it)."""
    path = encrypt(pdf(tmp_path, BODY, ""))
    assert pages.second_reader(path) is not None
    result = pages.read(path)
    assert result.sources == ["pdfium", "blank"]


def test_a_pypdf_error_on_one_page_leaves_it_empty(tmp_path):
    class Broken:
        @property
        def pages(self):
            raise pages.DependencyError("cryptography>=3.1 is required for AES algorithm")

    assert pages.pypdf_page(Broken(), 0, tmp_path / "x.pdf") == ""
