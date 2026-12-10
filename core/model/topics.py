"""The topic models, each returning the same output: one topic per work (-1 when left out) and 25 words per topic
from the shared vocabulary of the text.

LDA and NMF read the counts and TF-IDF of `nmf.matrix`. BERTopic reads precomputed vectors (the e5 instruction model
or BGE-M3), reduced with UMAP (15 neighbours, 5 dimensions, cosine), then grouped either by k-means (10 starts) or by
HDBSCAN followed by outlier reduction by embeddings and a recount of the words with the same fixed vocabulary.
"""
from typing import Any

import numpy as np

from core.model.nmf import TOP_WORDS, Matrix, Run, top_words
from core.model.nmf import run as nmf_run

LDA_ITERATIONS = 100
KMEANS_STARTS = 10


def lda(data: Matrix, k: int, seed: int) -> Run:
    from sklearn.decomposition import LatentDirichletAllocation

    model = LatentDirichletAllocation(n_components=k, learning_method="batch", max_iter=LDA_ITERATIONS,
                                      random_state=seed)
    document_topic = model.fit_transform(data.counts)
    return Run(k, seed, [int(x) for x in document_topic.argmax(axis=1)], top_words(model.components_, data.vocabulary))


def _bertopic(data: Matrix, clusterer: Any, seed: int) -> Any:
    from bertopic import BERTopic
    from sklearn.feature_extraction.text import CountVectorizer
    from umap import UMAP

    fixed = CountVectorizer(tokenizer=str.split, token_pattern=None, lowercase=False, vocabulary=data.vocabulary)
    reducer = UMAP(n_neighbors=15, n_components=5, min_dist=0.0, metric="cosine", random_state=seed,
                   compatibility_layout=True)
    return BERTopic(umap_model=reducer, hdbscan_model=clusterer, language="multilingual", vectorizer_model=fixed,
                    top_n_words=TOP_WORDS)


def _topics(model: Any, labels: list[int]) -> dict[int, list[str]]:
    return {topic: [word for word, _ in model.get_topic(topic)] for topic in sorted(set(labels)) if topic != -1}


def bertopic_kmeans(data: Matrix, token_texts: list[str], vectors: np.ndarray, k: int, seed: int) -> Run:
    from sklearn.cluster import KMeans

    model = _bertopic(data, KMeans(n_clusters=k, n_init=KMEANS_STARTS, random_state=seed), seed)
    labels, _ = model.fit_transform(token_texts, embeddings=vectors)
    labels = [int(x) for x in labels]
    return Run(k, seed, labels, _topics(model, labels))


def bertopic_hdbscan_outliers(data: Matrix, token_texts: list[str], vectors: np.ndarray, min_size: int,
                              seed: int) -> Run:
    from hdbscan import HDBSCAN

    clusterer = HDBSCAN(min_cluster_size=min_size, metric="euclidean", cluster_selection_method="eom",
                        prediction_data=True)
    model = _bertopic(data, clusterer, seed)
    labels, _ = model.fit_transform(token_texts, embeddings=vectors)
    labels = [int(x) for x in labels]
    if -1 in labels and len(set(labels) - {-1}) > 0:
        reduced = model.reduce_outliers(token_texts, labels, strategy="embeddings", embeddings=vectors)
        labels = [int(x) for x in reduced]
        model.update_topics(token_texts, topics=labels, top_n_words=TOP_WORDS,
                            vectorizer_model=model.vectorizer_model)
    topics = _topics(model, labels)
    return Run(len(topics), seed, labels, topics)


METHODS = ("bertopic", "nmf", "lda")
CLUSTERINGS = ("kmeans", "hdbscan")


def by_min_size(method: str, clustering: str) -> bool:
    """HDBSCAN is set by the smallest group size; the other models by the number of topics."""
    return method == "bertopic" and clustering == "hdbscan"


def run(method: str, clustering: str, data: Matrix, token_texts: list[str], vectors: np.ndarray | None, setting: int,
        seed: int) -> Run:
    if method == "lda":
        return lda(data, setting, seed)
    if method == "nmf":
        return nmf_run(data, setting, seed)
    if vectors is None:
        raise ValueError("BERTopic needs the vectors of the text")
    if clustering == "kmeans":
        return bertopic_kmeans(data, token_texts, vectors, setting, seed)
    return bertopic_hdbscan_outliers(data, token_texts, vectors, setting, seed)
