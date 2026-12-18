# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Bonus run: quality against noise with +-1 SD, and the refusal rate.

uv run plot_hw.py [--name A-hw]   -> results/noise-A-hw.png
Reads results/<name>.csv (scored loops), runs/log-<name>.jsonl and
runs/failed-<name>.jsonl (a loop is refused if it failed and was never scored).
Refused loops have no score, so the means are over scored loops only.
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
INK, MUTED, GRID, REFUSED = "#191919", "#666666", "#e4e4e4", "#9c9c9c"
# column, label, divide by, colour, marker, x offset (so error bars do not overlap)
METRICS = [("cosine_sim", "cosine (meaning)", 1, "#257de0", "o", -0.9),
           ("levenshtein_sim", "Levenshtein (letters)", 1, "#f47230", "s", 0),
           ("judge_score", "judge score / 5", 5, "#00b894", "^", 0.9)]
PANELS = [("char", "Letter noise"), ("word", "Word noise")]


def jsonl(path):
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()
            if l.strip()]


def condition(loop_id):
    """t1-char-0.4-44 -> ("char", 0.4)"""
    _, noise, level, _ = loop_id.rsplit("-", 3)
    return noise, float(level)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="A-hw")
    args = ap.parse_args()
    with (ROOT / f"results/{args.name}.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    scored = {log["id"] for log in jsonl(ROOT / f"runs/log-{args.name}.jsonl")}
    refused = {d["id"] for d in jsonl(ROOT / f"runs/failed-{args.name}.jsonl")}
    refused -= scored
    tried = defaultdict(int)  # loops per condition: scored + refused
    for r in rows:
        tried[(r["noise"], float(r["level"]))] += 1
    lost = defaultdict(int)
    for i in refused:
        tried[condition(i)] += 1
        lost[condition(i)] += 1

    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10,
                         "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED})
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.4), sharex=True,
                             sharey="row", height_ratios=(3.2, 1))
    for col, (noise, title) in enumerate(PANELS):
        ax, bar_ax = axes[0, col], axes[1, col]
        # the no-noise loops are level 0 of both panels
        keys = sorted({k for k in tried if k[0] in (noise, "none")},
                      key=lambda k: k[1])
        levels = [k[1] for k in keys]
        x = [lv * 100 for lv in levels]
        for column, label, scale, colour, marker, dx in METRICS:
            groups = defaultdict(list)
            for r in rows:
                if r["noise"] in (noise, "none"):
                    groups[float(r["level"])].append(float(r[column]) / scale)
            y = [mean(groups[lv]) for lv in levels]
            sd = [stdev(groups[lv]) for lv in levels]
            # a score cannot leave 0-1, so the SD bars are cut there
            yerr = [[m - max(0, m - d) for m, d in zip(y, sd)],
                    [min(1, m + d) - m for m, d in zip(y, sd)]]
            ax.errorbar([v + dx for v in x], y, yerr=yerr, color=colour,
                        marker=marker, lw=2, ms=8, mec="white", mew=1.5,
                        elinewidth=1.2, capsize=3, label=label)
            print(f"{noise:<5} {label:<22}", " ".join(
                f"{lv:.0%}={m:.2f}±{s:.2f}(n={len(groups[lv])})"
                for lv, m, s in zip(levels, y, sd)))
        ax.set_title(title, loc="left", color=INK, fontsize=11)
        ax.set_ylim(-0.03, 1.05)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1])

        rate = [lost[k] / tried[k] for k in keys]
        bars = bar_ax.bar(x, rate, width=5, color=REFUSED)
        for b, r, k in zip(bars, rate, keys):
            bar_ax.text(b.get_x() + b.get_width() / 2, r + 0.04,
                        f"{r:.0%}" if r else "0", ha="center", va="bottom",
                        fontsize=9, color=INK if r else MUTED)
        print(f"{noise:<5} refused", " ".join(
            f"{k[1]:.0%}={lost[k]}/{tried[k]}" for k in keys))
        bar_ax.set_ylim(0, 1.15)
        bar_ax.set_yticks([0, 0.5, 1], ["0", "50%", "100%"])
        bar_ax.set_xticks(x)
        bar_ax.set_xlabel("noise level (%)")
        for a in (ax, bar_ax):
            a.grid(axis="y", color=GRID, lw=0.8)
            a.set_axisbelow(True)
            a.spines[["top", "right", "left"]].set_visible(False)
            a.spines["bottom"].set_color(GRID)
            a.tick_params(length=0)
    axes[0, 0].set_ylabel("score (0-1)")
    axes[1, 0].set_ylabel("refused")
    n_texts = len({r["text"] for r in rows})
    fig.suptitle(f"Translation loop quality against input noise, bonus run "
                 f"({args.name})", x=0.01, ha="left", fontweight="bold")
    fig.text(0.01, 0.915,
             f"Mean ± 1 SD (cut at 0 and 1) over {n_texts} texts × 3 seeds; {len(rows)} scored "
             f"loops. Refused loops ({len(refused)}) have no score and are left "
             "out of the means (lower panels: share refused).",
             color=MUTED, fontsize=9)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0.05, 1, 0.90))
    fig.subplots_adjust(hspace=0.22)
    out = ROOT / f"results/noise-{args.name}.png"
    fig.savefig(out, dpi=160)
    print("saved", out.name)


if __name__ == "__main__":
    main()
