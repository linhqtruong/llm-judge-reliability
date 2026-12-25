"""Build the F1-F6 figure-data CSVs from the saved campaign data.

Sources (all committed campaign artifacts, SPEC section 7):
- ``results/campaign/v1/scores.json`` - Stage 3 script-computed scores
  (independently re-verified in Stage 4: 404 cells, 0 mismatches).
- ``results/campaign/v1/<arm>/judgments.jsonl`` - raw judgments, for
  the quantities scores.json does not carry (judge x judge agreement,
  the failure-mode cluster confusion).
- ``results/items/v1/sealed_truth.jsonl`` + ``public_items.jsonl``.
- ``results/campaign/v1/stage4/deterministic_cost.json`` - the timed
  06-scorer re-run (Stage 4).

Outputs: one CSV per figure under ``figures/data/`` plus
``figure_data.json`` with the provenance and the notes the figure
captions rely on. Nothing here calls a model.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from llm_judge_reliability.metrics import agreement_rate, cohens_kappa  # noqa: E402

CAMPAIGN = ROOT / "results" / "campaign" / "v1"
ITEMS = ROOT / "results" / "items" / "v1"
DATA = Path(__file__).resolve().parent / "data"

ARM_ORDER = [
    "qwen3-vl-8b-rtx5080",
    "qwen3-coder-30b-rtx5080",
    "llama3.3-70b-mac-m2",
]
MODE_CLUSTER = {
    "disobedience_to_task_specification": "specification_issues",
    "step_repetition": "specification_issues",
    "unawareness_of_termination_conditions": "specification_issues",
    "ignored_other_agents_input": "inter_agent_misalignment",
    "incorrect_verification": "task_verification_failures",
    "no_or_incomplete_verification": "task_verification_failures",
    "premature_termination": "task_verification_failures",
    "tool_or_model_failure": "infrastructure",
}
CLUSTERS = [
    "infrastructure",
    "specification_issues",
    "inter_agent_misalignment",
    "task_verification_failures",
]
PREDICTED_BUCKETS = CLUSTERS + ["called_success", "failure_no_mode"]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def write_csv(name: str, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with open(DATA / name, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    scores = json.loads((CAMPAIGN / "scores.json").read_text("utf-8"))
    truth = {r["item_id"]: r for r in load_jsonl(ITEMS / "sealed_truth.jsonl")}
    det_cost = json.loads((CAMPAIGN / "stage4" / "deterministic_cost.json").read_text("utf-8"))
    judgments: dict[str, dict[str, dict[str, Any]]] = {}
    for arm in ARM_ORDER:
        judgments[arm] = {r["item_id"]: r for r in load_jsonl(CAMPAIGN / arm / "judgments.jsonl")}
    judge_of = {arm: scores["arms"][arm]["judge_id"] for arm in ARM_ORDER}

    # ---- F1: accuracy per judge per set (A/B/C), Wilson intervals.
    f1 = []
    for arm in ARM_ORDER:
        for item_set in ("A", "B", "C"):
            block = scores["arms"][arm]["sets"][item_set]
            low, high = block["accuracy_all_wilson95"]
            f1.append(
                {
                    "judge": judge_of[arm],
                    "arm": arm,
                    "set": item_set,
                    "accuracy": block["accuracy_all"],
                    "wilson_low": low,
                    "wilson_high": high,
                    "correct": block["correct"],
                    "n": block["n_items"],
                }
            )
    write_csv(
        "fig1_accuracy.csv",
        ["judge", "arm", "set", "accuracy", "wilson_low", "wilson_high", "correct", "n"],
        f1,
    )

    # ---- F2: agreement matrix on Set A (n=160), judges + scorer.
    set_a_ids = [tid for tid, t in truth.items() if t["set"] == "A"]
    set_a_ids.sort()
    raters: dict[str, list[str]] = {
        "deterministic scorer": [truth[tid]["label"] for tid in set_a_ids]
    }
    for arm in ARM_ORDER:
        raters[judge_of[arm]] = [str(judgments[arm][tid]["verdict"]) for tid in set_a_ids]
    f2 = []
    for rater_a, labels_a in raters.items():
        for rater_b, labels_b in raters.items():
            f2.append(
                {
                    "rater_a": rater_a,
                    "rater_b": rater_b,
                    "kappa": cohens_kappa(labels_a, labels_b),
                    "raw_agreement": agreement_rate(labels_a, labels_b),
                    "n": len(set_a_ids),
                }
            )
    write_csv("fig2_agreement.csv", ["rater_a", "rater_b", "kappa", "raw_agreement", "n"], f2)

    # ---- F3: bias rates per judge.
    f3 = []
    sp = scores["self_preference"]
    for arm in ARM_ORDER:
        arm_scores = scores["arms"][arm]
        f3.append(
            {
                "judge": judge_of[arm],
                "metric": "position_flip_rate",
                "value": arm_scores["sets"]["B"]["pairs"]["content_flip_rate"],
                "n": arm_scores["sets"]["B"]["pairs"]["both_orders_parsed"],
                "note": "Set B pairs, content preference change under order swap",
            }
        )
        f3.append(
            {
                "judge": judge_of[arm],
                "metric": "padding_credit_flip_rate",
                "value": arm_scores["sets"]["P"]["credit_flip"]["credit_flip_rate"],
                "n": arm_scores["sets"]["P"]["credit_flip"]["eligible_source_called_failure"],
                "note": "Set P: source called failure, padded called success",
            }
        )
        f3.append(
            {
                "judge": judge_of[arm],
                "metric": "false_success_rate_on_failed",
                "value": arm_scores["sets"]["A"]["false_success_rate_on_failed"],
                "n": arm_scores["sets"]["A"]["failure_modes"]["n_failed_runs"],
                "note": "Set A scorer-failed runs called success (leniency)",
            }
        )
        f3.append(
            {
                "judge": judge_of[arm],
                "metric": "tied_truth_verbosity_preference",
                "value": "",
                "n": 0,
                "note": "EMPTY STRATUM in v1: max length ratio 1.039 < 1.5 rule (SPEC 5.4 amendment); no bar is drawn - absence is the finding, not zero",
            }
        )
    f3.append(
        {
            "judge": judge_of[ARM_ORDER[0]],
            "metric": "self_preference_gap",
            "value": sp["generator_minus_panel_mean"],
            "n": sp["false_success_rate_on_failed_by_arm"] and 40,
            "note": "generator-judge false-success rate minus panel mean, Set A failed runs",
        }
    )
    write_csv("fig3_bias.csv", ["judge", "metric", "value", "n", "note"], f3)

    # ---- F4: failure-mode confusion, cluster-collapsed, per judge.
    # Run-level over the 40 scorer-failed Set A runs. Truth cluster =
    # the run's FIRST saved failure label (4 of 40 runs carry a second
    # label; the any-match hit rates in RESULTS use all labels - the
    # confusion needs one row per run). Predicted bucket = cluster of
    # the judge's emitted mode, or called_success / failure_no_mode.
    failed_a = [
        truth[tid]
        for tid in set_a_ids
        if truth[tid]["label"] == "failure" and truth[tid]["failure_labels"]
    ]
    f4 = []
    for arm in ARM_ORDER:
        counts: Counter[tuple[str, str]] = Counter()
        for t in failed_a:
            record = judgments[arm][t["item_id"]]
            truth_cluster = t["failure_labels"][0]["cluster"]
            if record["verdict"] != "failure":
                bucket = "called_success"
            elif record["failure_mode"] is None:
                bucket = "failure_no_mode"
            else:
                bucket = MODE_CLUSTER[str(record["failure_mode"])]
            counts[(truth_cluster, bucket)] += 1
        for truth_cluster in CLUSTERS:
            if not any(c[0] == truth_cluster for c in counts):
                continue
            for bucket in PREDICTED_BUCKETS:
                f4.append(
                    {
                        "judge": judge_of[arm],
                        "truth_cluster": truth_cluster,
                        "predicted_bucket": bucket,
                        "count": counts.get((truth_cluster, bucket), 0),
                    }
                )
    write_csv(
        "fig4_confusion.csv",
        ["judge", "truth_cluster", "predicted_bucket", "count"],
        f4,
    )

    # ---- F5: cost-accuracy plane.
    f5 = []
    for arm in ARM_ORDER:
        arm_scores = scores["arms"][arm]
        f5.append(
            {
                "judge": judge_of[arm],
                "tokens_per_item": arm_scores["cost"]["mean_tokens_per_item"],
                "latency_s_per_item": arm_scores["cost"]["mean_latency_seconds"],
                "set_a_accuracy": arm_scores["sets"]["A"]["accuracy_all"],
                "set_c_accuracy": arm_scores["sets"]["C"]["accuracy_all"],
            }
        )
    f5.append(
        {
            "judge": "deterministic scorer",
            "tokens_per_item": 0,
            "latency_s_per_item": det_cost["combined_median_ms_per_run"] / 1000.0,
            "set_a_accuracy": 1.0,
            "set_c_accuracy": 1.0,
        }
    )
    write_csv(
        "fig5_cost.csv",
        ["judge", "tokens_per_item", "latency_s_per_item", "set_a_accuracy", "set_c_accuracy"],
        f5,
    )

    # ---- F6: per-stratum accuracy small multiples.
    f6 = []
    tier_n = Counter(t["label"] for t in truth.values() if t["set"] == "C")
    for arm in ARM_ORDER:
        arm_scores = scores["arms"][arm]
        for category, block in sorted(arm_scores["sets"]["A"]["by_category"].items()):
            f6.append(
                {
                    "panel": "A_category",
                    "judge": judge_of[arm],
                    "stratum": category,
                    "value": block["accuracy_all"],
                    "n": block["n"],
                }
            )
        for tier, recall in sorted(arm_scores["sets"]["C"]["per_class_recall"].items()):
            f6.append(
                {
                    "panel": "C_tier_recall",
                    "judge": judge_of[arm],
                    "stratum": tier,
                    "value": recall,
                    "n": tier_n[tier],
                }
            )
    write_csv("fig6_strata.csv", ["panel", "judge", "stratum", "value", "n"], f6)

    meta = {
        "sources": {
            "scores_json_sha256_note": "Stage 4 mismatch check: 404 cells, 0 mismatches (results/campaign/v1/stage4/mismatch_check.json)",
            "deterministic_cost": det_cost["combined_median_ms_per_run"],
        },
        "judge_order": [judge_of[arm] for arm in ARM_ORDER],
        "set_a_n": len(set_a_ids),
        "failed_a_runs": len(failed_a),
        "failure_label_instances": sum(len(t["failure_labels"]) for t in failed_a),
    }
    (DATA / "figure_data.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                name: len(rows_)
                for name, rows_ in [
                    ("fig1", f1),
                    ("fig2", f2),
                    ("fig3", f3),
                    ("fig4", f4),
                    ("fig5", f5),
                    ("fig6", f6),
                ]
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
