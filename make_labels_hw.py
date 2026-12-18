# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Blind labelling sheets for two people, bonus run (A-hw).

uv run make_labels_hw.py [--seed 1]
Picks 40 scored loops: 5 clean, 19 at noise 10-30%, 16 at noise 40-50%,
char and word noise each half of the noisy ones, at most one loop per
(text, noise, level), every text at least 5 times. Writes
  results/human_a.csv, results/human_b.csv   same rows; fill in human_kept
  results/human-read-hw.md                   the same pairs, easier to read
  results/human_key_hw.csv                   neutral id -> loop id
                                             (do NOT open before labelling)
No score, noise level, seed or judge answer is in the three labelling files.
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
N_CLEAN, N_MID, N_HIGH, MIN_PER_TEXT = 5, 19, 16, 5
OUT = ["human_a.csv", "human_b.csv", "human-read-hw.md", "human_key_hw.csv"]


def write_csv(path, fields, rows):
    # utf-8-sig: Excel then recognises the encoding (and the Hebrew).
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def pick(loops, rng):
    """One draw: one loop per (text, noise, level), quotas by band and type."""
    groups = defaultdict(list)
    for d in loops:
        groups[d["text"], d["noise"], d["level"]].append(d)
    one = [rng.choice(sorted(g, key=lambda d: d["id"]))
           for _, g in sorted(groups.items())]
    clean = [d for d in one if d["noise"] == "none"]  # one per text
    band = lambda d, lo, hi: d["noise"] != "none" and lo <= d["level"] <= hi
    picked = rng.sample(clean, N_CLEAN)
    for lo, hi, n in ((0.1, 0.3, N_MID), (0.4, 0.5, N_HIGH)):
        for noise, k in (("char", (n + 1) // 2), ("word", n // 2)):
            pool = [d for d in one if d["noise"] == noise and band(d, lo, hi)]
            picked += rng.sample(pool, k)
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    for name in OUT:
        if (RESULTS / name).exists():
            sys.exit(f"results/{name} already exists: move it away first")
    with (RESULTS / "A-hw.csv").open(encoding="utf-8") as f:
        scored = {r["id"] for r in csv.DictReader(f)}
    loops = [json.loads(l) for l in (ROOT / "runs/log-A-hw.jsonl")
             .read_text(encoding="utf-8").splitlines() if l.strip()]
    loops = [d for d in loops if d["id"] in scored]
    texts = {d["text"] for d in loops}

    rng = random.Random(args.seed)
    for _ in range(1000):  # redraw until every text is well represented
        picked = pick(loops, rng)
        per_text = Counter(d["text"] for d in picked)
        if set(per_text) == texts and min(per_text.values()) >= MIN_PER_TEXT:
            break
    else:
        sys.exit("no draw met the per-text minimum")
    rng.shuffle(picked)

    rows = [{"id": f"h{i:02d}", "original": d["original"], "final": d["final"],
             "human_kept": "", "loop_id": d["id"]}
            for i, d in enumerate(picked, 1)]
    for name in ("human_a.csv", "human_b.csv"):
        write_csv(RESULTS / name, ["id", "original", "final", "human_kept"],
                  rows)
    write_csv(RESULTS / "human_key_hw.csv", ["id", "loop_id"], rows)
    page = ["# Blind labelling sheet (bonus run)",
            "Each person labels **alone**, without talking about the pairs, "
            "in their own file: person A in `human_a.csv`, person B in "
            "`human_b.csv` (column `human_kept`).",
            "Question for each pair: **was the meaning of the original kept "
            "in the final text?** Write `yes` or `no`. Count meaning as lost "
            "if a name, number, date or negation changed, or if something "
            "was added or left out that changes what the text says.",
            "Do not open `human_key_hw.csv` until both files are complete."]
    for r in rows:
        page += [f"## {r['id']}", f"**Original**\n\n{r['original']}",
                 f"**Final**\n\n{r['final']}", "---"]
    (RESULTS / "human-read-hw.md").write_text("\n\n".join(page) + "\n",
                                              encoding="utf-8")
    level = Counter("clean" if d["noise"] == "none" else
                    f"{d['noise']} {'40-50' if d['level'] >= 0.4 else '10-30'}"
                    for d in picked)
    print(f"{len(rows)} pairs | per text {dict(sorted(per_text.items()))} | "
          f"{dict(sorted(level.items()))}")


if __name__ == "__main__":
    main()
