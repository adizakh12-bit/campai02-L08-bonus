# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Agreement between two blind labellers: percent agreement and Cohen's kappa.

uv run agreement.py [--a results/human_a.csv] [--b results/human_b.csv]
Prints both numbers and every row where the two disagree, with its texts.
uv run agreement.py --resolve h21=no,h24=no --out results/human-hw.csv
also writes the final labels: the shared answer where A and B agree, the
given decision where they do not (every disagreement must be decided).
No key, score or noise level is read: the disagreements stay blind.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).parent
VALUES = {"yes": True, "y": True, "no": False, "n": False}


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = {r["id"]: r for r in csv.DictReader(f)}
    for r in rows.values():
        value = (r["human_kept"] or "").strip().lower()
        if value not in VALUES:
            sys.exit(f"{path.name} {r['id']}: human_kept is {value!r}, "
                     "expected yes or no")
        r["kept"] = VALUES[value]
    return rows


def kappa(a, b):
    """Cohen's kappa for two yes/no lists: (po - pe) / (1 - pe)."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return po, pe, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="results/human_a.csv")
    ap.add_argument("--b", default="results/human_b.csv")
    ap.add_argument("--resolve", default="", help="id=yes|no,... decisions")
    ap.add_argument("--out", help="write the final labels to this CSV")
    args = ap.parse_args()
    a, b = load(ROOT / args.a), load(ROOT / args.b)
    if a.keys() != b.keys():
        sys.exit("the two files do not have the same ids")
    for i in a:
        if (a[i]["original"], a[i]["final"]) != (b[i]["original"], b[i]["final"]):
            sys.exit(f"{i}: the texts differ between the two files")
    ids = sorted(a)
    ka, kb = [a[i]["kept"] for i in ids], [b[i]["kept"] for i in ids]
    po, pe, k = kappa(ka, kb)
    both_yes = sum(x and y for x, y in zip(ka, kb))
    both_no = sum(not x and not y for x, y in zip(ka, kb))
    print(f"{len(ids)} rows | A yes {sum(ka)}, B yes {sum(kb)} | "
          f"both yes {both_yes}, both no {both_no}, disagree "
          f"{len(ids) - both_yes - both_no}")
    print(f"agreement {po:.1%} | chance agreement {pe:.1%} | "
          f"Cohen's kappa {k:.3f}")
    for i in ids:
        if ka[ids.index(i)] != kb[ids.index(i)]:
            print(f"\n=== {i}: A {a[i]['human_kept']}, B {b[i]['human_kept']}"
                  f"\nORIGINAL: {a[i]['original']}\nFINAL:    {a[i]['final']}")
    if args.out:
        write_final(ids, a, b, args.resolve, ROOT / args.out)


def write_final(ids, a, b, resolve, path):
    decided = {}
    for item in filter(None, resolve.split(",")):
        i, _, value = item.partition("=")
        if value.strip().lower() not in VALUES:
            sys.exit(f"--resolve {item}: use id=yes or id=no")
        decided[i.strip()] = VALUES[value.strip().lower()]
    open_ids = [i for i in ids if a[i]["kept"] != b[i]["kept"]
                and i not in decided]
    if open_ids:
        sys.exit("decide these first: " + ", ".join(open_ids))
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "original", "final", "human_kept", "human_a",
                    "human_b", "decided"])
        for i in ids:
            agree = a[i]["kept"] == b[i]["kept"]
            kept = a[i]["kept"] if agree else decided[i]
            w.writerow([i, a[i]["original"], a[i]["final"],
                        "yes" if kept else "no", a[i]["human_kept"],
                        b[i]["human_kept"], "" if agree else "yes"])
    print(f"\nwrote {path.name}: {len(ids)} final labels "
          f"({len(ids) - len(decided)} agreed, {len(decided)} decided)")


if __name__ == "__main__":
    main()
