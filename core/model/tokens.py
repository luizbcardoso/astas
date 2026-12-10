"""Tokens for the topic models.

spaCy lemmas of nouns, proper nouns and adjectives, without stop words, academic words and generic adjectives;
an `s`-plural spelling map (the more frequent form wins, endings like `us`/`is`/`ss` excluded); gensim two-word
phrases (min count 5, threshold 10). A reference corpus reuses the map and the phrases of the corpus it serves.
"""
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

KEEP_POS = {"NOUN", "PROPN", "ADJ"}
SPACY_MODELS = {"en": "en_core_web_sm", "pt": "pt_core_news_sm"}
PHRASE_MIN_COUNT = 5
PHRASE_THRESHOLD = 10
MIN_LEMMA_CHARS = 3

ACADEMIC_WORDS = {
    "en": {
        "study", "result", "work", "use", "method", "methodology", "analysis",
        "objective", "aim", "purpose", "research", "thesis", "dissertation",
        "chapter", "paper", "data", "approach", "context", "conclusion",
        "finding", "hypothesis", "evaluation", "present", "development",
    },
    "pt": {
        "estudo", "resultado", "trabalho", "uso", "utilização", "método", "metodologia",
        "análise", "objetivo", "propósito", "pesquisa", "tese", "dissertação",
        "capítulo", "artigo", "dado", "abordagem", "contexto", "conclusão",
        "hipótese", "avaliação", "presente", "desenvolvimento", "autor", "figura",
        "tabela", "parte", "forma", "tipo", "caso", "etapa", "programa", "pós-graduação",
    },
}
GENERIC_ADJECTIVES = {
    "en": {
        "high", "low", "different", "possible", "significant", "new", "great",
        "good", "important", "main", "various", "several", "able", "better",
        "best", "relevant", "large", "small", "same", "other", "certain",
        "general", "specific", "total", "higher", "lower",
    },
    "pt": {
        "alto", "baixo", "diferente", "possível", "significativo", "novo", "grande",
        "bom", "importante", "principal", "vário", "diverso", "capaz", "melhor",
        "relevante", "pequeno", "mesmo", "outro", "certo", "geral", "específico",
        "total", "maior", "menor", "primeiro", "segundo", "último",
    },
}
# A word with one of these endings is usually not an `s` plural ('albicans', 'aureus', 'species', 'mass')
NOT_PLURAL_ENDINGS = {"en": ("us", "is", "ss", "ans", "ens", "cies"), "pt": ("us", "ss", "ans", "ens")}


@dataclass
class Tokenized:
    tokens: list[list[str]]
    spelling: dict[str, str]
    phrases: Any
    report: dict[str, int | None] = field(default_factory=dict)


def load_nlp(language: str) -> Any:
    import spacy

    return spacy.load(SPACY_MODELS[language], disable=["ner", "parser"])


def lemmas_of(doc: Any, language: str) -> list[str]:
    lemmas = []
    for token in doc:
        lemma = token.lemma_.lower()
        if not token.is_alpha or token.is_stop or token.pos_ not in KEEP_POS:
            continue
        if len(lemma) < MIN_LEMMA_CHARS or lemma in ACADEMIC_WORDS[language] or lemma in GENERIC_ADJECTIVES[language]:
            continue
        lemmas.append(lemma)
    return lemmas


def spelling_map(lemma_lists: list[list[str]], language: str) -> tuple[dict[str, str], int]:
    """`word`/`words` pairs written one way: the more frequent form wins (ties to the shorter)."""
    counts: Counter = Counter()
    for lemmas in lemma_lists:
        counts.update(lemmas)
    spelling = {}
    for word in counts:
        shorter = word[:-1]
        if not word.endswith("s") or shorter not in counts or word.endswith(NOT_PLURAL_ENDINGS[language]):
            continue
        if counts[word] > counts[shorter]:
            spelling[shorter] = word
        else:
            spelling[word] = shorter
    return spelling, sum(counts[word] for word in spelling)


def apply_spelling(lemma_lists: list[list[str]], spelling: dict[str, str]) -> list[list[str]]:
    return [[spelling.get(lemma, lemma) for lemma in lemmas] for lemmas in lemma_lists]


def lemmatize(texts: list[str], language: str, nlp: Any = None) -> list[list[str]]:
    nlp = nlp or load_nlp(language)
    return [lemmas_of(doc, language) for doc in nlp.pipe(texts, batch_size=16)]


def tokenize(texts: list[str], language: str, nlp: Any = None, spelling: dict[str, str] | None = None,
             phrases: Any = None) -> Tokenized:
    from gensim.models.phrases import Phrases

    lemma_lists = lemmatize(texts, language, nlp)
    changed = None
    if spelling is None:
        spelling, changed = spelling_map(lemma_lists, language)
    lemma_lists = apply_spelling(lemma_lists, spelling)
    if phrases is None:
        phrases = Phrases(lemma_lists, min_count=PHRASE_MIN_COUNT, threshold=PHRASE_THRESHOLD)
    report = {"lemmas": sum(len(lemmas) for lemmas in lemma_lists), "spellings_unified": len(spelling),
              "occurrences_unified": changed}
    return Tokenized([phrases[lemmas] for lemmas in lemma_lists], spelling, phrases, report)
