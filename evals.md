# L08 evals: can we trust the translation loop?

**Short answer:** only on clean text.

- **Bonus run** (6 texts, one in Hebrew; letter and word noise 0–50%; 3 seeds; 198 loops): the judge (sonnet) found the meaning kept in 15 of 18 clean loops, 9 of 18 at 10% letter noise and 3 of 18 at 10% word noise. From 40% letter noise and 20% word noise it was kept in none, apart from 1 loop at 30% word noise. At high noise the model also refused up to half the loops (5a).
- **The checks:** cosine alone is not safe. FP reaches 0 only at a threshold of 0.95, and only just (5b). A haiku judge passed no broken text, against 2 for sonnet, at a tenth of the cost, but it rejected 4 good ones (5c).
- **Class run:** without noise the meaning survived in 3 of 4 loops (version A) and 4 of 4 (version B). At 40% noise it survived in none. Version B is not proven better than A (p = 0.26).

## 1. Setup

- **Loop:** EN → FR → HE → EN. Each call is a new `claude -p` process with a clean context and no tools.
- **Models:** translators `claude-haiku-5-5`, judge `claude-sonnet-5-5`, embeddings `paraphrase-multilingual-MiniLM-L12-v2`.
- **Test set:** 4 English texts on marketing communication (79–83 words): abstract, news, idioms, facts. All names are fictitious.
- **Noise:** none, letters 20/40%, words 20/40%, seed 42, added before the first translator only. 20 loops per version.
- **Judge:** five yes/no checks (meaning, names, numbers, negation, nothing invented). The code counts them (0–5), because the judge added them up wrongly in testing.

## 2. Results

| Noise | Judge A | Judge B | Cosine A | Cosine B | Kept A | Kept B |
|---|---|---|---|---|---|---|
| none | 4.00 | 4.75 | 0.72 | 0.95 | 3/4 | 4/4 |
| letters 20% | 3.00 | 2.75 | 0.94 | 0.88 | 2/4 | 1/4 |
| letters 40% | 1.25 | 1.75 | 0.70 | 0.70 | 0/4 | 0/4 |
| words 20% | 1.50 | 1.25 | 0.72 | 0.69 | 0/4 | 0/4 |
| words 40% | 0.50 | 0.75 | 0.62 | 0.48 | 0/4 | 0/4 |

Data: [A.csv](results/A.csv), [B.csv](results/B.csv). Graphs: [A](results/noise-A.png), [B](results/noise-B.png).

**A/B test** ([ab.md](results/ab.md)): judge score 2.05 → 2.25, p = 0.26, effect size 0.22. H0 is not rejected. One loop (`t2`, no noise) gives 3 of the 4 points gained.

**Judging the judges:** accuracy against our 10 labels.

| Labels | Judge agent | Cosine ≥ 0.85 |
|---|---|---|
| [Original, blind](results/confusion.md) | 0.70 | 0.60 |
| [Corrected](results/confusion-corrected.md) | 0.90 | 0.80 |

We corrected two slips (`h02`, `h04`) after seeing the judge's answers, so the second row is not blind. The original labels are kept in `human.csv`.

**Typical failure:** `translator-he` sometimes adds its own comments. In A, this ruined `t2` without noise. It also happened in B.

## 3. When does each metric lie?

- **Levenshtein:** when a few letters change the facts. `t2` with 20% letter noise scored 0.83, although 3 March became 3 May.
- **Cosine:** when the topic stays but a fact changes. In `h10` a "regional museum" became "an ergonomic system and a jingle", and cosine was still 0.94.
- **Judge agent:** when the line is a matter of opinion. It gave `h08` 5/5, and we marked it broken.

## 4. 10/90 audit (`audit.py`)

Product = version A translators. Testing = judge + the whole version B run.

| | Product | Testing | Testing share |
|---|---|---|---|
| Cost (USD) | 0.035 | 0.276 | 89% |
| Tokens | 103,647 | 187,503 | 64% |
| Call minutes | 5.8 | 9.0 | 61% |

The 10/90 rule holds for cost, less so for tokens and time. Pilot runs, prompt tests and our labelling time are not counted.

## 5. Limits

Only 4 texts, 1 repeat and 10 human labels, 2 of them corrected. The loop tests the whole chain, not the quality of the French or Hebrew. The cosine model reads only the first 128 tokens: all 4 originals fit, but 20 of the 40 final texts were longer, so cosine ignored their endings.

## 5a. Bonus run: refused loops (homework grid, version A)

A refused loop gets **no score**. It is not counted as 0 and is left out of every average, because no final text exists to judge. Every refusal is logged in `runs/failed-A-hw.jsonl`.

All refusals were the translator model's own (`stop_reason: refusal`, no output). The judge refused none. A loop counts as refused only if all 3 attempts were refused, in both runs. A refusal does not count toward the script's 5-failures-in-a-row stop, which is meant for usage limits and network errors.

Two runs (plus the t6 pilot). Run 1 scored 127 loops, then hit the 5-in-a-row stop on refusals and left 3 loops unrun. Run 2 ran those 3 and retried the 36 refused loops: 5 of the 36 then passed. So refusals are frequent at high noise but not fully repeatable. t1-word-0.5-44 was refused at `translator-fr` in run 1 and at `translator-he` in run 2.

| Condition | Loops | Scored | Refused | Missing | Refusal rate |
|---|---|---|---|---|---|
| no noise | 18 | 18 | 0 | 0 | 0% |
| char 10% | 18 | 18 | 0 | 0 | 0% |
| char 20% | 18 | 18 | 0 | 0 | 0% |
| char 30% | 18 | 18 | 0 | 0 | 0% |
| char 40% | 18 | 16 | 2 | 0 | 11% |
| char 50% | 18 | 8 | 10 | 0 | 56% |
| word 10% | 18 | 18 | 0 | 0 | 0% |
| word 20% | 18 | 18 | 0 | 0 | 0% |
| word 30% | 18 | 13 | 5 | 0 | 28% |
| word 40% | 18 | 13 | 5 | 0 | 28% |
| word 50% | 18 | 9 | 9 | 0 | 50% |
| **Total** | **198** | **167** | **31** | **0** | **16%** |

Refusals by text: t1 7, t2 3, t3 9, t4 4, t5 8, t6 (Hebrew) 0. Each condition has 6 texts × 3 seeds = 18 loops.

Refused at `translator-fr` (29): t1-char-0.4-44, t1-char-0.5-42, t1-char-0.5-43, t1-char-0.5-44, t1-word-0.3-43, t1-word-0.5-43, t2-char-0.5-42, t2-word-0.5-42, t2-word-0.5-44, t3-char-0.5-42, t3-char-0.5-44, t3-word-0.3-43, t3-word-0.4-43, t3-word-0.4-44, t3-word-0.5-42, t3-word-0.5-43, t3-word-0.5-44, t4-char-0.5-42, t4-char-0.5-43, t4-word-0.3-44, t4-word-0.5-44, t5-char-0.4-42, t5-char-0.5-42, t5-char-0.5-44, t5-word-0.3-43, t5-word-0.3-44, t5-word-0.4-42, t5-word-0.4-44, t5-word-0.5-44.

Refused at `translator-he` (2): t1-word-0.5-44, t3-word-0.4-42.

Refused in run 1 but scored in run 2 (5): t1-word-0.4-43, t1-word-0.4-44, t5-char-0.5-43, t5-word-0.2-43, t5-word-0.5-42.

**Bias warning:** at char 50% and word 50%, about half the loops have no score. The averages there come from the loops the model agreed to translate, so they are not comparable to the low-noise conditions. Read them together with the refusal rate.

Grid totals (167 scored loops): $1.32, 1.17M tokens, 55.4 call-minutes. Time on the clock: 17.7 min (run 1) + 4.6 min (run 2), with 4 workers.

## 5b. Bonus run: cosine threshold

Truth: 40 blind human labels (`results/human-hw.csv`, 10 kept, 30 broken), made by two people separately (agreement 95%, Cohen's kappa 0.875; we decided the 2 disagreements together). Sweep from 0.60 to 0.95 in steps of 0.05: `threshold.py`, `results/threshold.md`, `results/threshold.png`.

**Chosen threshold: 0.95** (FP 0, FN 8).

**Why:** in marketing communication a false positive is the costlier error. A broken translation that passes silently can send a wrong name, date or price to customers. A false negative only costs one more human check. So we choose the threshold that keeps FP lowest, even if FN goes up.

| threshold | 0.80 | 0.85 | 0.90 | **0.95** |
|---|---|---|---|---|
| FP (broken text passes) | 7 | 6 | 5 | **0** |
| FN (good text rejected) | 1 | 1 | 2 | **8** |

What this choice means:

- **FP reaches 0 only at the last step, and only just.** The highest-scoring broken text has cosine 0.947, 0.003 below the threshold. On new texts we expect some FP, so 0 here is not a guarantee.
- At any lower threshold FP stays far from 0 (5 or more). The threshold with the fewest total errors, 0.90, would let 5 of 30 broken texts through.
- The price: 8 of 10 good texts go to a person, and cosine passes only 2 of 40 texts on its own. **Cosine is not a safe check on its own.** It cannot see a changed name, number or negation. On the same 40 labels the judge did better (FP 2, FN 0, see `results/confusion-hw.md`), so the text above 0.95 should still be checked by the judge.
- Only 40 labels, and the threshold is chosen on the same labels it is scored on. Check it on new labels before relying on it.

## 5c. Bonus run: second A/B test, judge sonnet vs judge haiku

No new translation loops. The same 167 final texts were judged twice: by sonnet (the judge in `results/A-hw.csv`) and again by haiku (`rejudge.py`), with the same prompt and the same metrics in the message. The 31 refused loops have no final text and are left out. Full report: `results/ab2.md` (`ab2.py`).

**H0:** both judges give the same scores. Two-sided paired permutation test, 10,000 random sign flips, seed 0, alpha 0.05. Effect size: Cohen's d_z (mean difference / SD of the differences).

| measure | sonnet | haiku | haiku - sonnet | p (two-sided) | d_z | result |
|---|---|---|---|---|---|---|
| judge score (0-5) | 1.75 | 1.81 | +0.07 | 0.21 | +0.11 (negligible) | keep H0 |
| meaning kept (share yes) | 0.23 | 0.13 | -0.10 | 0.0001 | -0.32 (small) | **reject H0** |

The 0-5 scores do not differ, but haiku is stricter on "meaning kept". In 16 loops haiku said no where sonnet said yes, and never the other way round. Agreement on "meaning kept" is 90.4% (kappa 0.68).

Against the 40 human labels (10 kept, 30 broken):

| judge | TP | FP | FN | TN | accuracy |
|---|---|---|---|---|---|
| sonnet | 10 | 2 | 0 | 28 | 0.95 |
| haiku | 6 | **0** | 4 | 30 | 0.90 |

By our rule from 5b (a false positive is the costlier error), **haiku fits better**. It passed no broken text, while sonnet passed 2; the price is 4 good texts sent to a person. This difference rests on 2 labels only, so it is a hint, not proof.

10/90 audit, judge calls only, on the same 167 loops:

| judge | tokens | cost (USD) | call minutes |
|---|---|---|---|
| sonnet | 303,335 | 1.030 | 9.6 |
| haiku | 393,805 | 0.096 | 14.6 |

Haiku costs about a tenth of sonnet, although it used 30% more tokens and more time per call. The re-judge took 4.2 minutes on the clock with 4 workers, and no call failed or was refused.

## 5d. Bonus run: 10/90 audit (`audit_hw.py`)

Same split as the class audit (section 4). **Building** = the translator calls, which make the product: the translation loops, including refused calls. **Testing** = the sonnet judge in the loops + the haiku re-judge.

| | Building (translators) | Testing (both judges) | Testing share |
|---|---|---|---|
| Cost (USD), measured | 0.297 | 1.126 | **79%** |
| Cost (USD), with estimates | 0.310 | 1.126 | 78% |
| Tokens, measured | 941,027 | 697,140 | 43% |
| Tokens, with estimates | 1,088,498 | 697,140 | 39% |
| Call minutes, measured | 48.5 | 24.2 | 33% |
| Call minutes, with estimates | 55.6 | 24.6 | 31% |

Testing split: sonnet judge $1.030, 303,335 tokens, 9.6 min; haiku re-judge $0.096, 393,805 tokens, 14.6 min.

**Measured from the logs:** every translator and judge call in the 167 scored loops (including the t6 pilot), all 167 haiku judge calls, and the last attempt of each of the 67 refused loop attempts (its cost, tokens and API time are kept in the error text).

**Estimated (not in the logs), added only to the "with estimates" rows:**

- The other 2 of the 3 attempts of each refused call: assumed equal to the last one ($0.010, 139k tokens, 5.3 min).
- 5 loops refused at `translator-he` first had a `translator-fr` call that worked but was not logged: assumed to be an average translator call ($0.003, 9k tokens, 0.5 min).
- Time of retried attempts: the code keeps only the last attempt's seconds. 21 extra attempts in the loops were timed at the average call time (1.7 min), split 3:1 between translators and judge, because the log does not say which call was retried. The haiku re-judge had no retries.
- For refused calls, "minutes" is API time only, without the start-up of the `claude` process, so it is a little low.

**Not counted at all**, as in the class audit: the first attempt of the pilot loop t6-word-0.5-42 (it ran before failures were logged), the Claude Code session that wrote and ran the scripts, the local embedding model (no API cost), and the two people's labelling time.

**Reading:** testing takes 78–79% of the cost, close to the 10/90 rule but below the class run's 89%. It takes only 39–43% of the tokens and about a third of the call minutes. The cost share comes from the judge's price, not its volume: sonnet costs about ten times more per token than the haiku translators. With the haiku judge alone, testing would cost about $0.10, which is about 24% of this smaller total.

## 6. Status and next steps

The homework plan is done in the bonus run:

| Planned | Done | Where |
|---|---|---|
| 6 texts, one in Hebrew | t1–t5 English, t6 Hebrew | 5a |
| Noise 0–50%, 3 seeds | 198 loops: 167 scored, 31 refused | 5a, `results/noise-A-hw.png` |
| ≥ 40 labels from each partner separately | 40 + 40 blind labels, agreement 95%, kappa 0.875 | 5b |
| A justified cosine threshold | 0.95 (fewest FP) | 5b |
| A second A/B test | judge sonnet vs judge haiku | 5c |

Still open:

- **Check the threshold and the judge choice on new labels.** Both were chosen on the same 40 labels, and only 10 of them are "kept".
- **High noise:** up to half the loops are refused at 50% noise, so the averages there cover only the loops the model agreed to translate.
- **The cosine model reads only the first 128 tokens** (section 5), so long final texts are judged on their beginning only.
