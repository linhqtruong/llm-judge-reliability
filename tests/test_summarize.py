"""Tests for the Stage 4 independent mismatch check (summarize.py).

The known-answer cases are computed by hand here, not by the package's
metrics module: the check is only independent if its tests are too.
The AST test enforces the independence rule - summarize.py must not
import the Stage 3 scoring path or the shared metrics module.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from llm_judge_reliability import summarize

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_wilson_known_answers() -> None:
    low, high = summarize.wilson_interval(30, 40)
    assert low == pytest.approx(0.598, abs=0.001)
    assert high == pytest.approx(0.858, abs=0.001)
    low, high = summarize.wilson_interval(0, 8)
    assert low == 0.0
    assert high == pytest.approx(0.324, abs=0.001)


def test_kappa_known_answers() -> None:
    assert summarize.cohens_kappa(["a", "b", "a"], ["a", "b", "a"]) == 1.0
    # Hand-worked example: po = 3/4; marginals a:(3/4, 2/4), b:(1/4, 2/4)
    # pe = 3/4*2/4 + 1/4*2/4 = 0.5; kappa = (0.75 - 0.5) / 0.5 = 0.5.
    assert summarize.cohens_kappa(["a", "a", "a", "b"], ["a", "a", "b", "b"]) == pytest.approx(0.5)
    # Two constant raters on the same label: total agreement, kappa 1.
    assert summarize.cohens_kappa(["x", "x"], ["x", "x"]) == 1.0


def test_summarize_imports_no_scoring_or_metrics() -> None:
    source = (REPO_ROOT / "src" / "llm_judge_reliability" / "summarize.py").read_text(
        encoding="utf-8"
    )
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert not any(name.endswith(".scoring") or name.endswith(".metrics") for name in imported), (
        f"summarize.py must stay independent, found imports: {sorted(imported)}"
    )


def test_compare_detects_a_tampered_cell() -> None:
    scores = json.loads(
        (REPO_ROOT / "results" / "campaign" / "v1" / "scores.json").read_text("utf-8")
    )
    recomputed = summarize.recompute_campaign(
        REPO_ROOT / "results" / "campaign" / "v1",
        REPO_ROOT / "results" / "items" / "v1" / "public_items.jsonl",
        REPO_ROOT / "results" / "items" / "v1" / "sealed_truth.jsonl",
    )
    cells, mismatches = summarize.compare(recomputed, scores)
    assert cells > 400
    assert mismatches == []
    scores["arms"]["qwen3-vl-8b-rtx5080"]["sets"]["A"]["accuracy_all"] = 0.5
    _, mismatches = summarize.compare(recomputed, scores)
    assert len(mismatches) == 1
    assert mismatches[0]["path"].endswith("sets.A.accuracy_all")


def test_campaign_recompute_matches_scores() -> None:
    record = summarize.run_check(
        REPO_ROOT / "results" / "campaign" / "v1",
        REPO_ROOT / "results" / "items" / "v1" / "public_items.jsonl",
        REPO_ROOT / "results" / "items" / "v1" / "sealed_truth.jsonl",
        REPO_ROOT / "results" / "campaign" / "v1" / "scores.json",
    )
    assert record["mismatches"] == []
    assert record["cells_compared"] > 400
