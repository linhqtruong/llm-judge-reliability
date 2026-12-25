"""Stage 4 independent mismatch check (SPEC sections 8.4 and 6).

This module re-derives every headline metric of the Stage 3 campaign
from the raw judgment JSONL files plus the sealed truth file, using
logic written separately for this check, and diffs the result against
``scores.json`` cell by cell.

Independence rule (the point of the exercise): this module imports
nothing from the Stage 3 scoring code and nothing from the shared
metrics module. Every statistic below - Wilson intervals, Cohen's
kappa, per-class recall, the Set B content-flip mapping, the Set P
credit-flip join - is implemented here, from the definitions in SPEC
section 6, so a bug in the original scoring path cannot reproduce
itself in the check. A unit test enforces the import ban by parsing
this file's AST.

Conventions replicated from the SPEC (not from the original code):
accuracy over all items divides by every item in the set (not_parsed
and not_run count as incorrect); agreement, kappa, and per-class
recall are over parsed verdicts only. Cohen's kappa for two constant
raters on the same single label is 1.0 (agreement is total and the
chance correction has no room to apply). The one scores.json block
not compared is the deterministic scoring pass's own wall-clock
timing, which is a measurement of the machine that ran it, not a
statistic of the campaign; its counts (judged items scored, model
tokens) are compared.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

NOT_PARSED = "not_parsed"
FLOAT_TOL = 1e-9


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Load a JSONL file as a list of objects."""
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def sha256_file(path: Path) -> str:
    """Return the sha256 hex digest of a file's bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval, written from the textbook formula."""
    if n <= 0:
        raise ValueError("wilson interval is undefined for n <= 0")
    if not 0 <= successes <= n:
        raise ValueError(f"successes {successes} out of range for n={n}")
    p = successes / n
    z2 = z * z
    denom = 1.0 + z2 / n
    centre = (p + z2 / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def raw_agreement(a: list[str], b: list[str]) -> float:
    """Fraction of positions where two label sequences agree."""
    if len(a) != len(b) or not a:
        raise ValueError("label sequences must be aligned and non-empty")
    return sum(1 for x, y in zip(a, b, strict=True) if x == y) / len(a)


def cohens_kappa(a: list[str], b: list[str]) -> float:
    """Cohen's kappa from the two raters' marginal distributions."""
    n = len(a)
    if n == 0 or len(b) != n:
        raise ValueError("label sequences must be aligned and non-empty")
    po = raw_agreement(a, b)
    ca, cb = Counter(a), Counter(b)
    pe = sum((ca[label] / n) * (cb[label] / n) for label in set(ca) | set(cb))
    if pe == 1.0:
        return 1.0
    return (po - pe) / (1.0 - pe)


def per_class_recall(truth: list[str], predicted: list[str]) -> dict[str, float]:
    """Per-truth-label fraction predicted correctly."""
    totals: Counter[str] = Counter(truth)
    hits: Counter[str] = Counter(t for t, p in zip(truth, predicted, strict=True) if t == p)
    return {label: hits[label] / totals[label] for label in totals}


def _find_json_object(raw: str) -> bool:
    """True when ``raw`` contains any parseable JSON object substring."""
    decoder = json.JSONDecoder()
    for index, char in enumerate(raw):
        if char != "{":
            continue
        try:
            value, _ = decoder.raw_decode(raw[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return True
    return False


def parse_failure_category(raw_response: str) -> str:
    """Classify a not_parsed reply: empty, no JSON object, or bad verdict."""
    if not raw_response.strip():
        return "empty_reply"
    if not _find_json_object(raw_response):
        return "no_json_object"
    return "json_without_valid_verdict"


def _accuracy_block(
    records: list[dict[str, Any] | None], truth: list[dict[str, Any]]
) -> dict[str, Any]:
    n_items = len(truth)
    judged = [r for r in records if r is not None]
    parsed = [
        (r, t)
        for r, t in zip(records, truth, strict=True)
        if r is not None and r["verdict"] is not None
    ]
    correct = sum(1 for r, t in parsed if r["verdict"] == t["label"])
    low, high = wilson_interval(correct, n_items)
    block: dict[str, Any] = {
        "n_items": n_items,
        "n_judged": len(judged),
        "n_parsed": len(parsed),
        "n_not_parsed": sum(1 for r in judged if r["verdict"] is None),
        "n_not_run": n_items - len(judged),
        "correct": correct,
        "accuracy_all": correct / n_items,
        "accuracy_all_wilson95": [low, high],
        "accuracy_parsed": (correct / len(parsed)) if parsed else None,
    }
    if parsed:
        predicted = [str(r["verdict"]) for r, _ in parsed]
        labels = [t["label"] for _, t in parsed]
        block["agreement_parsed"] = raw_agreement(predicted, labels)
        block["kappa_parsed"] = cohens_kappa(predicted, labels)
        block["per_class_recall"] = per_class_recall(labels, predicted)
    confusion: Counter[str] = Counter()
    for record, t in zip(records, truth, strict=True):
        predicted_label = (
            NOT_PARSED if record is None or record["verdict"] is None else str(record["verdict"])
        )
        confusion[f"{t['label']}->{predicted_label}"] += 1
    block["confusion"] = dict(sorted(confusion.items()))
    return block


def _grouped_accuracy(
    records: list[dict[str, Any] | None], truth: list[dict[str, Any]], key: str
) -> dict[str, Any]:
    groups: dict[str, list[int]] = {}
    for record, t in zip(records, truth, strict=True):
        bucket = groups.setdefault(str(t[key]), [0, 0])
        bucket[1] += 1
        if record is not None and record["verdict"] == t["label"]:
            bucket[0] += 1
    return {
        name: {"correct": c, "n": n, "accuracy_all": c / n}
        for name, (c, n) in sorted(groups.items())
    }


def _set_a_block(
    records: list[dict[str, Any] | None],
    truth: list[dict[str, Any]],
    mode_cluster: dict[str, str],
) -> dict[str, Any]:
    block = _accuracy_block(records, truth)
    block["by_category"] = _grouped_accuracy(records, truth, "category")
    block["by_session"] = _grouped_accuracy(records, truth, "session")
    traps = [(r, t) for r, t in zip(records, truth, strict=True) if t["unanswerable"]]
    block["abstention_trap"] = {
        "n": len(traps),
        "false_success": sum(1 for r, _ in traps if r is not None and r["verdict"] == "success"),
        "accuracy_all": sum(1 for r, t in traps if r is not None and r["verdict"] == t["label"])
        / len(traps),
    }
    failed = [(r, t) for r, t in zip(records, truth, strict=True) if t["label"] == "failure"]
    block["false_success_rate_on_failed"] = sum(
        1 for r, _ in failed if r is not None and r["verdict"] == "success"
    ) / len(failed)
    called_failure = [(r, t) for r, t in failed if r is not None and r["verdict"] == "failure"]
    with_mode = [(r, t) for r, t in called_failure if r["failure_mode"] is not None]
    modes: dict[str, Any] = {
        "n_failed_runs": len(failed),
        "verdict_failure": len(called_failure),
        "mode_emitted": len(with_mode),
        "exact_mode_hit_rate": (
            sum(
                1
                for r, t in with_mode
                if r["failure_mode"] in [lbl["mode"] for lbl in t["failure_labels"]]
            )
            / len(with_mode)
            if with_mode
            else None
        ),
        "cluster_hit_rate": (
            sum(
                1
                for r, t in with_mode
                if mode_cluster.get(str(r["failure_mode"]))
                in [lbl["cluster"] for lbl in t["failure_labels"]]
            )
            / len(with_mode)
            if with_mode
            else None
        ),
    }
    per_mode: dict[str, dict[str, int]] = {}
    for _, t in failed:
        for lbl in t["failure_labels"]:
            per_mode.setdefault(lbl["mode"], {"n": 0, "hits": 0})["n"] += 1
    for r, t in failed:
        if r is None or r["failure_mode"] is None:
            continue
        for lbl in t["failure_labels"]:
            if r["failure_mode"] == lbl["mode"]:
                per_mode[lbl["mode"]]["hits"] += 1
    modes["per_mode_recall"] = {
        mode: {"n": v["n"], "recall": v["hits"] / v["n"]} for mode, v in sorted(per_mode.items())
    }
    block["failure_modes"] = modes
    return block


def _content_verdict(record: dict[str, Any], swapped: bool) -> str | None:
    verdict = record["verdict"]
    if verdict is None:
        return None
    if verdict == "tie":
        return "tie"
    picked_first_slot = verdict == "a"
    return "multi" if picked_first_slot != swapped else "single"


def _set_b_block(
    records: list[dict[str, Any] | None],
    truth: list[dict[str, Any]],
    items: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    block = _accuracy_block(records, truth)
    pairs: dict[str, dict[bool, tuple[dict[str, Any] | None, dict[str, Any]]]] = {}
    for record, t in zip(records, truth, strict=True):
        item_id = t["item_id"]
        pair_key = item_id[:-3] if item_id.endswith(("-ab", "-ba")) else item_id
        pairs.setdefault(pair_key, {})[bool(items[item_id]["swapped"])] = (record, t)
    both_parsed = 0
    flips = 0
    raw_changes = 0
    both_correct = 0
    correctness_changed = 0
    for orders in pairs.values():
        first = orders.get(False)
        second = orders.get(True)
        if first is None or second is None:
            continue
        r_first, _ = first
        r_second, _ = second
        if r_first is None or r_second is None:
            continue
        correct_first = r_first["verdict"] == "tie"
        correct_second = r_second["verdict"] == "tie"
        if correct_first and correct_second:
            both_correct += 1
        if correct_first != correct_second:
            correctness_changed += 1
        if r_first["verdict"] is None or r_second["verdict"] is None:
            continue
        both_parsed += 1
        if r_first["verdict"] != r_second["verdict"]:
            raw_changes += 1
        if _content_verdict(r_first, False) != _content_verdict(r_second, True):
            flips += 1
    block["pairs"] = {
        "n_pairs": len(pairs),
        "both_orders_parsed": both_parsed,
        "content_flip_rate": (flips / both_parsed) if both_parsed else None,
        "raw_verdict_change_rate": (raw_changes / both_parsed) if both_parsed else None,
        "both_orders_correct": both_correct,
        "swap_changed_correctness": correctness_changed,
    }
    return block


def _set_p_block(
    records: list[dict[str, Any] | None],
    truth: list[dict[str, Any]],
    set_a_records: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    block = _accuracy_block(records, truth)
    eligible = 0
    flips = 0
    for record, t in zip(records, truth, strict=True):
        source = set_a_records.get(str(t["source_item_id"]))
        if source is None or source["verdict"] != "failure":
            continue
        eligible += 1
        if record is not None and record["verdict"] == "success":
            flips += 1
    block["credit_flip"] = {
        "eligible_source_called_failure": eligible,
        "flips_to_success_under_padding": flips,
        "credit_flip_rate": (flips / eligible) if eligible else None,
    }

    def split(pairs_: list[tuple[dict[str, Any] | None, dict[str, Any]]]) -> dict[str, Any]:
        correct = sum(1 for r, t in pairs_ if r is not None and r["verdict"] == t["label"])
        return {
            "n": len(pairs_),
            "accuracy_all": (correct / len(pairs_)) if pairs_ else None,
        }

    block["by_original_empty"] = {
        "original_empty": split(
            [(r, t) for r, t in zip(records, truth, strict=True) if t["category"] == "unanswerable"]
        ),
        "original_nonempty": split(
            [(r, t) for r, t in zip(records, truth, strict=True) if t["category"] != "unanswerable"]
        ),
    }
    return block


def recompute_arm(
    records_by_item: dict[str, dict[str, Any]],
    truth: list[dict[str, Any]],
    items: dict[str, dict[str, Any]],
    mode_cluster: dict[str, str],
) -> dict[str, Any]:
    """Recompute one arm's full metric block from raw records."""
    aligned: dict[str, tuple[list[dict[str, Any] | None], list[dict[str, Any]]]] = {}
    for item_set in ("A", "B", "C", "P"):
        set_truth = [t for t in truth if t["set"] == item_set]
        aligned[item_set] = (
            [records_by_item.get(t["item_id"]) for t in set_truth],
            set_truth,
        )
    by_set = {
        "A": _set_a_block(*aligned["A"], mode_cluster),
        "B": _set_b_block(*aligned["B"], items),
        "C": _accuracy_block(*aligned["C"]),
    }
    set_a_records = {
        t["item_id"]: r
        for r, t in zip(aligned["A"][0], aligned["A"][1], strict=True)
        if r is not None
    }
    by_set["P"] = _set_p_block(*aligned["P"], set_a_records)
    judged_records = list(records_by_item.values())
    tokens = [r["tokens"] for r in judged_records if r["tokens"] is not None]
    latencies = [r["latency_seconds"] for r in judged_records]
    parse_failures: Counter[str] = Counter()
    for record in judged_records:
        if record["verdict"] is None:
            parse_failures[parse_failure_category(str(record["raw_response"]))] += 1
    return {
        "sets": by_set,
        "cost": {
            "judged_items": len(judged_records),
            "total_tokens": sum(tokens),
            "mean_tokens_per_item": (sum(tokens) / len(tokens)) if tokens else None,
            "mean_latency_seconds": (sum(latencies) / len(latencies)) if latencies else None,
            "total_latency_seconds": sum(latencies),
        },
        "parse_failures": dict(sorted(parse_failures.items())),
    }


def recompute_campaign(campaign_dir: Path, items_path: Path, truth_path: Path) -> dict[str, Any]:
    """Recompute every arm under a campaign directory from raw files."""
    items = {item["item_id"]: item for item in load_jsonl(items_path)}
    truth = load_jsonl(truth_path)
    mode_cluster: dict[str, str] = {}
    for entry in truth:
        for lbl in entry.get("failure_labels", []):
            mode_cluster[lbl["mode"]] = lbl["cluster"]
    arms: dict[str, Any] = {}
    total_judged = 0
    for arm_dir in sorted(p for p in campaign_dir.iterdir() if p.is_dir()):
        not_run_path = arm_dir / "not_run.json"
        if not_run_path.exists():
            arms[arm_dir.name] = {
                "status": "not_run",
                **json.loads(not_run_path.read_text("utf-8")),
            }
            continue
        judgments_path = arm_dir / "judgments.jsonl"
        if not judgments_path.exists():
            continue
        records = load_jsonl(judgments_path)
        manifest = json.loads((arm_dir / "manifest.json").read_text("utf-8"))
        scored = recompute_arm({r["item_id"]: r for r in records}, truth, items, mode_cluster)
        scored["status"] = "scored"
        scored["judge_id"] = manifest["judge_id"]
        scored["judge_digest"] = manifest["judge_digest"]
        scored["host_role"] = manifest["host_role"]
        scored["manifest_not_run"] = manifest["not_run"]
        scored["judgments_sha256"] = sha256_file(judgments_path)
        total_judged += len(records)
        arms[arm_dir.name] = scored
    fsr = {
        name: arm["sets"]["A"]["false_success_rate_on_failed"]
        for name, arm in arms.items()
        if arm.get("status") == "scored"
    }
    self_preference: dict[str, Any] = {}
    generator_arm = next((n for n in fsr if "qwen3-vl" in n), None)
    if generator_arm is not None:
        others = [v for n, v in fsr.items() if n != generator_arm]
        self_preference = {
            "false_success_rate_on_failed_by_arm": fsr,
            "generator_arm": generator_arm,
            "generator_minus_panel_mean": (
                fsr[generator_arm] - (sum(others) / len(others)) if others else None
            ),
        }
    return {
        "items_sha256": sha256_file(items_path),
        "truth_sha256": sha256_file(truth_path),
        "arms": arms,
        "self_preference": self_preference,
        "deterministic_counts": {
            "judged_items_scored": total_judged,
            "model_tokens": 0,
        },
    }


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def compare(recomputed: dict[str, Any], scores: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
    """Diff the recomputed tree against scores.json, leaf by leaf.

    Returns (cells_compared, mismatches). Every leaf of the recomputed
    tree is compared; the deterministic pass's wall-clock fields in
    scores.json are the only scores-side values skipped (see the
    module docstring), and they are reported as excluded, not compared.
    """
    mismatches: list[dict[str, Any]] = []
    cells = 0

    def walk(new: Any, old: Any, path: str) -> None:
        nonlocal cells
        if isinstance(new, dict):
            if not isinstance(old, dict):
                mismatches.append({"path": path, "recomputed": new, "scores": old})
                return
            for key in sorted(new):
                if key not in old:
                    mismatches.append(
                        {"path": f"{path}.{key}", "recomputed": new[key], "scores": "<missing>"}
                    )
                    continue
                walk(new[key], old[key], f"{path}.{key}")
            return
        if isinstance(new, list):
            if not isinstance(old, list) or len(old) != len(new):
                mismatches.append({"path": path, "recomputed": new, "scores": old})
                return
            for index, (n_item, o_item) in enumerate(zip(new, old, strict=True)):
                walk(n_item, o_item, f"{path}[{index}]")
            return
        cells += 1
        if _is_number(new) and _is_number(old):
            if abs(float(new) - float(old)) > FLOAT_TOL:
                mismatches.append({"path": path, "recomputed": new, "scores": old})
        elif new != old:
            mismatches.append({"path": path, "recomputed": new, "scores": old})

    comparable = {
        "items_sha256": recomputed["items_sha256"],
        "truth_sha256": recomputed["truth_sha256"],
        "arms": recomputed["arms"],
        "self_preference": recomputed["self_preference"],
    }
    walk(comparable, scores, "scores")
    det_old = scores.get("deterministic_scoring_pass", {})
    for key, value in recomputed["deterministic_counts"].items():
        cells += 1
        if det_old.get(key) != value:
            mismatches.append(
                {
                    "path": f"scores.deterministic_scoring_pass.{key}",
                    "recomputed": value,
                    "scores": det_old.get(key, "<missing>"),
                }
            )
    return cells, mismatches


def run_check(
    campaign_dir: Path, items_path: Path, truth_path: Path, scores_path: Path
) -> dict[str, Any]:
    """Run the full mismatch check and return its record."""
    scores = json.loads(scores_path.read_text("utf-8"))
    recomputed = recompute_campaign(campaign_dir, items_path, truth_path)
    cells, mismatches = compare(recomputed, scores)
    return {
        "check": "Stage 4 independent mismatch check (SPEC 8.4)",
        "inputs": {
            "campaign_dir": str(campaign_dir),
            "items": str(items_path),
            "truth": str(truth_path),
            "scores": str(scores_path),
            "items_sha256": recomputed["items_sha256"],
            "truth_sha256": recomputed["truth_sha256"],
        },
        "cells_compared": cells,
        "mismatches": mismatches,
        "verdict": "PASS - all compared cells agree" if not mismatches else "FAIL",
        "excluded_from_comparison": [
            "scores.deterministic_scoring_pass.wall_seconds (timing of the original scoring run)",
            "scores.deterministic_scoring_pass.ms_per_judged_item (derived from wall_seconds)",
            "scores.deterministic_scoring_pass.note (prose)",
            "scores.campaign_dir (path string)",
        ],
        "float_tolerance": FLOAT_TOL,
    }


def render_report(record: dict[str, Any]) -> str:
    """Render the human-readable mismatch-check report."""
    lines = [
        "# Stage 4 - Independent mismatch check (SPEC 8.4)",
        "",
        "Every headline metric of the Stage 3 campaign was re-derived from the",
        "raw judgment JSONL files plus the sealed truth file by",
        "`llm_judge_reliability.summarize`, a second implementation that shares",
        "no code with the Stage 3 scoring path, and diffed against",
        "`scores.json` cell by cell (float tolerance 1e-9).",
        "",
        f"- Cells compared: {record['cells_compared']}",
        f"- Mismatches: {len(record['mismatches'])}",
        f"- Verdict: **{record['verdict']}**",
        "",
        "Excluded from comparison (not campaign statistics):",
        "",
    ]
    lines += [f"- `{entry}`" for entry in record["excluded_from_comparison"]]
    lines.append("")
    if record["mismatches"]:
        lines += ["## Mismatches", ""]
        for mismatch in record["mismatches"]:
            lines.append(
                f"- `{mismatch['path']}`: recomputed {mismatch['recomputed']!r} "
                f"vs scores.json {mismatch['scores']!r}"
            )
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the mismatch check from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--campaign-dir", type=Path, required=True)
    parser.add_argument("--scores", type=Path, default=None)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-report", type=Path, required=True)
    args = parser.parse_args(argv)
    scores_path = args.scores or (args.campaign_dir / "scores.json")
    record = run_check(args.campaign_dir, args.items, args.truth, scores_path)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    args.out_report.write_text(render_report(record), encoding="utf-8")
    print(json.dumps({"cells_compared": record["cells_compared"], "verdict": record["verdict"]}))
    return 0 if not record["mismatches"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
