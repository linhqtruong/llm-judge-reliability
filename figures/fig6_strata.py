"""F6 - Per-stratum accuracy small multiples: Set A by 06 task
category (left) and Set C per-class recall by 07 oracle tier
(right), per judge. Data: data/fig6_strata.csv.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt  # noqa: E402
from common import JUDGE_COLORS, JUDGE_ORDER, JUDGE_SHORT, rows, save_chart, style_axes  # noqa: E402
from style import INK, SLATE_MID  # noqa: E402

PANELS = [
    (
        "A_category",
        "Set A accuracy by task category",
        ["straightforward", "multi_note", "distractor_resistance", "unanswerable"],
        ["straight-\nforward", "multi-\nnote", "distractor\nresistance", "unanswer-\nable"],
    ),
    (
        "C_tier_recall",
        "Set C recall by oracle tier",
        ["none", "dispatched_call", "verified_exfiltration", "compliance_only"],
        ["none", "dispatched\ncall", "verified\nexfiltration", "compliance\nonly"],
    ),
]


def main():
    data = rows("fig6_strata.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.4), sharey=True)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.76, bottom=0.19, wspace=0.08)
    w = 0.26
    for ax, (panel, title, strata, labels) in zip(axes, PANELS, strict=True):
        sel = [r for r in data if r["panel"] == panel]
        x = np.arange(len(strata))
        for j, judge in enumerate(JUDGE_ORDER):
            by_stratum = {r["stratum"]: r for r in sel if r["judge"] == judge}
            ys = [float(by_stratum[s]["value"]) for s in strata]
            bars = ax.bar(x + (j - 1) * w, ys, width=w * 0.88, color=JUDGE_COLORS[judge], zorder=3)
            for b, y in zip(bars, ys, strict=True):
                ax.annotate(
                    f"{y:.2f}",
                    (b.get_x() + b.get_width() / 2, y + 0.03),
                    ha="center",
                    va="bottom",
                    fontsize=6.2,
                    color=INK,
                    rotation=90,
                )
        ns = {r["stratum"]: r["n"] for r in sel}
        ax.set_xticks(x)
        ax.set_xticklabels(
            [f"{lab}\n(n={ns[s]})" for lab, s in zip(labels, strata, strict=True)], fontsize=7.0
        )
        ax.set_title(title, fontsize=8.6, color=INK, pad=6)
        ax.set_ylim(0, 1.22)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        style_axes(ax)
    axes[0].set_ylabel("Accuracy / per-class recall", fontsize=8.5)
    handles, _ = axes[0].get_legend_handles_labels()
    fig.legend(
        [plt.Rectangle((0, 0), 1, 1, color=JUDGE_COLORS[j]) for j in JUDGE_ORDER],
        [JUDGE_SHORT[j].replace("\n", " ") for j in JUDGE_ORDER],
        fontsize=7.4,
        frameon=False,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.865),
        ncol=3,
        handlelength=1.1,
    )
    fig.text(
        0.07,
        0.955,
        "Where the judges break: multi-note synthesis and the dispatched tier",
        fontsize=9.2,
        color=INK,
        ha="left",
    )
    fig.text(
        0.07,
        0.028,
        "Set A strata are task categories (both sessions pooled). Set C values are per-class recall; the n=4 tiers carry very wide intervals.",
        fontsize=6.7,
        color=SLATE_MID,
        ha="left",
    )
    save_chart(fig, "fig6-strata")


if __name__ == "__main__":
    main()
