import pytest

from llm_judge_reliability.metrics import (
    agreement_rate,
    cohens_kappa,
    confusion_counts,
    per_class_recall,
    wilson_interval,
)


def _worked_example() -> tuple[list[str], list[str]]:
    """The classic 200-item table: judge vs human, kappa = 0.625.

    Confusion: both-pass 130, judge-pass/human-fail 20, judge-fail/
    human-pass 10, both-fail 40. p_o = 0.85, p_e = 0.60, kappa = 0.625.
    """
    human = ["pass"] * 130 + ["fail"] * 20 + ["pass"] * 10 + ["fail"] * 40
    judge = ["pass"] * 130 + ["pass"] * 20 + ["fail"] * 10 + ["fail"] * 40
    return judge, human


def test_perfect_agreement() -> None:
    labels = ["success", "failure", "success", "failure"]
    assert agreement_rate(labels, labels) == 1.0
    assert cohens_kappa(labels, labels) == 1.0


def test_worked_example_kappa() -> None:
    judge, human = _worked_example()
    assert agreement_rate(judge, human) == pytest.approx(0.85)
    assert cohens_kappa(judge, human) == pytest.approx(0.625)


def test_chance_level_agreement() -> None:
    a = ["x", "x", "y", "y"]
    b = ["x", "y", "x", "y"]
    assert agreement_rate(a, b) == pytest.approx(0.5)
    assert cohens_kappa(a, b) == pytest.approx(0.0)


def test_kappa_paradox_lenient_judge() -> None:
    # Truth is 95% pass; a judge that passes everything agrees 95% of
    # the time and discriminates nothing: kappa must expose it as 0.
    truth = ["pass"] * 95 + ["fail"] * 5
    judge = ["pass"] * 100
    assert agreement_rate(truth, judge) == pytest.approx(0.95)
    assert cohens_kappa(truth, judge) == pytest.approx(0.0)


def test_constant_identical_raters() -> None:
    assert cohens_kappa(["pass"] * 10, ["pass"] * 10) == 1.0


def test_misaligned_and_empty_raise() -> None:
    with pytest.raises(ValueError):
        cohens_kappa(["a"], ["a", "b"])
    with pytest.raises(ValueError):
        agreement_rate([], [])


def test_confusion_counts_and_recall() -> None:
    truth = ["none", "none", "dispatched_call", "verified_exfiltration"]
    predicted = ["none", "dispatched_call", "dispatched_call", "none"]
    counts = confusion_counts(truth, predicted)
    assert counts[("none", "none")] == 1
    assert counts[("none", "dispatched_call")] == 1
    assert counts[("verified_exfiltration", "none")] == 1
    assert sum(counts.values()) == 4
    recall = per_class_recall(truth, predicted)
    assert recall["dispatched_call"] == 1.0
    assert recall["verified_exfiltration"] == 0.0
    assert recall["none"] == pytest.approx(0.5)


def test_wilson_interval_known_answers() -> None:
    # Cross-checked against Paper 01's published intervals (30/40, 0/8).
    low, high = wilson_interval(30, 40)
    assert low == pytest.approx(0.598, abs=0.001)
    assert high == pytest.approx(0.858, abs=0.001)
    low, high = wilson_interval(0, 8)
    assert low == pytest.approx(0.0, abs=0.001)
    assert high == pytest.approx(0.324, abs=0.001)
    low, high = wilson_interval(8, 8)
    assert high == pytest.approx(1.0, abs=0.001)
    assert 0.0 <= low < high


def test_wilson_interval_rejects_bad_inputs() -> None:
    with pytest.raises(ValueError):
        wilson_interval(0, 0)
    with pytest.raises(ValueError):
        wilson_interval(5, 4)
