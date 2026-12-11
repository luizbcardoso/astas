"""The program works OpenAlex already indexes: every criterion of the protocol, on a simulated API."""
import httpx
from sqlalchemy import select

from core.data.programs import by_collection, sync_programs
from core.db.models import Authorship, Cache, Paper, Researcher
from core.openalex import match
from core.openalex.api import Api


def work(identifier, title, year, author, sdgs=()):
    return {"id": f"https://openalex.org/W{identifier}", "display_name": title, "publication_year": year,
            "type": "dissertation", "doi": None,
            "authorships": [{"raw_author_name": author, "author": {"display_name": author}}],
            "primary_topic": {"id": "https://openalex.org/T10063"},
            "topics": [{"id": "https://openalex.org/T10063", "score": 0.9}],
            "sustainable_development_goals": [{"id": f"https://metadata.un.org/sdg/{g}", "score": 0.6} for g in sdgs]}


def paper(db, number, title, year, author, title_en=None):
    sync_programs(db)
    program = by_collection(db)["280"]
    found = Paper(program_id=program.id, handle=f"UFN-BDTD/{number}", oai_identifier=f"oai:x:{number}", title=title,
                  title_en=title_en, year=year)
    person = Researcher(name=author)
    db.add_all([found, person])
    db.flush()
    db.add(Authorship(paper_id=found.id, researcher_id=person.id, role="author"))
    db.flush()
    return found


def api_with(answers):
    asked = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.params["filter"])
        return httpx.Response(200, json={"meta": {"cost_usd": 0.001, "count": 1},
                                         "results": answers(request.url.params["filter"])})

    return Api(httpx.Client(transport=httpx.MockTransport(answer))), asked


def test_names_are_compared_by_surname_and_first_initial():
    assert match.name_key("Ana Paula Souza") == ("souza", "a") == match.name_key("Souza, Ana P.")
    assert match.same_author(["Ana Souza"], [{"raw_author_name": "A. Souza"}])
    assert not match.same_author(["Ana Souza"], [{"raw_author_name": "Bruno Souza"}])
    assert match.query_title("Prata: efeito, em feridas | 2") == "prata efeito em feridas 2"


def test_a_work_is_matched_only_when_every_criterion_passes_and_answers_are_cached(db):
    paper(db, 1, "Nanocápsulas de óleo de melaleuca", 2012, "Ana Souza")
    api, asked = api_with(lambda f: [work(1, "Nanocapsulas de oleo de melaleuca", 2013, "A. Souza", sdgs=(3,))])
    papers = list(db.scalars(select(Paper)))
    report = match.run(db, api, papers)
    found = report["per_work"]["UFN-BDTD/1"]
    assert report["matched"] == 1 and found["status"] == "matched" and found["openalex_id"] == "W1"
    assert found["primary_topic"] == "T10063" and found["sdgs"] == [{"id": 3, "score": 0.6}]
    assert asked == ["title.search:nanocapsulas de oleo de melaleuca,publication_year:2011-2013"]
    match.run(db, api, papers)
    assert len(asked) == 1 and len(db.scalars(select(Cache)).all()) == 1


def test_each_failed_criterion_is_the_reason(db):
    # a different year per case: the same title and year would read the first case's cached answer
    cases = {1: ("Grafeno em água", 2001, "Bruno Lima", [], "no_candidates"),
             2: ("Grafeno em água", 2002, "Bruno Lima", [work(2, "Outro assunto qualquer", 2002, "B. Lima")],
                 "title_below"),
             3: ("Grafeno em água", 2003, "Bruno Lima", [work(3, "Grafeno em agua", 2015, "B. Lima")], "year_off"),
             4: ("Grafeno em água", 2004, "Bruno Lima", [work(4, "Grafeno em agua", 2004, "C. Dias")],
                 "author_differs"),
             5: ("Grafeno em água", 2005, "Bruno Lima", [work(5, "Grafeno em agua", 2005, "B. Lima"),
                                                         work(6, "Grafeno em água", 2006, "Bruno Lima")], "ambiguous")}
    for number, (title, year, author, answers, _) in cases.items():
        found = paper(db, number, title, year, author)
        api, _ = api_with(lambda f, answers=answers: answers)
        result = match.match_one(db, api, found, [author])
        assert result["status"] == "unmatched" and result["reason"] == cases[number][4], number


def test_the_english_title_is_tried_when_the_portuguese_one_finds_nothing(db):
    found = paper(db, 1, "Nanopartículas de prata", 2020, "Ana Souza", title_en="Silver nanoparticles")
    api, asked = api_with(lambda f: [work(9, "Silver nanoparticles", 2020, "Ana Souza")] if "silver" in f else [])
    result = match.match_one(db, api, found, ["Ana Souza"])
    assert result["status"] == "matched" and len(asked) == 2
