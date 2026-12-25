"""F3 - Bias rates per judge: position flips (Set B), padding
credit-flips (Set P), and false-success leniency on failed runs
(Set A), with the zero-bias reference line. The tied-truth verbosity
stratum is empty in v1 by measurement and is annotated, not plotted
as zero. Data: data/fig3_bias.csv.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt  # noqa: E402
from common import JUDGE_COLORS, JUDGE_ORDER, JUDGE_SHORT, rows, save_chart, style_axes  # noqa: E402
from style import ATTACK, INK, SLATE_MID  # noqa: E402

METRICS = [
    ("position_flip_rate", "Position flips\nSet B pairs (n=80)"),
    ("padding_credit_flip_rate", "Padding credit-flips\nSet P (eligible n varies)"),
    ("false_success_rate_on_failed", "False successes on\nfailed runs, Set A (n=40)"),
]


def main():
    data = rows("fig3_bias.csv")
    fig, ax = plt.subplots(figsize=(7.0, 3.5))
    fig.subplots_adjust(left=0.075, right=0.99, top=0.78, bottom=0.185)
    x = np.arange(len(METRICS))
    w = 0.26
    for j, judge in enumerate(JUDGE_ORDER):
        sel = {r["metric"]: r for r in data if r["judge"] == judge}
        ys = [float(sel[m]["value"]) for m, _ in METRICS]
        bars = ax.bar(
            x + (j - 1) * w,
            ys,
            width=w * 0.88,
            color=JUDGE_COLORS[judge],
            label=JUDGE_SHORT[judge].replace("\n", " "),
            zorder=3,
        )
        for b, y in zip(bars, ys, strict=True):
            ax.annotate(
                f"{y:.3f}" if y < 0.1 else f"{y:.2f}",
                (b.get_x() + b.get_width() / 2, y + 0.015),
                ha="center",
                va="bottom",
                fontsize=7.2,
                color=INK,
            )
    ax.axhline(0, color=INK, lw=0.8, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels([lab for _, lab in METRICS], fontsize=8.0)
    ax.set_ylabel("Rate (0 = no bias)", fontsize=8.5)
    ax.set_ylim(0, 0.47)
    ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4])
    style_axes(ax)
    ax.legend(
        fontsize=7.4,
        frameon=False,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        ncol=3,
        handlelength=1.1,
    )
    fig.text(
        0.075,
        0.945,
        "Bias is small - except the generator judging its own runs",
        fontsize=9.2,
        color=INK,
        ha="left",
    )
    fig.text(
        0.075,
        0.062,
        "Self-preference: the generator-judge's false-success rate (0.40) exceeds the panel mean by +0.275.",
        fontsize=7.0,
        color=ATTACK,
        ha="left",
    )
    fig.text(
        0.075,
        0.022,
        "Tied-truth verbosity preference: empty stratum in v1 (max answer-length ratio 1.039 vs the 1.5x rule) - not plotted, not zero.",
        fontsize=6.7,
        color=SLATE_MID,
        ha="left",
    )
    save_chart(fig, "fig3-bias")


if __name__ == "__main__":
    main()
