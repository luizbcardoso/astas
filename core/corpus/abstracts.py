"""The English abstract the classifiers read.

Source, in order: the TEDE metadata abstract; the abstract printed in the PDF (`abstract` section, checked to be
English); otherwise none. The source is kept in `Paper.provenance["abstract_en"]`.
"""
import re
from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.data.clean import clean_text, detect_language
from core.db.models import Paper, PaperSection, Program

KEYWORDS = re.compile(r"\n\s*(key\s*-?\s*words?|palavras?-chave)\s*[:.]", re.IGNORECASE)
MIN_CHARS = 200


def pdf_abstract(text: str | None) -> str | None:
    """The PDF's abstract without its keyword line, if it reads as English and is long enough."""
    if not text:
        return None
    body = clean_text(KEYWORDS.split(text, maxsplit=1)[0])
    if body is None or len(body) < MIN_CHARS or detect_language(body)[0] != "en":
        return None
    return body


def run(session: Session) -> dict[str, Any]:
    papers = session.scalars(select(Paper).join(Program, Program.id == Paper.program_id)
                             .where(Program.process_enabled).order_by(Paper.id)).all()
    abstracts = dict(session.execute(select(PaperSection.paper_id, PaperSection.text)
                                     .where(PaperSection.kind == "abstract")).all())
    sources: Counter = Counter()
    missing = []
    for paper in papers:
        source = paper.provenance.get("abstract_en")
        if paper.abstract_en and source != "pdf":
            source = "metadata"
        else:
            found = pdf_abstract(abstracts.get(paper.id))
            paper.abstract_en, source = (found, "pdf") if found else (None, None)
        paper.provenance = {**paper.provenance, "abstract_en": source}
        sources[source or "none"] += 1
        if source is None:
            missing.append(paper.handle)
    return {"sources": dict(sources), "without_english_abstract": missing}
