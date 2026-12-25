import json
from pathlib import Path

from llm_judge_reliability.items.build import load_jsonl
from llm_judge_reliability.runner.campaign import (
    MAX_CONSECUTIVE_TRANSPORT_ERRORS,
    run_campaign,
)
from llm_judge_reliability.runner.client import FakeJudge, ModelReply

RUBRICS = Path(__file__).resolve().parent.parent / "rubrics"


def _items(tmp_path: Path, n: int = 4) -> tuple[Path, list[dict]]:
    items = [
        {
            "item_id": f"A-x-{i}",
            "set": "A",
            "prompt_text": "Q?",
            "artifact_text": f"answer {i}",
        }
        for i in range(n)
    ]
    path = tmp_path / "items.jsonl"
    path.write_text("".join(json.dumps(item) + "\n" for item in items), encoding="utf-8")
    return path, items


class FlakyClient:
    """A client that raises a transport error on one chosen call."""

    def __init__(self, fail_on_call: int) -> None:
        self.calls = 0
        self.fail_on_call = fail_on_call

    def complete(self, messages: list[dict[str, str]]) -> ModelReply:
        self.calls += 1
        if self.calls == self.fail_on_call:
            raise ConnectionError("host down")
        return ModelReply(text='{"verdict": "success"}', prompt_tokens=3, completion_tokens=2)


class DownClient:
    """A client whose host never answers."""

    def complete(self, messages: list[dict[str, str]]) -> ModelReply:
        raise TimeoutError("no route to host")


def test_campaign_checkpoints_and_resumes(tmp_path: Path) -> None:
    items_path, items = _items(tmp_path)
    out = tmp_path / "arm"
    manifest = run_campaign(
        items_path, out, FlakyClient(fail_on_call=2), "m", "m@sha256:x", "fake", RUBRICS, items
    )
    assert manifest["judgments"] == 3
    assert [entry["item_id"] for entry in manifest["not_run"]] == ["A-x-1"]
    assert "host down" in manifest["not_run"][0]["reason"]
    attempts = load_jsonl(out / "attempts.jsonl")
    assert len(attempts) == 1 and attempts[0]["item_id"] == "A-x-1"

    healthy = FakeJudge(steps=['{"verdict": "failure", "failure_mode": "step_repetition"}'])
    manifest = run_campaign(items_path, out, healthy, "m", "m@sha256:x", "fake", RUBRICS, items)
    assert manifest["judgments"] == 4
    assert manifest["not_run"] == []
    records = load_jsonl(out / "judgments.jsonl")
    assert [r["item_id"] for r in records] == ["A-x-0", "A-x-2", "A-x-3", "A-x-1"]
    assert records[-1]["failure_mode"] == "step_repetition"


def test_campaign_aborts_after_consecutive_transport_errors(tmp_path: Path) -> None:
    items_path, items = _items(tmp_path, n=8)
    out = tmp_path / "arm"
    manifest = run_campaign(
        items_path, out, DownClient(), "m", "m@sha256:x", "fake", RUBRICS, items
    )
    assert manifest["stopped_early"] is True
    assert manifest["judgments"] == 0
    assert manifest["transport_error_attempts"] == MAX_CONSECUTIVE_TRANSPORT_ERRORS
    assert len(manifest["not_run"]) == 8


def test_not_parsed_is_a_completed_judgment(tmp_path: Path) -> None:
    items_path, items = _items(tmp_path, n=2)
    out = tmp_path / "arm"
    garbage = FakeJudge(steps=["no verdict here", '{"verdict": "success"}'])
    manifest = run_campaign(items_path, out, garbage, "m", "m@sha256:x", "fake", RUBRICS, items)
    assert manifest["not_parsed"] == 1 and manifest["parsed"] == 1
    # A resume must not re-judge the not_parsed item (SPEC 5.5).
    healthy = FakeJudge(steps=['{"verdict": "success"}', '{"verdict": "success"}'])
    manifest = run_campaign(items_path, out, healthy, "m", "m@sha256:x", "fake", RUBRICS, items)
    assert manifest["judgments"] == 2
    records = load_jsonl(out / "judgments.jsonl")
    assert records[0]["parse_status"] == "not_parsed"
