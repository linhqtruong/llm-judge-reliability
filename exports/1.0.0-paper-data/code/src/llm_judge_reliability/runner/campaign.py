r"""Stage 3 campaign runner: resumable, per-item checkpointed judging.

SPEC section 8.3 runs all item sets against all panel judges. Model
hosts are shared with other projects, so a campaign arm must survive
interruption: every judgment record is appended to ``judgments.jsonl``
(and flushed) the moment it completes, and a restarted run skips items
that already have a record - the project 07 pattern. A ``not_parsed``
reply is a completed judgment (SPEC 5.5: counted, never re-prompted);
only a transport failure leaves an item unjudged, and those attempts
are logged to ``attempts.jsonl`` so the final manifest can account
for every unjudged item as not_run with its reason.

The runner reads public items only. It never opens the sealed truth
file; scoring joins happen in the scoring module, after an arm's runs
complete (SPEC 3.3).

Usage (module-style, from the repo root):

    JUDGE_OLLAMA_RTX_5080=http://192.168.68.45:11434 \\
    python -m llm_judge_reliability.runner.campaign \\
        --items results/items/v1/public_items.jsonl \\
        --out results/campaign/v1/qwen3-vl-8b-rtx5080 \\
        --host-role rtx-5080 --model qwen3-vl:8b-instruct
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from llm_judge_reliability.items.build import load_jsonl, sha256_file
from llm_judge_reliability.runner.client import FakeJudge, ModelClient, OllamaClient
from llm_judge_reliability.runner.prompts import RUBRIC_FOR_SET, load_rubric
from llm_judge_reliability.runner.run import ROLE_ENV, judge_item

# Abort an invocation after this many consecutive transport failures:
# the host is down or unreachable, and checkpointing makes a restart
# cheap. Attempting the remaining hundreds of items at the client's
# full timeout each would burn hours for no information.
MAX_CONSECUTIVE_TRANSPORT_ERRORS = 5


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
    """Append one JSON record and flush, so a kill loses at most the call in flight."""
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
        handle.flush()


def load_completed(judgments_path: Path) -> dict[str, dict[str, Any]]:
    """Return existing judgment records keyed by item id (empty if none)."""
    if not judgments_path.exists():
        return {}
    return {record["item_id"]: record for record in load_jsonl(judgments_path)}


def fetch_tags(base_url: str, timeout: float = 15.0) -> dict[str, Any]:
    """Return the host's /api/tags payload (the not-run evidence record)."""
    with urllib.request.urlopen(f"{base_url.rstrip('/')}/api/tags", timeout=timeout) as response:
        return dict(json.loads(response.read().decode("utf-8")))


def run_campaign(
    items_path: Path,
    out_dir: Path,
    client: ModelClient,
    judge_id: str,
    judge_digest: str | None,
    host_role: str,
    rubrics_dir: Path,
    items: list[dict[str, Any]],
    base_url: str | None = None,
) -> dict[str, Any]:
    """Judge items with per-item checkpointing; return (and write) the manifest.

    Items that already have a judgment record in ``out_dir`` are
    skipped. Transport failures are appended to ``attempts.jsonl``
    and the item stays unjudged for a later invocation; after
    MAX_CONSECUTIVE_TRANSPORT_ERRORS in a row the invocation stops
    early (the manifest records ``stopped_early``).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    judgments_path = out_dir / "judgments.jsonl"
    attempts_path = out_dir / "attempts.jsonl"
    completed = load_completed(judgments_path)
    started_at = _now_iso()
    consecutive_errors = 0
    stopped_early = False
    for item in items:
        item_id = item["item_id"]
        if item_id in completed:
            continue
        try:
            record = judge_item(client, judge_id, judge_digest, host_role, rubrics_dir, item)
        except Exception as exc:  # transport failure: record the attempt, keep the item unjudged
            _append_jsonl(
                attempts_path,
                {
                    "item_id": item_id,
                    "at": _now_iso(),
                    "error": f"{type(exc).__name__}: {exc}",
                },
            )
            consecutive_errors += 1
            if consecutive_errors >= MAX_CONSECUTIVE_TRANSPORT_ERRORS:
                stopped_early = True
                break
            continue
        consecutive_errors = 0
        _append_jsonl(judgments_path, record)
        completed[item_id] = record

    last_error: dict[str, str] = {}
    if attempts_path.exists():
        for attempt in load_jsonl(attempts_path):
            last_error[attempt["item_id"]] = attempt["error"]
    records = [completed[item["item_id"]] for item in items if item["item_id"] in completed]
    not_run = [
        {
            "item_id": item["item_id"],
            "reason": last_error.get(item["item_id"], "not attempted"),
        }
        for item in items
        if item["item_id"] not in completed
    ]
    manifest: dict[str, Any] = {
        "stage": "campaign Stage 3 (SPEC 8.3)",
        "items_file": items_path.name,
        "items_sha256": sha256_file(items_path),
        "judge_id": judge_id,
        "judge_digest": judge_digest,
        "host_role": host_role,
        "base_url": base_url,
        "started_at": started_at,
        "finished_at": _now_iso(),
        "items_total": len(items),
        "judgments": len(records),
        "parsed": sum(1 for r in records if r["parse_status"] == "parsed"),
        "not_parsed": sum(1 for r in records if r["parse_status"] == "not_parsed"),
        "not_run": not_run,
        "transport_error_attempts": sum(1 for _ in load_jsonl(attempts_path))
        if attempts_path.exists()
        else 0,
        "stopped_early": stopped_early,
        "judgments_sha256": sha256_file(judgments_path) if judgments_path.exists() else None,
        "rubrics": {
            rubric_id: {
                "version": load_rubric(rubrics_dir, rubric_id).version,
                "sha256": load_rubric(rubrics_dir, rubric_id).sha256,
            }
            for rubric_id in sorted(set(RUBRIC_FOR_SET.values()))
        },
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def main(argv: list[str] | None = None) -> int:
    """Run one campaign arm from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rubrics", type=Path, default=Path("rubrics"))
    parser.add_argument("--host-role", choices=[*ROLE_ENV, "fake"], required=True)
    parser.add_argument("--model", default="qwen3-vl:8b-instruct")
    parser.add_argument("--fake-replies", type=Path, default=None)
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="judge only the first N items of the file (pilot); resume covers the rest",
    )
    args = parser.parse_args(argv)

    items = load_jsonl(args.items)
    if args.limit is not None:
        items = items[: args.limit]

    client: ModelClient
    judge_digest: str | None = None
    base_url: str | None = None
    if args.host_role == "fake":
        if args.fake_replies is None:
            print("--fake-replies is required for the fake host role", file=sys.stderr)
            return 2
        steps = json.loads(args.fake_replies.read_text(encoding="utf-8"))
        client = FakeJudge(steps=steps)
        judge_id = "fake-scripted"
    else:
        env_name = ROLE_ENV[args.host_role]
        base_url = os.environ.get(env_name)
        if not base_url:
            print(f"environment variable {env_name} is not set", file=sys.stderr)
            return 2
        ollama = OllamaClient(base_url=base_url, model=args.model, timeout=args.timeout)
        judge_digest = ollama.snapshot()
        if judge_digest is None:
            # The panel model is not on its assigned host: record the
            # arm as not_run with the /api/tags listing as evidence -
            # never substitute a different model or host (SPEC 4).
            args.out.mkdir(parents=True, exist_ok=True)
            evidence: dict[str, Any] = {
                "stage": "campaign Stage 3 (SPEC 8.3)",
                "judge_id": args.model,
                "host_role": args.host_role,
                "base_url": base_url,
                "status": "not_run",
                "reason": "model not listed by the assigned host's /api/tags",
                "recorded_at": _now_iso(),
            }
            try:
                evidence["api_tags"] = fetch_tags(base_url)
            except Exception as exc:  # host unreachable: the error is the evidence
                evidence["api_tags_error"] = f"{type(exc).__name__}: {exc}"
            (args.out / "not_run.json").write_text(
                json.dumps(evidence, indent=1, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(evidence, indent=1, sort_keys=True))
            return 3
        client = ollama
        judge_id = args.model

    started = time.perf_counter()
    manifest = run_campaign(
        args.items,
        args.out,
        client,
        judge_id,
        judge_digest,
        args.host_role,
        args.rubrics,
        items,
        base_url=base_url,
    )
    manifest["wall_seconds_this_invocation"] = round(time.perf_counter() - started, 1)
    print(json.dumps(manifest, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
