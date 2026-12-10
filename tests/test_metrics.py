"""The topic measures, on small hand-written cases."""
import math

import numpy as np
import pytest

from core.model import metrics


def test_counting_measures():
    assert metrics.coverage([0, 1, -1, 1], 4) == 0.75
    assert metrics.effective_topics([0, 0, 1, 1, 2, 2]) == pytest.approx(3)
    assert metrics.effective_topics([0, 0, 0, 1]) < 2
    assert metrics.diversity({0: ["a", "b"], 1: ["b", "c"]}) == 0.75


def test_agreement_measures():
    vectors = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0], [0.1, 0.9]])
    assert metrics.silhouette([0, 0, 1, 1], vectors) > 0.8
    assert math.isnan(metrics.silhouette([0, -1, -1, -1], vectors))
    assert metrics.silhouette([0, 0, 1, -1], vectors, all_works=True) != metrics.silhouette([0, 0, 1, -1], vectors)
    supervisors = ["Ana", "Ana", "Bia", "Bia"]
    assert metrics.supervisor_agreement([0, 0, 1, 1], supervisors) == pytest.approx(1)
    assert metrics.stability([[0, 0, 1, 1], [1, 1, 0, 0], [0, 0, 1, 1]]) == pytest.approx(1)


def test_frozen_seed_is_the_medoid_with_ties_to_the_lowest_seed():
    seeds = {0: [0, 0, 1, 1], 1: [0, 0, 1, 1], 2: [0, 1, 0, 1]}
    assert metrics.medoid_seed(seeds)[0] == 0
    assert metrics.medoid_seed({3: [0, 1], 1: [0, 1]}) == (1, pytest.approx(1))


def test_coherence_rewards_words_that_occur_together():
    texts = [["silver", "antimicrobial", "bacteria"], ["silver", "antimicrobial", "bacteria"],
             ["gold", "cell", "toxicity"], ["gold", "cell", "toxicity"]] * 3
    together = ("silver", "antimicrobial", "bacteria")
    apart = ("silver", "cell", "toxicity")
    scores = metrics.coherence([together, apart, ("silver", "unknown", "absent")], texts, "c_npmi")
    assert scores[together] > scores[apart]
    assert ("silver", "unknown", "absent") not in scores
    assert metrics.mean_of_topics({0: list(together), 1: list(apart)}, scores) == pytest.approx(
        (scores[together] + scores[apart]) / 2)
