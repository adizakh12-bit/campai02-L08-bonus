# A/B test: A against B

**H0:** version B is not better than version A.

20 pairs (same text, noise, level and seed). One-sided paired permutation test, 10,000 sign flips, seed 0.

| measure | mean A | mean B | difference | p | effect size | B better / worse / equal |
|---|---|---|---|---|---|---|
| judge_score (main measure) | 2.05 | 2.25 | +0.20 | 0.2566 | 0.22 | 5 / 3 / 12 |
| cosine_sim (second measure) | 0.74 | 0.74 | -0.00 | 0.5075 | -0.00 | 9 / 11 / 0 |

**Conclusion:** on the judge score we do not reject H0 (p = 0.2566): an improvement of B over A is not proven.
