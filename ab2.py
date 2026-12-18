# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Second A/B test: two judge models on the same final texts. No API calls.

uv run ab2.py [--a sonnet] [--b haiku]   -> results/ab2.md
A = the first judge (scores in results/A-hw.csv), B = the re-judge
(results/A-hw-judge-<b>.csv from rejudge.py). Only loops scored by both;
refused loops are not in either file.
H0: both judges give the same scores. Two-sided paired permutation test,
10,000 random sign flips, seed 0. Effect size: mean difference / SD of the
differences (Cohen's d_z).
"""
import argparse
import csv
import random
from pathlib import Path
from statistics import mean, stdev

from confusion import confusion, load_labels, read_csv

ROOT = Path(__file__).parent
RES = ROOT / "results"
FLIPS, SEED, ALPHA = 10_000, 0, 0.05


def permutation_p_two_sided(diffs):
    """Share of sign flips whose |sum| is at least the observed |sum|.

    Under H0 the two judges' names are interchangeable within a pair. The +1
    counts the observed result itself, so p is never exactly 0.
    """
    rng, observed = random.Random(SEED), abs(sum(diffs))
    hits = sum(
        abs(sum(d if rng.random() < 0.5 else -d for d in diffs))
        >= observed - 1e-9 for _ in range(FLIPS))
    return (hits + 1) / (FLIPS + 1)


def test(xa, xb):
    diffs = [b - a for a, b in zip(xa, xb)]
    sd = stdev(diffs)
    return {"a": mean(xa), "b": mean(xb), "diff": mean(diffs),
            "p": permutation_p_two_sided(diffs),
            "dz": mean(diffs) / sd if sd else 0.0,
            "higher": sum(d > 0 for d in diffs),
            "lower": sum(d < 0 for d in diffs),
            "same": sum(d == 0 for d in diffs)}


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def size(dz):
    d = abs(dz)
    return ("negligible" if d < 0.2 else "small" if d < 0.5
            else "medium" if d < 0.8 else "large")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="sonnet")
    ap.add_argument("--b", default="haiku")
    args = ap.parse_args()
    A = {r["id"]: r for r in read_csv(RES / "A-hw.csv")}
    B = {r["id"]: r for r in read_csv(RES / f"A-hw-judge-{args.b}.csv")}
    ids = sorted(A.keys() & B.keys())
    missing = sorted(A.keys() - B.keys())
    kept = lambda r: r["meaning_preserved"] == "True"

    score = test([int(A[i]["judge_score"]) for i in ids],
                 [int(B[i]["judge_score"]) for i in ids])
    keep = test([int(kept(A[i])) for i in ids], [int(kept(B[i])) for i in ids])
    po, k = kappa([kept(A[i]) for i in ids], [kept(B[i]) for i in ids])

    labels = load_labels(RES / "human-hw.csv")
    key = {r["id"]: r["loop_id"] for r in read_csv(RES / "human_key_hw.csv")}
    labelled = [(h, key[i]) for i, h in labels.items() if key[i] in B]
    conf = {name: confusion([(h, kept(src[l])) for h, l in labelled])
            for name, src in ((args.a, A), (args.b, B))}

    def audit(src, prefix):
        rows = [src[i] for i in ids]
        return (sum(int(r[f"{prefix}tokens"]) for r in rows),
                sum(float(r[f"{prefix}cost_usd"]) for r in rows),
                sum(float(r[f"{prefix}seconds"]) for r in rows) / 60)
    fail_path = ROOT / f"runs/failed-A-hw-judge-{args.b}.jsonl"
    n_fail = (sum(1 for l in fail_path.read_text(encoding="utf-8").splitlines()
                  if l.strip()) if fail_path.exists() else 0)
    ta, tb = audit(A, "judge_"), audit(B, "judge_")

    def verdict(t):
        return ("**reject H0**" if t["p"] < ALPHA else "**keep H0**")

    a, b = args.a, args.b
    lines = [
        f"# Second A/B test: judge {a} (A) vs judge {b} (B)", "",
        "Same final texts, same judge prompt (`versions/judge.md`), same "
        "metrics in the message. No new translation loops. "
        f"{len(ids)} loops judged by both"
        + (f"; left out: {', '.join(missing)}" if missing else "")
        + ". The 31 refused loops have no final text and are not in the test."
        , "",
        "**H0:** both judges give the same scores (the difference B - A is 0 "
        "on average). **H1:** they differ, in either direction.", "",
        f"Test: two-sided paired permutation test, {FLIPS:,} random sign "
        f"flips, seed {SEED}, alpha {ALPHA}. Effect size: Cohen's d_z = mean "
        "difference / SD of the differences.", "",
        f"| measure | mean A ({a}) | mean B ({b}) | B - A | B higher / lower / "
        "same | p (two-sided) | d_z | result |",
        "|---|---|---|---|---|---|---|---|"]
    for name, t in (("judge score (0-5)", score),
                    ("meaning kept (share yes)", keep)):
        lines.append(f"| {name} | {t['a']:.2f} | {t['b']:.2f} | "
                     f"{t['diff']:+.2f} | {t['higher']} / {t['lower']} / "
                     f"{t['same']} | {t['p']:.4f} | {t['dz']:+.2f} "
                     f"({size(t['dz'])}) | {verdict(t)} |")
    lines += ["", f"Agreement on \"meaning kept\": {po:.1%} of loops, "
              f"Cohen's kappa {k:.2f}.", "",
              "## Each judge against the 40 human labels", "",
              f"Truth: `human-hw.csv` ({sum(labels.values())} kept, "
              f"{len(labels) - sum(labels.values())} broken). Positive = "
              "meaning kept. FP = the judge passes a text the humans call "
              "broken (the costly error, see 5b in evals.md).", "",
              "| judge | n | TP | FP | FN | TN | accuracy | precision | "
              "recall |", "|---|---|---|---|---|---|---|---|---|"]
    show = lambda v: "n/a" if v is None else f"{v:.2f}"
    for name, c in conf.items():
        lines.append(f"| {name} | {len(labelled)} | {c['TP']} | {c['FP']} | "
                     f"{c['FN']} | {c['TN']} | {show(c['accuracy'])} | "
                     f"{show(c['precision'])} | {show(c['recall'])} |")
    lines += ["", "## Cost (10/90 audit)", "",
              f"Judge calls only, on the same {len(ids)} loops. Tokens = input "
              "+ output; minutes = time inside the calls, retries included.",
              "", "| judge | tokens | cost (USD) | call minutes | "
              "per loop |", "|---|---|---|---|---|"]
    for name, (tok, cost, mins) in ((a, ta), (b, tb)):
        lines.append(f"| {name} | {tok:,} | {cost:.3f} | {mins:.1f} | "
                     f"${cost / len(ids):.5f}, {mins * 60 / len(ids):.1f} s |")
    lines += ["", f"Failed or refused {b} judge calls: {n_fail} "
              f"(`runs/failed-A-hw-judge-{b}.jsonl`)."]
    (RES / "ab2.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
