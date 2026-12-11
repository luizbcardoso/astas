"""The statistics of the comparison, fixed in 00_protocolo.md: paired bootstrap intervals (2,000 resamplings, seed 0),
permutation p-values against chance (1,000 shuffles, seed 0, p = (b + 1) / (m + 1), Phipson and Smyth, 2010), the
exact McNemar test (binomial on the discordant pairs, McNemar, 1947) and Hungarian matching of two runs' topics
(Kuhn, 1955). Every function takes plain lists, so each number can be recomputed from the CSVs of data/results.
"""
from collections import Counter
from collections.abc import Callable, Sequence
from itertools import combinations
from typing import Any

import numpy as np
from sklearn.metrics import adjusted_mutual_info_score, cohen_kappa_score

BOOTSTRAP, PERMUTATIONS, SEED = 2000, 1000, 0
Measure = Callable[[Sequence[Any], Sequence[Any]], float]


def accuracy(truth: Sequence[Any], given: Sequence[Any]) -> float:
    return float(np.mean([a == b for a, b in zip(truth, given, strict=True)])) if truth else float("nan")


def kappa(truth: Sequence[Any], given: Sequence[Any]) -> float:
    """Cohen's kappa; 0 when both sides use one and the same class only (no agreement beyond chance to measure)."""
    if len(set(truth) | set(given)) < 2:
        return 0.0
    return float(cohen_kappa_score(list(truth), list(given)))


def ami(first: Sequence[Any], second: Sequence[Any]) -> float:
    return float(adjusted_mutual_info_score(list(first), list(second)))


def bootstrap(truth: Sequence[Any], given: Sequence[Any], measure: Measure, resamples: int = BOOTSTRAP,
              seed: int = SEED) -> dict[str, float]:
    """The measure and its 95% percentile interval over works resampled with replacement."""
    truth, given = list(truth), list(given)
    rng = np.random.default_rng(seed)
    n = len(truth)
    values = []
    for _ in range(resamples):
        index = rng.integers(0, n, n)
        values.append(measure([truth[i] for i in index], [given[i] for i in index]))
    low, high = np.nanpercentile(values, [2.5, 97.5])
    return {"value": measure(truth, given), "low": float(low), "high": float(high), "n": n}


def paired_difference(truth: Sequence[Any], first: Sequence[Any], second: Sequence[Any], measure: Measure,
                      resamples: int = BOOTSTRAP, seed: int = SEED) -> dict[str, float]:
    """measure(second) - measure(first) on the same works, with its paired 95% interval (the same resampled works
    for both): the effect size of changing from `first` to `second`."""
    truth, first, second = list(truth), list(first), list(second)
    rng = np.random.default_rng(seed)
    n = len(truth)
    values = []
    for _ in range(resamples):
        index = rng.integers(0, n, n)
        t = [truth[i] for i in index]
        values.append(measure(t, [second[i] for i in index]) - measure(t, [first[i] for i in index]))
    low, high = np.nanpercentile(values, [2.5, 97.5])
    return {"value": measure(truth, second) - measure(truth, first), "low": float(low), "high": float(high), "n": n}


def permutation(first: Sequence[Any], second: Sequence[Any], measure: Measure, shuffles: int = PERMUTATIONS,
                seed: int = SEED) -> dict[str, float]:
    """The measure against chance: `second` shuffled `shuffles` times; p = (b + 1) / (m + 1), b the shuffles that
    reach the observed value. `chance` is the mean under shuffling (the shuffled-labels baseline)."""
    first, second = list(first), list(second)
    observed = measure(first, second)
    rng = np.random.default_rng(seed)
    shuffled = [measure(first, list(rng.permutation(second))) for _ in range(shuffles)]
    reached = sum(value >= observed for value in shuffled)
    return {"value": observed, "chance": float(np.mean(shuffled)), "p": (reached + 1) / (shuffles + 1),
            "shuffles": shuffles}


def mcnemar(first_right: Sequence[bool], second_right: Sequence[bool]) -> dict[str, float]:
    """Exact McNemar test of two classifiers on the same works: b = only the first right, c = only the second right,
    two-sided binomial p on b + c discordant pairs."""
    from scipy.stats import binomtest

    b = sum(1 for x, y in zip(first_right, second_right, strict=True) if x and not y)
    c = sum(1 for x, y in zip(first_right, second_right, strict=True) if y and not x)
    p = float(binomtest(b, b + c, 0.5).pvalue) if b + c else 1.0
    return {"only_first": b, "only_second": c, "discordant": b + c, "p": p, "n": len(first_right)}


def majority(truth: Sequence[Any]) -> dict[str, Any]:
    """Always answering the most common class: its class, accuracy and kappa (0)."""
    found, count = Counter(truth).most_common(1)[0]
    return {"class": found, "accuracy": count / len(truth), "kappa": 0.0}


def mean_sd(values: Sequence[float]) -> dict[str, float]:
    found = [v for v in values if v is not None and not np.isnan(v)]
    if not found:
        return {"mean": float("nan"), "sd": float("nan"), "n": 0}
    return {"mean": float(np.mean(found)), "sd": float(np.std(found, ddof=1)) if len(found) > 1 else 0.0,
            "n": len(found)}


def pairwise_ami(partitions: Sequence[dict[str, Any]]) -> dict[str, float]:
    """Mean, minimum and maximum AMI over every pair of partitions (handle -> class), on the works each pair shares:
    the stability across seeds or executions."""
    values = []
    for first, second in combinations(partitions, 2):
        shared = sorted(set(first) & set(second))
        if len(shared) > 1:
            values.append(ami([first[h] for h in shared], [second[h] for h in shared]))
    if not values:
        return {"mean": float("nan"), "min": float("nan"), "max": float("nan"), "pairs": 0}
    return {"mean": float(np.mean(values)), "min": float(np.min(values)), "max": float(np.max(values)),
            "pairs": len(values)}


def hungarian(first: dict[str, str], second: dict[str, str]) -> list[tuple[str, str, int]]:
    """Pairs of topics (first, second, shared works) that maximise the works both put together (Kuhn, 1955)."""
    from scipy.optimize import linear_sum_assignment

    left, right = sorted(set(first.values())), sorted(set(second.values()))
    shared = sorted(set(first) & set(second))
    overlap = np.zeros((len(left), len(right)), dtype=int)
    for handle in shared:
        overlap[left.index(first[handle]), right.index(second[handle])] += 1
    rows, columns = linear_sum_assignment(-overlap)
    return [(left[r], right[c], int(overlap[r, c])) for r, c in zip(rows, columns, strict=True)]


def jaccard(first: Sequence[str], second: Sequence[str]) -> float:
    a, b = set(first), set(second)
    return len(a & b) / len(a | b) if a | b else 1.0


def precision_recall_f1(truth: Sequence[set[int]], given: Sequence[set[int]], label: int) -> dict[str, float]:
    """Per label of a multi-label assignment (SDGs): precision, recall, F1 and support."""
    tp = sum(1 for t, g in zip(truth, given, strict=True) if label in t and label in g)
    fp = sum(1 for t, g in zip(truth, given, strict=True) if label not in t and label in g)
    fn = sum(1 for t, g in zip(truth, given, strict=True) if label in t and label not in g)
    precision = tp / (tp + fp) if tp + fp else float("nan")
    recall = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else float("nan")
    return {"precision": precision, "recall": recall, "f1": f1, "support": tp + fn}


def micro_f1(truth: Sequence[set[int]], given: Sequence[set[int]]) -> float:
    tp = sum(len(t & g) for t, g in zip(truth, given, strict=True))
    fp = sum(len(g - t) for t, g in zip(truth, given, strict=True))
    fn = sum(len(t - g) for t, g in zip(truth, given, strict=True))
    return 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else float("nan")
