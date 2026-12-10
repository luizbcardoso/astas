"""OpenAlex articles related to each local topic and each program work, with the reason they were chosen.

Candidates, every answer cached in `work.cache` (kind "openalex"): articles and reviews of 2008-2025 with an
abstract from (1) the footprint, the most cited works whose primary topic is the local topic's OpenAlex topic,
(2) a keyword search with the topic terms or the work's keywords and (3) OpenAlex's semantic search (Qwen3-Embedding
over title, abstract and venue, https://help.openalex.org/api/semantic-search/) with the topic label and terms or the
work's title and abstract.
Score: `a·cosine(BGE-M3) + b·BM25 + c·OpenAlex-topic overlap`, the first two min-max scaled within the query's
candidates. The reason keeps the three parts, the shared terms and the shared OpenAlex topics. The candidates'
BGE-M3 vectors are kept, so a new run encodes only the articles it has not seen.
"""
import math
import re
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlencode

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core.db.models import Cache, LiteratureItem, OpenAlexVector, Paper, PaperOpenAlexTopic, PaperTopic, Topic
from core.openalex import trends
from core.openalex.api import Api, short

FILTER = f"type:article|review,has_abstract:true,publication_year:{trends.FIRST}-{trends.LAST}"
SELECT = "id,title,publication_year,doi,primary_location,abstract_inverted_index,topics"
PER_SEARCH = 50  # the semantic search's maximum
PER_FOOTPRINT = 25
FOOTPRINT_TOPICS = 3
SEMANTIC_CHARACTERS = 1500  # the API refuses longer free-key searches ("the limit is 1500"), not 2,000 as documented
SEMANTIC_PAUSE = 1.5  # semantic search takes one request a second; a margin keeps it under
KEYWORDS = 5
WEIGHTS = (0.5, 0.3, 0.2)  # cosine, BM25 and OpenAlex-topic overlap
TOP = 10
STOP = frozenset("""A about above after again against all also am an and any are as at be because been before being
below between both but by can could did do does doing down during each few for from further had has have having he her
here hers herself him himself his how i if in into is it its itself just me more most my myself no nor not now of off
on once only or other our ours ourselves out over own same she should so some such than that the their theirs them
themselves then there these they this those through to too under until up very was we were what when where which while
who whom why will with would you your yours yourself yourselves using used use based study studies results result
showed show shows obtained work present paper research""".split())


@dataclass
class Query:
    key: str  # "topic:<run>:<code>" or "work:<handle>"
    semantic: str
    keywords: list[str]
    terms: list[str]  # BM25 query tokens
    vector: np.ndarray
    openalex: dict[str, float]  # OpenAlex topic -> weight, summing to 1
    footprint: list[str]
    topic_id: int | None = None
    paper_id: int | None = None
    handle: str | None = None


@dataclass
class Candidate:
    id: str
    title: str
    abstract: str
    year: int | None
    doi: str | None
    venue: str | None
    topics: list[str]
    sources: set[str] = field(default_factory=set)

    @property
    def text(self) -> str:
        return f"{self.title}\n\n{self.abstract}"


def abstract(inverted: dict[str, list[int]] | None) -> str:
    if not inverted:
        return ""
    words = sorted((position, word) for word, positions in inverted.items() for position in positions)
    return " ".join(word for _, word in words)


def candidate(item: dict[str, Any]) -> Candidate:
    location = item.get("primary_location") or {}
    return Candidate(short(item["id"]), " ".join((item.get("title") or "").split()),
                     abstract(item.get("abstract_inverted_index")), item.get("publication_year"),
                     item.get("doi"), ((location.get("source") or {}).get("display_name")),
                     [short(t["id"]) for t in item.get("topics") or []])


def cached_get(session: Session, api: Api, path: str, params: dict[str, Any]) -> dict[str, Any]:
    key = "openalex:" + path + "?" + urlencode(sorted(params.items()))
    row = session.get(Cache, key)
    if row is not None:
        return row.value
    if "search.semantic" in params:
        time.sleep(SEMANTIC_PAUSE)
    data = api.get(path, params)
    value = {"results": data.get("results", []), "meta": {"count": data.get("meta", {}).get("count")}}
    session.add(Cache(key=key, kind="openalex", value=value))
    session.flush()
    return value


def phrase(term: str) -> str:
    term = term.replace("_", " ").replace('"', "").strip()
    return f'"{term}"' if " " in term else term


def searches(query: Query) -> dict[str, dict[str, Any]]:
    """The calls of one query: source name -> works params."""
    base = {"filter": FILTER, "select": SELECT}
    keyword = " OR ".join(phrase(t) for t in query.keywords[:KEYWORDS])
    calls = {f"footprint:{t}": {**base, "filter": f"{FILTER},primary_topic.id:{t}", "sort": "cited_by_count:desc",
                                "per_page": PER_FOOTPRINT} for t in query.footprint[:FOOTPRINT_TOPICS]}
    if keyword:
        calls["keyword"] = {**base, "search": keyword, "per_page": PER_SEARCH}
    calls["semantic"] = {**base, "search.semantic": query.semantic[:SEMANTIC_CHARACTERS], "per_page": PER_SEARCH}
    return calls


def candidates(session: Session, api: Api, query: Query) -> dict[str, Candidate]:
    """The query's candidates, each with the sources that found it."""
    found: dict[str, Candidate] = {}
    for source, params in searches(query).items():
        for item in cached_get(session, api, "works", params)["results"]:
            c = candidate(item)
            if c.title and c.abstract:
                found.setdefault(c.id, c).sources.add(source.split(":")[0])
    return found


# ---------- queries ----------

def unit(vector: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(vector))
    return vector / norm if norm else vector


def openalex_topics(session: Session, paper_ids: list[int]) -> dict[int, list[tuple[str, float]]]:
    rows = session.execute(select(PaperOpenAlexTopic.paper_id, PaperOpenAlexTopic.openalex_topic_id,
                                  PaperOpenAlexTopic.score).where(PaperOpenAlexTopic.paper_id.in_(paper_ids))
                           .order_by(PaperOpenAlexTopic.paper_id, PaperOpenAlexTopic.rank)).all()
    found: dict[int, list[tuple[str, float]]] = {}
    for paper_id, topic, score in rows:
        found.setdefault(paper_id, []).append((topic, float(score)))
    return found


def topic_queries(session: Session, run_id: int, vectors: dict[int, np.ndarray]) -> list[Query]:
    """One query per topic: label and terms, the centroid of its works' vectors and the share of their OpenAlex
    primary topics."""
    topics = session.scalars(select(Topic).where(Topic.run_id == run_id).order_by(Topic.code)).all()
    members: dict[int, list[int]] = {}
    for topic_id, paper_id in session.execute(select(PaperTopic.topic_id, PaperTopic.paper_id).where(
            PaperTopic.topic_id.in_([t.id for t in topics]), PaperTopic.is_primary)).all():
        members.setdefault(topic_id, []).append(paper_id)
    ranked = openalex_topics(session, [p for ps in members.values() for p in ps])
    footprint = trends.footprint(session, run_id)
    queries = []
    for topic in topics:
        papers = [p for p in members.get(topic.id, []) if p in vectors]
        if not papers:
            continue
        primary = Counter(ranked[p][0][0] for p in papers if p in ranked)
        total = sum(primary.values()) or 1
        terms = [t.replace("_", " ") for t in topic.terms[:10]]
        label = str((topic.label or {}).get("en") or "")
        centroid = unit(np.mean([vectors[p] for p in papers], axis=0))
        queries.append(Query(f"topic:{run_id}:{topic.code}", f"{label}. {', '.join(terms)}".strip(". "),
                             list(topic.terms[:KEYWORDS]), tokens(" ".join(terms)), centroid,
                             {t: n / total for t, n in primary.items()}, footprint.get(topic.code, []),
                             topic_id=topic.id))
    return queries


def work_queries(session: Session, papers: Sequence[Paper], vectors: dict[int, np.ndarray]) -> list[Query]:
    """One query per work: its title and English abstract, its keywords and its three OpenAlex topics."""
    ranked = openalex_topics(session, [p.id for p in papers])
    queries = []
    for paper in papers:
        if paper.id not in vectors or not paper.abstract_en:
            continue
        title = " ".join((paper.title_en or paper.title).split())
        found = ranked.get(paper.id, [])
        total = sum(s for _, s in found) or 1.0
        queries.append(Query(f"work:{paper.handle}", f"{title}\n\n{' '.join(paper.abstract_en.split())}",
                             list(paper.keywords_en or []), tokens(f"{title} {paper.abstract_en}"), vectors[paper.id],
                             {t: s / total for t, s in found}, [found[0][0]] if found else [],
                             paper_id=paper.id, handle=paper.handle))
    return queries


# ---------- scores ----------

def stem(word: str) -> str:
    """A light plural rule, so that topic lemmas ('nanoemulsion') meet article words ('nanoemulsions')."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def tokens(text: str) -> list[str]:
    return [stem(w) for w in re.findall(r"[a-zà-ÿ][a-zà-ÿ0-9-]+", text.lower()) if w not in STOP]


def bm25(query: list[str], documents: list[list[str]], k1: float = 1.2, b: float = 0.75) -> np.ndarray:
    """Okapi BM25 (Robertson and Zaragoza, 2009) with the query's candidates as the collection."""
    size = len(documents)
    mean = sum(len(d) for d in documents) / size if size else 0.0
    frequency = Counter(w for d in documents for w in set(d))
    wanted = set(query)
    scores = np.zeros(size)
    for i, document in enumerate(documents):
        counts = Counter(w for w in document if w in wanted)
        for word, n in counts.items():
            idf = math.log(1 + (size - frequency[word] + 0.5) / (frequency[word] + 0.5))
            scores[i] += idf * n * (k1 + 1) / (n + k1 * (1 - b + b * len(document) / (mean or 1)))
    return scores


def scaled(values: np.ndarray) -> np.ndarray:
    low, high = float(values.min()), float(values.max())
    return (values - low) / (high - low) if high > low else np.zeros_like(values)


@dataclass
class Features:
    ids: list[str]
    cosine: np.ndarray  # raw
    bm25: np.ndarray  # raw
    overlap: np.ndarray

    def hybrid(self, weights: tuple[float, float, float] = WEIGHTS) -> np.ndarray:
        a, b, c = weights
        return a * scaled(self.cosine) + b * scaled(self.bm25) + c * self.overlap


def features(query: Query, found: dict[str, Candidate], vectors: dict[str, np.ndarray]) -> Features:
    ids = sorted(found)
    matrix = np.array([vectors[i] for i in ids]) if ids else np.zeros((0, len(query.vector)))
    words = [tokens(found[i].text) for i in ids]
    return Features(ids, matrix @ query.vector if ids else np.zeros(0), bm25(query.terms, words),
                    np.array([sum(query.openalex.get(t, 0.0) for t in found[i].topics) for i in ids]))


def top(scores: np.ndarray, ids: list[str], k: int = TOP) -> list[str]:
    return [ids[i] for i in np.argsort(-scores, kind="stable")[:k]]


def reason(query: Query, c: Candidate, f: Features, index: int, weights: tuple[float, float, float]) -> dict[str, Any]:
    words = set(tokens(c.text))
    shared = [w for w, _ in Counter(query.terms).most_common() if w in words]
    return {"cosine": round(float(f.cosine[index]), 4), "bm25": round(float(f.bm25[index]), 4),
            "topic_overlap": round(float(f.overlap[index]), 4), "weights": list(weights),
            "shared_terms": shared[:10], "shared_openalex_topics": sorted(set(c.topics) & set(query.openalex)),
            "sources": sorted(c.sources)}


# ---------- the job's pieces ----------

Encode = Callable[[list[str]], np.ndarray]


def encode_missing(found: dict[str, Candidate], vectors: dict[str, np.ndarray], encode: Encode,
                   on_part: Callable[[int, int], None] | None = None) -> int:
    missing = [i for i in found if i not in vectors]
    for start in range(0, len(missing), 256):
        part = missing[start:start + 256]
        for i, vector in zip(part, encode([found[i].text for i in part]), strict=True):
            vectors[i] = np.asarray(vector, dtype=float)
        if on_part:
            on_part(start + len(part), len(missing))
    return len(missing)


def vector_model() -> str:
    from core.config import get_settings

    return f"bge-m3:{get_settings().literature_max_tokens}"


def stored_vectors(session: Session, ids: Sequence[str], model: str) -> dict[str, np.ndarray]:
    rows = session.execute(select(OpenAlexVector.openalex_work_id, OpenAlexVector.vector)
                           .where(OpenAlexVector.model == model, OpenAlexVector.openalex_work_id.in_(list(ids))))
    return {i: np.asarray(vector, dtype=float) for i, vector in rows}


def keep_vectors(session: Session, vectors: dict[str, np.ndarray], model: str) -> None:
    session.add_all([OpenAlexVector(openalex_work_id=i, model=model, vector=vector.tolist())
                     for i, vector in vectors.items()])
    session.flush()


def store(session: Session, run_id: int, query: Query, found: dict[str, Candidate], f: Features,
          weights: tuple[float, float, float] = WEIGHTS, k: int = TOP) -> int:
    if not f.ids:
        return 0
    scores = f.hybrid(weights)
    position = {i: n for n, i in enumerate(f.ids)}
    for rank, i in enumerate(top(scores, f.ids, k), start=1):
        c = found[i]
        session.add(LiteratureItem(run_id=run_id, topic_id=query.topic_id, paper_id=query.paper_id, rank=rank,
                                   openalex_work_id=c.id, title=c.title, year=c.year, doi=c.doi, venue=c.venue,
                                   score=round(float(scores[position[i]]), 4),
                                   reason=reason(query, c, f, position[i], weights)))
    return min(k, len(f.ids))


def clear(session: Session, run_id: int) -> None:
    session.execute(delete(LiteratureItem).where(LiteratureItem.run_id == run_id))



def collect(session: Session, api: Api, queries: Sequence[Query],
            on_query: Callable[[int, int], None] | None = None) -> dict[str, dict[str, Candidate]]:
    """Every query's candidates; the cache is committed after each query."""
    found = {}
    for number, query in enumerate(queries, start=1):
        found[query.key] = candidates(session, api, query)
        session.commit()
        if on_query:
            on_query(number, len(queries))
    return found


def bge_encoder(cache: str = "models/huggingface") -> Encode:
    """BGE-M3, the works' own encoder, cut at LITERATURE_MAX_TOKENS (512 by default: a title and an abstract)."""
    from core.config import get_settings
    from core.corpus.embeddings import BgeM3

    model = BgeM3(cache).model
    model.max_seq_length = get_settings().literature_max_tokens
    return lambda texts: model.encode(texts, batch_size=32, normalize_embeddings=True, convert_to_numpy=True)


def program_vectors(session: Session, papers: Sequence[Paper]) -> dict[int, np.ndarray]:
    from core.corpus.embeddings import MODEL
    from core.db.models import Embedding

    rows = session.execute(select(Embedding.paper_id, Embedding.vector).where(
        Embedding.model == MODEL, Embedding.input == "abstract", Embedding.paper_id.in_([p.id for p in papers]))).all()
    return {paper_id: unit(np.asarray(vector, dtype=float)) for paper_id, vector in rows}
