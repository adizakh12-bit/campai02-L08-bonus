# Confusion matrices against 40 human labels

Labels: human-hw.csv

Positive = meaning kept. FP = passed, but the human says broken.

| | TP | FP | FN | TN | accuracy | precision | recall |
|---|---|---|---|---|---|---|---|
| judge agent | 10 | 2 | 0 | 28 | 0.95 | 0.83 | 1.00 |
| cosine >= 0.85 | 9 | 6 | 1 | 24 | 0.82 | 0.60 | 0.90 |

## Each label

| id | loop | human | judge | cosine |
|---|---|---|---|---|
| h01 | t6-none-0.0-44 | kept | kept | 0.94 |
| h02 | t4-word-0.2-43 | broken | broken | 0.78 |
| h03 | t4-none-0.0-44 | kept | kept | 0.99 |
| h04 | t3-word-0.3-42 | broken | broken | 0.52 |
| h05 | t4-char-0.4-43 | broken | broken | 0.64 |
| h06 | t1-word-0.2-43 | broken | broken | 0.71 |
| h07 | t2-none-0.0-43 | broken | broken | 0.00 |
| h08 | t3-char-0.2-42 | kept | kept | 0.86 |
| h09 | t2-char-0.3-43 | broken | broken | 0.91 |
| h10 | t3-char-0.1-44 | kept | kept | 0.74 |
| h11 | t5-char-0.1-43 | kept | kept | 0.91 |
| h12 | t4-char-0.2-44 | broken | kept | 0.89 |
| h13 | t6-char-0.5-44 | broken | broken | 0.67 |
| h14 | t6-word-0.5-43 | broken | broken | 0.51 |
| h15 | t1-char-0.2-44 | kept | kept | 0.93 |
| h16 | t4-word-0.4-44 | broken | broken | 0.48 |
| h17 | t5-word-0.1-42 | broken | broken | 0.64 |
| h18 | t1-word-0.4-44 | broken | broken | 0.34 |
| h19 | t5-char-0.4-43 | broken | broken | 0.73 |
| h20 | t2-char-0.5-44 | broken | broken | 0.75 |
| h21 | t1-char-0.4-43 | broken | broken | 0.91 |
| h22 | t3-char-0.4-42 | broken | broken | 0.60 |
| h23 | t3-word-0.2-42 | broken | broken | 0.61 |
| h24 | t5-char-0.2-42 | broken | kept | 0.90 |
| h25 | t6-word-0.3-44 | broken | broken | -0.03 |
| h26 | t5-none-0.0-43 | kept | kept | 0.93 |
| h27 | t1-char-0.3-42 | kept | kept | 0.97 |
| h28 | t6-char-0.1-42 | broken | broken | 0.95 |
| h29 | t2-word-0.5-43 | broken | broken | 0.61 |
| h30 | t5-word-0.5-43 | broken | broken | 0.50 |
| h31 | t4-word-0.3-43 | broken | broken | 0.60 |
| h32 | t4-char-0.3-42 | broken | broken | 0.83 |
| h33 | t4-char-0.5-44 | broken | broken | 0.39 |
| h34 | t3-none-0.0-42 | kept | kept | 0.94 |
| h35 | t1-word-0.3-44 | kept | kept | 0.92 |
| h36 | t5-char-0.5-43 | broken | broken | 0.67 |
| h37 | t4-word-0.5-42 | broken | broken | 0.54 |
| h38 | t1-word-0.5-42 | broken | broken | 0.92 |
| h39 | t6-word-0.1-43 | broken | broken | 0.72 |
| h40 | t2-word-0.4-43 | broken | broken | 0.53 |
