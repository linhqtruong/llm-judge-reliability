"""F5 - Cost-accuracy plane: mean tokens per judged item (x) vs
Set A accuracy (y), per judge; the deterministic scorer is plotted
at its measured re-run cost (0 tokens, 0.030 ms/item, Stage 4) and
1.0 self-agreement. Data: data/fig5_cost.csv.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt  # noqa: E402
from common import JUDGE_COLORS, rows, save_chart, style_axes  # noqa: E402
from style import INK, SLATE_MID  # noqa: E402

LABELS = {
    "qwen3-vl:8b-instruct": ("qwen3-vl:8b (generator)", -10, -2, "right"),
    "qwen3-coder:30b": ("qwen3-coder:30b", 0, 11, "center"),
    "llama3.3:70b": ("llama3.3:70b", -10, -2, "right"),
}


def main():
    data = rows("fig5_cost.csv")
    fig, ax = plt.subplots(figsize=(7.0, 3.4))
    fig.subplots_adjust(left=0.075, right=0.99, top=0.84, bottom=0.16)
    for r in data:
        judge = r["judge"]
        x = float(r["tokens_per_item"])
        y = float(r["set_a_accuracy"])
        if judge == "deterministic scorer":
            ax.scatter([x], [y], marker="D", s=64, color=INK, zorder=5)
            ax.annotate(
                "deterministic scorer\n0 tokens - 0.030 ms/item (measured re-run)\nagreement with self = 1.0 by construction",
                (x, y),
                xytext=(14, -4),
                textcoords="offset points",
                fontsize=7.4,
                color=INK,
                va="center",
            )
            continue
        name, dx, dy, ha = LABELS[judge]
        ax.scatter(
            [x], [y], s=72, color=JUDGE_COLORS[judge], zorder=5, edgecolor="white", linewidth=0.8
        )
        ax.annotate(
            name,
            (x, y),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=7.4,
            color=INK,
            va="center",
            ha=ha,
        )
    ax.set_xlabel("Mean tokens per judged item (all 456 items)", fontsize=8.5)
    ax.set_ylabel("Set A accuracy vs truth", fontsize=8.5)
    ax.set_xlim(-40, 830)
    ax.set_ylim(0.78, 1.04)
    ax.set_yticks([0.8, 0.85, 0.9, 0.95, 1.0])
    style_axes(ax, xgrid=True)
    fig.text(
        0.075,
        0.945,
        "The reference costs 0.030 ms per item - the fastest judge costs 0.13 s",
        fontsize=9.2,
        color=INK,
        ha="left",
    )
    fig.text(
        0.075,
        0.028,
        "Tokens are means over each arm's 456 judgment records. Latency per item: qwen3-vl 0.13 s - qwen3-coder 0.42 s - llama3.3 27.60 s.",
        fontsize=6.7,
        color=SLATE_MID,
        ha="left",
    )
    save_chart(fig, "fig5-cost-accuracy")


if __name__ == "__main__":
    main()
