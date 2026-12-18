# Second A/B test: judge sonnet (A) vs judge haiku (B)

Same final texts, same judge prompt (`versions/judge.md`), same metrics in the message. No new translation loops. 167 loops judged by both. The 31 refused loops have no final text and are not in the test.

**H0:** both judges give the same scores (the difference B - A is 0 on average). **H1:** they differ, in either direction.

Test: two-sided paired permutation test, 10,000 random sign flips, seed 0, alpha 0.05. Effect size: Cohen's d_z = mean difference / SD of the differences.

| measure | mean A (sonnet) | mean B (haiku) | B - A | B higher / lower / same | p (two-sided) | d_z | result |
|---|---|---|---|---|---|---|---|
| judge score (0-5) | 1.75 | 1.81 | +0.07 | 34 / 22 / 111 | 0.2101 | +0.11 (negligible) | **keep H0** |
| meaning kept (share yes) | 0.23 | 0.13 | -0.10 | 0 / 16 / 151 | 0.0001 | -0.32 (small) | **reject H0** |

Agreement on "meaning kept": 90.4% of loops, Cohen's kappa 0.68.

## Each judge against the 40 human labels

Truth: `human-hw.csv` (10 kept, 30 broken). Positive = meaning kept. FP = the judge passes a text the humans call broken (the costly error, see 5b in evals.md).

| judge | n | TP | FP | FN | TN | accuracy | precision | recall |
|---|---|---|---|---|---|---|---|---|
| sonnet | 40 | 10 | 2 | 0 | 28 | 0.95 | 0.83 | 1.00 |
| haiku | 40 | 6 | 0 | 4 | 30 | 0.90 | 1.00 | 0.60 |

## Cost (10/90 audit)

Judge calls only, on the same 167 loops. Tokens = input + output; minutes = time inside the calls, retries included.

| judge | tokens | cost (USD) | call minutes | per loop |
|---|---|---|---|---|
| sonnet | 303,335 | 1.030 | 9.6 | $0.00617, 3.4 s |
| haiku | 393,805 | 0.096 | 14.6 | $0.00057, 5.2 s |

Failed or refused haiku judge calls: 0 (`runs/failed-A-hw-judge-haiku.jsonl`).
