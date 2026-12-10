"""Research lines from the CAPES catalogue, matched to the program's works."""
import io

from sqlalchemy import select

from core.data import capes
from core.data.programs import by_collection, sync_programs
from core.db.models import Authorship, Paper, PaperLine, Researcher, ResearchLine

NEW = ("AN_BASE;CD_PROGRAMA;NM_PROGRAMA;CD_ENTIDADE_CAPES;NM_PRODUCAO;NM_DISCENTE;DT_TITULACAO;NM_GRAU_ACADEMICO;"
       "NM_LINHA_PESQUISA;NM_AREA_CONCENTRACAO;NM_ORIENTADOR\n"
       "2024;42039010002P8;NANOCIÊNCIAS;42039010;NANOCÁPSULAS DE ÓLEO;ANA SOUZA;12DEC2024:00:00:00;MESTRADO;"
       "LINHA UM;NANO;X\n"
       "2024;99999999001P1;OUTRO;99999999;OUTRO TRABALHO;B;12DEC2024:00:00:00;MESTRADO;L;A;Y\n")
OLD = ("AnoBase;CodigoPrograma;NomePrograma;TituloTese;Autor;DataDefesa;Nivel;LinhaPesquisa;Orientador_1\n"
       "2010;42039010002P8;NANOCIÊNCIAS;Simulação de grafeno;Bruno Lima;01/07/2010;Mestrado;LINHA DOIS;Y\n")


def test_rows_of_the_institution_from_both_file_layouts():
    new = list(capes.institution_rows(io.StringIO(NEW), "42039010"))
    old = list(capes.institution_rows(io.StringIO(OLD), "42039010"))
    assert [r["NM_PRODUCAO"] for r in new] == ["NANOCÁPSULAS DE ÓLEO"]
    assert old[0]["NM_LINHA_PESQUISA"] == "LINHA DOIS" and old[0]["NM_DISCENTE"] == "Bruno Lima"
    assert capes.year_of(new[0]) == 2024 and capes.year_of(old[0]) == 2010


def program_with_papers(db):
    sync_programs(db)
    program = by_collection(db)["280"]
    papers = []
    for number, title, year, author in ((1, "Nanocápsulas de óleo", 2024, "Ana Souza"),
                                        (2, "Simulação de grafeno em água", 2010, "Bruno Lima"),
                                        (3, "Outro tema", 2025, "Carla Dias")):
        paper = Paper(program_id=program.id, handle=f"UFN-BDTD/{number}", oai_identifier=f"oai:x:{number}",
                      title=title, year=year, abstract_pt=f"Resumo sobre {title.lower()}.")
        researcher = Researcher(name=author)
        db.add_all([paper, researcher])
        db.flush()
        db.add(Authorship(paper_id=paper.id, researcher_id=researcher.id, role="author"))
        papers.append(paper)
    db.flush()
    return program, papers


def test_catalogue_rows_matched_by_title_or_by_author(db):
    program, papers = program_with_papers(db)
    rows = [*capes.institution_rows(io.StringIO(NEW), "42039010"),
            *capes.institution_rows(io.StringIO(OLD), "42039010"),
            {**dict.fromkeys(capes.KEEP, ""), "AN_BASE": "2023", "CD_PROGRAMA": "42039010002P8",
             "NM_PRODUCAO": "Trabalho sem par", "NM_DISCENTE": "Ninguém", "NM_LINHA_PESQUISA": "NÃO INFORMADO"},
            {**dict.fromkeys(capes.KEEP, ""), "AN_BASE": "2011", "CD_PROGRAMA": "42039010002P8",
             "NM_PRODUCAO": "Outro sem par", "NM_DISCENTE": "Alguém", "NM_LINHA_PESQUISA": "Linha dois."}]
    report = capes.store(db, program, rows)
    assert report["matched"] == 2 and report["by"] == {"title": 1, "author": 1}
    observed = {db.get(Paper, row.paper_id).handle: db.get(ResearchLine, row.line_id).name
                for row in db.scalars(select(PaperLine).where(PaperLine.source == "capes"))}
    assert observed == {"UFN-BDTD/1": "LINHA UM", "UFN-BDTD/2": "LINHA DOIS"}
    assert sorted(line.name for line in db.scalars(select(ResearchLine))) == ["LINHA DOIS", "LINHA UM", "NÃO INFORMADO"]
    assert capes.store(db, program, rows)["matched"] == 2
    assert len(db.scalars(select(ResearchLine)).all()) == 3
    assert db.scalars(select(ResearchLine).where(ResearchLine.name == "LINHA DOIS")).one().works == 2
