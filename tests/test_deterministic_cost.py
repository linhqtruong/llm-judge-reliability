"""Tests for the deterministic-cost re-run driver (Stage 4)."""

from __future__ import annotations

from pathlib import Path

from llm_judge_reliability import deterministic_cost, deterministic_cost_worker

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_timing_stats_known_values() -> None:
    stats = deterministic_cost_worker.timing_stats([0.10, 0.20, 0.30, 0.40])
    assert stats["median_seconds"] == 0.25
    assert stats["mean_seconds"] == 0.25
    assert stats["min_seconds"] == 0.10


def test_default_project06_is_the_sibling_checkout() -> None:
    project06 = deterministic_cost.default_project06()
    assert project06.name == "06-multi-agent-platform-hardened"
    assert project06.parent == REPO_ROOT.parent


def test_worker_is_a_standalone_script_not_a_package_import() -> None:
    worker = REPO_ROOT / "src" / "llm_judge_reliability" / "deterministic_cost_worker.py"
    assert worker.is_file()
    text = worker.read_text(encoding="utf-8")
    assert "llm_judge_reliability" not in text.split('"""', 2)[-1]
