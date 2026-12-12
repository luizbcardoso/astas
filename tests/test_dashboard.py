"""Dashboard routes over a small hand-written snapshot: two topics, four works, not real data."""
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.routes import dashboard
from core.db import models as m

S = 7
NAME = {"pt": "Programa de Pós-Graduação em Nanociências", "en": "Graduate Program in Nanosciences"}


def paper(pid: int, title: str, year: int | None, degree: str = "master", **extra) -> m.PubPaper:
    extra.setdefault("handle", f"h/{pid}")
    return m.PubPaper(snapshot_id=S, id=pid, program_id=1, oai_identifier=f"oai:{pid}",
                      degree=degree, year=year, title=title, **extra)


@pytest.fixture
def client(db):
    dashboard._cache.clear()  # the hand-written snapshot reuses its id across tests
    db.add(m.PubSnapshot(id=S, program_id=1, version=3, published_at=datetime(2026, 12, 1, tzinfo=UTC),
                         manifest={"params": {"text": "profile", "method": "bertopic", "clustering": "kmeans",
                                             "embedding": "e5-instruct", "seed": 0}}))
    db.flush()
    db.add_all([
        m.PubProgram(snapshot_id=S, id=1, collection="280", slug="ppgnano", acronym="PPGNano", name=NAME),
        paper(1, "Nanocápsulas na pele", 2010, abstract_pt="Hidrogel com nanocápsulas.", keywords_pt=["pele"],
              title_en="Nanocapsules on skin", provenance={"title_en": "ia"}, access_rights="open",
              source_url="https://tede.example/1", defended_on=date(2010, 3, 5), year_source="metadata"),
        paper(2, "GRAFENO E MOLÉCULAS", 2016, "doctorate", title_display="Grafeno e moléculas",
              defended_on=date(2016, 4, 1), year_source="duplicate",
              keywords_pt=["grafeno", "Sensores"]),
        paper(3, "Grafeno funcionalizado", 2022, keywords_pt=["Grafeno", "grafeno"], keywords_en=["graphene"],
              provenance={"keywords_en": "ia"}),
        paper(4, "Trabalho sem ano", None),
        m.PubResearcher(snapshot_id=S, id=1, name="Autora Um"),
        m.PubResearcher(snapshot_id=S, id=2, name="Orientadora A"),
        m.PubAuthorship(snapshot_id=S, id=1, paper_id=1, researcher_id=1, role="author"),
        m.PubAuthorship(snapshot_id=S, id=2, paper_id=1, researcher_id=2, role="advisor"),
        m.PubAuthorship(snapshot_id=S, id=3, paper_id=2, researcher_id=2, role="advisor"),
        m.PubTopic(snapshot_id=S, id=1, run_id=1, code="T01", label={"pt": "Pele", "en": "Skin"}, terms=["skin"]),
        m.PubTopic(snapshot_id=S, id=2, run_id=1, code="T02", label={"pt": "Grafeno", "en": "Graphene"},
                   terms=["graphene"]),
        *(m.PubPaperTopic(snapshot_id=S, paper_id=pid, topic_id=tid, weight=1.0, is_primary=True)
          for pid, tid in ((1, 1), (2, 2), (3, 2), (4, 1))),
        m.PubOpenAlexTopic(snapshot_id=S, id="domain:Physical Sciences", level="domain", name="Physical Sciences"),
        m.PubOpenAlexTopic(snapshot_id=S, id="field:Materials Science", level="field", name="Materials Science",
                           parent_id="domain:Physical Sciences"),
        m.PubOpenAlexTopic(snapshot_id=S, id="subfield:Materials Chemistry", level="subfield",
                           name="Materials Chemistry", parent_id="field:Materials Science"),
        m.PubOpenAlexTopic(snapshot_id=S, id="T10074", level="topic", name="Carbon Nanotubes",
                           parent_id="subfield:Materials Chemistry"),
        *(m.PubPaperOpenAlexTopic(snapshot_id=S, paper_id=pid, rank=1, openalex_topic_id="T10074", score=0.9,
                                  source="api") for pid in (2, 3)),
        m.PubRelatedWork(snapshot_id=S, run_id=1, paper_id=1, rank=1, related_paper_id=2, similarity=0.712),
        *(m.PubPaperProjection(snapshot_id=S, run_id=1, paper_id=pid, x=pid / 4, y=1 - pid / 4) for pid in (1, 2, 3)),
        m.PubMetric(snapshot_id=S, id=1, run_id=1, name="npmi", value=0.11789),
        m.PubMetric(snapshot_id=S, id=2, run_id=1, name="diversity", value=0.8),
        m.PubSdg(snapshot_id=S, id=3, name={"pt": "Saúde e Bem-estar", "en": "Good health and well-being"},
                 short={"pt": "Saúde", "en": "Health"}, color="#4C9F38"),
        m.PubSdg(snapshot_id=S, id=7, name={"pt": "Energia Limpa", "en": "Affordable and clean energy"},
                 short={"pt": "Energia", "en": "Energy"}, color="#FCC30B"),
        m.PubPaperSdg(snapshot_id=S, paper_id=1, sdg_id=3, score=0.81, source="local"),
        m.PubPaperSdg(snapshot_id=S, paper_id=1, sdg_id=7, score=0.49, source="local"),  # below 0.5: hidden
        m.PubPaperSdg(snapshot_id=S, paper_id=2, sdg_id=7, score=0.6, source="local"),
        m.PubFacet(snapshot_id=S, id=1, run_id=1, paper_id=2, kind="nanosystem", value={"value": "carbon nanotubes"}),
        m.PubFacet(snapshot_id=S, id=2, run_id=1, paper_id=3, kind="nanosystem", value={"value": "carbon nanotubes"}),
        m.PubFacet(snapshot_id=S, id=3, run_id=1, paper_id=3, kind="application",
                   value={"value": "sensors, electronics and energy"}),
        m.PubLiteratureItem(snapshot_id=S, id=1, run_id=1, topic_id=2, rank=1, openalex_work_id="W9",
                            title="Nanotubes review", year=2020, doi="https://doi.org/10.1/x", score=0.9,
                            reason={"shared_terms": ["graphene", "tube", "carbon", "sheet", "extra"]}),
        m.PubLiteratureItem(snapshot_id=S, id=2, run_id=1, paper_id=1, rank=1, openalex_work_id="W8",
                            title="Skin article", year=2019, score=0.8),
        *(m.PubOpenAlexTrend(snapshot_id=S, openalex_topic_id="T10074", scope=scope, year=year, count=count,
                             share=count / total)
          for scope, total in (("world", 1000), ("brazil", 100))
          for year, count in ((2010, 10), (2016, 20), (2022, 40))),
        m.PubResearchLine(snapshot_id=S, id=21, program_id=1, position=1,
                          label={"pt": "Desenvolvimento de sistemas", "en": "Development of systems"}),
        m.PubResearchLine(snapshot_id=S, id=22, program_id=1, position=2,
                          label={"pt": "Modelagem e simulação", "en": "Modeling and simulation"}),
        m.PubPaperLine(snapshot_id=S, paper_id=1, line_id=21, source="capes"),
        m.PubPaperLine(snapshot_id=S, paper_id=2, line_id=22, source="capes"),
        m.PubPaperLine(snapshot_id=S, paper_id=3, line_id=22, source="llm"),
        m.PubPaperLine(snapshot_id=S, paper_id=4, line_id=None, source="llm"),
    ])
    db.flush()
    db.add(m.ActiveSnapshot(program_id=1, snapshot_id=S))
    db.commit()
    return TestClient(app, base_url="https://testserver")


def get(client, path: str):
    response = client.get(f"/api/public/programs/ppgnano/{path}")
    assert response.status_code == 200, response.text
    assert "set-cookie" not in response.headers
    return response.json()


def test_overview_counts_and_shares(client):
    body = get(client, "overview")
    assert body["stats"] == {"works": 4, "master": 3, "doctorate": 1, "first_year": 2010, "last_year": 2022,
                             "advisors": 1, "without_year": 1, "co_supervised": 0, "open_access": 1, "with_sdg": 2}
    assert client.get("/api/public/programs").json()[0]["works"] == 4
    assert body["per_year"][0] == {"year": 2010, "master": 1, "doctorate": 0}
    assert len(body["per_year"]) == 13
    assert [(g["id"], g["works"]) for g in body["sdgs"]] == [(3, 1), (7, 1)]
    graphene = next(t for t in body["topics"] if t["code"] == "T02")
    assert graphene["label"] == {"pt": "Grafeno", "en": "Graphene", "ai": True}
    assert graphene["area"] == "physical_sciences"
    assert [p["share"] for p in graphene["periods"]] == [0.0, 1.0, 1.0]
    assert body["grew"][0]["code"] == "T02" and body["shrank"][0]["code"] == "T01"


def test_topic_detail_and_unknown_topic(client):
    body = get(client, "topics/t02")
    assert body["total"] == 2 and [w["id"] for w in body["items"]] == [3, 2]
    assert body["openalex"] == [{"path": ["Physical Sciences", "Materials Science", "Materials Chemistry",
                                          "Carbon Nanotubes"], "works": 2}]
    assert body["keywords"] == {"pt": [{"word": "grafeno", "works": 2}, {"word": "Sensores", "works": 1}],
                                "en": [{"word": "graphene", "works": 1}]}
    assert body["keywords_ai"] == {"en": 1}
    assert body["facets"]["nanosystem"] == [{"key": "carbon_nanotubes", "value": "carbon nanotubes", "works": 2}]
    assert body["facets"]["application"][0]["key"] == "sensors_electronics_and_energy"
    assert body["sdgs"] == [{"id": 7, "name": {"pt": "Energia Limpa", "en": "Affordable and clean energy"},
                             "short": {"pt": "Energia", "en": "Energy"}, "color": "#FCC30B", "works": 1}]
    assert body["literature"] == [{"id": "W9", "title": "Nanotubes review", "year": 2020, "venue": None,
                                   "url": "https://doi.org/10.1/x", "terms": ["graphene", "tube", "carbon", "sheet"]}]
    trend = body["trend"]
    assert trend["footprint"] == [{"id": "T10074", "name": "Carbon Nanotubes"}] and trend["last_year"] == 2022
    assert [(p["world"], p["brazil"]) for p in trend["periods"]] == [(0.01, 0.1), (0.02, 0.2), (0.04, 0.4)]
    assert client.get("/api/public/programs/ppgnano/topics/T99").status_code == 404


def test_search_ignores_accents_and_case_and_reports_topics(client):
    body = get(client, "works?q=NANOCAPSULA")
    assert [w["id"] for w in body["items"]] == [1]
    assert body["items"][0]["author"] == "Autora Um"
    assert body["topics"] == [{"code": "T01", "label": {"pt": "Pele", "en": "Skin"}, "works": 1, "all_terms": 1}]
    assert get(client, "works?topic=T02&degree=doctorate")["total"] == 1
    assert get(client, "works?year_from=2015&year_to=2020")["total"] == 1


def test_work_detail_with_people_topics_and_similar(client):
    body = get(client, "works/1")
    assert body["authors"] == ["Autora Um"] and body["advisors"] == ["Orientadora A"]
    assert body["ai"] == {"title_en": True}
    assert body["topics"] == [{"code": "T01", "label": {"pt": "Pele", "en": "Skin", "ai": True}, "area": None,
                               "works": 2, "primary": True}]
    assert body["similar"][0]["id"] == 2 and body["similar"][0]["similarity"] == 0.71
    assert body["similar"][0]["title"] == "Grafeno e moléculas"
    assert [g["id"] for g in body["sdgs"]] == [3] and body["sdgs"][0]["score"] == 0.81
    assert body["literature"][0]["url"] == "https://openalex.org/W8"
    assert client.get("/api/public/programs/ppgnano/works/999").status_code == 404
    assert get(client, "works/2")["title"] == "Grafeno e moléculas"


def test_defense_date_only_when_the_record_itself_gives_it(client):
    # TEDE labels dc.date.issued "Data de defesa"; a record merged from a duplicate may carry the other record's date
    assert get(client, "works/1")["defended_on"] == "2010-03-05"
    assert get(client, "works/2")["defended_on"] is None
    assert get(client, "works/2")["year"] == 2016


def test_world_and_etag(client):
    body = get(client, "world")
    assert body["classified"] == 2
    assert body["domains"] == [{"name": "Physical Sciences", "area": "physical_sciences", "works": 2}]
    assert body["topics"][0]["subfields"] == [{"name": "Materials Chemistry", "works": 2}]
    assert [p["world"] for p in body["topics"][0]["trend"]] == [0.01, 0.02, 0.04]
    sparse = body["sparse"]
    assert (sparse["checked"], sparse["last_year"], [w["id"] for w in sparse["works"]]) == (2, 2022, [2, 3])
    assert sparse["works"][0] == {"id": 2, "title": "Grafeno e moléculas", "year": 2016, "topic": "Carbon Nanotubes",
                                  "world": 20}
    first = client.get("/api/public/programs/ppgnano/world")
    again = client.get("/api/public/programs/ppgnano/world", headers={"If-None-Match": first.headers["etag"]})
    assert again.status_code == 304


def test_unpublished_program_is_404(client):
    assert client.get("/api/public/programs/ppgxyz/overview").status_code == 404


def test_map_points_carry_the_public_id_topic_and_area(client):
    body = get(client, "map")
    assert body["works"] == 4 and len(body["points"]) == 3
    assert body["points"][1] == {"id": 2, "x": 0.5, "y": 0.5, "code": "T02", "area": "physical_sciences"}
    assert body["points"][0]["area"] is None


def test_search_e10_04_accents_english_stop_words_names_and_sdg(client):
    def ids(query: str) -> list[int]:
        return [w["id"] for w in get(client, f"works?{query}")["items"]]

    assert ids("q=nanocápsula") == ids("q=nanocapsula") == [1]
    assert ids("q=skin") == [1]  # only in title_en
    partial = get(client, "works?q=os grafenos das moléculas na pele")
    assert partial["terms"] == ["grafenos", "moléculas", "pele"]
    assert [(w["id"], w["matched"]) for w in partial["items"]][:1] == [(2, 2)] and partial["all_terms"] == 0
    assert {w["id"] for w in partial["items"]} == {1, 2, 3}
    assert partial["items"][0]["missing"] == ["pele"]
    assert ids("q=orientadora") == [2, 1]  # a supervisor's name, newest first
    assert ids("sdg=7") == [2] and ids("sdg=3&q=grafeno") == []


def test_works_filters_take_several_values_and_count_the_rest(client):
    body = get(client, "works?topic=T01&topic=t02&year_from=2010&year_to=2016")
    assert [w["id"] for w in body["items"]] == [2, 1]
    everything = get(client, "works")["facets"]
    assert everything == {"topic": {"T01": 2, "T02": 2}, "degree": {"master": 3, "doctorate": 1},
                          "sdg": {"3": 1, "7": 1}, "line": {"21": 1, "22": 2},
                          "year": {"2010": 1, "2016": 1, "2022": 1}}
    facets = get(client, "works?topic=T02&degree=doctorate")["facets"]
    assert facets["topic"] == {"T02": 1} and facets["degree"] == {"master": 1, "doctorate": 1}
    assert facets["year"] == {"2016": 1} and facets["sdg"] == {"7": 1}
    assert get(client, "works?q=grafeno")["facets"]["topic"] == {"T02": 2}
    assert get(client, "works?year_from=2022")["facets"]["year"] == everything["year"]
    assert get(client, "works?sdg=3&sdg=7&line=22")["total"] == 1
    assert client.get("/api/public/programs/ppgnano/works?sdg=18").status_code == 422


def test_method_gives_the_model_and_the_explained_metrics(client):
    assert get(client, "method") == {"model": {"text": "profile", "method": "bertopic", "clustering": "kmeans",
                                               "embedding": "e5-instruct", "topics": 2, "seed": 0},
                                     "metrics": {"npmi": 0.118}}


def test_public_label_marks_the_llm_labels_as_ai():
    assert dashboard.public_label({"en": "Skin delivery", "source": "llm"}) == {
        "pt": None, "en": "Skin delivery", "ai": True}
    assert dashboard.public_label({"pt": "Pele", "en": "Skin", "source": "authors"})["ai"] is False


def test_search_keeps_numbers_as_terms(client):
    body = get(client, "works?q=grafeno 2022")
    assert body["terms"] == ["grafeno", "2022"]
    assert {w["id"]: w["missing"] for w in body["items"]} == {3: ["2022"], 2: ["2022"]}  # not in any text
    assert body["all_terms"] == 0


def test_search_treats_percent_and_underscore_as_letters(client):
    assert get(client, "works?q=%25")["total"] == 0
    assert get(client, "works?q=_")["total"] == 0
    assert dashboard.like_escape("a_b%c\\") == "a\\_b\\%c\\\\"


def test_work_lookup_uses_the_last_segment_of_the_handle(client, db):
    db.add(paper(5, "Handle longo", 2020, handle="a/b/1005"))
    db.add(paper(6, "Outra coleção", 2020, handle="x/1006"))
    db.commit()
    assert get(client, "works/1005")["title"] == "Handle longo"
    assert get(client, "works/1006")["title"] == "Outra coleção"


def test_research_lines_on_overview_topic_work_and_filter(client):
    lines = get(client, "overview")["lines"]
    assert [(line["id"], line["works"], line["ai"]) for line in lines["lines"]] == [(21, 1, 0), (22, 2, 1)]
    assert lines["lines"][1]["periods"] == [0, 1, 1] and lines["lines"][1]["ai_periods"] == [0, 0, 1]
    assert lines["none"]["works"] == 1 and lines["unknown"] == 0
    topic = get(client, "topics/T02")["lines"]
    assert [(line["id"], line["works"]) for line in topic["lines"]] == [(22, 2)] and topic["none"]["works"] == 0
    assert get(client, "works/1")["line"] == {"id": 21, "label": {"pt": "Desenvolvimento de sistemas",
                                                                 "en": "Development of systems"}, "ai": False}
    assert get(client, "works/3")["line"]["ai"] is True
    assert get(client, "works/4")["line"] == {"id": None, "label": None, "ai": True}
    assert get(client, "works?line=22")["total"] == 2


def test_work_cards_carry_their_topic_area(client):
    items = get(client, "works?q=grafeno")["items"]
    assert {item["topic"]["code"]: item["topic"]["area"] for item in items} == {"T02": "physical_sciences"}
