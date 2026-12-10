"""Tokens, the shared vocabulary and the topic models, on small hand-written cases."""
import numpy as np

from core.model import nmf, tokens, topics


def test_spelling_map_keeps_the_more_frequent_form_and_skips_latin_endings():
    lists = [["nanoparticle", "nanoparticles", "nanoparticles"], ["albicans", "albican", "species", "specie"]]
    spelling, changed = tokens.spelling_map(lists, "en")
    assert spelling == {"nanoparticle": "nanoparticles"} and changed == 1


def test_tokens_keep_subject_words_and_drop_academic_ones():
    result = tokens.tokenize(["This study presents the results of silver nanoparticles in water."], "en")
    words = result.tokens[0]
    assert "silver" in words and "water" in words
    assert not {"study", "result", "present"} & set(words)


def test_nmf_on_two_clear_themes():
    lists = [["silver", "nanoparticle", "antimicrobial", "bacteria"], ["gold", "nanoparticle", "antimicrobial", "cell"],
             ["essential_oil", "nanoemulsion", "biofilm", "candida"], ["nanoemulsion", "essential_oil", "biofilm"],
             ["silver", "antimicrobial", "bacteria"], ["biofilm", "candida", "nanoemulsion"]]
    data = nmf.matrix(lists)
    assert "nanoparticle" in data.vocabulary
    run = nmf.run(data, 2, 0)
    assert run.labels[0] == run.labels[1] == run.labels[4] != run.labels[2] == run.labels[3] == run.labels[5]
    assert all(len(words) == len(data.vocabulary) for words in run.topics.values())


def themed(n: int = 40) -> tuple[nmf.Matrix, list[str], np.ndarray]:
    lists = [["silver", "nanoparticle", "antimicrobial", "bacteria", "dressing"] if i % 2 else
             ["essential_oil", "nanoemulsion", "biofilm", "candida", "yeast"] for i in range(n)]
    rng = np.random.default_rng(0)
    vectors = np.array([[1.0, 0.0] if i % 2 else [0.0, 1.0] for i in range(n)]) + rng.normal(0, 0.05, (n, 2))
    return nmf.matrix(lists), [" ".join(t) for t in lists], vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def two_groups(labels: list[int]) -> bool:
    return len({labels[i] for i in range(0, 40, 2)}) == 1 and len({labels[i] for i in range(1, 40, 2)}) == 1 \
        and labels[0] != labels[1]


def test_lda_and_bertopic_split_two_clear_themes():
    data, texts, vectors = themed()
    assert two_groups(topics.lda(data, 2, 0).labels)
    kmeans = topics.bertopic_kmeans(data, texts, vectors, 2, 0)
    assert two_groups(kmeans.labels) and len(kmeans.topics) == 2
    density = topics.bertopic_hdbscan_outliers(data, texts, vectors, 5, 0)
    assert -1 not in density.labels and density.topics
    assert topics.run("nmf", "kmeans", data, texts, None, 2, 0).k == 2
    assert topics.run("bertopic", "kmeans", data, texts, vectors, 2, 0).k == 2
    assert topics.by_min_size("bertopic", "hdbscan") and not topics.by_min_size("nmf", "hdbscan")
