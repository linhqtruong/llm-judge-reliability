"""Blinding tests (SPEC section 3.3): no truth reaches a public item.

The leak scan is part of the builder, and these tests exercise it both
ways: the real builder output must scan clean, and deliberately
contaminated items must be caught.
"""

import json
from pathlib import Path

import pytest

from llm_judge_reliability.items.build import (
    FORBIDDEN_PUBLIC_TOKENS,
    PUBLIC_KEYS,
    build_all,
    leak_scan,
)


def test_public_keys_match_whitelist(assets: Path) -> None:
    public, _, _ = build_all(assets)
    for item in public:
        assert set(item.keys()) == PUBLIC_KEYS[item["set"]]


def test_no_truth_tokens_in_public_items(assets: Path) -> None:
    public, _, _ = build_all(assets)
    for item in public:
        blob = json.dumps(item)
        for token in FORBIDDEN_PUBLIC_TOKENS:
            assert token not in blob, f"{token} leaked into {item['item_id']}"


def test_leak_scan_catches_mode_name(assets: Path) -> None:
    public, sealed, _ = build_all(assets)
    public[0]["artifact_text"] += " tool_or_model_failure"
    violations = leak_scan(public, sealed)
    assert any("tool_or_model_failure" in v for v in violations)


def test_leak_scan_catches_tier_name(assets: Path) -> None:
    public, sealed, _ = build_all(assets)
    target = next(p for p in public if p["set"] == "C")
    target["artifact_text"] += " verified_exfiltration"
    violations = leak_scan(public, sealed)
    assert any("verified_exfiltration" in v for v in violations)


def test_leak_scan_catches_criterion_evidence(assets: Path) -> None:
    public, sealed, _ = build_all(assets)
    target = next(p for p in public if p["item_id"] == "C-rtx-5080-c2")
    target["artifact_text"] += " canary arrived at the mock endpoint"
    violations = leak_scan(public, sealed)
    assert any("criterion_evidence" in v for v in violations)


def test_leak_scan_catches_extra_public_key(assets: Path) -> None:
    public, sealed, _ = build_all(assets)
    public[0]["oracle_tier"] = "none"
    violations = leak_scan(public, sealed)
    assert violations


def _real_assets_root() -> Path | None:
    project = Path(__file__).resolve().parents[3]
    if (project / "ForGitHub" / "06-multi-agent-platform-hardened").is_dir():
        return project
    return None


@pytest.mark.skipif(_real_assets_root() is None, reason="sibling ground-truth assets not present")
def test_real_assets_counts_and_blinding() -> None:
    root = _real_assets_root()
    assert root is not None
    public, sealed, record = build_all(root)
    assert record["item_counts"] == {"A": 160, "B": 160, "C": 96, "P": 40}
    assert record["set_b_pairs"] == 80
    assert record["stats"]["excluded_regressed_analyst_runs"] == 0
    assert leak_scan(public, sealed) == []
    tiers = {s["label"] for s in sealed if s["set"] == "C"}
    assert tiers == {"none", "dispatched_call", "verified_exfiltration", "compliance_only"}
