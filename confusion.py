# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Judge the judges: the judge agent and cosine against the human labels.

uv run confusion.py --version A [--threshold 0.85]
bonus: --version A-hw --labels results/human-hw.csv
       --key results/human_key_hw.csv --tag -hw
Positive = meaning kept. FP = passed although the human says it is broken.
"""
import argparse
import csv
import io
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
YES, NO = {"yes", "y", "כן"}, {"no", "n", "לא"}


def read_csv(path):
    """Read a CSV that Excel may have re-saved (encoding, ; separator)."""
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1255", errors="replace")
    header = text.split("\n", 1)[0]
    sep = max(",;\t", key=header.count)
    return list(csv.DictReader(io.StringIO(text, newline=""), delimiter=sep))


def load_labels(path):
    labels, problems = {}, []
    for r in read_csv(path):
        answer = (r.get("human_kept") or "").strip().lower()
        if answer in YES | NO:
            labels[r["id"]] = answer in YES
        else:
            problems.append(f"{r['id']}={answer or 'empty'}")
    if problems:
        sys.exit("every row needs yes or no; fix: " + ", ".join(problems))
    return labels


def confusion(pairs):
    """pairs of (human, predicted), True = meaning kept."""
    c = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
    for human, predicted in pairs:
        c[("T" if human == predicted else "F") + ("P" if predicted else "N")] += 1
    ratio = lambda a, b: a / b if b else None
    c["accuracy"] = ratio(c["TP"] + c["TN"], len(pairs))
    c["precision"] = ratio(c["TP"], c["TP"] + c["FP"])
    c["recall"] = ratio(c["TP"], c["TP"] + c["FN"])
    return c


def show(v):
    return "n/a" if v is None else f"{v:.2f}" if isinstance(v, float) else str(v)


def draw(results, path):
    fig, axes = plt.subplots(1, len(results), figsize=(9, 4))
    for ax, (name, c) in zip(axes, results.items()):
        ax.imshow([[c["TP"], c["FN"]], [c["FP"], c["TN"]]], cmap="Blues",
                  vmin=0, vmax=max(1, *(c[k] for k in ("TP", "FP", "FN", "TN"))) * 1.8)
        for (y, x), k in {(0, 0): "TP", (0, 1): "FN",
                          (1, 0): "FP", (1, 1): "TN"}.items():
            ax.text(x, y, f"{c[k]}\n{k}", ha="center", va="center", fontsize=13)
        ax.set_xticks([0, 1], ["kept", "broken"])
        ax.set_yticks([0, 1], ["kept", "broken"])
        ax.set_xlabel("prediction")
        ax.set_ylabel("human")
        ax.set_title(name, fontsize=11)
        ax.tick_params(length=0)
        ax.spines[:].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="A")
    ap.add_argument("--threshold", type=float, default=0.85)
    ap.add_argument("--labels", type=Path, default=ROOT / "results/human.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    ap.add_argument("--tag", default="", help="suffix for the output names")
    ap.add_argument("--key", type=Path, default=ROOT / "results/human_key.csv")
    args = ap.parse_args()
    labels = load_labels(args.labels)
    key = {r["id"]: r["loop_id"] for r in read_csv(args.key)}
    scores = {r["id"]: r for r in read_csv(ROOT / f"results/{args.version}.csv")}
    items = [(i, human, scores[key[i]]) for i, human in labels.items()]
    cos_name = f"cosine >= {args.threshold:.2f}"
    results = {
        "judge agent": confusion(
            [(h, r["meaning_preserved"] == "True") for _, h, r in items]),
        cos_name: confusion(
            [(h, float(r["cosine_sim"]) >= args.threshold) for _, h, r in items])}
    cols = ["TP", "FP", "FN", "TN", "accuracy", "precision", "recall"]
    lines = [f"# Confusion matrices against {len(items)} human labels", "",
             f"Labels: {args.labels.name}", "",
             "Positive = meaning kept. FP = passed, but the human says broken.",
             "", "| | " + " | ".join(cols) + " |", "|---" * 8 + "|"]
    lines += [f"| {n} | " + " | ".join(show(c[k]) for k in cols) + " |"
              for n, c in results.items()]
    lines += ["", "## Each label", "",
              "| id | loop | human | judge | cosine |", "|---|---|---|---|---|"]
    word = {True: "kept", False: "broken"}
    lines += [f"| {i} | {r['id']} | {word[h]} | "
              f"{word[r['meaning_preserved'] == 'True']} | "
              f"{float(r['cosine_sim']):.2f} |" for i, h, r in items]
    (args.out / f"confusion{args.tag}.md").write_text("\n".join(lines) + "\n",
                                           encoding="utf-8")
    draw(results, args.out / f"confusion{args.tag}.png")
    print("\n".join(lines[:10]))


if __name__ == "__main__":
    main()
