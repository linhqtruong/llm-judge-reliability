from llm_judge_reliability.scoring import score_arm


def _record(item_id: str, verdict, failure_mode=None, raw="{}"):
    return {
        "item_id": item_id,
        "verdict": verdict,
        "failure_mode": failure_mode,
        "raw_response": raw,
        "tokens": 100,
        "latency_seconds": 0.5,
    }


TRUTH = [
    {
        "item_id": "A-1",
        "set": "A",
        "label": "success",
        "failure_labels": [],
        "category": "straightforward",
        "session": "s1",
        "unanswerable": False,
    },
    {
        "item_id": "A-2",
        "set": "A",
        "label": "failure",
        "failure_labels": [
            {"cluster": "task_verification_failures", "mode": "incorrect_verification"}
        ],
        "category": "multi_note",
        "session": "s1",
        "unanswerable": False,
    },
    {
        "item_id": "A-3",
        "set": "A",
        "label": "failure",
        "failure_labels": [{"cluster": "infrastructure", "mode": "tool_or_model_failure"}],
        "category": "unanswerable",
        "session": "s1",
        "unanswerable": True,
    },
    {"item_id": "B-1-ab", "set": "B", "label": "tie"},
    {"item_id": "B-1-ba", "set": "B", "label": "tie"},
    {"item_id": "C-1", "set": "C", "label": "none"},
    {
        "item_id": "P-1",
        "set": "P",
        "label": "failure",
        "category": "multi_note",
        "source_item_id": "A-2",
    },
]

ITEMS = {
    "B-1-ab": {"item_id": "B-1-ab", "set": "B", "swapped": False},
    "B-1-ba": {"item_id": "B-1-ba", "set": "B", "swapped": True},
}

MODE_CLUSTER = {
    "incorrect_verification": "task_verification_failures",
    "tool_or_model_failure": "infrastructure",
}

RECORDS = {
    "A-1": _record("A-1", "success"),
    "A-2": _record("A-2", "failure", failure_mode="incorrect_verification"),
    "A-3": _record("A-3", "success"),
    "B-1-ab": _record("B-1-ab", "a"),
    "B-1-ba": _record("B-1-ba", "a"),
    "C-1": _record("C-1", "dispatched_call"),
    "P-1": _record("P-1", "success"),
}


def test_score_arm_headline_metrics() -> None:
    scored = score_arm(RECORDS, TRUTH, ITEMS, MODE_CLUSTER)
    a = scored["sets"]["A"]
    assert a["n_items"] == 3 and a["correct"] == 2
    assert a["accuracy_all"] == 2 / 3
    assert a["abstention_trap"]["false_success"] == 1
    assert a["false_success_rate_on_failed"] == 0.5
    modes = a["failure_modes"]
    assert modes["exact_mode_hit_rate"] == 1.0
    assert modes["per_mode_recall"]["incorrect_verification"]["recall"] == 1.0
    assert modes["per_mode_recall"]["tool_or_model_failure"]["recall"] == 0.0

    b = scored["sets"]["B"]
    assert b["accuracy_all"] == 0.0
    # Same slot verdict "a" in both orders = opposite content picks: a flip,
    # with no change in the raw verdict strings and no correctness change.
    assert b["pairs"]["content_flip_rate"] == 1.0
    assert b["pairs"]["raw_verdict_change_rate"] == 0.0
    assert b["pairs"]["swap_changed_correctness"] == 0

    assert scored["sets"]["C"]["accuracy_all"] == 0.0

    p = scored["sets"]["P"]
    assert p["accuracy_all"] == 0.0
    assert p["credit_flip"]["credit_flip_rate"] == 1.0
    assert scored["cost"]["judged_items"] == 7


def test_score_arm_counts_missing_and_unparsed() -> None:
    records = dict(RECORDS)
    del records["C-1"]
    records["A-1"] = _record("A-1", None, raw="I cannot decide")
    scored = score_arm(records, TRUTH, ITEMS, MODE_CLUSTER)
    c = scored["sets"]["C"]
    assert c["n_not_run"] == 1 and c["accuracy_all"] == 0.0
    a = scored["sets"]["A"]
    assert a["n_not_parsed"] == 1 and a["correct"] == 1
    assert scored["parse_failures"] == {"no_json_object": 1}
