"""F4 - Failure-mode confusion, cluster-collapsed, per judge.

Rows within each panel: the deterministic classifier's cluster for
each scorer-failed Set A run (first saved label; 40 runs, 44 label
instances). Columns: the cluster of the mode the judge assigned,
plus 'called success' (the judge never reached the mode question)
and 'failure, no mode'. Panels are stacked vertically so all three
judges share one column axis. Data: data/fig4_confusion.csv.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt  # noqa: E402
from common import JUDGE_ORDER, JUDGE_SHORT, rows, save_chart  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from style import ATTACK, INK, WHITE  # noqa: E402

BUCKETS = [
    "infrastructure",
    "specification_issues",
    "task_verification_failures",
    "inter_agent_misalignment",
    "called_success",
    "failure_no_mode",
]
BUCKET_LABELS = [
    "infrastructure",
    "specification",
    "verification",
    "inter-agent",
    "called success",
    "failure, no mode",
]
CLUSTER_SHORT = {
    "infrastructure": "infrastructure",
    "specification_issues": "specification",
    "task_verification_failures": "verification",
    "inter_agent_misalignment": "inter-agent",
}


def main():
    data = rows("fig4_confusion.csv")
    clusters = []
    for r in data:
        if r["truth_cluster"] not in clusters:
            clusters.append(r["truth_cluster"])
    cmap = LinearSegmentedColormap.from_list("house_red", [WHITE, "#E8CFCB", ATTACK])
    fig, axes = plt.subplots(3, 1, figsize=(7.0, 4.3), sharex=True)
    fig.subplots_adjust(left=0.115, right=0.99, top=0.865, bottom=0.115, hspace=0.42)
    for ax, judge in zip(axes, JUDGE_ORDER, strict=True):
        m = np.zeros((len(clusters), len(BUCKETS)))
        for r in data:
            if r["judge"] == judge:
                m[clusters.index(r["truth_cluster"]), BUCKETS.index(r["predicted_bucket"])] = int(
                    r["count"]
                )
        ax.imshow(m, cmap=cmap, vmin=0, vmax=30, aspect="auto")
        for i in range(len(clusters)):
            for j in range(len(BUCKETS)):
                if m[i, j] > 0:
                    ax.text(
                        j,
                        i,
                        f"{int(m[i, j])}",
                        ha="center",
                        va="center",
                        fontsize=8.0,
                        color=WHITE if m[i, j] >= 12 else INK,
                    )
        ax.set_yticks(range(len(clusters)))
        ax.set_yticklabels([CLUSTER_SHORT[c] for c in clusters], fontsize=7.4)
        ax.set_title(
            JUDGE_SHORT[judge].replace("\n", " "),
            fontsize=8.6,
            color=INK,
            loc="left",
            pad=3,
        )
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[-1].set_xticks(range(len(BUCKETS)))
    axes[-1].set_xticklabels(BUCKET_LABELS, fontsize=7.4)
    fig.text(0.115, 0.955, "No judge can name the failure mode", fontsize=9.2, color=INK, ha="left")
    fig.text(
        0.115,
        0.918,
        "Rows: classifier cluster (first label, n=40 failed runs). Columns: cluster of the judge's assigned mode.",
        fontsize=7.0,
        color="#6E7B88",
        ha="left",
    )
    fig.text(
        0.115,
        0.042,
        "The 30 infrastructure failures (tool/model errors) are read as verification or specification failures.",
        fontsize=6.7,
        color="#6E7B88",
        ha="left",
    )
    fig.text(
        0.115,
        0.014,
        "No judge ever assigns the infrastructure cluster itself.",
        fontsize=6.7,
        color="#6E7B88",
        ha="left",
    )
    save_chart(fig, "fig4-failure-modes")


if __name__ == "__main__":
    main()
