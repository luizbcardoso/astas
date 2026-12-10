"""One harvested xoai record to one clean record.

No imputation: a value is read from the record, recovered later from a duplicate twin or the PDF text, or left empty.
Every record-level correction is appended to an audit list (rule, handle, field, before, after).
"""
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from urllib.parse import quote

QUALIFIERS = ("none", "pt_BR", "por")
PARTICLES = {"da", "de", "do", "das", "dos", "e", "di", "du", "del", "van", "von"}
HANDLE_URL = "http://tede.universidadefranciscana.edu.br:8080/handle/"
KEPT_BUNDLES = {"ORIGINAL", "TEXT"}

# Function words of one language only; words shared by two languages, `in` and `as`, are left out.
STOPWORDS = {
    "pt": {"do", "da", "dos", "das", "não", "uma", "um", "com", "foi", "são", "em", "na", "nas", "ao",
           "aos", "pelo", "pela", "pelos", "também", "mais", "muito", "isso", "então", "seu", "sua"},
    "en": {"the", "of", "and", "to", "is", "was", "were", "with", "this", "that", "for", "are",
           "by", "an", "which", "from", "be", "it", "on", "these", "has", "have", "been", "their"},
    "es": {"el", "los", "las", "del", "y", "es", "con", "su", "sus", "fue", "una", "pero", "muy", "hay"},
    "fr": {"le", "les", "des", "du", "et", "est", "une", "dans", "pour", "sur", "qui", "cette", "sont",
           "avec", "par", "aux", "ont", "été", "ces", "pas"},
}
MIXED_RATIO = 0.3
TAG_LANGUAGE = {"por": "pt", "eng": "en", "spa": "es", "fra": "fr"}
KEYWORD_SEPARATORS = r"\s*[;,]\s*|(?<!\b[A-Za-z])\.\s+"

FUNDER_NAMES = {
    "capes": "CAPES",
    "coordenacao de aperfeicoamento de pessoal de nivel superior": "CAPES",
    "acordo capes cofen": "CAPES/COFEN",
    "acordo capes cofen edital no08 2021": "CAPES/COFEN",
    "fundacred": "Fundacred",
    "fapergs": "FAPERGS",
    "cnpq": "CNPq",
    "inct": "INCT",
    "prosuc": "PROSUC",
    "ufn": "UFN",
}
FUNDER_PREFIXES = {"programa capes abdias nascimento": "CAPES/Abdias Nascimento"}
DEGREES = {"Dissertação": "master", "Tese": "doctorate"}


@dataclass
class Audit:
    events: list[dict[str, Any]] = field(default_factory=list)
    counts: Counter = field(default_factory=Counter)

    def add(self, rule: str, handle: str | None, **detail: Any) -> None:
        self.events.append({"rule": rule, "handle": handle, **detail})
        self.counts[rule] += 1


# ---------- text ----------

def get_values(metadata: dict[str, list[str]], name: str) -> list[str]:
    """All values of `<name>.<qualifier>` for the known qualifiers; sibling fields are not mixed in."""
    return [value for qualifier in QUALIFIERS for value in metadata.get(f"{name}.{qualifier}", [])]


def first(values: list[str]) -> str | None:
    return values[0] if values else None


def clean_text(text: str | None) -> str | None:
    if text is None:
        return None
    text = re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()
    return text or None


def fold(text: str) -> str:
    """Comparison key only: no accents, lowercase, alphanumerics."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", ascii_text.lower()).strip()


# ---------- names (§3) ----------

def fix_token_case(token: str) -> str:
    return token[0].upper() + token[1:] if token.islower() and token not in PARTICLES else token


def drop_repeated_sequence(tokens: list[str]) -> list[str]:
    folded = [fold(token) for token in tokens]
    for size in range(len(tokens) // 2, 0, -1):
        for start in range(len(tokens) - 2 * size + 1):
            middle = start + size
            if folded[start:middle] == folded[middle:middle + size]:
                return drop_repeated_sequence(tokens[:middle] + tokens[middle + size:])
    return tokens


def format_name(name: str | None) -> str | None:
    """`Surname, Given` → `Given Surname`, with case, punctuation and repeated-name fixes."""
    name = clean_text(name)
    if name is None:
        return None
    if "," in name:
        surname, given = name.split(",", 1)
        name = f"{given.strip()} {surname.strip()}"
    name = name.strip(" .,;-")
    return " ".join(drop_repeated_sequence([fix_token_case(token) for token in name.split()])) or None


def people(metadata: dict[str, list[str]], fields: list[str]) -> list[str]:
    names: list[str] = []
    for name_field in fields:
        for value in get_values(metadata, name_field):
            name = format_name(value)
            if name and name not in names:
                names.append(name)
    return names


# ---------- languages (§4) ----------

def detect_language(text: str) -> tuple[str, dict[str, int]]:
    words = re.findall(r"\w+", text.lower())
    scores = {language: sum(1 for word in words if word in stopwords) for language, stopwords in STOPWORDS.items()}
    ranked = sorted(scores, key=lambda language: scores[language], reverse=True)
    if scores[ranked[1]] >= MIXED_RATIO * scores[ranked[0]]:
        return "mixed", scores
    return ranked[0], scores


def route_abstracts(handle: str, metadata: dict[str, list[str]], audit: Audit) -> tuple[str | None, str | None]:
    """Abstracts go by detected language, not by tag; disagreements are audited."""
    candidates = [("resumo.por", "por", value) for value in metadata.get("dc.description.resumo.por", [])]
    for suffix in ("por", "eng", "spa", "fra"):
        candidates += [(f"abstract.{suffix}", suffix, v) for v in metadata.get(f"dc.description.abstract.{suffix}", [])]
    abstracts: dict[str, str | None] = {"pt": None, "en": None}
    for source, suffix, value in candidates:
        text = clean_text(value)
        if text is None:
            continue
        language, scores = detect_language(text)
        if language != TAG_LANGUAGE[suffix]:
            audit.add("abstract_language", handle, field=source, tag=TAG_LANGUAGE[suffix], detected=language,
                      scores=scores)
        if language == "mixed":
            language = TAG_LANGUAGE[suffix]
        if language in abstracts and abstracts[language] is None:
            abstracts[language] = text
    return abstracts["pt"], abstracts["en"]


def title_en(metadata: dict[str, list[str]]) -> str | None:
    value = clean_text(first(metadata.get("dc.title.alternative.eng", [])))
    if value is None or detect_language(value)[0] == "pt":
        return None
    return value


# ---------- keywords (§5) ----------

def split_keywords(values: list[str]) -> list[str]:
    keywords: list[str] = []
    seen: set[str] = set()
    for value in values:
        for piece in re.split(KEYWORD_SEPARATORS, value):
            keyword = clean_text(piece)
            if keyword is None:
                continue
            keyword = keyword.rstrip(".").strip()
            if keyword and keyword.lower() not in seen:
                seen.add(keyword.lower())
                keywords.append(keyword)
    return keywords


# ---------- dates, access, funding (§6, §6b) ----------

def parse_date(value: str | None, harvest_year: int) -> date | None:
    if value is None:
        return None
    try:
        parsed = date.fromisoformat(value[:10])
    except ValueError:
        return None
    return parsed if 1990 <= parsed.year <= harvest_year else None


def normalize_funder(value: str | None, handle: str, audit: Audit) -> str | None:
    if value is None:
        return None
    key = fold(value)
    if key in FUNDER_NAMES:
        return FUNDER_NAMES[key]
    for prefix, name in FUNDER_PREFIXES.items():
        if key.startswith(prefix):
            return name
    audit.add("funding_dropped", handle, value=value)
    return None


def funding(metadata: dict[str, list[str]], handle: str, audit: Audit) -> list[str]:
    funders: list[str] = []
    for value in get_values(metadata, "dc.description.sponsorship"):
        name = normalize_funder(clean_text(value), handle, audit)
        if name and name not in funders:
            funders.append(name)
    return funders


def embargo_until(metadata: dict[str, list[str]]) -> date | None:
    value = first(get_values(metadata, "dc.date.available"))
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


# ---------- files (§7) ----------

def clean_files(files: list[dict[str, str | None]]) -> list[dict[str, Any]]:
    """ORIGINAL and TEXT only; the URL rebuilt with the name percent-encoded (the `+` form answers 404)."""
    kept = []
    for item in files:
        if item.get("bundle") not in KEPT_BUNDLES or not item.get("url") or not item.get("name"):
            continue
        kept.append({
            "bundle": item["bundle"],
            "name": item["name"],
            "format": item.get("format"),
            "size": int(str(item["size"])) if item.get("size") else None,
            "url": str(item["url"]).rsplit("/", 1)[0] + "/" + quote(str(item["name"])),
            "md5": item.get("checksum"),
        })
    return kept


def pdf_checksums(record: dict[str, Any]) -> set[str]:
    return {f["md5"] for f in record["files"]
            if f["bundle"] == "ORIGINAL" and f["format"] == "application/pdf" and f["md5"]}


# ---------- one record (§8) ----------

def build_record(identifier: str, collection: str | None, metadata: dict[str, list[str]],
                 files: list[dict[str, str | None]], harvest_year: int, audit: Audit) -> dict[str, Any]:
    handle = first(metadata.get("others.handle", [])) or identifier.rsplit(":", 1)[-1]
    abstract_pt, abstract_en = route_abstracts(handle, metadata, audit)
    issued = parse_date(first(get_values(metadata, "dc.date.issued")), harvest_year)
    document_type = clean_text(first(get_values(metadata, "dc.type")))
    return {
        "identifier": identifier,
        "handle": handle,
        "collection": collection.removeprefix("col_UFN-BDTD_") if collection else None,
        "source_url": HANDLE_URL + handle,
        "title": clean_text(first(get_values(metadata, "dc.title"))),
        "title_en": title_en(metadata),
        "document_type": document_type,
        "degree": DEGREES.get(document_type or ""),
        "issue_date": issued,
        "date_source": "metadata" if issued else None,
        "date_precision": "day" if issued else None,
        "authors": people(metadata, ["dc.creator"]),
        "supervisors": people(metadata, ["dc.contributor.advisor1", "dc.contributor.advisor2"]),
        "co_supervisors": people(metadata, ["dc.contributor.advisor-co1", "dc.contributor.advisor-co2"]),
        "referees": people(metadata, [f"dc.contributor.referee{i}" for i in range(1, 6)]),
        "abstract_pt": abstract_pt,
        "abstract_en": abstract_en,
        "keywords_pt": split_keywords(metadata.get("dc.subject.por", [])),
        "keywords_en": split_keywords(metadata.get("dc.subject.eng", [])),
        "research_line": clean_text(first(get_values(metadata, "dc.subject.cnpq"))),
        "program_name": clean_text(first(get_values(metadata, "dc.publisher.program"))),
        "language": clean_text(first(get_values(metadata, "dc.language"))),
        "access_rights": clean_text(first(get_values(metadata, "dc.rights"))),
        "embargo_until": embargo_until(metadata),
        "funding": funding(metadata, handle, audit),
        "last_modified": first(metadata.get("others.lastModifyDate", [])) or "",
        "files": clean_files(files),
        "merged_handles": [],
    }


COVERAGE_FIELDS = ["title", "title_en", "document_type", "issue_date", "authors", "supervisors", "co_supervisors",
                   "referees", "abstract_pt", "abstract_en", "keywords_pt", "keywords_en", "research_line",
                   "program_name"]


def coverage(records: list[dict[str, Any]]) -> dict[str, int]:
    return {name: sum(1 for record in records if record[name]) for name in COVERAGE_FIELDS}
