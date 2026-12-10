"""Text helpers shared by the page reader and the section cutter (`docs/guides/pdf_extraction/README.md`)."""
import re
import unicodedata

INVISIBLE = re.compile("[\u200b\u200c\u200d\ufeff\u00ad]")
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")  # PostgreSQL text cannot hold NUL; the rest is noise
SPACING_ACCENTS = {"˜": "\u0303", "´": "\u0301", "`": "\u0300", "ˆ": "\u0302", "¨": "\u0308"}
LATEX_ACCENT = re.compile(r"([˜´`ˆ¨])([A-Za-zı])")
LATEX_CEDILLA = re.compile(r"¸([cC])|([cC])¸")
LATEX_ACCENTS_MIN = 20  # loose accents in the first pages before a document is treated as an old LaTeX file
LATEX_PAGES = 30

# Numbering before a title: "CAPÍTULO 1 -", "2.1", "1)", "1–", "IV -" and glued "1INTRODUÇÃO" (an uppercase word,
# so "2D materials" is not numbered). Applied to raw lines and to `normalize`d (uppercase) lines.
NUMBERING = re.compile(
    r"^\s*((?i:CAP[IÍ]TULO|CHAPTER)\s+[0-9IVX]+\s*[-–:.]?\s*"
    r"|[0-9]+(\.[0-9]+)*(\s*[.)\-–]\s*|\s+)(?=[A-ZÀ-Ý])"
    r"|[0-9]+(\.[0-9]+)*(?=[A-ZÀ-Ý]{2})"
    r"|[IVX]+\s*[-–.]\s+)")
PAGE_NUMBER = re.compile(r"^\s*[0-9]{1,3}\s*$")

KINDS = {
    "abstract": re.compile(r"^(ABSTRACT)$"),
    "resumo": re.compile(r"^(RESUMO)$"),
    "introduction": re.compile(r"^(INTRODUCAO|INTRODUCTION|INTRODUCAO GERAL|GENERAL INTRODUCTION)\b"),
    "objectives": re.compile(r"^(OBJETIVOS?|OBJECTIVES?|AIMS?)\b"),
    "methods": re.compile(r"^(METODOLOGIA|MATERIAIS? E METODOS|METODOS|METHODOLOGY|MATERIALS? AND METHODS|METHODS)\b"),
    "results": re.compile(r"^(RESULTADOS|RESULTS|DISCUSSAO|DISCUSSION)\b"),
    "articles": re.compile(r"^(ARTIGO|MANUSCRITO|ARTICLE|MANUSCRIPT"
                           r"|CAPITULO [0-9IVX]+ ?[-–:]? ?(ARTIGO|MANUSCRITO))\b"),
    "conclusion": re.compile(r"^(CONCLUSAO|CONCLUSOES|CONCLUSAO GERAL|CONSIDERACOES FINAIS|CONCLUSOES E PERSPECTIVAS"
                             r"|CONCLUSION|CONCLUSIONS|FINAL CONSIDERATIONS|CONCLUDING REMARKS)\b"),
    "references": re.compile(r"^(REFERENCIAS|REFERENCIAS BIBLIOGRAFICAS|BIBLIOGRAFIA|REFERENCES|BIBLIOGRAPHY)\b"),
    "appendix": re.compile(r"^(APENDICES?|ANEXOS?|APPENDIX|APPENDICES|ANNEX)\b"),
}
# Kinds still recognised when a heading is split by spaces ("INTRODUÇ ÃO"): compared letters only.
SPLIT_TOLERANT_KINDS = ("introduction", "conclusion", "references", "resumo", "abstract")


def latex_accents(texts: list[str]) -> bool:
    return len(LATEX_ACCENT.findall("".join(texts[:LATEX_PAGES]))) > LATEX_ACCENTS_MIN


def repair(text: str, loose_accents: bool) -> str:
    """Loose LaTeX accents (Introdu¸c˜ao → Introdução), ligatures, invisible and control characters.

    The LaTeX repair comes before NFKC, which turns "´" into a space plus a combining accent.
    """
    if loose_accents:
        text = LATEX_CEDILLA.sub(lambda m: (m.group(1) or m.group(2)) + "\u0327", text)
        text = LATEX_ACCENT.sub(lambda m: m.group(2).replace("ı", "i") + SPACING_ACCENTS[m.group(1)], text)
        text = unicodedata.normalize("NFC", text)
    return CONTROL.sub("", INVISIBLE.sub("", unicodedata.normalize("NFKC", text)))


def normalize(text: str) -> str:
    """Comparison form of a heading: no accents or invisible characters, single spaces, uppercase."""
    text = unicodedata.normalize("NFKD", INVISIBLE.sub("", text))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", text).strip().upper()


def strip_numbering(title: str) -> str:
    return NUMBERING.sub("", title).strip(" .:-–")


def compact(text: str) -> str:
    """Letters only, so "INTRODUÇ ÃO" equals "INTRODUÇÃO"."""
    return re.sub(r"[^A-Z]", "", strip_numbering(normalize(text)))


def kind_of(title: str) -> str | None:
    clean = strip_numbering(normalize(title))
    for kind, pattern in KINDS.items():
        if pattern.search(clean):
            return kind
    for kind in SPLIT_TOLERANT_KINDS:
        if KINDS[kind].search(compact(title)):
            return kind
    return None


def level_of(title: str) -> int:
    """Heading depth from its numbering: "5" → 1, "5.10" → 2; unnumbered headings are top level."""
    match = re.match(r"^\s*([0-9]+(\.[0-9]+)*)", title)
    return match.group(1).count(".") + 1 if match else 1


def split_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]
