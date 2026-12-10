"""The data jobs end to end on a simulated TEDE, with hand-written records."""
import hashlib

import httpx
import pytest
from sqlalchemy import func, select

from core.data import files
from core.db.models import Authorship, Cache, Paper, PaperFile, ReviewItem
from tests.conftest import run_job
from tests.fixtures.xoai import bitstream, list_records, record
from worker import handlers

PDF = b"%PDF-1.4 test"
MD5 = hashlib.md5(PDF, usedforsecurity=False).hexdigest()
COVER = "UNIVERSIDADE FRANCISCANA\nSanta Maria, RS\n2011\nSíntese de nanotubos. Fernanda Lima. Orientador Carlos Souza"


def work(item, title, issued=None, author="Lima, Fernanda", text=True, **fields):
    values = {"dc.title.por": [title], "dc.creator.pt_BR": [author], "dc.contributor.advisor1.pt_BR": ["Souza, Carlos"],
              "dc.type.por": ["Dissertação"], "dc.publisher.program.por": ["Mestrado Acadêmico em Nanociências"],
              "dc.rights.por": ["Acesso Aberto"],
              "dc.description.resumo.por": ["Os resultados do estudo com uma síntese não foram muito bons."],
              "dc.subject.por": ["Nanotubos; Síntese"], **fields}
    if issued:
        values["dc.date.issued.none"] = [issued]
    streams = [bitstream("ORIGINAL", f"Tese {item}.pdf", MD5, item=item)]
    if text:
        streams.append(bitstream("TEXT", f"Tese {item}.pdf.txt", f"t{item}", fmt="text/plain", item=item))
    return record(item, fields=values, bitstreams=streams)


RECORDS = [work(1, "Síntese de nanotubos de carbono", "2015-03-02"),
           work(2, "SÍNTESE DE NANOTUBOS DE CARBONO.", None),
           work(3, "Filmes de quitosana", None, author="Souza, Bia"),
           work(4, "Outro trabalho sem texto", None, author="Souza, Bia", text=False),
           work(5, "Trabalho de outro programa", "2018-01-01",
                **{"dc.publisher.program.por": ["Mestrado em Outra Coisa"]})]


def tede(request: httpx.Request) -> httpx.Response:
    path, params = request.url.path, dict(request.url.params)
    if path.endswith("/oai/request"):
        if params.get("verb") == "Identify":
            return httpx.Response(200, text='<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><Identify>'
                                  "<repositoryName>Teste</repositoryName><granularity>YYYY-MM-DDThh:mm:ssZ</granularity>"
                                  "</Identify></OAI-PMH>")
        return httpx.Response(200, text=list_records(RECORDS, size=len(RECORDS)))
    if "/browse" in path:
        return httpx.Response(200, text="Mostrando resultados 1 a 20 de 5" if "/280/" in path else "")
    if path.endswith(".txt"):
        return httpx.Response(200, text=COVER, headers={"content-type": "text/plain"})
    if "/bitstream/" in path:
        return httpx.Response(200, content=PDF, headers={"content-type": "application/pdf"})
    return httpx.Response(200, text="<html>Lima Fernanda</html>")


@pytest.fixture
def simulated(monkeypatch, tmp_path):
    monkeypatch.setattr(handlers, "http_client", lambda: httpx.Client(transport=httpx.MockTransport(tede)))
    monkeypatch.setattr(handlers.oai.time, "sleep", lambda _: None)
    monkeypatch.setattr(files, "MEDIA", tmp_path)
    monkeypatch.setattr(files.time, "sleep", lambda _: None)
    monkeypatch.setattr(handlers.Tede, "__init__", _fast_tede(handlers.Tede.__init__))
    monkeypatch.setenv("TEDE_OAI_URL", "http://tede.example/oai/request")
    handlers.get_settings.cache_clear()
    yield tmp_path
    handlers.get_settings.cache_clear()


def _fast_tede(original):
    def init(self, session, client, base, pause=0.2):
        original(self, session, client, base, pause=0)
    return init


def test_harvest_stores_every_record(db, simulated):
    harvested = run_job(db.get_bind(), handlers.harvest, {"mode": "full"})
    assert harvested["new"] == 5 and harvested["identify"]["repositoryName"] == "Teste"


def test_web_check_compares_the_counts(db, simulated):
    run_job(db.get_bind(), handlers.harvest, {"mode": "full"})
    assert run_job(db.get_bind(), handlers.web_check)["collections"]["280"] == {"oai": 5, "web": 5}


def test_clean_loads_unique_works_people_and_pdfs(db, simulated):
    engine = db.get_bind()
    run_job(engine, handlers.harvest, {"mode": "full"})
    metric = run_job(engine, handlers.clean_records)
    assert metric["cleaning"]["records"] == 5
    assert metric["dedup"]["duplicate_pairs"] == 1 and metric["dedup"]["unique"] == 4
    assert metric["dates"]["cover_recovery"][0]["year"] == 2011
    assert [m["handle"] for m in metric["dates"]["program_mismatches"]] == ["UFN-BDTD/5"]
    assert metric["load"]["loaded"] == 4 and metric["files"] == {"downloaded": 4, "files": 4}
    assert db.scalar(select(func.count()).select_from(Paper).where(Paper.year_source == "cover")) == 1
    assert db.scalar(select(func.count()).select_from(Authorship)) == 8
    assert {"program_mismatch", "no_year"} <= set(db.scalars(select(ReviewItem.kind)))
    assert db.scalar(select(func.count()).select_from(PaperFile).where(PaperFile.access_status == "on_disk")) == 4

    cached = db.scalar(select(func.count()).select_from(Cache))
    again = run_job(engine, handlers.clean_records)
    assert again["tede_fetched"] == 0 and again["files"]["kept"] == 4
    assert db.scalar(select(func.count()).select_from(Cache)) == cached
