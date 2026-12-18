# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""The manager: text -> noise -> loop of 3 translators -> judge, whole grid.

uv run run_loop.py --version A [--texts t1,t2] [--workers 4]
English texts run EN-FR-HE-EN, Hebrew texts HE-EN-FR-HE. The default is the
homework grid (no noise, then char and word noise 10-50%, seeds 42-44), saved
as A-hw; add --grid class for the small class grid, saved as A.
Every finished loop is logged at once: run the same command again to resume.
"""
import argparse
import csv
import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from claude_call import CallFailed, call
from judge_tools import metrics
from noise import add_noise, is_hebrew

ROOT = Path(__file__).parent
# grid: noise levels, seeds, suffix of the output files
GRIDS = {"homework": ((0.1, 0.2, 0.3, 0.4, 0.5), (42, 43, 44), "-hw"),
         "class": ((0.2, 0.4), (42,), "")}
STEPS, STEPS_HE = ("fr", "he", "en"), ("en", "fr", "he")
MAX_FAILS_IN_A_ROW = 5  # then stop: probably a usage limit or no network
TRANSLATOR_MODEL, JUDGE_MODEL = "haiku", "sonnet"
CHECKS = ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok")
FIELDS = ["id", "text", "noise", "level", "seed", "cosine_sim",
          "levenshtein_sim", "judge_score", "meaning_preserved",
          "input_tokens", "output_tokens", "cost_usd", "seconds",
          "translator_tokens", "translator_cost_usd", "translator_seconds",
          "judge_tokens", "judge_cost_usd", "judge_seconds"]
LOCK = threading.Lock()


def read(path):
    return path.read_text(encoding="utf-8").strip()


def parse_verdict(reply):
    """Take the first JSON object and insist on five real true/false answers."""
    start = reply.find("{")
    if start < 0:
        raise ValueError(f"judge gave no JSON: {reply[:200]}")
    verdict, _ = json.JSONDecoder().raw_decode(reply[start:])
    for key in (*CHECKS, "invented"):
        if not isinstance(verdict.get(key), bool):
            raise ValueError(f"judge gave no true/false for {key}")
    return verdict


def total(calls, key):
    return sum(c[key] for c in calls)


def loop_id(text_id, noise, level, seed):
    return f"{text_id}-{noise}-{level}-{seed}"


def fingerprint(original, noise, level, seed, prompts):
    """Changes when the input, a prompt or a model changes."""
    parts = [original, add_noise(original, noise, level, seed),
             TRANSLATOR_MODEL, JUDGE_MODEL, prompts]
    data = json.dumps(parts, sort_keys=True).encode()
    return hashlib.sha256(data).hexdigest()[:12]


def load_log(path):
    """Finished loops by id. A half-written last line is dropped."""
    if not path.exists():
        return {}
    # Bytes, because an interruption can cut a Hebrew letter in half.
    lines, done = path.read_bytes().rstrip(b"\n").split(b"\n"), {}
    for n, line in enumerate(lines, 1):
        try:
            log = json.loads(line)
        except ValueError:
            if n < len(lines):
                sys.exit(f"{path.name} line {n} is damaged")
            continue
        done[log["id"]] = log
    tidy = path.with_suffix(".tmp")
    tidy.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n"
                            for d in done.values()), encoding="utf-8")
    os.replace(tidy, path)
    return done


def run_one(text_id, original, noise, level, seed, prompts):
    noisy = add_noise(original, noise, level, seed)
    log = {"id": loop_id(text_id, noise, level, seed), "text": text_id,
           "noise": noise, "level": level, "seed": seed,
           "fingerprint": fingerprint(original, noise, level, seed, prompts),
           "original": original, "noisy": noisy}
    current, calls = noisy, []
    for step in STEPS_HE if is_hebrew(original) else STEPS:
        try:
            calls.append(call(TRANSLATOR_MODEL, prompts[step], current))
        except CallFailed as err:  # say which agent failed
            raise CallFailed(f"translator-{step}: {err}",
                             refused=err.refused) from err
        current = log[step] = calls[-1]["text"]
    log["final"] = current
    with LOCK:  # one embedding model, used by one thread at a time
        measured = metrics(original, current)
    message = (f"ORIGINAL:\n{original}\n\nFINAL:\n{current}\n\n"
               f"METRICS: {json.dumps(measured)}")
    try:
        judge = call(JUDGE_MODEL, prompts["judge"], message,
                     parse=parse_verdict)
    except CallFailed as err:
        raise CallFailed(f"judge: {err}", refused=err.refused) from err
    verdict = judge["parsed"]
    # Count the checks here: the model's own sum is not reliable.
    score = sum(verdict[k] for k in CHECKS) + (not verdict["invented"])
    both = calls + [judge]
    row = {k: log[k] for k in ("id", "text", "noise", "level", "seed")}
    row |= {"cosine_sim": measured["cosine_sim"],
            "levenshtein_sim": measured["levenshtein_sim"],
            "judge_score": score,
            "meaning_preserved": verdict["meaning_preserved"],
            "input_tokens": total(both, "input_tokens"),
            "output_tokens": total(both, "output_tokens"),
            "cost_usd": round(total(both, "cost_usd"), 6),
            "seconds": round(total(both, "seconds"), 1)}
    for who, part in (("translator", calls), ("judge", [judge])):
        row[f"{who}_tokens"] = (total(part, "input_tokens")
                                + total(part, "output_tokens"))
        row[f"{who}_cost_usd"] = round(total(part, "cost_usd"), 6)
        row[f"{who}_seconds"] = round(total(part, "seconds"), 1)
    log |= {"judge": verdict, "row": row, "attempts": total(both, "attempts"),
            "models": [c["model"] for c in both]}
    return log


def save_csv(path, rows):
    rows = sorted(rows, key=lambda r: (r["text"], r["noise"] != "none",
                                       r["noise"], r["level"], r["seed"]))
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def run_jobs(jobs, workers, log_path, fail_path):
    """Run the jobs, log each finished loop at once, return (logs, failed).

    A failed or refused loop gets no row and no score (so it never counts as
    0 in an average); it is written to fail_path and retried on the next run.
    """
    logs, failed, in_a_row = [], 0, 0
    pool = ThreadPoolExecutor(workers)
    try:
        with log_path.open("a", encoding="utf-8") as log_file, \
                fail_path.open("a", encoding="utf-8") as fail_file:
            futures = {pool.submit(run_one, *job): job for job in jobs}
            for i, future in enumerate(as_completed(futures), 1):
                job = futures[future]
                name = f"[{i}/{len(jobs)}] {loop_id(job[0], *job[2:5])}"
                try:
                    log = future.result()
                except CallFailed as err:
                    # A refusal is a real answer, not a broken connection or
                    # a usage limit, so it does not count toward the stop.
                    failed = failed + 1
                    in_a_row = 0 if err.refused else in_a_row + 1
                    kind = "REFUSED" if err.refused else "FAILED"
                    print(f"{name} {kind}: {err}", flush=True)
                    fail_file.write(json.dumps(
                        {"id": loop_id(job[0], *job[2:5]),
                         "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                         "refused": err.refused,
                         "error": str(err)}, ensure_ascii=False) + "\n")
                    fail_file.flush()
                    if in_a_row == MAX_FAILS_IN_A_ROW:
                        print("too many failures in a row, stopping")
                        break
                    continue
                in_a_row = 0
                log_file.write(json.dumps(log, ensure_ascii=False) + "\n")
                log_file.flush()
                logs.append(log)
                r = log["row"]
                print(f"{name} cos {r['cosine_sim']:.2f} judge "
                      f"{r['judge_score']} kept={r['meaning_preserved']}",
                      flush=True)
    finally:  # also on Ctrl+C: do not start the loops that are still waiting
        pool.shutdown(wait=True, cancel_futures=True)
    return logs, failed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--grid", choices=GRIDS, default="homework")
    ap.add_argument("--texts", help="comma list, e.g. t1,t2 (default: all)")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    levels, seeds, suffix = GRIDS[args.grid]
    name = args.version + suffix
    prompts = {s: read(ROOT / f"versions/{args.version}/translator-{s}.md")
               for s in STEPS}
    prompts["judge"] = read(ROOT / "versions/judge.md")
    texts = {p.stem: read(p) for p in sorted((ROOT / "texts").glob("t*.txt"))}
    if args.texts:
        texts = {t: texts[t] for t in args.texts.split(",")}
    conditions = [("none", 0.0)] + [(n, lv) for n in ("char", "word")
                                    for lv in levels]
    jobs = [(t, texts[t], n, lv, seed, prompts)
            for t in texts for n, lv in conditions for seed in seeds]

    log_path = ROOT / f"runs/log-{name}.jsonl"
    done = load_log(log_path)
    todo = []
    for job in jobs:
        old = done.get(loop_id(job[0], *job[2:5]))
        if old is None:
            todo.append(job)
        elif "fingerprint" not in old and old["original"] == job[1]:
            continue  # class logs, made before fingerprints were added
        elif old.get("fingerprint") != fingerprint(*job[1:]):
            sys.exit(f"{old['id']} in {log_path.name} was made with another "
                     "text, prompt or model: move that log away first")
    print(f"{len(jobs)} loops, {len(jobs) - len(todo)} already done")
    start = time.perf_counter()
    logs, failed = run_jobs(todo, args.workers, log_path,
                            ROOT / f"runs/failed-{name}.jsonl")
    rows = [log["row"] for log in logs]
    everything = [log["row"] for log in done.values()] + rows
    save_csv(ROOT / f"results/{name}.csv", everything)
    print(f"this run: {len(rows)} loops, {failed} failed | "
          f"{total(rows, 'input_tokens')} tokens in, "
          f"{total(rows, 'output_tokens')} out | "
          f"${total(rows, 'cost_usd'):.2f} | "
          f"{time.perf_counter() - start:.0f}s\n"
          f"saved {name}.csv: {len(everything)} rows")


if __name__ == "__main__":
    main()
