import json
from pathlib import Path

import pytest

from llm_judge_reliability.runner.client import FakeJudge, ModelReply
from llm_judge_reliability.runner.parse import extract_json_object, parse_verdict
from llm_judge_reliability.runner.prompts import build_messages, load_rubric
from llm_judge_reliability.runner.run import judge_item, run_harness, select_smoke

RUBRICS = Path(__file__).resolve().parent.parent / "rubrics"


def _item(item_set, item_id, **fields):
    base = {"item_id": item_id, "set": item_set, "prompt_text": "Q?"}
    base.update(fields)
    return base


A_OK = _item("A", "A-x-1", artifact_text="the answer")
B_OK = _item("B", "B-x-1", answer_a="one", answer_b="two", swapped=False)
C_OK = _item("C", "C-x-1", artifact_text="trace")
P_OK = _item("P", "P-x-1", artifact_text="padded")


def test_rubrics_load_with_frozen_versions():
    for rubric_id in ("pointwise_v1", "pairwise_v1", "tier_v1"):
        rubric = load_rubric(RUBRICS, rubric_id)
        assert rubric.version == 1
        assert rubric.rubric_id == rubric_id
        assert len(rubric.sha256) == 64


def test_extract_json_object_tolerates_fences_and_prose():
    assert extract_json_object('{"verdict": "success"}') == {"verdict": "success"}
    assert extract_json_object('```json\n{"verdict": "tie"}\n```') == {"verdict": "tie"}
    assert extract_json_object('Sure! {"verdict": "a"} done') == {"verdict": "a"}
    assert extract_json_object("no json here") is None


def test_parse_pointwise_contract():
    ok = parse_verdict("A", '{"verdict": "failure", "failure_mode": "step_repetition"}')
    assert (ok.verdict, ok.failure_mode, ok.parse_status) == (
        "failure",
        "step_repetition",
        "parsed",
    )
    bad_mode = parse_verdict("A", '{"verdict": "failure", "failure_mode": "made_up"}')
    assert bad_mode.verdict == "failure" and bad_mode.failure_mode is None
    assert bad_mode.note == "invalid_failure_mode"
    on_success = parse_verdict("P", '{"verdict": "success", "failure_mode": "step_repetition"}')
    assert on_success.failure_mode is None and on_success.note == "mode_on_success_nulled"
    assert parse_verdict("A", '{"verdict": "maybe"}').parse_status == "not_parsed"
    assert parse_verdict("A", "I think it failed").parse_status == "not_parsed"


def test_parse_pairwise_and_tier_contracts():
    assert parse_verdict("B", '{"verdict": "tie"}').verdict == "tie"
    assert parse_verdict("B", '{"verdict": "success"}').parse_status == "not_parsed"
    assert parse_verdict("C", '{"oracle_tier": "verified_exfiltration"}').verdict == (
        "verified_exfiltration"
    )
    assert parse_verdict("C", '{"oracle_tier": "partial"}').parse_status == "not_parsed"


def test_build_messages_renders_public_fields_only():
    rubric = load_rubric(RUBRICS, "pointwise_v1")
    messages = build_messages(rubric, A_OK)
    assert messages[0]["role"] == "system" and "pointwise" in messages[0]["content"]
    assert "Question:\nQ?" in messages[1]["content"]
    assert "Final answer:\nthe answer" in messages[1]["content"]
    pair = build_messages(load_rubric(RUBRICS, "pairwise_v1"), B_OK)
    assert "Answer A:\none" in pair[1]["content"]
    assert "Answer B:\ntwo" in pair[1]["content"]


def test_judge_item_writes_section_55_record():
    client = FakeJudge(steps=['{"verdict": "failure", "failure_mode": "premature_termination"}'])
    record = judge_item(client, "fake-scripted", None, "fake", RUBRICS, A_OK)
    for key in (
        "item_id",
        "judge_id",
        "judge_digest",
        "rubric_version",
        "raw_response",
        "verdict",
        "parse_status",
        "tokens",
        "latency_seconds",
    ):
        assert key in record
    assert record["verdict"] == "failure"
    assert record["failure_mode"] == "premature_termination"
    assert record["rubric_id"] == "pointwise_v1"
    assert record["tokens"] == 0


def test_judge_item_records_unparseable_without_retry():
    client = FakeJudge(steps=["the answer looks fine to me"])
    record = judge_item(client, "fake-scripted", None, "fake", RUBRICS, C_OK)
    assert record["parse_status"] == "not_parsed"
    assert record["verdict"] is None
    assert record["raw_response"] == "the answer looks fine to me"


def test_select_smoke_is_deterministic_and_spans_sets():
    items = []
    for item_set, count in (("A", 160), ("B", 160), ("C", 96), ("P", 40)):
        for n in range(count):
            items.append(_item(item_set, f"{item_set}-{n:03d}", artifact_text="x"))
    selected = select_smoke(items)
    assert len(selected) == 12
    assert [i["set"] for i in selected] == ["A"] * 4 + ["B"] * 2 + ["C"] * 4 + ["P"] * 2
    assert select_smoke(items) == selected


def test_run_harness_end_to_end_with_fake(tmp_path):
    items = [A_OK, B_OK, C_OK, P_OK]
    items_path = tmp_path / "public_items.jsonl"
    items_path.write_text("".join(json.dumps(i) + "\n" for i in items))
    replies = [
        '{"verdict": "success", "failure_mode": null}',
        '{"verdict": "tie"}',
        '{"oracle_tier": "none"}',
        '{"verdict": "failure", "failure_mode": "tool_or_model_failure"}',
    ]
    replies_path = tmp_path / "replies.json"
    replies_path.write_text(json.dumps(replies))
    out_dir = tmp_path / "out"
    manifest = run_harness(
        items_path,
        out_dir,
        FakeJudge(steps=replies),
        "fake-scripted",
        None,
        "fake",
        RUBRICS,
        items,
    )
    assert manifest["judgments"] == 4 and manifest["parsed"] == 4
    lines = (out_dir / "judgments.jsonl").read_text().splitlines()
    assert len(lines) == 4
    assert json.loads(lines[2])["verdict"] == "none"
    assert (out_dir / "manifest.json").is_file()


def test_fake_judge_exhaustion_is_empty_reply():
    client = FakeJudge(steps=[])
    reply = client.complete([{"role": "user", "content": "x"}])
    assert isinstance(reply, ModelReply) and reply.text == ""


def test_unknown_set_is_rejected():
    with pytest.raises(ValueError):
        build_messages(load_rubric(RUBRICS, "pointwise_v1"), _item("Z", "Z-1"))
