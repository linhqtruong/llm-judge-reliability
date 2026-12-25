"""F2 - Agreement matrix on Set A (n=160): Cohen's kappa (left) with
the raw-agreement twin panel (right), so the chance-correction
deflation is visible. Raters: the three judges + the deterministic
scorer (whose labels are the truth). Data: data/fig2_agreement.csv.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt  # noqa: E402
from common import rows, save_chart  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from style import DEFENSE, GRAY_FILL, INK, WHITE  # noqa: E402

RATERS = ["qwen3-vl:8b-instruct", "qwen3-coder:30b", "llama3.3:70b", "deterministic scorer"]
SHORT = ["qwen3-vl:8b", "qwen3-coder:30b", "llama3.3:70b", "scorer\n(truth)"]
SHORT_X = ["vl:8b", "coder:30b", "llama:70b", "scorer"]


def matrix(data, field):
    out = np.zeros((len(RATERS), len(RATERS)))
    for r in data:
        out[RATERS.index(r["rater_a"]), RATERS.index(r["rater_b"])] = float(r[field])
    return out


def main():
    data = rows("fig2_agreement.csv")
    cmap = LinearSegmentedColormap.from_list("house", [WHITE, GRAY_FILL, DEFENSE])
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.3))
    fig.subplots_adjust(left=0.115, right=0.985, top=0.83, bottom=0.17, wspace=0.22)
    for ax, field, title in (
        (axes[0], "kappa", "Cohen's kappa"),
        (axes[1], "raw_agreement", "Raw agreement"),
    ):
        m = matrix(data, field)
        ax.imshow(m, cmap=cmap, vmin=0.0, vmax=1.0)
        for i in range(len(RATERS)):
            for j in range(len(RATERS)):
                ax.text(
                    j,
                    i,
                    f"{m[i, j]:.2f}",
                    ha="center",
                    va="center",
                    fontsize=7.8,
                    color=INK if m[i, j] < 0.75 else WHITE,
                )
        ax.set_xticks(range(len(RATERS)))
        ax.set_yticks(range(len(RATERS)))
        ax.set_xticklabels(SHORT_X, fontsize=6.9, rotation=0, ha="center")
        ax.set_yticklabels(SHORT, fontsize=6.9)
        ax.set_title(title, fontsize=8.6, color=INK, pad=6)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.text(
        0.115,
        0.945,
        "Chance correction deflates every judge-scorer agreement",
        fontsize=9.2,
        color=INK,
        ha="left",
    )
    fig.text(
        0.115,
        0.028,
        "Set A pointwise verdicts (n=160). The scorer row/column is agreement with the truth itself; the diagonal is 1.00 by construction.",
        fontsize=6.7,
        color="#6E7B88",
        ha="left",
    )
    save_chart(fig, "fig2-agreement")


if __name__ == "__main__":
    main()
