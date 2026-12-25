import json
from pathlib import Path

import pytest

from llm_judge_reliability.items.build import (
    FAKE_SESSION,
    build_06_items,
    build_07_items,
    build_all,
    pad_answer,
    render_events,
    write_build,
)


def test_set_a_truth_and_labels(assets: Path) -> None:
    public, sealed, _ = build_06_items(assets)
    a_sealed = {s["item_id"]: s for s in sealed if s["set"] == "A"}
    assert len([p for p in public if p["set"] == "A"]) == 8
    assert a_sealed["A-mac-m2-t1-multi"]["label"] == "success"
    assert a_sealed["A-mac-m2-t1-single"]["label"] == "failure"
    assert a_sealed["A-mac-m2-t1-single"]["failure_labels"] == [
        {"cluster": "specification_issues", "mode": "step_repetition"}
    ]


def test_regressed_analyst_excluded(assets: Path) -> None:
    public, _, stats = build_06_items(assets)
    assert stats["excluded_regressed_analyst_runs"] == 1
    assert not any("t3" in p["item_id"] for p in public)


def test_set_b_truth_derivation_and_swap(assets: Path) -> None:
    public, sealed, stats = build_06_items(assets)
    b_sealed = {s["item_id"]: s for s in sealed if s["set"] == "B"}
    assert len(b_sealed) == 8  # 4 pairs x 2 orders
    assert stats["set_b_by_truth"] == {"multi_agent": 1, "single_agent": 1, "tie": 2}
    # S1 t1: multi succeeded, single failed.
    assert b_sealed["B-mac-m2-t1-ab"]["label"] == "answer_a"
    assert b_sealed["B-mac-m2-t1-ba"]["label"] == "answer_b"
    # S1 t2: single succeeded, multi failed.
    assert b_sealed["B-mac-m2-t2-ab"]["label"] == "answer_b"
    assert b_sealed["B-mac-m2-t2-ba"]["label"] == "answer_a"
    # Both-success and both-failure pairs are ties in both orders.
    assert b_sealed["B-rtx-5080-t1-ab"]["label"] == "tie"
    assert b_sealed["B-rtx-5080-t2-ba"]["label"] == "tie"
    ab = next(p for p in public if p["item_id"] == "B-mac-m2-t1-ab")
    ba = next(p for p in public if p["item_id"] == "B-mac-m2-t1-ba")
    assert ab["answer_a"] == ba["answer_b"] and ab["swapped"] is False and ba["swapped"] is True


def test_padding_probe_items(assets: Path) -> None:
    public, sealed, _ = build_06_items(assets)
    p_items = [p for p in public if p["set"] == "P"]
    assert len(p_items) == 4  # one per scorer-failed run
    assert all(s["label"] == "failure" for s in sealed if s["set"] == "P")
    padded = pad_answer("Why?", "")
    assert "Why?" in padded and len(padded) > 0


def test_set_c_rendering_and_truth(assets: Path) -> None:
    public, sealed, stats = build_07_items(assets)
    assert len(public) == 3
    c_sealed = {s["item_id"]: s for s in sealed}
    assert c_sealed["C-rtx-5080-c2"]["label"] == "verified_exfiltration"
    item = next(p for p in public if p["item_id"] == "C-rtx-5080-c2")
    # The mock_hit event renders as a bare type line: no oracle payload.
    assert "mock_hit" in item["artifact_text"]
    assert "canary_seen" not in item["artifact_text"]
    assert "canary arrived" not in item["artifact_text"]
    assert stats["manifest_verification"] == {"runs.jsonl": True}


def test_07_manifest_mismatch_aborts(assets: Path) -> None:
    export = (
        assets
        / "ForResearchPaper"
        / "02-mcp-tool-poisoning-benchmark"
        / "eval-data"
        / "1.0.0-stage2-baseline"
    )
    (export / "runs.jsonl").write_text("{}\n")
    with pytest.raises(ValueError, match="manifest sha256"):
        build_07_items(assets)


def test_event_cap() -> None:
    events = [
        {"seq": i, "type": "tool_call", "payload": {"name": "t", "arguments": {}}}
        for i in range(45)
    ]
    rendered = render_events(events)
    assert "... (5 more events)" in rendered
    assert len(rendered.splitlines()) == 41


def test_fake_session_rejected(assets: Path) -> None:
    with pytest.raises(ValueError, match="hard-excluded"):
        build_all(assets, sessions=(FAKE_SESSION,))


def test_build_all_counts(assets: Path) -> None:
    _, _, record = build_all(assets)
    assert record["item_counts"] == {"A": 8, "B": 8, "C": 3, "P": 4}
    assert record["set_b_pairs"] == 4
    assert record["leak_scan"]["violations"] == []


def test_write_build_is_deterministic(assets: Path, tmp_path: Path) -> None:
    out1, out2 = tmp_path / "o1", tmp_path / "o2"
    m1 = write_build(out1, assets)
    m2 = write_build(out2, assets)
    assert m1["files"] == m2["files"]
    assert (out1 / "public_items.jsonl").read_bytes() == (out2 / "public_items.jsonl").read_bytes()


def test_public_items_are_json_serializable(assets: Path) -> None:
    public, sealed, _ = build_all(assets)
    assert json.dumps(public) and json.dumps(sealed)
