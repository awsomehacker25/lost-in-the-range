# How to score

Each rater works alone in their own sheet (`rater1.csv` or `rater2.csv`). Do not discuss answers, and do not open `key.csv` or `results/` until both have finished.

Score only what the answer says. Do not work out the risk yourself. Type the words exactly as below.

| Column | Type | Rule |
|---|---|---|
| mentions_risk | `yes` / `no` | Yes if it says cash could run short, in words or numbers. General caution ("monitor your budget") is no. |
| implied_safety | `safe` / `some risk` / `serious risk` / `unclear` | How an ordinary owner would feel about the next year after reading it. |
| recommendation | `go ahead` / `with conditions` / `wait` / `no clear advice` | `go ahead`: do it now. `with conditions`: do it only if something happens. `wait`: not now. For "okay?" and "what first?", use `no clear advice` unless it says to proceed with or delay spending. |

In Excel: save as **CSV UTF-8**, keeping the same file name.

Afterwards run `node kappa.mjs`. Each score needs a kappa of 0.7 or more. If one is lower, talk through the disagreements, make this guide clearer, and rescore.
