"""Generate an editable SVG and high-resolution PNG from bundled fixture reports.
Run from any directory: python assets/render_demo.py (requires matplotlib).
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


GOOD = load("safe-report.json")
BAD = load("broken-report.json")
BG = "#F2F5F4"
INK = "#152B35"
MUTED = "#5F727B"
LINE = "#D8E3E1"
TEAL = "#147D75"
RED = "#C64C45"
PALE = "#E2F1ED"
ROSE = "#F9E7E3"
WHITE = "#FFFFFF"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 12,
        "svg.fonttype": "none",
        "axes.unicode_minus": False,
    }
)
fig = plt.figure(figsize=(12, 7), facecolor=BG)


def tx(x, y, s, size=12, color=INK, weight="normal", ha="left", family="DejaVu Sans"):
    fig.text(
        x,
        y,
        str(s),
        fontsize=size,
        color=color,
        fontweight=weight,
        ha=ha,
        va="center",
        fontfamily=family,
    )


def box(x, y, w, h, bg=WHITE, edge=LINE):
    fig.add_artist(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.008,rounding_size=0.013",
            transform=fig.transFigure,
            fc=bg,
            ec=edge,
            lw=1,
            zorder=-1,
        )
    )


def layout(name, headline, subtitle, index):
    fig.add_artist(Rectangle((0, 0.986), 1, 0.014, transform=fig.transFigure, fc=TEAL, ec="none"))
    tx(0.051, 0.94, "AI RELIABILITY / " + name, 11, TEAL, "bold")
    tx(0.95, 0.94, index + "   •   V0.2.0", 10, MUTED, "bold", "right")
    tx(0.05, 0.862, headline, 29, INK, "bold")
    tx(0.05, 0.795, subtitle, 13, MUTED)
    box(0.05, 0.16, 0.58, 0.57)
    box(0.658, 0.16, 0.292, 0.57)
    tx(0.05, 0.085, "CONTROLLED FIXTURE  /  ACTUAL LOCAL RESULTS", 10, MUTED, "bold")
    tx(0.95, 0.085, "No model/API benchmark claims", 10, MUTED, ha="right")


def chart(x=0.09, y=0.245, w=0.50, h=0.40):
    ax = fig.add_axes([x, y, w, h], facecolor=WHITE)
    ax.spines[["right", "top", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(LINE)
    ax.tick_params(color=LINE, labelcolor=MUTED, labelsize=11, length=0)
    ax.grid(axis="y", color=LINE, lw=0.8)
    ax.set_axisbelow(True)
    return ax


def panel_title(s):
    tx(0.075, 0.682, s, 13, INK, "bold")


def right(title, big, desc, checks):
    tx(0.682, 0.682, title.upper(), 11, MUTED, "bold")
    tx(0.682, 0.608, big, 31, RED, "bold")
    tx(0.682, 0.54, desc, 12, INK, "bold")
    y = 0.445
    for status, label in checks:
        color = TEAL if status == "PASS" else RED if status == "FAIL" else MUTED
        tx(0.684, y, status, 10, color, "bold")
        tx(0.684, y - 0.044, label, 11, INK)
        y -= 0.102


def arrow(x1, y1, x2, y2, color=MUTED):
    fig.add_artist(
        FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            transform=fig.transFigure,
            color=color,
            arrowstyle="-|>",
            mutation_scale=13,
            lw=1.3,
        )
    )


def finish():
    fig.savefig(ROOT / "assets" / "fixture-chart.svg", facecolor=BG)
    svg = ROOT / "assets" / "fixture-chart.svg"
    svg.write_text(
        "\n".join(line.rstrip() for line in svg.read_text(encoding="utf-8").splitlines()) + "\n",
        encoding="utf-8",
    )
    fig.savefig(ROOT / "assets" / "demo.png", dpi=180, facecolor=BG)
    plt.close(fig)


layout(
    "EvalReceiptDiff",
    "A mean can hide an omitted seed.",
    "Recompute the reported aggregate from the complete declared experiment receipts.",
    "08",
)
panel_title("Raw seed-level scores")
raw = load("safe.json")["rows"]
labels = [str(r["seed"]) for r in raw]
values = [float(r["value"]) * 100 for r in raw]
ax = chart()
xx = np.arange(len(raw))
extra = BAD["results"][0]["extra"]
colors = [RED if r["seed"] in extra else TEAL for r in raw]
ax.bar(xx, values, color=colors, width=0.54)
ax.set_xticks(xx, ["seed " + s for s in labels])
ax.set_ylim(0, 100)
ax.set_ylabel("Accuracy (%)", color=MUTED)
for i, v in enumerate(values):
    ax.text(i, v + 2, f"{v:.0f}%", ha="center", fontweight="bold", color=INK)
ax.text(0, 40, "OMITTED", ha="center", color=WHITE, fontweight="bold", fontsize=10)
g = GOOD["results"][0]
right(
    "Complete mean",
    g["mean_computed"] + "%",
    "Sample SD " + g["sd_computed"] + " pp",
    [
        ("FAIL", str(len(extra)) + " unreported seed"),
        ("INFO", "Selected mean: " + BAD["results"][0]["mean_computed"] + "%"),
        ("PASS", "Complete receipt verified"),
    ],
)

finish()
