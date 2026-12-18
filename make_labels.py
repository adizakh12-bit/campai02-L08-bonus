# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Make a blind labelling sheet: no scores, no noise level, neutral ids.

uv run make_labels.py --version A --per-condition 2 --seed 1 --exclude ID,ID
Writes results/human.csv (to fill in), human-read.md (easier to read) and
human_key.csv (neutral id -> loop id; do not open before labelling).
"""
import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"


def has_labels(path):
    if not path.exists():
        return False
    with path.open(encoding="utf-8-sig", newline="") as f:
        return any((r.get("human_kept") or "").strip() for r in csv.DictReader(f))


def write_csv(path, fields, rows):
    # utf-8-sig: Excel then recognises the encoding.
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="A")
    ap.add_argument("--per-condition", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--exclude", default="", help="loop ids already discussed")
    args = ap.parse_args()
    if has_labels(RESULTS / "human.csv"):
        sys.exit("human.csv already has labels: move it away first")
    excluded = set(filter(None, args.exclude.split(",")))
    groups = defaultdict(list)
    with (ROOT / f"runs/log-{args.version}.jsonl").open(encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if d["id"] not in excluded:
                groups[d["noise"], d["level"]].append(d)
    rng = random.Random(args.seed)
    picked = []
    for key in sorted(groups):
        pool = sorted(groups[key], key=lambda d: d["id"])
        picked += rng.sample(pool, args.per_condition)
    rng.shuffle(picked)
    rows = [{"id": f"h{i:02d}", "original": d["original"], "final": d["en"],
             "human_kept": "", "loop_id": d["id"]}
            for i, d in enumerate(picked, 1)]
    write_csv(RESULTS / "human.csv",
              ["id", "original", "final", "human_kept"], rows)
    write_csv(RESULTS / "human_key.csv", ["id", "loop_id"], rows)
    page = ["# Blind labelling sheet",
            "Question for each pair: **was the meaning kept?** "
            "Write yes or no in human.csv, column human_kept."]
    for r in rows:
        page += [f"## {r['id']}", f"**Original**\n\n{r['original']}",
                 f"**Final**\n\n{r['final']}"]
    (RESULTS / "human-read.md").write_text("\n\n".join(page) + "\n",
                                           encoding="utf-8")
    print(f"{len(rows)} pairs written to human.csv and human-read.md")


if __name__ == "__main__":
    main()
