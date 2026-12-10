"""An English research-theme profile of each work, written by an LLM from its metadata and PDF sections, with a
literal quote as evidence for each field.

The closed lists (nanosystem, application, methods) are the facets of the nanosciences corpus, so two models'
answers can be compared with Cohen's kappa. Evidence comes first in each field, so the model quotes before it
writes; a field whose quote is not in the source text is not trusted.
"""
import json
import re
import unicodedata
from typing import Any

from pydantic import BaseModel, Field, ValidationError, field_validator

NANOSYSTEMS = [
    "polymeric nanocapsules or nanoparticles",
    "lipid nanocarriers (liposomes, solid lipid nanoparticles, nanostructured lipid carriers)",
    "nanoemulsions",
    "cyclodextrin inclusion complexes",
    "carbon nanotubes",
    "graphene, fullerenes and other 2D nanomaterials",
    "metal or metal oxide nanoparticles",
    "nanocomposites, films and biomaterials",
    "other nanomaterial",
    "no specific nanosystem",
]
APPLICATIONS = [
    "drug delivery and therapy",
    "toxicology and safety",
    "skin, cosmetics and topical use",
    "antimicrobial and antiparasitic",
    "food and agriculture",
    "environment and water treatment",
    "radiation, imaging and medical physics",
    "sensors, electronics and energy",
    "construction and engineering materials",
    "bioinformatics and health informatics",
    "science, society, regulation and innovation",
    "fundamental properties",
]
METHODS = {
    "synthesis": "synthesis or preparation",
    "characterization": "physicochemical characterization",
    "in_vitro": "in vitro (cells or microorganisms)",
    "in_vivo": "in vivo (animals)",
    "clinical": "human or clinical",
    "simulation": "computational simulation",
    "data_analysis": "data analysis or informatics",
    "survey": "survey, documents or social analysis",
}
EVIDENCE_FIELDS = ("research_problem", "nanosystem", "application", "methods", "main_findings")
MAX_KEYWORDS = 8
MIN_EVIDENCE_WORDS = 3
NEAR_SHARE = 0.8



class Quoted(BaseModel):
    evidence: str
    summary: str


class NanosystemField(BaseModel):
    evidence: str
    value: str

    @field_validator("value")
    @classmethod
    def allowed(cls, value: str) -> str:
        if value not in NANOSYSTEMS:
            raise ValueError("not an allowed nanosystem")
        return value


class ApplicationField(BaseModel):
    evidence: str
    value: str

    @field_validator("value")
    @classmethod
    def allowed(cls, value: str) -> str:
        if value not in APPLICATIONS:
            raise ValueError("not an allowed application")
        return value


class MethodsField(BaseModel):
    evidence: str
    synthesis: bool
    characterization: bool
    in_vitro: bool
    in_vivo: bool
    clinical: bool
    simulation: bool
    data_analysis: bool
    survey: bool


class Profile(BaseModel):
    research_problem: Quoted
    nanosystem: NanosystemField
    application: ApplicationField
    methods: MethodsField
    main_findings: Quoted
    keywords_en: list[str] = Field(max_length=MAX_KEYWORDS)


def _object(properties: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": list(properties)}


TEXT = {"type": "string"}
# Written out (no $ref), so Ollama's `format` and the schema in DeepSeek's prompt are the same
SCHEMA = _object({
    "research_problem": _object({"evidence": TEXT, "summary": TEXT}),
    "nanosystem": _object({"evidence": TEXT, "value": {"type": "string", "enum": NANOSYSTEMS}}),
    "application": _object({"evidence": TEXT, "value": {"type": "string", "enum": APPLICATIONS}}),
    "methods": _object({"evidence": TEXT, **{key: {"type": "boolean"} for key in METHODS}}),
    "main_findings": _object({"evidence": TEXT, "summary": TEXT}),
    "keywords_en": {"type": "array", "items": TEXT, "maxItems": MAX_KEYWORDS},
})

INSTRUCTIONS = (
    "You are an expert in nanoscience reading a master's dissertation or doctoral thesis of a "
    "Nanosciences graduate program in Brazil: its title, keywords, abstracts, introduction and "
    "conclusion. Write a short research-theme profile in English, in JSON. Every 'evidence' is one quote "
    "of 5 to 40 words copied exactly, character by character, from the text below (Portuguese or English,"
    " as written there); write the evidence before the field.\n"
    "- research_problem: the problem or question the work addresses, in one or two sentences.\n"
    "- nanosystem: the main nanostructure the work prepares or studies. An oil or drug inside "
    "nanocapsules is 'polymeric nanocapsules or nanoparticles'; inside a nanoemulsion is 'nanoemulsions';"
    " liposomes, solid lipid nanoparticles and nanostructured lipid carriers are 'lipid nanocarriers', "
    "not nanoemulsions. Use 'nanocomposites, films and biomaterials' only for solid composites, films, "
    "coatings, scaffolds, dressings or implants. When the title names two systems, take the first. Use "
    "'no specific nanosystem' when the work studies none.\n"
    "- application: the main purpose stated by the work. 'drug delivery and therapy' is treating a "
    "disease in people or animals; 'antimicrobial and antiparasitic' is acting against bacteria, fungi, "
    "parasites or pests; 'toxicology and safety' is when the main aim is to measure toxicity; 'sensors, "
    "electronics and energy' includes gas sensors and biosensors; 'fundamental properties' is when no use"
    " is stated.\n"
    "- methods: one quote showing the methods, then true for each kind of method the work uses.\n"
    "- main_findings: the main results, in one or two sentences.\n"
    f"- keywords_en: up to {MAX_KEYWORDS} English keywords for the research theme.\n\n"
    "Allowed nanosystems:\n" + "\n".join("- " + value for value in NANOSYSTEMS)
    + "\n\nAllowed applications:\n" + "\n".join("- " + value for value in APPLICATIONS)
    + "\n\nMethods:\n" + "\n".join(f"- {key}: {label}" for key, label in METHODS.items())
    + "\n\nAnswer only with the JSON object.")


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char)).lower()
    return " ".join(re.findall(r"[a-z0-9]+", text))


def evidence_found(quote: str, source: str) -> bool:
    """Exact: the quote, folded (no accents, case or punctuation), is a substring of the folded source."""
    folded = fold(quote)
    return len(folded.split()) >= MIN_EVIDENCE_WORDS and f" {folded} " in f" {fold(source)} "


def trigrams(words: list[str]) -> set[tuple[str, ...]]:
    return {tuple(words[i:i + 3]) for i in range(len(words) - 2)}


def evidence_near(quote: str, source: str) -> bool:
    """Fuzzy: at least 80% of the quote's word trigrams occur in the source, so a dropped "of" or a changed
    ending still counts and a translation or a paraphrase does not."""
    words = fold(quote).split()
    if len(words) < MIN_EVIDENCE_WORDS:
        return False
    wanted = trigrams(words)
    return len(wanted & trigrams(fold(source).split())) / len(wanted) >= NEAR_SHARE


def parse(answer: str) -> Profile | None:
    try:
        return Profile.model_validate(json.loads(answer))
    except (json.JSONDecodeError, ValidationError):
        return None


def checked(profile: Profile, source: str, exact: bool = False) -> dict[str, bool]:
    test = evidence_found if exact else evidence_near
    return {name: test(getattr(profile, name).evidence, source) for name in EVIDENCE_FIELDS}


def methods_used(profile: Profile) -> list[str]:
    return [key for key in METHODS if getattr(profile.methods, key)]
