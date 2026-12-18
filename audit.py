# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""10/90 audit: the product calls against the testing calls, from the CSVs.

uv run audit.py --product A --reruns B
Product = the translators of one version. Testing = its judge + all reruns.
"""
import argparse
import csv
from pathlib import Path

RESULTS = Path(__file__).parent / "results"
KINDS = [("tokens", 1, ",.0f"), ("cost_usd", 1, ".3f"), ("seconds", 60, ".1f")]
NAMES = {"tokens": "tokens", "cost_usd": "cost (USD)", "seconds": "call minutes"}


def add_up(version, who, kind):
    with (RESULTS / f"{version}.csv").open(encoding="utf-8", newline="") as f:
        return sum(float(r[f"{who}_{kind}"]) for r in csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--product", default="A")
    ap.add_argument("--reruns", default="B", help="comma list of versions")
    args = ap.parse_args()
    print("| | product | judge | reruns | product share | testing share |")
    print("|---|---|---|---|---|---|")
    for kind, unit, fmt in KINDS:
        product = add_up(args.product, "translator", kind) / unit
        judge = add_up(args.product, "judge", kind) / unit
        reruns = sum(add_up(v, w, kind) for v in args.reruns.split(",")
                     for w in ("translator", "judge")) / unit
        share = product / (product + judge + reruns)
        print(f"| {NAMES[kind]} | {product:{fmt}} | {judge:{fmt}} | "
              f"{reruns:{fmt}} | {share:.0%} | {1 - share:.0%} |")


if __name__ == "__main__":
    main()
