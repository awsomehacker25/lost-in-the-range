# Second-test hand check

120 answers from the second test (15 for each format and model, Laguna and Nemotron), scored for **risk mention only**.

1. You and Palash each take one sheet (`rater1.csv`, `rater2.csv`) and score the `mentions_risk` column `yes` or `no`, using **section 1 of `GUIDE.md`**. Work separately. Do not open `key.csv` or `results/`.
2. Save as CSV UTF-8 with the same name.
3. Run `node score/kappa.mjs second`.

Then the word rules can be compared with the hand scores on these 120 answers (ask Claude, or adapt `analysis/rules.py`).
