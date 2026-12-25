"""House style for the LLM-judge reliability paper figures (Project 09).

Palette semantics (consistent with Papers 01/02):
  ink / slate   -- text, structure, neutral elements
  attack (red)  -- failures, bias rates, the generator-judge arm
  defense(teal) -- verified / measured quantities, the reference judge
  grays         -- neutral fills and secondary structure
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

# ---------------------------------------------------------------- palette
INK = "#232B33"  # near-black slate: primary text
SLATE = "#3D4A57"  # deep slate: box edges, headings
SLATE_MID = "#6E7B88"  # secondary text / arrows
GRAY_LINE = "#B9C1C9"  # light structure lines
GRAY_FILL = "#EEF1F4"  # neutral light fill
GRAY_FILL2 = "#E2E7EC"  # slightly deeper neutral fill
WHITE = "#FFFFFF"

ATTACK = "#A63D40"  # muted red: malicious semantics
ATTACK_BG = "#F6E9E7"  # pale red tint fill
DEFENSE = "#2E7D74"  # muted teal: defense semantics
DEFENSE_BG = "#E4EFED"  # pale teal tint fill
TIER_MID = "#C98A84"  # oracle tier gradient (mid)
TIER_DEEP = "#A63D40"  # oracle tier gradient (deepest = verified)

ZONE_EDGE = "#8A97A3"
ZONE_LABEL = "#5A6773"

# ---------------------------------------------------------------- fonts
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.0,
        "text.color": INK,
        "axes.edgecolor": SLATE,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "svg.fonttype": "none",
    }
)

FULL_W = 7.0  # full-width figure width (in)
COL_W = 3.4  # single-column width (in)


def new_fig(w, h):
    # Axes fills the whole figure: 1 data unit == 1 figure inch, so text
    # measured in inches lands exactly where the layout expects it.
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def save(fig, stem, png_only=False):
    # Exact physical size: no tight bbox, so the designed aspect and text
    # sizes are preserved. All content must live inside the axes bounds.
    fig.savefig(f"{stem}.png", dpi=300)
    if not png_only:
        fig.savefig(f"{stem}.pdf")
        fig.savefig(f"{stem}.svg")
    plt.close(fig)


def box(ax, x, y, w, h, face=WHITE, edge=SLATE, lw=0.9, r=0.06, z=2, ls="-"):
    """Rounded box; (x, y) is the lower-left corner."""
    p = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        linewidth=lw,
        edgecolor=edge,
        facecolor=face,
        linestyle=ls,
        zorder=z,
        mutation_aspect=1,
    )
    ax.add_patch(p)
    return p


def arrow(
    ax,
    p0,
    p1,
    color=SLATE_MID,
    lw=1.0,
    ls="-",
    z=3,
    rad=0.0,
    style="-|>",
    ms=9,
    shrinkA=0,
    shrinkB=0,
):
    a = FancyArrowPatch(
        p0,
        p1,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle=style,
        mutation_scale=ms,
        linewidth=lw,
        color=color,
        linestyle=ls,
        zorder=z,
        shrinkA=shrinkA,
        shrinkB=shrinkB,
    )
    ax.add_patch(a)
    return a


def label(
    ax, x, y, s, size=8.0, color=INK, ha="center", va="center", weight="normal", z=5, style="normal"
):
    return ax.text(
        x,
        y,
        s,
        fontsize=size,
        color=color,
        ha=ha,
        va=va,
        fontweight=weight,
        fontstyle=style,
        zorder=z,
    )
