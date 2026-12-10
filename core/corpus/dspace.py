"""A check of the extraction: the text DSpace extracted from the same PDF (TEXT bundle), a free second opinion.

Only the size is compared: a chosen file whose text is much shorter than DSpace's lost pages somewhere.
"""
from collections.abc import Callable

from sqlalchemy.orm import Session

from core.data import oai
from core.data.tede import Tede
from core.db.models import OaiRecord, Paper, PaperFile

LOW_RATIO = 0.8

# (paper, file) -> DSpace's text of that file, or None when TEDE has none
DspaceText = Callable[[Paper, PaperFile], str | None]


def text_bitstream(record_xml: str, pdf_name: str) -> tuple[str | None, str | None]:
    """URL and MD5 of the TEXT bitstream DSpace made from `pdf_name`."""
    for item in oai.files(record_xml):
        if item.get("bundle") == "TEXT" and item.get("name") == f"{pdf_name}.txt":
            return item.get("url"), item.get("checksum")
    return None, None


def from_tede(session: Session, tede: Tede) -> DspaceText:
    def read(paper: Paper, row: PaperFile) -> str | None:
        record = session.get(OaiRecord, paper.oai_identifier)
        url, md5 = text_bitstream(record.xml, row.original_name) if record else (None, None)
        return tede.text(url, md5).get("text") if url else None

    return read


def ratio(ours: int, theirs: str | None) -> float | None:
    """Our characters over DSpace's, whitespace ignored in both."""
    if not theirs:
        return None
    return round(ours / max(len("".join(theirs.split())), 1), 2)
