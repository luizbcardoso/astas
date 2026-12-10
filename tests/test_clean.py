from datetime import date

import pytest

from core.data import clean


@pytest.mark.parametrize(("raw", "expected"), [
    ("Carmo, Jose Dilmar Obregon do", "Jose Dilmar Obregon do Carmo"),
    ("Rech , Virginia Cielo", "Virginia Cielo Rech"),
    ("coutinho, Cadidja", "Cadidja Coutinho"),
    ("Silva Júnior, Elvandi da", "Elvandi da Silva Júnior"),
    ("Júnior, Elvandi da Silva", "Elvandi da Silva Júnior"),
    (". Eliane Aparecida Galvão dos Santos", "Eliane Aparecida Galvão dos Santos"),
    ("Benedetti, Franceliane Jobim Benedetti", "Franceliane Jobim Benedetti"),
    ("Junior , Luiz Fernando Rodrigues Luiz Fernando Rodrigues Junior", "Luiz Fernando Rodrigues Junior"),
    (None, None),
])
def test_names_follow_paper_1(raw, expected):
    assert clean.format_name(raw) == expected


@pytest.mark.parametrize(("values", "expected"), [
    (["Nanotubos de Carbono. Toxicidade. Gestação"], ["Nanotubos de Carbono", "Toxicidade", "Gestação"]),
    (["Nanopartícula; Cicatrização; Anti-inflamatório."], ["Nanopartícula", "Cicatrização", "Anti-inflamatório"]),
    (["Essential oils, L. monocytogenes, essential oils"], ["Essential oils", "L. monocytogenes"]),
])
def test_keywords_split_without_cutting_abbreviations(values, expected):
    assert clean.split_keywords(values) == expected


def test_abstracts_go_by_detected_language_and_are_audited():
    english = "The results of this study show that the nanoparticles were stable and that the method is useful."
    portuguese = "Os resultados do estudo mostram que as nanopartículas foram estáveis com uma síntese simples."
    audit = clean.Audit()
    pt, en = clean.route_abstracts("UFN-BDTD/9", {"dc.description.resumo.por": [portuguese],
                                                  "dc.description.abstract.por": [english]}, audit)
    assert (pt, en) == (portuguese, english)
    assert audit.events == [{"rule": "abstract_language", "handle": "UFN-BDTD/9", "field": "abstract.por",
                             "tag": "pt", "detected": "en", "scores": audit.events[0]["scores"]}]


def test_mixed_text_keeps_its_tag():
    mixed = ("Os resultados do estudo da síntese com uma rota não foram muito bons na escala. "
             "The results of the study were good and the method was useful.")
    assert clean.detect_language(mixed)[0] == "mixed"


def test_dates_funders_and_files():
    audit = clean.Audit()
    assert clean.parse_date("2015-06-30", 2026) == date(2015, 6, 30)
    assert clean.parse_date("1989-01-01", 2026) is None and clean.parse_date("sem data", 2026) is None
    metadata = {"dc.description.sponsorship.pt_BR": ["Coordenação de Aperfeiçoamento de Pessoal de Nível Superior",
                                                     "CAPES", "Don José"]}
    assert clean.funding(metadata, "UFN-BDTD/1", audit) == ["CAPES"]
    assert audit.counts["funding_dropped"] == 1
    files = clean.clean_files([
        {"bundle": "ORIGINAL", "name": "Ana Maria.pdf", "format": "application/pdf", "size": "10",
         "url": "http://tede.example/bitstream/tede/1/2/Ana+Maria.pdf", "checksum": "abc"},
        {"bundle": "THUMBNAIL", "name": "x.jpg", "url": "http://tede.example/x.jpg"},
    ])
    assert files == [{"bundle": "ORIGINAL", "name": "Ana Maria.pdf", "format": "application/pdf", "size": 10,
                      "url": "http://tede.example/bitstream/tede/1/2/Ana%20Maria.pdf", "md5": "abc"}]


def test_build_record_maps_the_schema():
    metadata = {
        "others.handle": ["UFN-BDTD/7"], "dc.title.por": ["Título  de\r\n teste"], "dc.type.por": ["Tese"],
        "dc.creator.pt_BR": ["Silva, Ana da"], "dc.contributor.advisor1.pt_BR": ["Lima, Carlos"],
        "dc.contributor.advisor-co1.none": ["Souza, Beatriz"], "dc.date.issued.none": ["2020-03-02"],
        "dc.publisher.program.por": ["Programa de Pós-Graduação em Nanociências"],
        "dc.rights.por": ["Acesso Embargado"], "dc.date.available.none": ["2027-01-01T00:00:00Z"],
    }
    record = clean.build_record("oai:x:UFN-BDTD/7", "col_UFN-BDTD_280", metadata, [], 2026, clean.Audit())
    assert record["title"] == "Título de teste" and record["degree"] == "doctorate"
    assert record["authors"] == ["Ana da Silva"] and record["co_supervisors"] == ["Beatriz Souza"]
    assert record["collection"] == "280" and record["issue_date"] == date(2020, 3, 2)
    assert record["embargo_until"] == date(2027, 1, 1) and record["date_source"] == "metadata"
