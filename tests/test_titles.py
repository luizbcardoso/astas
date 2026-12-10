from core.data.titles import load_terms, sentence_case

TERMS = load_terms()


def test_capitals_become_sentence_case_and_keep_listed_terms():
    cases = {
        "AVALIAÇÃO DO PERFIL TOXICOLÓGICO EM RATOS WISTAR": "Avaliação do perfil toxicológico em ratos Wistar",
        "NANOPARTÍCULAS DE TITÂNIO COM DIHIDROMIRICETINA PARA POSSÍVEL RESPOSTA CONTRA SARS-COV-2: SÍNTESE":
            "Nanopartículas de titânio com dihidromiricetina para possível resposta contra SARS-CoV-2: síntese",
        "EFEITOS DA COVID-LONGA NO PERFIL INFLAMATÓRIO": "Efeitos da COVID-longa no perfil inflamatório",
        "LIPÍDICOS CONTENDO VITAMINA E: VALIDAÇÃO": "Lipídicos contendo vitamina E: validação",
        "ÓLEO DE EUCALYPTUS GLOBULUS FRENTE À PSEUDOMONAS AERUGINOSA E CANDIDA SPP":
            "Óleo de Eucalyptus globulus frente à Pseudomonas aeruginosa e Candida spp",
        "CÉLULAS DE CAMUNDONGOS BALB/C": "Células de camundongos BALB/c",
        "ÓXIDO DE GRAFENO E A FRAGMENTAÇÃO DO DNA": "Óxido de grafeno e a fragmentação do DNA",
        "POLI-\"-CAPROLACTONA": "Poli-\"-caprolactona",
    }
    for capitals, expected in cases.items():
        assert sentence_case(capitals, TERMS) == expected


def test_a_term_inside_a_word_is_left_alone():
    assert sentence_case("DNAZIMAS E ATRAÇÃO", TERMS) == "Dnazimas e atração"


def test_titles_not_in_capitals_are_unchanged():
    for title in ("Nanocápsulas de resveratrol", "Síntese de nanotubos de carbono em meio aquoso", "2024"):
        assert sentence_case(title, TERMS) == title
