"""Measures of a topic model.

Per run: coverage of the program's works, effective number of topics, topic diversity (25 words), NPMI and C_V on
the modeled tokens (10 words, gensim), silhouette on fixed evaluation vectors (cosine), agreement with the first
supervisor (AMI); the `_all` forms count every work, those left out as one group. Per setting: stability, the mean
ARI between seeds; the chosen run is the seed with the highest mean ARI to the others (ties to the lowest seed).
"""
import math
from collections import Counter
from collections.abc import Sequence
from itertools import combinations
from typing import Any

import numpy as np
from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score, silhouette_score

TOP_N = 10
DIVERSITY_N = 25
MIN_WORDS_FOUND = 3
LEFT_OUT = -1

Topic = tuple[str, ...]


def coverage(labels: Sequence[int], works: int) -> float:
    return sum(1 for label in labels if label != LEFT_OUT) / works


def effective_topics(labels: Sequence[int]) -> float:
    """Exp of the entropy of the topic sizes: equal to K when every topic has the same size."""
    sizes = Counter(label for label in labels if label != LEFT_OUT)
    total = sum(sizes.values())
    return math.exp(-sum((size / total) * math.log(size / total) for size in sizes.values()))


def diversity(topics: dict[Any, list[str]], n: int = DIVERSITY_N) -> float:
    words = [word for topic in topics.values() for word in topic[:n]]
    return len(set(words)) / len(words)


def coherence(topics: list[Topic], token_lists: list[list[str]], measure: str) -> dict[Topic, float]:
    """Gensim coherence per topic (`c_npmi` or `c_v`, top 10 words); words absent from the texts are dropped and a
    topic with fewer than 3 words left gets no score."""
    from gensim.corpora import Dictionary
    from gensim.models.coherencemodel import CoherenceModel

    dictionary = Dictionary(token_lists)
    known = set(dictionary.token2id)
    kept, keys = [], []
    for topic in topics:
        present = [word for word in topic if word in known]
        if len(present) >= MIN_WORDS_FOUND:
            kept.append(present)
            keys.append(topic)
    model = CoherenceModel(topics=kept, texts=token_lists, dictionary=dictionary, coherence=measure, topn=TOP_N,
                           processes=1)
    return dict(zip(keys, model.get_coherence_per_topic(), strict=True))


def topic_keys(topics: dict[Any, list[str]]) -> list[Topic]:
    return [tuple(words[:TOP_N]) for words in topics.values()]


def mean_of_topics(topics: dict[Any, list[str]], scores: dict[Topic, float]) -> float:
    values = [scores[key] for key in topic_keys(topics) if key in scores]
    return float(np.mean(values)) if values else math.nan


def silhouette(labels: Sequence[int], vectors: Any, all_works: bool = False) -> float:
    """Cosine silhouette on evaluation vectors (SPECTER2) aligned with `labels`."""
    if all_works:
        chosen = list(range(len(labels)))
    else:
        chosen = [index for index, label in enumerate(labels) if label != LEFT_OUT]
    groups = [labels[index] for index in chosen]
    if len(set(groups)) < 2:
        return math.nan
    return float(silhouette_score(vectors[chosen], groups, metric="cosine"))


def supervisor_agreement(labels: Sequence[int], supervisors: Sequence[str], all_works: bool = False) -> float:
    chosen = [index for index, label in enumerate(labels) if all_works or label != LEFT_OUT]
    return float(adjusted_mutual_info_score([supervisors[i] for i in chosen], [labels[i] for i in chosen]))


def stability(seed_labels: list[Sequence[int]]) -> float:
    return float(np.mean([adjusted_rand_score(a, b) for a, b in combinations(seed_labels, 2)]))


def medoid_seed(seed_labels: dict[int, Sequence[int]]) -> tuple[int, float]:
    """The seed whose labels agree most with the other seeds (mean ARI); ties go to the lowest seed."""
    scored = []
    for seed, labels in seed_labels.items():
        others = [adjusted_rand_score(labels, other) for key, other in seed_labels.items() if key != seed]
        scored.append((-float(np.mean(others)), seed))
    negative, seed = min(scored)
    return seed, -negative
