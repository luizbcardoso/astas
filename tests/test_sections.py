"""Section cutting, one test per kind of document structure found in the corpus.

Works are written here as lists of page texts (or drawn by `tests/pdfs.py`); no real thesis enters the repository.
"""
from core.corpus import pages, sections
from tests.pdfs import draw

FILLER = "Linha de texto corrido com palavras suficientes para parecer uma página normal da tese."


def page(*lines: str, filler: int = 3) -> str:
    return "\n".join([*lines, *[FILLER] * filler])


def test_outline_gives_the_sections():
    """Group "PDF outline" (1470, 1491)."""
    texts = [page("Capa"), page("1 INTRODUÇÃO", "Primeiro parágrafo da introdução."), page("12", filler=4),
             page("2 REVISÃO BIBLIOGRÁFICA"), page("3 CONCLUSÃO", "A conclusão geral."),
             page("REFERÊNCIAS", "AUTOR, A. Título.")]
    outline = [[1, "1 INTRODUÇÃO", 2], [1, "2 REVISÃO BIBLIOGRÁFICA", 4], [1, "3 CONCLUSÃO", 5],
               [1, "REFERÊNCIAS", 6]]
    found = sections.extract(texts, outline)
    introduction = found["introduction"]
    assert (introduction.first_page, introduction.last_page, introduction.method) == (2, 3, "outline")
    assert introduction.text.startswith("Primeiro parágrafo")
    assert "12" not in introduction.text.split("\n")
    assert "REVISÃO" not in introduction.text
    assert found["conclusion"].text.startswith("A conclusão geral.")
    assert "AUTOR" not in found["conclusion"].text
    assert found["references"].first_page == 6


def test_a_short_outline_is_not_trusted():
    texts = [page("1 INTRODUÇÃO")]
    assert sections.extract(texts, [[1, "1 INTRODUÇÃO", 1]])["introduction"].method == "pattern"


def test_heading_split_over_two_lines_ends_on_the_second():
    """"CAPÍTULO 1" / "Introdução" and "1" / "INTRODUÇÃO"."""
    texts = [page("CAPÍTULO 1", "Introdução", "Começo do texto.")]
    assert sections.find_heading(texts, "Introdução", 0) == (0, 1)
    texts = [page("1", "INTRODUÇÃO", "Começo do texto.")]
    assert sections.find_heading(texts, "1 INTRODUÇÃO", 0) == (0, 1)


def test_chapter_cover_page_is_used_only_without_the_real_heading():
    """Group "chapter cover pages" (282, 321, 475)."""
    cover = "INTRODUÇÃO"
    real = page("1 INTRODUÇÃO", "Texto da introdução.")
    assert sections.find_heading([cover, real], "1 INTRODUÇÃO", 0) == (1, 0)
    assert sections.find_heading([cover, page("Outra coisa")], "1 INTRODUÇÃO", 0) == (0, 0)


def test_the_general_conclusion_wins_over_a_numbered_sub_conclusion():
    texts = [page("5.10 Conclusões específicas", "Parcial."), page("6 CONCLUSÕES", "Geral."),
             page("REFERÊNCIAS")]
    located = [sections.Heading("5.10 Conclusões específicas", 0, 0), sections.Heading("6 CONCLUSÕES", 1, 0),
               sections.Heading("REFERÊNCIAS", 2, 0)]
    assert sections.cut(texts, located, "toc")["conclusion"].text.startswith("Geral.")


def test_a_references_heading_inside_a_section_closes_it():
    texts = [page("1 INTRODUÇÃO", "a", "b", "c", "REFERÊNCIAS", "AUTOR, A. Título.")]
    cut = sections.cut(texts, [sections.Heading("1 INTRODUÇÃO", 0, 0)], "pattern")
    assert "AUTOR" not in cut["introduction"].text


def test_outline_on_a_drawn_pdf(tmp_path):
    path = draw(tmp_path / "outline.pdf",
                [["Capa da tese"], ["1 INTRODUÇÃO", FILLER, FILLER], ["2 MÉTODOS", FILLER], ["3 CONCLUSÃO", FILLER],
                 ["REFERÊNCIAS", "AUTOR, A."]],
                outline=[(1, "1 INTRODUÇÃO", 2), (1, "2 MÉTODOS", 3), (1, "3 CONCLUSÃO", 4), (1, "REFERÊNCIAS", 5)])
    read = pages.read(path)
    found = sections.extract(read.texts, read.outline)
    assert set(found) == {"introduction", "methods", "conclusion", "references"}
    assert found["introduction"].text.startswith("Linha de texto")


def thesis(toc: list[str], offset: int = 2) -> list[str]:
    """Cover, table of contents, then the body; printed page n is PDF index n + offset - 1."""
    body = [page("1 INTRODUÇÃO", "Texto da introdução."), page(filler=5), page("2 REVISÃO BIBLIOGRÁFICA"),
            page("3 CONCLUSÃO", "Texto da conclusão."), page("REFERÊNCIAS", "AUTOR, A. Título.")]
    return [page("Capa"), "\n".join(["SUMÁRIO", *toc])] + body[:max(0, offset - 2)] + body


def test_dotted_table_of_contents():
    """Group "normal: dotted table of contents, numbered headings" (283, 998)."""
    texts = thesis(["1 INTRODUÇÃO ........ 1", "2 REVISÃO BIBLIOGRÁFICA ........ 3", "3 CONCLUSÃO ........ 4",
                    "REFERÊNCIAS ........ 5"])
    found = sections.extract(texts, [])
    assert found["introduction"].method == "toc"
    assert (found["introduction"].first_page, found["introduction"].last_page) == (3, 4)
    assert found["conclusion"].text.startswith("Texto da conclusão.")
    assert set(found) == {"introduction", "conclusion", "references"}


def test_no_dot_leaders_and_page_glued_to_the_title():
    """Group "no dot leaders, or page glued to the title" (945)."""
    entries = sections.parse_toc_page(["1 INTRODUÇÃO 1", "1.1 JUSTIFICATIVA23", "2 REVISÃO   3"])
    assert entries == [("1 INTRODUÇÃO", 1), ("1.1 JUSTIFICATIVA", 23), ("2 REVISÃO", 3)]


def test_front_entries_with_roman_pages_do_not_swallow_the_next_line():
    """321 and 292 with PDFium: "LISTA DE ABREVIATURAS ..... xvi" then "Capítulo 1: INTRODUÇÃO ..... 1"."""
    entries = sections.parse_toc_page(["RESUMO........ ix", "LISTA DE ABREVIATURAS E SIGLAS........ xvi",
                                       "Capítulo 1: INTRODUÇÃO........ 1", "Capítulo 2: REFERENCIAL TEÓRICO..... 4"])
    assert entries == [("Capítulo 1: INTRODUÇÃO", 1), ("Capítulo 2: REFERENCIAL TEÓRICO", 4)]
    spaced = sections.parse_toc_page(["LISTA DE TABELAS . . . . . . xi", "1. Introdução . . . . . . 1"])
    assert spaced == [("1. Introdução", 1)]
    alone = sections.parse_toc_page(["LISTA DE TABELAS . . . . . .", "xi", "1. Introdução . . . . . . 1"])
    assert alone == [("1. Introdução", 1)]


def test_page_number_on_the_next_line():
    """Group "page number on the next line" (321)."""
    entries = sections.parse_toc_page(["1 INTRODUÇÃO ..........", "15", "2 MÉTODOS ....", "20"])
    assert entries == [("1 INTRODUÇÃO", 15), ("2 MÉTODOS", 20)]


def test_a_toc_title_missing_from_the_body_still_closes_the_previous_section():
    texts = thesis(["1 INTRODUÇÃO ........ 1", "2 FUNDAMENTAÇÃO TEÓRICA ........ 2",
                    "3 REVISÃO BIBLIOGRÁFICA ........ 3", "4 CONCLUSÃO ........ 4"])
    found = sections.extract(texts, [])
    assert found["introduction"].last_page == 3


def test_the_table_of_contents_ends_where_entries_stop():
    texts = ["SUMÁRIO\n1 INTRODUÇÃO ..... 3\n2 MÉTODOS ..... 5", "INTRODUÇÃO ..... 3\nMÉTODOS ..... 5",
             page("Texto comum")]
    entries, end = sections.toc_entries(texts)
    assert end == 1
    assert len(entries) == 4


def test_heading_patterns_without_outline_or_table_of_contents():
    """Last source (12 works in the guide): numbered or uppercase lines naming a section kind."""
    texts = [page("Capa"), page("1 INTRODUÇÃO", "Texto da introdução."), page("2 REVISÃO BIBLIOGRÁFICA"),
             page("3 CONCLUSÕES", "Texto da conclusão."), page("REFERÊNCIAS", "AUTOR, A.")]
    found = sections.extract(texts, [])
    assert found["introduction"].method == "pattern"
    assert (found["introduction"].first_page, found["introduction"].last_page) == (2, 2)
    assert found["conclusion"].text.startswith("Texto da conclusão.")


def test_resumo_and_abstract_from_the_front_pages():
    texts = [page("Capa"), page("RESUMO", "Este trabalho estuda nanopartículas."),
             page("ABSTRACT", "This work studies nanoparticles."), "SUMÁRIO\n1 INTRODUÇÃO ..... 1",
             page("1 INTRODUÇÃO", "Texto.")]
    found = sections.extract(texts, [])
    assert found["resumo"].text.startswith("Este trabalho")
    assert (found["resumo"].method, found["resumo"].first_page) == ("front", 2)
    assert found["abstract"].text.startswith("This work")


def test_thesis_by_articles_keeps_general_introduction_and_conclusion():
    """Group "thesis by articles" (1105, 1394)."""
    texts = [page("1 INTRODUÇÃO GERAL", "Texto geral."), page("2 ARTIGO 1", "Introduction", "Artigo."),
             page("3 ARTIGO 2", "Conclusion", "Outro artigo."), page("4 CONCLUSÃO GERAL", "Fecho."),
             page("REFERÊNCIAS")]
    found = sections.extract(texts, [])
    assert found["introduction"].text.startswith("Texto geral.")
    assert found["articles"].first_page == 2
    assert found["conclusion"].text.startswith("Fecho.")


def test_work_in_english():
    """Group "work in English" (1165)."""
    texts = [page("1 INTRODUCTION", "English text."), page("2 MATERIALS AND METHODS"),
             page("3 CONCLUSIONS", "Final text."), page("REFERENCES")]
    found = sections.extract(texts, [])
    assert {"introduction", "methods", "conclusion", "references"} <= set(found)


def test_a_chapter_never_runs_past_the_next_chapter_heading():
    """The outline lists only the introduction; "2 REVISÃO BIBLIOGRÁFICA" still ends it."""
    texts = [page("Capa"), page("1 INTRODUÇÃO", "Texto da introdução."), page("2 REVISÃO BIBLIOGRÁFICA", "Revisão."),
             page("3 CONCLUSÃO", "Fim.")]
    outline = [[1, "1 INTRODUÇÃO", 2], [2, "1.1 Algo", 2], [2, "1.2 Outro", 2]]
    found = sections.extract(texts, outline)
    assert found["introduction"].method == "outline"
    assert "Revisão." not in found["introduction"].text
    assert found["introduction"].last_page == 2


def section(kind: str, chars: int) -> sections.Section:
    return sections.Section(kind, kind, 1, 1, "toc", "x" * chars)


def test_section_status_by_size():
    """Group "partial only (embargo)" (1447, 1456, 1468): the heading stays, its pages are blank → omitted."""
    assert section("introduction", 50).status == "omitted"
    assert section("introduction", 1_000).status == "out_of_range"
    assert section("introduction", 6_500).status == "found"
    assert section("introduction", 41_000).status == "out_of_range"
    assert section("conclusion", 2_500).status == "found"
    assert section("conclusion", 21_000).status == "out_of_range"
    assert section("methods", 90_000).status == "found"
