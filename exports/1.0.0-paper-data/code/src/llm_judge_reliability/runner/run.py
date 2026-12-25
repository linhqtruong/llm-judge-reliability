"""Pilot harness: run a judge over public items, write section 5.5 records.

Usage (module-style, from the repo root):

    python -m llm_judge_reliability.runner.run \
        --items results/items/v1/public_items.jsonl \
        --out results/smoke/v1 \
        --host-role rtx-5080 --model qwen3-vl:8b-instruct --smoke

Host endpoints come from the environment, following the program's
pattern (project 07's ROLE_ENV): JUDGE_OLLAMA_MAC_M2 and
JUDGE_OLLAMA_RTX_5080. The `--fake` host role runs a scripted judge
from a JSON file of reply strings, for dry runs and tests.

The harness reads public items only. It never opens the sealed truth
file; scoring joins happen in Stage 4 (SPEC section 3.3). Every call
produces exactly one judgment record - an unreachable judge or an
unparseable reply is recorded, never retried silently (SPEC 5.5).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from llm_judge_reliability.items.build import load_jsonl, sha256_file
from llm_judge_reliability.runner.client import FakeJudge, ModelClient, OllamaClient
from llm_judge_reliability.runner.parse import parse_verdict
from llm_judge_reliability.runner.prompts import RUBRIC_FOR_SET, build_messages, load_rubric

ROLE_ENV = {
    "mac-m2": "JUDGE_OLLAMA_MAC_M2",
    "rtx-5080": "JUDGE_OLLAMA_RTX_5080",
}

# The Stage 2 smoke plan (SPEC section 8): 12 items, chosen by rule
# from public fields only - sorted item ids, spread positions for the
# single-answer sets, the first of each order for the pairwise set.
SMOKE_PLAN = {"A": (0, 40, 80, 120), "B": (0, 1), "C": (0, 24, 48, 72), "P": (0, 1)}


def select_smoke(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Select the 12-item smoke subset by the recorded rule.

    Args:
        items: All public items, in file order.

    Returns:
        The smoke subset: for each set, the items at the SMOKE_PLAN
        positions within that set's id-sorted order.

    Raises:
        ValueError: If a set has fewer items than the plan indexes.
    """
    selected: list[dict[str, Any]] = []
    for item_set, positions in SMOKE_PLAN.items():
        members = sorted(
            (item for item in items if item["set"] == item_set),
            key=lambda item: item["item_id"],
        )
        for position in positions:
            if position >= len(members):
                raise ValueError(
                    f"set {item_set} has {len(members)} items; smoke plan needs {position}"
                )
            selected.append(members[position])
    return selected


def judge_item(
    client: ModelClient,
    judge_id: str,
    judge_digest: str | None,
    host_role: str,
    rubrics_dir: Path,
    item: dict[str, Any],
) -> dict[str, Any]:
    """Judge one public item and return its section 5.5 record.

    The rubric for the item's set is loaded (and hashed) per call so a
    record always names the exact rubric text its judge saw.
    """
    rubric = load_rubric(rubrics_dir, RUBRIC_FOR_SET[item["set"]])
    messages = build_messages(rubric, item)
    started = time.perf_counter()
    reply = client.complete(messages)
    latency = time.perf_counter() - started
    parsed = parse_verdict(item["set"], reply.text)
    tokens = None
    if reply.prompt_tokens is not None and reply.completion_tokens is not None:
        tokens = reply.prompt_tokens + reply.completion_tokens
    record: dict[str, Any] = {
        "item_id": item["item_id"],
        "set": item["set"],
        "judge_id": judge_id,
        "judge_digest": judge_digest,
        "host_role": host_role,
        "rubric_id": rubric.rubric_id,
        "rubric_version": rubric.version,
        "rubric_sha256": rubric.sha256,
        "raw_response": reply.text,
        "verdict": parsed.verdict,
        "failure_mode": parsed.failure_mode,
        "parse_status": parsed.parse_status,
        "prompt_tokens": reply.prompt_tokens,
        "completion_tokens": reply.completion_tokens,
        "tokens": tokens,
        "latency_seconds": round(latency, 3),
    }
    if parsed.note is not None:
        record["parse_note"] = parsed.note
    return record


def run_harness(
    items_path: Path,
    out_dir: Path,
    client: ModelClient,
    judge_id: str,
    judge_digest: str | None,
    host_role: str,
    rubrics_dir: Path,
    items: list[dict[str, Any]],
) -> dict[str, Any]:
    """Judge the given items, write judgments.jsonl and a manifest.

    Returns:
        The run manifest (also written to out_dir/manifest.json).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    records = [
        judge_item(client, judge_id, judge_digest, host_role, rubrics_dir, item) for item in items
    ]
    judgments_path = out_dir / "judgments.jsonl"
    judgments_path.write_text(
        "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
    )
    manifest: dict[str, Any] = {
        "items_file": items_path.name,
        "items_sha256": sha256_file(items_path),
        "judge_id": judge_id,
        "judge_digest": judge_digest,
        "host_role": host_role,
        "judgments": len(records),
        "parsed": sum(1 for r in records if r["parse_status"] == "parsed"),
        "not_parsed": sum(1 for r in records if r["parse_status"] == "not_parsed"),
        "judgments_sha256": sha256_file(judgments_path),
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
    """Run the pilot harness from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rubrics", type=Path, default=Path("rubrics"))
    parser.add_argument("--host-role", choices=[*ROLE_ENV, "fake"], required=True)
    parser.add_argument("--model", default="qwen3-vl:8b-instruct")
    parser.add_argument("--fake-replies", type=Path, default=None)
    parser.add_argument("--smoke", action="store_true", help="run the 12-item smoke plan")
    parser.add_argument("--limit", type=int, default=None, help="first N items of each set")
    parser.add_argument("--item-id", action="append", default=None, help="explicit item id")
    args = parser.parse_args(argv)

    items = load_jsonl(args.items)
    if args.smoke:
        items = select_smoke(items)
    elif args.item_id:
        wanted = set(args.item_id)
        items = [item for item in items if item["item_id"] in wanted]
    elif args.limit is not None:
        limited: list[dict[str, Any]] = []
        for item_set in ("A", "B", "C", "P"):
            members = [item for item in items if item["set"] == item_set]
            limited.extend(members[: args.limit])
        items = limited

    client: ModelClient
    judge_digest: str | None = None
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
        ollama = OllamaClient(base_url=base_url, model=args.model)
        judge_digest = ollama.snapshot()
        client = ollama
        judge_id = args.model

    manifest = run_harness(
        args.items,
        args.out,
        client,
        judge_id,
        judge_digest,
        args.host_role,
        args.rubrics,
        items,
    )
    print(json.dumps(manifest, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
