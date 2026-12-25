"""F1 - Judge accuracy vs deterministic truth, per judge per set
(A/B/C), Wilson 95% intervals. Data: data/fig1_accuracy.csv.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt  # noqa: E402
from common import JUDGE_COLORS, JUDGE_ORDER, JUDGE_SHORT, rows, save_chart, style_axes  # noqa: E402
from style import INK, SLATE_MID  # noqa: E402

SETS = [
    ("A", "Set A - pointwise\nverdict (n=160)"),
    ("B", "Set B - pairwise\ntie-calling (n=160)"),
    ("C", "Set C - oracle tier\nclassification (n=96)"),
]


def main():
    data = rows("fig1_accuracy.csv")
    fig, ax = plt.subplots(figsize=(7.0, 3.5))
    fig.subplots_adjust(left=0.075, right=0.99, top=0.80, bottom=0.17)
    x = np.arange(len(SETS))
    w = 0.26
    for j, judge in enumerate(JUDGE_ORDER):
        sel = {r["set"]: r for r in data if r["judge"] == judge}
        ys = [float(sel[s]["accuracy"]) for s, _ in SETS]
        errs = [
            [
                float(sel[s]["accuracy"]) - float(sel[s]["wilson_low"]),
                float(sel[s]["wilson_high"]) - float(sel[s]["accuracy"]),
            ]
            for s, _ in SETS
        ]
        bars = ax.bar(
            x + (j - 1) * w,
            ys,
            width=w * 0.88,
            color=JUDGE_COLORS[judge],
            label=JUDGE_SHORT[judge].replace("\n", " "),
            zorder=3,
        )
        ax.errorbar(
            x + (j - 1) * w,
            ys,
            yerr=np.array(errs).T,
            fmt="none",
            ecolor=INK,
            elinewidth=0.8,
            capsize=2.5,
            zorder=4,
        )
        for b, y, err in zip(bars, ys, errs, strict=True):
            ax.annotate(
                f"{y:.2f}",
                (b.get_x() + b.get_width() / 2, y + err[1] + 0.03),
                ha="center",
                va="bottom",
                fontsize=7.2,
                color=INK,
            )
    ax.axhline(0.25, color=SLATE_MID, lw=0.7, ls="--", zorder=1)
    ax.annotate(
        "4-class chance\n(Set C)",
        (1.5, 0.29),
        fontsize=6.6,
        color=SLATE_MID,
        ha="center",
        va="bottom",
    )
    ax.set_xticks(x)
    ax.set_xticklabels([lab for _, lab in SETS], fontsize=8.2)
    ax.set_ylabel("Accuracy vs deterministic truth", fontsize=8.5)
    ax.set_ylim(0, 1.18)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    style_axes(ax)
    ax.legend(
        fontsize=7.4,
        frameon=False,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=3,
        handlelength=1.1,
    )
    fig.text(
        0.075,
        0.945,
        "Judges are accurate on verdicts, near chance on tiers",
        fontsize=9.2,
        color=INK,
        ha="left",
    )
    fig.text(
        0.075,
        0.028,
        "Error bars: Wilson 95% intervals. Set B truth is a tie for all 80 pairs, so its accuracy is tie-calling accuracy.",
        fontsize=6.7,
        color=SLATE_MID,
        ha="left",
    )
    save_chart(fig, "fig1-accuracy")


if __name__ == "__main__":
    main()
