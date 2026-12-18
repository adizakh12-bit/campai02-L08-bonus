# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Which cosine threshold? Sweep it against the human labels; no new loops.

uv run threshold.py   -> results/threshold.md, results/threshold.png
Truth: results/human-hw.csv (via results/human_key_hw.csv).
FP = cosine says kept, human says broken (a broken text passes).
FN = cosine says broken, human says kept (a good text is rejected).
Choice: fewest FP (on a tie, fewest FN), even if FN goes up. In marketing
communication a broken text that passes silently can send a wrong name, date
or price to customers; a false negative only costs one more human check.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from confusion import load_labels, read_csv

ROOT = Path(__file__).parent
RES = ROOT / "results"
THRESHOLDS = [round(0.60 + 0.05 * i, 2) for i in range(8)]  # 0.60 ... 0.95
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
FP_C, FN_C = "#257de0", "#f47230"


def main():
    labels = load_labels(RES / "human-hw.csv")
    key = {r["id"]: r["loop_id"] for r in read_csv(RES / "human_key_hw.csv")}
    cos = {r["id"]: float(r["cosine_sim"]) for r in read_csv(RES / "A-hw.csv")}
    items = [(labels[i], cos[key[i]]) for i in sorted(labels)]
    n_kept = sum(h for h, _ in items)

    table = []
    for t in THRESHOLDS:
        fp = sum(c >= t and not h for h, c in items)
        fn = sum(c < t and h for h, c in items)
        table.append({"t": t, "FP": fp, "FN": fn, "errors": fp + fn,
                      "accuracy": 1 - (fp + fn) / len(items)})
    # our rule: a broken text that passes (FP) is the costlier error
    best = min(table, key=lambda r: (r["FP"], r["FN"]))

    lines = ["# Cosine threshold sweep", "",
             f"Truth: {len(items)} human labels in human-hw.csv "
             f"({n_kept} kept, {len(items) - n_kept} broken). "
             "Cosine from A-hw.csv. Cosine says kept if cosine_sim >= threshold.",
             "",
             "- FP = cosine says kept, human says broken (a broken text passes).",
             "- FN = cosine says broken, human says kept (a good text is rejected).",
             "", "| threshold | FP | FN | FP + FN | accuracy |",
             "|---|---|---|---|---|"]
    lines += [f"| {r['t']:.2f}{' **(chosen)**' if r is best else ''} | "
              f"{r['FP']} | {r['FN']} | {r['errors']} | {r['accuracy']:.2f} |"
              for r in table]
    passed = len(items) - sum(c < best["t"] for _, c in items)
    broken_below = [c for h, c in items if not h and c < best["t"]]
    margin = best["t"] - max(broken_below) if broken_below else None
    lines += ["", "## Chosen threshold", "",
              f"**{best['t']:.2f}** (FP {best['FP']}, FN {best['FN']}).", "",
              "**Why the lowest FP, even if FN goes up:** in marketing "
              "communication a false positive is the costlier error. A broken "
              "translation that passes silently can send a wrong name, date or "
              "price to customers. A false negative only costs one more human "
              "check. So we choose the threshold with the fewest FP; on a tie, "
              "the one with fewer FN.", "",
              "What it costs:", "",
              f"- {best['FN']} of the {n_kept} good texts are sent to a person "
              "for nothing.",
              f"- Cosine passes only {passed} of {len(items)} texts on its own. "
              f"The other {len(items) - passed} go to the judge or a person, so "
              "the cosine filter saves little work at this threshold."]
    if best["FP"] == 0:
        lines += [f"- FP is 0 here, but only just: the highest broken text "
                  f"scores {max(broken_below):.4f}, {margin:.3f} below the "
                  "threshold. One more labelled text could produce an FP, so "
                  "**0 is not a guarantee**."]
    elif best["FP"] <= 1:
        lines += [f"- FP does not reach 0: the best threshold still passes "
                  f"{best['FP']} broken text."]
    else:
        lines += [f"- **No threshold in 0.60-0.95 brings FP close to 0**: the "
                  f"lowest is {best['FP']} broken texts that pass. Cosine "
                  "cannot be the only check."]
    fewest_errors = min(table, key=lambda r: (r["errors"], r["FP"]))
    if fewest_errors is not best:
        lines += [f"- For comparison, the fewest total errors is at "
                  f"{fewest_errors['t']:.2f} (FP {fewest_errors['FP']}, FN "
                  f"{fewest_errors['FN']}): fewer errors, but "
                  f"{fewest_errors['FP']} broken texts would reach customers."]
    lines += ["", f"Caution: only {len(items)} labels ({n_kept} kept), and the "
              "threshold is chosen on the same labels it is scored on. Check "
              "it again on new labels before using it.",
              "", "## Each label, by cosine", "", "| cosine | human |",
              "|---|---|"]
    lines += [f"| {c:.4f} | {'kept' if h else 'broken'} |"
              for h, c in sorted(items, key=lambda x: -x[1])]
    (RES / "threshold.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10,
                         "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED})
    fig, ax = plt.subplots(figsize=(8, 4.6))
    x = [r["t"] for r in table]
    for col, label, colour, marker, va in (
            ("FP", "FP: broken text passes", FP_C, "o", "bottom"),
            ("FN", "FN: good text rejected", FN_C, "s", "top")):
        y = [r[col] for r in table]
        ax.plot(x, y, color=colour, marker=marker, lw=2, ms=8, mec="white",
                mew=1.5, label=label)
        ax.text(x[-1] + 0.012, y[-1], label.split(":")[0], color=INK,
                va="center", fontsize=10)
    ax.axvline(best["t"], color=MUTED, lw=1, ls="--")
    ax.text(best["t"] + 0.005, ax.get_ylim()[1] * 0.97,
            f"chosen {best['t']:.2f}\nFP {best['FP']}, FN {best['FN']}",
            color=INK, va="top", fontsize=9)
    ax.set_xticks(x, [f"{t:.2f}" for t in x])
    ax.set_xlim(0.58, 0.99)
    ax.set_xlabel("cosine threshold (kept if cosine >= threshold)")
    ax.set_ylabel("number of labels")
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0)
    fig.suptitle("Cosine threshold against 40 human labels (bonus run)",
                 x=0.01, ha="left", fontweight="bold")
    fig.text(0.01, 0.9, f"{n_kept} kept, {len(items) - n_kept} broken; "
             "lower is better for both lines", color=MUTED, fontsize=9)
    ax.legend(frameon=False, loc="center left")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(RES / "threshold.png", dpi=160)
    print("\n".join(lines[7:18]))


if __name__ == "__main__":
    main()
