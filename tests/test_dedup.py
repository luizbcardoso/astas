from datetime import date

from core.data import clean, dedup


def record(handle, title, issued=None, md5=None, collection="280", authors=("Ana Lima",), **extra):
    base = {"handle": handle, "collection": collection, "title": title, "issue_date": issued, "authors": list(authors),
            "supervisors": ["Carlos Souza"], "document_type": "Dissertação", "degree": "master",
            "files": [{"bundle": "ORIGINAL", "format": "application/pdf", "md5": md5}] if md5 else [],
            "last_modified": "2026-01-01", "merged_handles": [], "date_source": "metadata" if issued else None,
            "date_precision": "day" if issued else None}
    for name in clean.COVERAGE_FIELDS + dedup.MERGE_FIELDS:
        base.setdefault(name, None)
    return {**base, **extra}


def test_rule_guards_and_clusters():
    records = [
        record("1", "Nanocápsulas de óleo de chia", date(2015, 3, 1)),
        record("2", "NANOCÁPSULAS DE ÓLEO DE CHIA.", None),
        record("3", "Nanocápsulas de óleo de chia e linhaça", date(2019, 3, 1)),
        record("4", "Síntese de grafeno", date(2014, 1, 1), md5="x"),
        record("5", "Síntese do grafeno funcionalizado", date(2014, 2, 1), md5="x"),
        record("6", "Toxicidade de nanotubos", md5="y"),
        record("7", "Ensino de física no campo", md5="y"),
        record("8", "Nanocápsulas de óleo de chia", date(2015, 3, 1), collection="355"),
    ]
    result = dedup.find_duplicates(records)
    decisions = {(p["a"], p["b"]): p["reason"] for p in result.candidates}
    assert decisions[("1", "2")] == "title"
    assert decisions[("6", "7")] == "same_pdf_unrelated_titles"
    assert ("1", "8") not in decisions and len(result.duplicates) >= 1
    assert all(len(cluster) == 2 for cluster in result.clusters)


def test_date_guard_keeps_master_and_doctorate_apart():
    a = record("1", "Desenvolvimento de nanoemulsões de açaí", date(2014, 11, 28))
    b = record("2", "Desenvolvimento de nanoemulsões de açaí", date(2020, 4, 20))
    assert dedup.find_duplicates([a, b]).candidates[0]["reason"] == "date_conflict"


def test_merge_backfills_keeps_canonical_and_fixes_author_from_twin():
    full = record("10", "Filmes de quitosana", date(2016, 5, 1), abstract_pt="Resumo", keywords_pt=["quitosana"],
                  authors=("Carlos Souza",), funding=[])
    empty = record("20", "Filmes de quitosana", None, funding=["CAPES"], authors=("Maura Santos",))
    result = dedup.find_duplicates([full, empty])
    audit = clean.Audit()
    unique = dedup.merge([full, empty], result, {"10"}, lambda *_: "not_found", audit)
    assert [r["handle"] for r in unique] == ["10"]
    assert unique[0]["merged_handles"] == ["20"] and unique[0]["funding"] == ["CAPES"]
    assert unique[0]["authors"] == ["Maura Santos"] and audit.counts["merge_author_from_twin"] == 1


def test_missing_date_comes_from_the_twin():
    dated = record("1", "Liberação controlada", date(2012, 6, 1))
    undated = record("2", "Liberação controlada", None, abstract_pt="A", abstract_en="B", keywords_pt=["x"])
    unique = dedup.merge([dated, undated], dedup.find_duplicates([dated, undated]), set(), lambda *_: "x",
                         clean.Audit())
    assert unique[0]["handle"] == "2" and unique[0]["issue_date"] == date(2012, 6, 1)
    assert unique[0]["date_source"] == "duplicate" and unique[0]["date_from"] == "1"
