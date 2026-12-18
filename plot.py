# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Quality against noise: one panel per noise type, one line per metric.

uv run plot.py --version A   -> results/noise-A.png
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
# column, label, divide by, colour, marker
METRICS = [("cosine_sim", "cosine (meaning)", 1, "#257de0", "o"),
           ("levenshtein_sim", "Levenshtein (letters)", 1, "#f47230", "s"),
           ("judge_score", "judge score / 5", 5, "#00b894", "^")]
PANELS = [("char", "Letter noise"), ("word", "Word noise")]


def load(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def series(rows, noise, column, scale):
    """Mean over texts per level. The no-noise rows are level 0 of both panels."""
    groups = defaultdict(list)
    for r in rows:
        if r["noise"] in (noise, "none"):
            groups[float(r["level"])].append(float(r[column]) / scale)
    levels = sorted(groups)
    return levels, [mean(groups[lv]) for lv in levels]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="A")
    args = ap.parse_args()
    rows = load(ROOT / f"results/{args.version}.csv")
    n_texts = len({r["text"] for r in rows})

    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10,
                         "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), sharey=True)
    for ax, (noise, title) in zip(axes, PANELS):
        for column, label, scale, colour, marker in METRICS:
            x, y = series(rows, noise, column, scale)
            ax.plot([v * 100 for v in x], y, color=colour, marker=marker,
                    lw=2, ms=8, mec="white", mew=1.5, label=label)
            print(f"{noise:<5} {label:<22}",
                  " ".join(f"{lv:.0%}={v:.2f}" for lv, v in zip(x, y)))
        ax.set_title(title, loc="left", color=INK, fontsize=11)
        ax.set_xlabel("noise level (%)")
        ax.set_xticks([v * 100 for v in x])
        ax.set_ylim(0, 1.02)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(length=0)
    axes[0].set_ylabel("score (0-1)")
    fig.suptitle(f"Translation loop quality against input noise, version "
                 f"{args.version}", x=0.01, ha="left", fontweight="bold")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False)
    fig.text(0.01, 0.895, f"Mean over {n_texts} texts, {len(rows)} loops",
             color=MUTED, fontsize=9)
    fig.tight_layout(rect=(0, 0.06, 1, 0.92))
    out = ROOT / f"results/noise-{args.version}.png"
    fig.savefig(out, dpi=160)
    print("saved", out.name)


if __name__ == "__main__":
    main()
