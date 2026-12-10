"""The shared vocabulary of the topic models (tokens in at least 2 works and at most half of them) and NMF: TF-IDF
from the counts, scikit-learn NMF (NNDSVDA start, 1000 iterations), each work to its largest weight, 25 top words
per topic.
"""
from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer

MIN_DOC_COUNT = 2
MAX_DOC_SHARE = 0.5
MAX_ITER = 1000
TOP_WORDS = 25


@dataclass
class Matrix:
    counts: Any
    tfidf: Any
    vocabulary: list[str]


@dataclass
class Run:
    k: int
    seed: int
    labels: list[int]
    topics: dict[int, list[str]]


def matrix(token_lists: list[list[str]]) -> Matrix:
    vectorizer = CountVectorizer(tokenizer=str.split, token_pattern=None, lowercase=False,
                                 min_df=MIN_DOC_COUNT, max_df=MAX_DOC_SHARE)
    counts = vectorizer.fit_transform([" ".join(tokens) for tokens in token_lists])
    vocabulary = [str(word) for word in vectorizer.get_feature_names_out()]
    return Matrix(counts, TfidfTransformer().fit_transform(counts), vocabulary)


def top_words(topic_word: Any, vocabulary: list[str], n: int = TOP_WORDS) -> dict[int, list[str]]:
    return {topic: [vocabulary[i] for i in np.argsort(weights)[::-1][:n]] for topic, weights in enumerate(topic_word)}


def run(data: Matrix, k: int, seed: int) -> Run:
    model = NMF(n_components=k, max_iter=MAX_ITER, random_state=seed)
    document_topic = model.fit_transform(data.tfidf)
    labels = [int(label) for label in document_topic.argmax(axis=1)]
    return Run(k, seed, labels, top_words(model.components_, data.vocabulary))
