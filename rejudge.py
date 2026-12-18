# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Second A/B test: re-judge the scored loops with another judge model.

uv run rejudge.py --model haiku [--name A-hw] [--workers 4]
No new translations: each scored loop in runs/log-<name>.jsonl is judged
again with the same prompt (versions/judge.md) and the same message the
first judge saw (original, final, metrics recomputed locally). Writes
  runs/log-<name>-judge-<model>.jsonl     every judged loop, at once (resume)
  runs/failed-<name>-judge-<model>.jsonl  refused or failed judge calls
  results/<name>-judge-<model>.csv        one row per judged loop
Run it again to resume: judged loops are skipped.
"""
import argparse
import csv
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from claude_call import CallFailed, call
from judge_tools import metrics
from run_loop import CHECKS, parse_verdict, read

ROOT = Path(__file__).parent
LOCK = threading.Lock()
FIELDS = ["id", "text", "noise", "level", "seed", "judge_score",
          "meaning_preserved", "judge_tokens", "judge_cost_usd",
          "judge_seconds", "attempts", "model"]


def jsonl(path):
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()
            if l.strip()]


def judge_one(log, model, prompt):
    with LOCK:  # one embedding model, used by one thread at a time
        measured = metrics(log["original"], log["final"])
    # The first judge saw these same numbers: stop if they do not match.
    for k in ("cosine_sim", "levenshtein_sim"):
        if abs(measured[k] - log["row"][k]) > 0.002:
            raise SystemExit(f"{log['id']}: {k} {measured[k]} differs from "
                             f"the log ({log['row'][k]}): not the same input")
    message = (f"ORIGINAL:\n{log['original']}\n\nFINAL:\n{log['final']}\n\n"
               f"METRICS: {json.dumps(measured)}")
    judge = call(model, prompt, message, parse=parse_verdict)
    verdict = judge["parsed"]
    score = sum(verdict[k] for k in CHECKS) + (not verdict["invented"])
    row = {k: log[k] for k in ("id", "text", "noise", "level", "seed")}
    row |= {"judge_score": score,
            "meaning_preserved": verdict["meaning_preserved"],
            "judge_tokens": judge["input_tokens"] + judge["output_tokens"],
            "judge_cost_usd": round(judge["cost_usd"], 6),
            "judge_seconds": round(judge["seconds"], 1),
            "attempts": judge["attempts"], "model": judge["model"]}
    return {"id": log["id"], "judge": verdict, "row": row}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--name", default="A-hw")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    tag = f"{args.name}-judge-{args.model}"
    with (ROOT / f"results/{args.name}.csv").open(encoding="utf-8") as f:
        scored = {r["id"] for r in csv.DictReader(f)}
    loops = [l for l in jsonl(ROOT / f"runs/log-{args.name}.jsonl")
             if l["id"] in scored]
    out_log = ROOT / f"runs/log-{tag}.jsonl"
    done = {d["id"]: d for d in jsonl(out_log)}
    todo = [l for l in loops if l["id"] not in done]
    prompt = read(ROOT / "versions/judge.md")
    print(f"{len(loops)} scored loops, {len(done)} already judged by "
          f"{args.model}, {len(todo)} to do", flush=True)

    start, failed, in_a_row = time.perf_counter(), 0, 0
    pool = ThreadPoolExecutor(args.workers)
    try:
        with out_log.open("a", encoding="utf-8") as log_file, \
                (ROOT / f"runs/failed-{tag}.jsonl").open(
                    "a", encoding="utf-8") as fail_file:
            futures = {pool.submit(judge_one, l, args.model, prompt): l
                       for l in todo}
            for i, fut in enumerate(as_completed(futures), 1):
                loop_id = futures[fut]["id"]
                try:
                    d = fut.result()
                except CallFailed as err:
                    failed += 1
                    in_a_row = 0 if err.refused else in_a_row + 1
                    kind = "REFUSED" if err.refused else "FAILED"
                    print(f"[{i}/{len(todo)}] {loop_id} {kind}: {err}",
                          flush=True)
                    fail_file.write(json.dumps(
                        {"id": loop_id, "refused": err.refused,
                         "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                         "error": str(err)}, ensure_ascii=False) + "\n")
                    fail_file.flush()
                    if in_a_row == 5:
                        print("too many failures in a row, stopping")
                        break
                    continue
                in_a_row = 0
                log_file.write(json.dumps(d, ensure_ascii=False) + "\n")
                log_file.flush()
                done[d["id"]] = d
                r = d["row"]
                print(f"[{i}/{len(todo)}] {loop_id} judge {r['judge_score']} "
                      f"kept={r['meaning_preserved']}", flush=True)
    finally:
        pool.shutdown(wait=True, cancel_futures=True)

    rows = sorted((d["row"] for d in done.values()), key=lambda r: r["id"])
    with (ROOT / f"results/{tag}.csv").open("w", encoding="utf-8",
                                            newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    new = [d["row"] for d in done.values() if d["id"] in
           {l["id"] for l in todo}]
    print(f"this run: {len(new)} judged, {failed} failed | "
          f"{sum(r['judge_tokens'] for r in new)} tokens | "
          f"${sum(r['judge_cost_usd'] for r in new):.3f} | "
          f"{sum(r['judge_seconds'] for r in new) / 60:.1f} call-min | "
          f"{time.perf_counter() - start:.0f}s on the clock\n"
          f"saved {tag}.csv: {len(rows)} rows")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
