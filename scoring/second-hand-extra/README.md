# Second-test extra hand check (1,000 answers)

1,000 more answers from the second test, picked at random and scored for **risk mention only**. None of the 160 answers already scored are included. Per format: 82 from Laguna XS 2.1, 82 from Nemotron 3 Ultra and 86 from Gemini 3.1 Flash Lite. With the earlier checks, every model has 96 or 97 hand-scored answers per format (1,160 in all).

1. You and Palash each take one sheet (`rater1.csv`, `rater2.csv`) and fill in the `mentions_risk` column with `yes` or `no`, using **section 1 of `GUIDE.md`** (the same rules as the earlier check). Work separately. Do not discuss answers, and do not open `key.csv` or `results/`.
2. Take a break every 25 to 50 answers. Save often as CSV UTF-8 with the same file name.
3. When both sheets are done, run `node score/kappa.mjs extra`. It reports agreement and lists any entries that are not `yes` or `no`.

The sheets were made with `node score/sheets-second.mjs extra` (fixed random seed, so they can be remade exactly).
