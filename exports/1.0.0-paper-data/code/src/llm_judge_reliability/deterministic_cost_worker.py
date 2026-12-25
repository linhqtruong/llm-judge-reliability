"""Worker for the deterministic-scorer cost re-run (Stage 4, SPEC 8.4).

This file is executed with **project 06's own interpreter** (its venv
carries pydantic/langgraph), never imported by project 09's package.
It re-runs project 06's deterministic scorers - ``score_run`` plus the
MAST ``classify_failure`` classifier - over the 160 saved real-session
runs that project 09's Set A/B/P items were built from, verifies that
the re-run reproduces every saved ``scores.success`` value and every
saved failure label, times the scoring pass and project 06's
``summarize`` aggregation separately, and prints one JSON object.

The point is a measured cost for the deterministic reference: the
judges' cost per item comes from their judgment records, and the
scorer it would replace must be priced by timing its actual code on
the actual items, not by asserting it is free.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Any

SESSIONS = ("2026-12-24-ollama-mac-m2", "2026-12-24-ollama-rtx-5080")


def one_scoring_pass(
    records: list[dict[str, Any]], tasks: dict[str, Any], notes_by_id: dict[str, Any]
) -> tuple[int, int]:
    """Score and label every record once; return (success matches, label matches)."""
    from multiagent_platform.evals.labels import classify_failure
    from multiagent_platform.evals.scoring import score_run

    success_matches = 0
    label_matches = 0
    for record in records:
        task = tasks[record["task_id"]]
        scores = score_run(
            task,
            status=record["status"],
            final=record["final"],
            retrieved_ids=record["retrieved_ids"],
            notes_by_id=notes_by_id,
        )
        if scores["success"] == record["scores"]["success"]:
            success_matches += 1
        researcher_visits = sum(1 for step in record["steps"] if step.get("node") == "researcher")
        labels = classify_failure(
            task,
            system=record["system"],
            status=record["status"],
            terminal_reason=record["terminal_reason"],
            scores=scores,
            researcher_visits=researcher_visits,
        )
        if [(lbl["cluster"], lbl["mode"]) for lbl in labels] == [
            (lbl["cluster"], lbl["mode"]) for lbl in record["failure_labels"]
        ]:
            label_matches += 1
    return success_matches, label_matches


def timing_stats(samples: list[float]) -> dict[str, float]:
    """Median/mean/min of a list of wall-second samples."""
    return {
        "median_seconds": statistics.median(samples),
        "mean_seconds": statistics.mean(samples),
        "min_seconds": min(samples),
    }


def main(argv: list[str] | None = None) -> int:
    """Run the timed re-run and print the JSON record."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project06", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args(argv)
    root = args.project06
    sys.path.insert(0, str(root / "src"))

    from multiagent_platform.corpus import load_corpus
    from multiagent_platform.evals.runner import summarize
    from multiagent_platform.evals.tasks import load_tasks

    tasks = {task.id: task for task in load_tasks(root / "evals" / "tasks.jsonl")}
    notes = load_corpus(root / "data" / "corpus")
    notes_by_id = {note.note_id: note for note in notes}
    records: list[dict[str, Any]] = []
    for session in SESSIONS:
        path = root / "evals" / "results" / session / "runs.jsonl"
        records += [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    # Warm-up pass doubles as the correctness verification.
    success_matches, label_matches = one_scoring_pass(records, tasks, notes_by_id)
    summarize(records)

    scoring_samples = []
    for _ in range(args.repeats):
        started = time.perf_counter()
        one_scoring_pass(records, tasks, notes_by_id)
        scoring_samples.append(time.perf_counter() - started)
    summarize_samples = []
    for _ in range(args.repeats):
        started = time.perf_counter()
        summarize(records)
        summarize_samples.append(time.perf_counter() - started)

    scoring = timing_stats(scoring_samples)
    summarizing = timing_stats(summarize_samples)
    n = len(records)
    combined_median = scoring["median_seconds"] + summarizing["median_seconds"]
    record = {
        "what": (
            "project 06 deterministic scorer re-run "
            "(score_run + classify_failure + runner.summarize)"
        ),
        "project06_sessions": list(SESSIONS),
        "runs_rescored": n,
        "verification": {
            "scores_success_reproduced": success_matches,
            "failure_labels_reproduced": label_matches,
            "of_runs": n,
        },
        "repeats": args.repeats,
        "scoring_pass": {
            **scoring,
            "samples_seconds": scoring_samples,
            "median_ms_per_run": 1000 * scoring["median_seconds"] / n,
        },
        "summarize_pass": {
            **summarizing,
            "samples_seconds": summarize_samples,
            "median_ms_per_run": 1000 * summarizing["median_seconds"] / n,
        },
        "combined_median_ms_per_run": 1000 * combined_median / n,
        "combined_median_seconds_per_160_runs": combined_median,
        "model_tokens": 0,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
    }
    print(json.dumps(record, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
