"""Driver for the deterministic-scorer cost re-run (Stage 4, SPEC 8.4).

Locates the sibling project 06 checkout and its venv interpreter,
runs :mod:`llm_judge_reliability.deterministic_cost_worker` under that
interpreter (project 09's own environment deliberately carries none
of project 06's dependencies), and writes the timing record as JSON
plus a short Markdown summary. The worker's output is the measured
cost of the deterministic reference that the campaign's cost
comparison (SPEC section 6, RQ4) rests on.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

PROJECT09_ROOT = Path(__file__).resolve().parents[2]
WORKER = Path(__file__).resolve().with_name("deterministic_cost_worker.py")


def default_project06() -> Path:
    """Return the sibling project 06 checkout path."""
    return PROJECT09_ROOT.parent / "06-multi-agent-platform-hardened"


def run_rerun(project06: Path, repeats: int = 5) -> dict[str, Any]:
    """Run the worker under project 06's interpreter; return its record.

    Raises:
        FileNotFoundError: If project 06's venv interpreter is missing.
        RuntimeError: If the worker exits non-zero.
    """
    interpreter = project06 / ".venv" / "bin" / "python"
    if not interpreter.is_file():
        raise FileNotFoundError(
            f"project 06 interpreter not found at {interpreter}; "
            "the cost re-run needs project 06's own environment"
        )
    proc = subprocess.run(
        [
            str(interpreter),
            str(WORKER),
            "--project06",
            str(project06),
            "--repeats",
            str(repeats),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"deterministic cost worker failed: {proc.stderr.strip()}")
    record: dict[str, Any] = json.loads(proc.stdout)
    record["project06_path"] = str(project06)
    record["interpreter"] = str(interpreter)
    return record


def render_markdown(record: dict[str, Any]) -> str:
    """Render the short human-readable cost summary."""
    verification = record["verification"]
    return "\n".join(
        [
            "# Stage 4 - Deterministic scorer cost re-run (SPEC 8.4)",
            "",
            "Project 06's deterministic scorers (`score_run` + the MAST",
            "`classify_failure` classifier, plus the runner's `summarize`",
            "aggregation) were re-run over the 160 saved real-session runs",
            "that project 09's Set A/B/P items were built from, timed with",
            f"{record['repeats']} repeats after one warm-up/verification pass,",
            "under project 06's own interpreter on the Mac M1.",
            "",
            f"- Runs re-scored: {record['runs_rescored']}",
            f"- Saved `scores.success` reproduced: "
            f"{verification['scores_success_reproduced']}/{verification['of_runs']}",
            f"- Saved failure labels reproduced: "
            f"{verification['failure_labels_reproduced']}/{verification['of_runs']}",
            f"- Scoring pass: median {record['scoring_pass']['median_seconds']:.4f}s "
            f"({record['scoring_pass']['median_ms_per_run']:.3f} ms/run)",
            f"- Summarize pass: median {record['summarize_pass']['median_seconds']:.4f}s "
            f"({record['summarize_pass']['median_ms_per_run']:.3f} ms/run)",
            f"- **Combined deterministic cost: "
            f"{record['combined_median_ms_per_run']:.3f} ms per judged item, "
            f"0 model tokens**",
            "",
            "Against the judges' measured costs (see the RESULTS headline",
            "table: ~660-675 tokens per item and mean latencies from 0.13s to",
            "27.6s per item), the deterministic reference costs orders of",
            "magnitude less wall time per item and no tokens at all. Its",
            "labels are the sealed truth, so its agreement with itself is",
            "1.0 by construction; the cost figure is the measured quantity.",
            "",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    """Run the re-run and write its JSON + Markdown records."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project06", type=Path, default=default_project06())
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-report", type=Path, required=True)
    args = parser.parse_args(argv)
    record = run_rerun(args.project06, args.repeats)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    args.out_report.write_text(render_markdown(record), encoding="utf-8")
    print(
        json.dumps(
            {
                "runs_rescored": record["runs_rescored"],
                "combined_median_ms_per_run": record["combined_median_ms_per_run"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
