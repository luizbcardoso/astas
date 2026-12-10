from datetime import date

from core.data import clean, years


def record(handle, collection="280", issued=None, source=None, program="Mestrado Acadêmico em Nanociências"):
    return {"handle": handle, "collection": collection, "issue_date": issued, "date_source": source,
            "date_precision": "day" if issued else None, "program_name": program}


def test_cover_year_reads_the_city_then_the_year():
    assert years.cover_year("UNIVERSIDADE FRANCISCANA\nSanta Maria, RS\n 2010\nResumo", "ok") == (2010, "ok")
    assert years.cover_year("Santa Maria, 25 de março de 2014", "ok") == (None, "no_match")
    assert years.cover_year(None, "restricted") == (None, "restricted")


def test_validation_then_recovery():
    heads = {"1": ("Santa Maria - RS 2015", "ok"), "2": ("Santa Maria 2012", "ok"), "3": (None, "no_text_bundle")}
    read = lambda record: heads[record["handle"]]  # noqa: E731
    records = [record("1", issued=date(2015, 8, 1), source="metadata"), record("2"), record("3")]
    assert years.validate(records, read, "280") == {"outcome": {"match": 1}, "mismatches": []}
    audit = clean.Audit()
    found = years.recover(records, read, audit)
    assert [f["status"] for f in found] == ["ok", "no_text_bundle"]
    assert records[1]["issue_date"] == date(2012, 1, 1) and records[1]["date_source"] == "cover"
    assert audit.counts["year_from_cover"] == 1


def test_program_named_in_another_collection_goes_to_review():
    audit = clean.Audit()
    names = {"450": ["Mestrado Profissional em Saúde Materno Infantil"]}
    found = years.program_mismatches([record("763", "450", program="Mestrado em Ciências da Saúde e da Vida"),
                                      record("700", "450", program="Mestrado Profissional em Saúde Materno-Infantil")],
                                     names, audit)
    assert [f["handle"] for f in found] == ["763"] and audit.counts["program_mismatch"] == 1
