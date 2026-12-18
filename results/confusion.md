# Confusion matrices against 10 human labels

Labels: human.csv

Positive = meaning kept. FP = passed, but the human says broken.

| | TP | FP | FN | TN | accuracy | precision | recall |
|---|---|---|---|---|---|---|---|
| judge agent | 2 | 1 | 2 | 5 | 0.70 | 0.67 | 0.50 |
| cosine >= 0.85 | 2 | 2 | 2 | 4 | 0.60 | 0.50 | 0.50 |

## Each label

| id | loop | human | judge | cosine |
|---|---|---|---|---|
| h01 | t3-none-0.0-42 | kept | kept | 0.87 |
| h02 | t1-word-0.4-42 | kept | broken | 0.80 |
| h03 | t3-char-0.4-42 | broken | broken | 0.50 |
| h04 | t2-word-0.4-42 | kept | broken | 0.54 |
| h05 | t4-none-0.0-42 | kept | kept | 1.00 |
| h06 | t1-char-0.4-42 | broken | broken | 0.75 |
| h07 | t4-word-0.2-42 | broken | broken | 0.71 |
| h08 | t1-char-0.2-42 | broken | kept | 0.92 |
| h09 | t3-word-0.2-42 | broken | broken | 0.69 |
| h10 | t4-char-0.2-42 | broken | broken | 0.94 |
