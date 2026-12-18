# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""10/90 audit for the whole bonus run, from the logs. No API calls.

uv run audit_hw.py   -> prints a markdown audit
Building = the translator calls (the product: the translation loops).
Testing  = the sonnet judge (in the loops) + the haiku re-judge.
Measured: what the logs record. Estimated (marked): what they do not record:
  - refused calls: the log keeps the cost, tokens and API time of the LAST
    of 3 attempts only; the other 2 are assumed equal to it;
  - a loop refused at translator-he had one translator-fr call that worked
    but was not logged; assumed equal to an average translator call;
  - retried attempts: their cost and tokens are counted if the reply came
    back but was unusable, their time never is; extra attempts are timed
    at the average call time of their kind.
"""
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent
RUNS = ROOT / "runs"


def jsonl(name):
    path = RUNS / name
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()
            if l.strip()] if path.exists() else []


def refusal_usage(error):
    """Cost, tokens and API seconds of the last attempt, from the error text."""
    text = error[error.index("{"):]
    cost = float(text.split("'total_cost_usd': ")[1].split(",")[0])
    tok = sum(int(text.split(f"'{k}': ")[1].split(",")[0].split("}")[0])
              for k in ("input_tokens", "cache_creation_input_tokens",
                        "cache_read_input_tokens", "output_tokens"))
    secs = int(text.split("'duration_api_ms': ")[1].split(",")[0]) / 1000
    return cost, tok, secs


def main():
    loops = jsonl("log-A-hw.jsonl")
    haiku = jsonl("log-A-hw-judge-haiku.jsonl")
    refused = jsonl("failed-A-hw.jsonl")
    # measured, from the scored loops
    m = {"build": [0.0, 0, 0.0], "sonnet": [0.0, 0, 0.0], "haiku": [0.0, 0, 0.0]}
    for l in loops:
        r = l["row"]
        m["build"] = [m["build"][0] + r["translator_cost_usd"],
                      m["build"][1] + r["translator_tokens"],
                      m["build"][2] + r["translator_seconds"]]
        m["sonnet"] = [m["sonnet"][0] + r["judge_cost_usd"],
                       m["sonnet"][1] + r["judge_tokens"],
                       m["sonnet"][2] + r["judge_seconds"]]
    for d in haiku:
        r = d["row"]
        m["haiku"] = [m["haiku"][0] + r["judge_cost_usd"],
                      m["haiku"][1] + r["judge_tokens"],
                      m["haiku"][2] + r["judge_seconds"]]
    # refused translator calls: last attempt measured, 2 more estimated
    ref_last = [refusal_usage(f["error"]) for f in refused]
    ref_m = [sum(x[i] for x in ref_last) for i in range(3)]
    ref_e = [2 * v for v in ref_m]
    # averages per call, for the estimates
    n_tr = 3 * len(loops)
    tr_call = [m["build"][i] / n_tr for i in range(3)]
    so_call = [m["sonnet"][i] / len(loops) for i in range(3)]
    ha_call = [m["haiku"][i] / len(haiku) for i in range(3)]
    he_refused = sum(f["error"].startswith("translator-he") for f in refused)
    lost_fr = [he_refused * v for v in tr_call]
    # extra attempts: time only (cost and tokens of usable replies counted)
    extra_loop = sum(l["attempts"] - 4 for l in loops)
    extra_haiku = sum(d["row"]["attempts"] - 1 for d in haiku)
    # the loop log does not say which call was retried: time at the loop
    # mean, split 3:1 between translators and judge (3 vs 1 call per loop)
    loop_call_s = (m["build"][2] + m["sonnet"][2]) / (4 * len(loops))
    extra_s_loop = extra_loop * loop_call_s
    extra_s_haiku = extra_haiku * ha_call[2]

    build_m = [m["build"][i] + ref_m[i] for i in range(3)]
    build_e = [ref_e[0] + lost_fr[0], ref_e[1] + lost_fr[1],
               ref_e[2] + lost_fr[2] + extra_s_loop * 0.75]
    test_m = [m["sonnet"][i] + m["haiku"][i] for i in range(3)]
    test_e = [0, 0, extra_s_loop * 0.25 + extra_s_haiku]

    def row(name, b, t, fmt):
        share = t / (b + t)
        return f"| {name} | {b:{fmt}} | {t:{fmt}} | {share:.0%} |"

    print(f"loops scored {len(loops)}, haiku judged {len(haiku)}, refused "
          f"loop attempts {len(refused)} (x3 calls), refused at he "
          f"{he_refused}, extra attempts: loops {extra_loop}, haiku "
          f"{extra_haiku}")
    print("\nmeasured parts:")
    for k, v in m.items():
        print(f"  {k:<7} ${v[0]:.3f}  {v[1]:,} tok  {v[2] / 60:.1f} min")
    print(f"  refused last attempts ${ref_m[0]:.4f} {ref_m[1]:,} tok "
          f"{ref_m[2] / 60:.2f} min (API time)")
    print("estimated parts:")
    print(f"  refused other 2 attempts ${ref_e[0]:.4f} {ref_e[1]:,} tok "
          f"{ref_e[2] / 60:.2f} min")
    print(f"  lost translator-fr calls ({he_refused}) ${lost_fr[0]:.4f} "
          f"{lost_fr[1]:,.0f} tok {lost_fr[2] / 60:.2f} min")
    print(f"  retry time: loops {extra_s_loop / 60:.1f} min, haiku "
          f"{extra_s_haiku / 60:.1f} min")
    print("\n| | Building (translators) | Testing (both judges) | Testing share |")
    print("|---|---|---|---|")
    tot_b = [build_m[i] + build_e[i] for i in range(3)]
    tot_t = [test_m[i] + test_e[i] for i in range(3)]
    print(row("Cost (USD), measured", build_m[0], test_m[0], ".3f"))
    print(row("Cost (USD), with estimates", tot_b[0], tot_t[0], ".3f"))
    print(row("Tokens, measured", build_m[1], test_m[1], ",.0f"))
    print(row("Tokens, with estimates", tot_b[1], tot_t[1], ",.0f"))
    print(row("Call minutes, measured", build_m[2] / 60, test_m[2] / 60, ".1f"))
    print(row("Call minutes, with estimates", tot_b[2] / 60, tot_t[2] / 60,
              ".1f"))
    print("\ntesting split: sonnet ${:.3f} {:,} tok {:.1f} min | haiku ${:.3f} "
          "{:,} tok {:.1f} min".format(m["sonnet"][0], m["sonnet"][1],
                                       m["sonnet"][2] / 60, m["haiku"][0],
                                       m["haiku"][1], m["haiku"][2] / 60))


if __name__ == "__main__":
    main()
