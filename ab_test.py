# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Paired A/B test: is version B really better than A, or was it luck?

uv run ab_test.py --a A --b B [--out ab.md]
One-sided paired permutation test: 10,000 random sign flips, seed 0.
"""
import argparse
import csv
import random
import sys
from pathlib import Path
from statistics import mean, stdev

RESULTS = Path(__file__).parent / "results"
FLIPS, SEED, ALPHA = 10_000, 0, 0.05
METRICS = [("judge_score", "main measure"), ("cosine_sim", "second measure")]


def load(version):
    with (RESULTS / f"{version}.csv").open(encoding="utf-8", newline="") as f:
        return {(r["text"], r["noise"], r["level"], r["seed"]): r
                for r in csv.DictReader(f)}


def permutation_p(diffs):
    """Share of random sign flips whose mean is at least the observed one.

    Under H0 the names A and B are interchangeable within a pair. The +1
    counts the observed result itself, so p is never exactly 0.
    """
    rng, observed = random.Random(SEED), sum(diffs)
    hits = sum(
        sum(d if rng.random() < 0.5 else -d for d in diffs) >= observed - 1e-9
        for _ in range(FLIPS))
    return (hits + 1) / (FLIPS + 1)


def compare(a, b, keys, metric):
    xa = [float(a[k][metric]) for k in keys]
    xb = [float(b[k][metric]) for k in keys]
    diffs = [y - x for x, y in zip(xa, xb)]
    sd = stdev(diffs)
    return {"a": mean(xa), "b": mean(xb), "diff": mean(diffs),
            "p": permutation_p(diffs),
            "effect": mean(diffs) / sd if sd else 0.0,
            "better": sum(d > 1e-9 for d in diffs),
            "worse": sum(d < -1e-9 for d in diffs)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="A")
    ap.add_argument("--b", default="B")
    ap.add_argument("--out", default="ab.md")
    args = ap.parse_args()
    a, b = load(args.a), load(args.b)
    if a.keys() != b.keys():
        sys.exit(f"not paired, loops without a partner: {a.keys() ^ b.keys()}")
    keys = sorted(a)
    res = {m: compare(a, b, keys, m) for m, _ in METRICS}
    lines = [f"# A/B test: {args.a} against {args.b}", "",
             f"**H0:** version {args.b} is not better than version {args.a}.",
             "", f"{len(keys)} pairs (same text, noise, level and seed). "
             f"One-sided paired permutation test, {FLIPS:,} sign flips, "
             f"seed {SEED}.", "",
             f"| measure | mean {args.a} | mean {args.b} | difference | p | "
             f"effect size | {args.b} better / worse / equal |",
             "|---|---|---|---|---|---|---|"]
    for m, role in METRICS:
        r = res[m]
        lines.append(
            f"| {m} ({role}) | {r['a']:.2f} | {r['b']:.2f} | {r['diff']:+.2f} "
            f"| {r['p']:.4f} | {r['effect']:.2f} | {r['better']} / "
            f"{r['worse']} / {len(keys) - r['better'] - r['worse']} |")
    main_p = res["judge_score"]["p"]
    verdict = (f"we reject H0 (p = {main_p:.4f} < {ALPHA}): version {args.b} "
               f"is probably better than {args.a}" if main_p < ALPHA else
               f"we do not reject H0 (p = {main_p:.4f}): an improvement of "
               f"{args.b} over {args.a} is not proven")
    lines += ["", f"**Conclusion:** on the judge score {verdict}."]
    (RESULTS / args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
