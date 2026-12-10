import httpx
import pytest
from sqlalchemy import select

from core.data import oai
from core.db.models import OaiRecord
from tests.fixtures.xoai import NO_RECORDS, bitstream, list_records, record

URL = "http://tede.example/oai/request"
TITLE = {"dc.title.por": ["Nanocápsulas de teste"], "dc.creator.pt_BR": ["Silva, Ana Teste da"]}


def client_for(answers):
    """Answers in order; each request is recorded so the test can check the parameters."""
    seen = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, text=answers[len(seen) - 1])

    return httpx.Client(transport=httpx.MockTransport(handle)), seen


def test_full_harvest_follows_tokens_and_counts(db):
    pages = [list_records([record(1, fields=TITLE), record(2)], token="t1", size=3),
             list_records([record(3, collection="355")], token=None, size=3)]
    client, seen = client_for(pages)
    result = oai.harvest(db, client, URL, "xoai", mode="full", pause=0)
    assert result.as_dict() == {"mode": "full", "pages": 2, "received": 3, "complete_list_size": 3,
                                "new": 3, "changed": 0, "unchanged": 0, "deleted": 0}
    assert seen[1] == {"verb": "ListRecords", "resumptionToken": "t1"}
    stored = db.get(OaiRecord, "oai:tede.example:UFN-BDTD/3")
    assert stored.set_spec == "col_UFN-BDTD_355" and len(stored.sha256) == 64


def test_second_harvest_reports_changed_deleted_and_unlisted(db):
    client, _ = client_for([list_records([record(1, fields=TITLE), record(2), record(3)])])
    oai.harvest(db, client, URL, "xoai", mode="full", pause=0)
    changed = record(1, fields={**TITLE, "dc.title.por": ["Título corrigido"]}, datestamp="2026-11-20T10:00:00Z")
    client, _ = client_for([list_records([changed, record(2, deleted=True)])])
    result = oai.harvest(db, client, URL, "xoai", mode="full", pause=0)
    assert (result.counts["changed"], result.counts["deleted"], result.counts["unchanged"]) == (1, 2, 0)
    deleted = db.scalars(select(OaiRecord.identifier).where(OaiRecord.deleted)).all()
    assert sorted(deleted) == ["oai:tede.example:UFN-BDTD/2", "oai:tede.example:UFN-BDTD/3"]


def test_incremental_asks_from_last_datestamp_and_accepts_no_records(db):
    client, _ = client_for([list_records([record(1, datestamp="2026-11-05T08:30:00Z")])])
    oai.harvest(db, client, URL, "xoai", mode="full", pause=0)
    client, seen = client_for([NO_RECORDS])
    result = oai.harvest(db, client, URL, "xoai", pause=0)
    assert seen[0]["from"] == "2026-11-05T08:30:00Z"
    assert result.mode == "incremental" and result.received == 0 and result.counts["new"] == 0


def test_same_record_in_another_place_of_the_page_is_unchanged(db):
    client, _ = client_for([list_records([record(1), record(2)]).replace("</record>", "</record>\n   ")])
    oai.harvest(db, client, URL, "xoai", mode="full", pause=0)
    client, _ = client_for([list_records([record(2)])])
    assert oai.harvest(db, client, URL, "xoai", mode="full", pause=0).counts["unchanged"] == 1


def test_first_incremental_harvest_is_full(db):
    client, seen = client_for([list_records([record(1)])])
    assert oai.harvest(db, client, URL, "xoai", pause=0).mode == "full"
    assert "from" not in seen[0]


def test_reading_a_stored_record():
    fields = {"dc.title.por": ["Título"], "dc.creator.none": ["Souza, B."],
              "dc.contributor.advisor1.pt_BR": ["Lima, C."]}
    bitstreams = [bitstream("ORIGINAL", "Tese Final.pdf", "abc"),
                  bitstream("TEXT", "Tese Final.pdf.txt", "def", fmt="text/plain")]
    page = oai.ET.fromstring(list_records([record(9, fields=fields, bitstreams=bitstreams)]))
    xml = oai.ET.tostring(page.find("oai:ListRecords/oai:record", oai.NS), encoding="unicode")
    data = oai.metadata(xml)
    assert data["dc.title.por"] == ["Título"] and data["dc.contributor.advisor1.pt_BR"] == ["Lima, C."]
    assert not any(key.startswith("bundles") for key in data)
    assert [(f["bundle"], f["checksum"]) for f in oai.files(xml)] == [("ORIGINAL", "abc"), ("TEXT", "def")]


def test_oai_error_is_raised():
    error = '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><error code="badArgument">bad</error></OAI-PMH>'
    client, _ = client_for([error])
    with pytest.raises(RuntimeError, match="badArgument"):
        list(oai.pages(client, URL, "xoai", pause=0))
