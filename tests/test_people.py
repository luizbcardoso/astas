from core.data import clean, people


def record(handle, authors=(), supervisors=(), co=(), referees=(), modified="2026-01-01"):
    return {"handle": handle, "authors": list(authors), "supervisors": list(supervisors), "co_supervisors": list(co),
            "referees": list(referees), "last_modified": modified}


def test_three_levels_and_the_uniqueness_guard():
    records = [
        record("1", ["Virgínia Cielo Rech"], ["Aline de Oliveira Fogaça"]),
        record("2", ["Virginia Cielo Rech"], ["Aline Oliveira Fogaça"]),
        record("3", ["Carina Boeck"], ["Carina Rodrigues Boeck"]),
        record("4", ["Helmoz Appelt"], ["Helmoz Roseniaim Appelt"], ["Helmoz Roseiniaim Appelt"]),
        record("5", ["Diego da Silva Alves"], ["Diego Alves Silva"]),
    ]
    result = people.People()
    people.unify(records, result)
    assert result.groups_by_level == {"spelling": 1, "particles_order": 1, "omitted_middle": 1}
    assert records[2]["authors"] == ["Carina Rodrigues Boeck"]
    assert records[3]["authors"] == ["Helmoz Appelt"] and len(result.ambiguous) == 1
    assert records[4]["authors"] != records[4]["supervisors"]


def test_a_typo_is_merged_only_when_the_thesis_prints_the_other_spelling():
    records = [record("1", ["Fernada Figueira Marquezan"]), record("2", ["Fernanda Figueira Marquezan"]),
               record("3", ["Fernanda Figueira Marquezan"]), record("4", ["Alexandra Nava"]),
               record("5", ["Alexandre Nava"]), record("6", ["Alexandre Nava"])]
    texts = {"1": "banca fernanda figueira marquezan", "4": "autora alexandra nava santa maria"}

    def evidence(rec, given, other):
        return people.pdf_evidence(texts[rec["handle"]].split() if rec["handle"] in texts else None, given, other)

    result = people.People()
    people.unify(records, result)
    audit = clean.Audit()
    people.review_typos(records, result, evidence, lambda *_: True, audit)
    decisions = {row["given"]: row["decision"] for row in result.typo_review}
    assert decisions == {"Fernada Figueira Marquezan": "merge", "Alexandra Nava": "keep"}
    assert records[0]["authors"] == ["Fernanda Figueira Marquezan"] and records[3]["authors"] == ["Alexandra Nava"]
    assert audit.counts["name_typo"] == 1 and result.people == 3


def test_evidence_counts_the_distinguishing_word_near_the_name():
    tokens = "profa dra liana s fernandes orientadora".split()
    assert people.pdf_evidence(tokens, "Liana Fernandez", "Liana Fernandes") == "typo"
    assert people.pdf_evidence(None, "a b", "a c") == "no_text"
    assert people.pdf_evidence("nada aqui".split(), "Ana Lima", "Ana Lina") == "not_found"


def test_author_written_as_supervisor_is_flagged():
    audit = clean.Audit()
    flagged = people.suspect_authors([record("475", ["Helmoz Roseiniaim Appelt"], ["Helmoz Roseniaim Appelt"])], audit)
    assert flagged == {"475"} and audit.counts["author_is_supervisor"] == 1
