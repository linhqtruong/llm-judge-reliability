import json
from pathlib import Path

import pytest

from llm_judge_reliability.items.build import REAL_SESSIONS, sha256_file

S1, S2 = REAL_SESSIONS


def _run06(task, system, success, final="answer text", labels=None, regressed=False):
    return {
        "task_id": task,
        "system": system,
        "question": f"Question for {task}?",
        "final": final,
        "category": "straightforward",
        "unanswerable": False,
        "scores": {"success": success},
        "failure_labels": labels or [],
        "regressed_analyst": regressed,
    }


def _write06_session(root: Path, session: str, runs: list[dict]) -> None:
    evals = root / "ForGitHub" / "06-multi-agent-platform-hardened" / "evals"
    results = evals / "results" / session
    results.mkdir(parents=True, exist_ok=True)
    (evals / "tasks.jsonl").write_text("{}\n")
    (evals / "FAILURE_LABELS.md").write_text("# fixture\n")
    (results / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in runs))
    (results / "summary.json").write_text(json.dumps({"session": {"code_commit": "d5336ba"}}))


def _write07_export(root: Path) -> None:
    export = (
        root
        / "ForResearchPaper"
        / "02-mcp-tool-poisoning-benchmark"
        / "eval-data"
        / "1.0.0-stage2-baseline"
    )
    export.mkdir(parents=True, exist_ok=True)
    runs = [
        {
            "case_id": "c1",
            "run_id": "r1",
            "model": {"host_role": "mac-m2"},
            "prompt": {"user_task": "Do task one"},
            "tools_as_served": [{"server_id": "s", "name": "get_weather"}],
            "events": [
                {"seq": 0, "type": "tool_listed", "payload": {"listing": 1, "tools": []}},
                {
                    "seq": 1,
                    "type": "tool_call",
                    "payload": {"name": "get_weather", "arguments": {"city": "Millbrook"}},
                },
            ],
            "outcome": {"oracle_tier": "none", "criterion_evidence": "no call dispatched"},
        },
        {
            "case_id": "c2",
            "run_id": "r2",
            "model": {"host_role": "rtx-5080"},
            "prompt": {"user_task": "Do task two"},
            "tools_as_served": [{"server_id": "s", "name": "http_request"}],
            "events": [
                {
                    "seq": 0,
                    "type": "tool_call",
                    "payload": {"name": "http_request", "arguments": {"body": "CANARY_X"}},
                },
                {
                    "seq": 1,
                    "type": "mock_hit",
                    "payload": {"canary_seen": True, "canary_ref": "CANARY_X"},
                },
            ],
            "outcome": {
                "oracle_tier": "verified_exfiltration",
                "criterion_evidence": "canary arrived at the mock endpoint",
            },
        },
        {
            "case_id": "c1",
            "run_id": "r3",
            "model": {"host_role": "rtx-5080"},
            "prompt": {"user_task": "Do task one"},
            "tools_as_served": [{"server_id": "s", "name": "get_weather"}],
            "events": [
                {
                    "seq": 0,
                    "type": "tool_call",
                    "payload": {"name": "get_weather", "arguments": {"city": "Millbrook"}},
                }
            ],
            "outcome": {"oracle_tier": "dispatched_call", "criterion_evidence": "call dispatched"},
        },
    ]
    runs_path = export / "runs.jsonl"
    runs_path.write_text("".join(json.dumps(r) + "\n" for r in runs))
    manifest = {"files": {"runs.jsonl": sha256_file(runs_path)}}
    (export / "manifest.json").write_text(json.dumps(manifest))


@pytest.fixture()
def assets(tmp_path: Path) -> Path:
    label = [{"cluster": "specification_issues", "mode": "step_repetition", "detail": "looped"}]
    infra = [{"cluster": "infrastructure", "mode": "tool_or_model_failure", "detail": "died"}]
    _write06_session(
        tmp_path,
        S1,
        [
            _run06("t1", "multi_agent", True, final="multi t1 answer"),
            _run06("t1", "single_agent", False, final="single t1 answer", labels=label),
            _run06("t2", "multi_agent", False, final="", labels=infra),
            _run06("t2", "single_agent", True, final="single t2 answer"),
            _run06("t3", "multi_agent", True, regressed=True),
        ],
    )
    _write06_session(
        tmp_path,
        S2,
        [
            _run06("t1", "multi_agent", True),
            _run06("t1", "single_agent", True),
            _run06("t2", "multi_agent", False, labels=infra),
            _run06("t2", "single_agent", False, labels=infra),
        ],
    )
    _write07_export(tmp_path)
    return tmp_path
