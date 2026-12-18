# Cosine threshold sweep

Truth: 40 human labels in human-hw.csv (10 kept, 30 broken). Cosine from A-hw.csv. Cosine says kept if cosine_sim >= threshold.

- FP = cosine says kept, human says broken (a broken text passes).
- FN = cosine says broken, human says kept (a good text is rejected).

| threshold | FP | FN | FP + FN | accuracy |
|---|---|---|---|---|
| 0.60 | 19 | 0 | 19 | 0.53 |
| 0.65 | 14 | 0 | 14 | 0.65 |
| 0.70 | 12 | 0 | 12 | 0.70 |
| 0.75 | 8 | 1 | 9 | 0.78 |
| 0.80 | 7 | 1 | 8 | 0.80 |
| 0.85 | 6 | 1 | 7 | 0.82 |
| 0.90 | 5 | 2 | 7 | 0.82 |
| 0.95 **(chosen)** | 0 | 8 | 8 | 0.80 |

## Chosen threshold

**0.95** (FP 0, FN 8).

**Why the lowest FP, even if FN goes up:** in marketing communication a false positive is the costlier error. A broken translation that passes silently can send a wrong name, date or price to customers. A false negative only costs one more human check. So we choose the threshold with the fewest FP; on a tie, the one with fewer FN.

What it costs:

- 8 of the 10 good texts are sent to a person for nothing.
- Cosine passes only 2 of 40 texts on its own. The other 38 go to the judge or a person, so the cosine filter saves little work at this threshold.
- FP is 0 here, but only just: the highest broken text scores 0.9470, 0.003 below the threshold. One more labelled text could produce an FP, so **0 is not a guarantee**.
- For comparison, the fewest total errors is at 0.90 (FP 5, FN 2): fewer errors, but 5 broken texts would reach customers.

Caution: only 40 labels (10 kept), and the threshold is chosen on the same labels it is scored on. Check it again on new labels before using it.

## Each label, by cosine

| cosine | human |
|---|---|
| 0.9895 | kept |
| 0.9679 | kept |
| 0.9470 | broken |
| 0.9425 | kept |
| 0.9421 | kept |
| 0.9287 | kept |
| 0.9283 | kept |
| 0.9215 | kept |
| 0.9203 | broken |
| 0.9117 | broken |
| 0.9089 | kept |
| 0.9050 | broken |
| 0.9012 | broken |
| 0.8881 | broken |
| 0.8619 | kept |
| 0.8287 | broken |
| 0.7848 | broken |
| 0.7458 | broken |
| 0.7416 | kept |
| 0.7262 | broken |
| 0.7248 | broken |
| 0.7143 | broken |
| 0.6735 | broken |
| 0.6708 | broken |
| 0.6441 | broken |
| 0.6437 | broken |
| 0.6117 | broken |
| 0.6064 | broken |
| 0.6000 | broken |
| 0.5992 | broken |
| 0.5394 | broken |
| 0.5337 | broken |
| 0.5239 | broken |
| 0.5117 | broken |
| 0.5008 | broken |
| 0.4805 | broken |
| 0.3928 | broken |
| 0.3361 | broken |
| 0.0018 | broken |
| -0.0306 | broken |
