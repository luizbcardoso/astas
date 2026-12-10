"""Hand-written xoai records for the tests: invented people and works, shaped like the TEDE's."""
from xml.sax.saxutils import escape


def field(path: list[str], values: list[str]) -> str:
    inner = "".join(f'<field name="value">{escape(value)}</field>' for value in values)
    for name in reversed(path):
        inner = f'<element name="{name}">{inner}</element>'
    return inner


def bitstream(bundle: str, name: str, md5: str, size: int = 1000, fmt: str = "application/pdf", item: int = 1) -> str:
    url = f"http://tede.example/bitstream/tede/{item}/{bundle.lower()}/{name.replace(' ', '+')}"
    leaves = {"name": name, "format": fmt, "size": str(size), "url": url, "checksum": md5, "checksumAlgorithm": "MD5"}
    fields = "".join(f'<field name="{key}">{escape(value)}</field>' for key, value in leaves.items())
    return (f'<element name="bundle"><field name="name">{bundle}</field><element name="bitstreams">'
            f'<element name="bitstream">{fields}</element></element></element>')


def record(item: int, collection: str = "280", datestamp: str = "2026-11-01T10:00:00Z", deleted: bool = False,
           fields: dict[str, list[str]] | None = None, bitstreams: list[str] | None = None) -> str:
    head = (f'<header{" status=\"deleted\"" if deleted else ""}>'
            f"<identifier>oai:tede.example:UFN-BDTD/{item}</identifier><datestamp>{datestamp}</datestamp>"
            f"<setSpec>com_UFN-BDTD_279</setSpec><setSpec>col_UFN-BDTD_{collection}</setSpec></header>")
    if deleted:
        return f"<record>{head}</record>"
    values = {"others.handle": [f"UFN-BDTD/{item}"], **(fields or {})}
    body = "".join(field(path.split("."), vals) for path, vals in values.items())
    bundles = f'<element name="bundles">{"".join(bitstreams or [])}</element>'
    return f'<record>{head}<metadata><metadata xmlns="http://www.lyncode.com/xoai">{body}{bundles}</metadata></metadata></record>'


def list_records(records: list[str], token: str | None = None, size: int | None = None) -> str:
    resumption = ""
    if token is not None or size is not None:
        resumption = f'<resumptionToken completeListSize="{size}" cursor="0">{token or ""}</resumptionToken>'
    return (f'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords>{"".join(records)}{resumption}'
            "</ListRecords></OAI-PMH>")


NO_RECORDS = ('<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
              '<error code="noRecordsMatch">No matches for the query</error></OAI-PMH>')
