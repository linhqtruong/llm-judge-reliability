"""Agreement metrics for scoring LLM judges against deterministic ground truth.

Pure-stdlib implementations of the statistics SPEC section 6 requires:
raw agreement, Cohen's kappa, confusion counts, and per-class recall.
Every function is a pure function of two aligned label sequences, so any
number the study reports can be recomputed from the saved judgment JSONL
and the sealed truth files by anyone, with no third-party dependency.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence


def _check_aligned(a: Sequence[str], b: Sequence[str]) -> int:
    """Return the shared length of two label sequences, or raise.

    Args:
        a: First rater's labels.
        b: Second rater's labels.

    Returns:
        The number of items.

    Raises:
        ValueError: If the sequences differ in length or are empty.
    """
    if len(a) != len(b):
        raise ValueError(f"label sequences differ in length: {len(a)} != {len(b)}")
    if len(a) == 0:
        raise ValueError("agreement metrics are undefined for empty inputs")
    return len(a)


def agreement_rate(a: Sequence[str], b: Sequence[str]) -> float:
    """Return the raw fraction of items on which two raters agree.

    Args:
        a: First rater's labels.
        b: Second rater's labels.

    Returns:
        Observed agreement p_o in [0, 1]. Reported alongside kappa, never
        instead of it: raw agreement is inflated by class imbalance.
    """
    n = _check_aligned(a, b)
    return sum(1 for x, y in zip(a, b, strict=True) if x == y) / n


def cohens_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    """Return Cohen's kappa between two raters' nominal labels.

    kappa = (p_o - p_e) / (1 - p_e), where p_e is the agreement expected
    by chance given both raters' marginal label distributions. A kappa of
    1 is perfect agreement, 0 is chance-level, negative is worse than
    chance.

    Args:
        a: First rater's labels.
        b: Second rater's labels.

    Returns:
        Cohen's kappa. If both raters are constant on the same single
        label (p_e == 1), returns 1.0: agreement is total and the chance
        correction has no room to apply.
    """
    n = _check_aligned(a, b)
    observed = agreement_rate(a, b)
    counts_a = Counter(a)
    counts_b = Counter(b)
    labels = set(counts_a) | set(counts_b)
    expected = sum((counts_a[label] / n) * (counts_b[label] / n) for label in labels)
    if expected == 1.0:
        return 1.0
    return (observed - expected) / (1.0 - expected)


def confusion_counts(truth: Sequence[str], predicted: Sequence[str]) -> dict[tuple[str, str], int]:
    """Return the confusion table of predicted labels against truth.

    Args:
        truth: Deterministic ground-truth labels.
        predicted: The judge's labels, aligned with ``truth``.

    Returns:
        Mapping of (truth_label, predicted_label) to item count. Every
        reported accuracy in the study ships with this table, per SPEC
        section 6.
    """
    _check_aligned(truth, predicted)
    return dict(Counter(zip(truth, predicted, strict=True)))


def per_class_recall(truth: Sequence[str], predicted: Sequence[str]) -> dict[str, float]:
    """Return per-class recall (sensitivity) of predictions against truth.

    Args:
        truth: Deterministic ground-truth labels.
        predicted: The judge's labels, aligned with ``truth``.

    Returns:
        Mapping of each truth label to the fraction of its items the
        judge labeled correctly. Splitting recall per class is what
        separates a lenient judge from a harsh one at equal kappa.
    """
    _check_aligned(truth, predicted)
    totals = Counter(truth)
    hits = Counter(t for t, p in zip(truth, predicted, strict=True) if t == p)
    return {label: hits[label] / totals[label] for label in totals}
