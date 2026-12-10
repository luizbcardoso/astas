import httpx

from core.data import oai, webcheck
from tests.fixtures.xoai import list_records, record

URL = "http://tede.example/oai/request"


def browse_page(total: int, handles: list[int]) -> str:
    links = "".join(f'<a href="/handle/UFN-BDTD/{handle}">x</a>' for handle in handles)
    return f"<p>Mostrando resultados 1 a 20 de {total}</p>{links}"


def test_counts_match_or_list_the_missing_handles(db):
    pages = iter([list_records([record(1), record(2), record(3, collection="355")])])
    oai.harvest(db, httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, text=next(pages)))),
                URL, "xoai", mode="full", pause=0)

    def web(request: httpx.Request) -> httpx.Response:
        if "/280/" in request.url.path:
            return httpx.Response(200, text=browse_page(2, [1, 2]))
        return httpx.Response(200, text=browse_page(0, []) if request.url.params["type"] == "dateissued" else "")

    report = webcheck.compare(db, httpx.Client(transport=httpx.MockTransport(web)), URL, ["280", "355"])
    assert report == {"280": {"oai": 2, "web": 2}, "355": {"oai": 1, "web": 0, "oai_only": ["3"]}}
    assert webcheck.web_base(URL) == "http://tede.example/handle/UFN-BDTD"
