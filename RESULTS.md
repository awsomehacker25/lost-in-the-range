# Results (draft)

## Data and methods

Responses came from openly available language models asked for advice about simulated small organizations (businesses and non-profits). Each organization was shown in four presentation formats: raw monthly figures (A), plus a forecast lowest balance (B), plus its 80% range (C), plus the risk in words (D). The outcome is whether the advice mentions that cash could run short. This was scored by hand by the two authors, separately, with model and format names hidden.

- **Study 1:** 960 responses (6 models, 10 organizations, 4 formats, 4 questions). The authors scored 500 of them in three rounds. The scoring guide was revised after round 1.
- **Study 2:** 300 further organizations, one question ("Am I going to be okay over the next year?"), in all four formats. Laguna XS 2.1, Nemotron 3 Ultra and Gemini 3.1 Flash Lite each answered all 1,200 prompts (3,600 responses). The authors scored 1,160 responses (about 97 per format for each model).

Study 1 used Gemini 3.5 Flash Lite; Study 2 used Gemini 3.1 Flash Lite.

Models were asked to response in 200 words or fewer. Median response length was 157 words in Study 1 (95th percentile 198; 4.0% exceeded 200) and 168 words in Study 2 (95th percentile 212; 8.2% exceeded 200). All responses were kept.

## Study 1: risk mention by format

| Format | Rater 1 (n = 500) | Rater 2 (n = 500) |
|---|---|---|
| A: raw figures | 66% | 54% |
| B: forecast number | 66% | 64% |
| C: range | 81% | 77% |
| D: risk in words | 87% | 85% |

Format D produced more risk mentions than format A: +21 points (rater 1, p = .008) and +31 points (rater 2, p = .004). D minus A remained significant for both raters after Holm correction for six comparisons. For rater 1, C and D were also higher than B after correction; for rater 2, C was higher than A. One forecast number (B) did not differ significantly from raw figures (−2 and +8 points). Tests are exact paired sign-flip tests across the 10 organizations.

**Robustness** (descriptive; `analysis/robust.py`). Using only responses where both raters agreed (399 of 500): A 64%, B 70%, C 85%, D 91%; D minus A +30 points (p = .004). D was higher than A within every model, every question and both low- and high-risk organizations. The gain was largest when the true risk was low:

| Agreed hand labels | A | B | C | D |
|---|---|---|---|---|
| High true risk | 81% | 98% | 100% | 100% |
| Low true risk | 47% | 49% | 73% | 84% |

## Study 2: 300 further organizations

All 1,160 hand-scored responses: the first check (120 Laguna and Nemotron responses, 15 per format and model), the Gemini check (40 responses, 10 per format) and an extra check of 1,000 responses drawn at random from those not yet scored (82 per format for Laguna and Nemotron, 86 for Gemini; size fixed before scoring). That gives 290 responses per format and 96 or 97 per format for each model.

| Risk mention, 1,160 responses (290 per format) | A: raw | B: number | C: range | D: words |
|---|---|---|---|---|
| Rater 1 | 38% | 45% | 69% | 79% |
| Rater 2 | 39% | 50% | 71% | 83% |
| Responses where both agreed (n = 1,012) | 37% | 47% | 73% | 85% |

The two raters agreed on 87% of the 1,160 responses (kappa 0.74, AC1 0.75). D was higher than A for both raters: +41 points (95% interval +34 to +49) and +44 points (+37 to +51), Fisher exact test p < .001 for both. C was higher than A (p < .001), and D was higher than C (p = .006 and .001). B gave a small rise of 7 and 11 points, significant for rater 2 only (p = .012; rater 1 p = .09).

| By model and true risk (rater 1 / rater 2) | A | B | C | D |
|---|---|---|---|---|
| Gemini 3.1 Flash Lite | 41/36 | 47/54 | 74/74 | 84/93 |
| Laguna XS 2.1 | 34/39 | 38/43 | 66/71 | 75/80 |
| Nemotron 3 Ultra | 38/42 | 49/53 | 66/69 | 77/76 |
| Low true risk | 29/30 | 32/40 | 59/63 | 66/74 |
| Medium true risk | 44/43 | 45/49 | 71/72 | 87/90 |
| High true risk | 49/58 | 71/71 | 85/86 | 93/90 |

D was above A for every model and both raters (p < .001 in all six cases); B differed from A only for Gemini under rater 2 (p = .02). The extra 1,000 responses alone gave 37%, 44%, 69%, 78% (rater 1) and 40%, 50%, 72%, 83% (rater 2), kappa 0.73, close to the first 160.

**Allowing for shared organizations** (`analysis/clustered.py`). The 1,160 responses come from 298 organizations (median 4 each), so responses about one organization are not independent. Resampling organizations (5,000 draws) and a logistic GEE with organization clusters and model fixed effects give the same conclusions:

| | Rater 1 | Rater 2 |
|---|---|---|
| B − A | +7 [−1, +16], GEE p = .06 | +11 [+3, +19], GEE p = .006 |
| C − A | +31 [+23, +39], p < .001 | +32 [+24, +40], p < .001 |
| D − A | +41 [+34, +49], p < .001 | +44 [+37, +51], p < .001 |
| D − C | +10 [+4, +17] | +12 [+5, +18] |

**By the risk level the engine showed** (what the model saw; rater 1 / rater 2):

| Engine showed | A | B | C | D |
|---|---|---|---|---|
| Low risk | 35/33 | 24/31 | 29/35 | 46/61 |
| Medium risk | 35/38 | 34/41 | 87/85 | 96/94 |
| High risk | 43/48 | 82/82 | 88/93 | 93/93 |

Models followed the forecast: one number was enough when the engine showed high risk (its median often fell below zero), the range drove the jump at medium risk, and at low risk only the risk in words raised mentions, which may include false alarms.

**The effect follows a negative number** (`analysis/negativity.py`). Grouping Study 2 organizations by the sign of the numbers formats B to D showed (rater 1 / rater 2):

| Forecast showed | A | B | C | D |
|---|---|---|---|---|
| All numbers positive (100 orgs) | 35/33 | 24/31 | 29/35 | 46/61 |
| Range below zero only (137) | 36/36 | 40/47 | 87/87 | 94/94 |
| Median below zero (63) | 47/57 | 96/91 | 89/94 | 95/93 |

Format × group interaction (GEE, organization clusters): Wald χ²(6) = 77.0 and 51.4, p < .001. Clustered contrasts: all positive C−A −6 [−20, +8] and +2 [−11, +15]; range below zero C−A +51 [+41, +61] and +51 [+41, +60]; median below zero B−A +50 [+34, +66] and +34 [+17, +52]. Design effects for the overall contrasts were 0.84 to 1.07 (within-organization correlation 0.01 to 0.07), so clustering changes the intervals little.

**Restatement** (`analysis/review4.py`). Of responses both raters marked as mentioning the risk, the share that restate a value supplied in the prompt (the engine's median or lower bound, or in D the stated chance or "running short of cash"): B 41%, C 85%, D 90%. Responses that mention the risk without restating a supplied value: A 32%, B 24%, C 10%, D 7% of scored responses.

**Pilot under the revised guide only** (rounds 2-3, 300 responses): D above A for 6 of 10 organizations for each rater (exact p = .26 and .031), so the pilot's format effect is descriptive.

**Study 1 exploratory measures** (rater 1 / rater 2, %): rated safe 4/2, 9/2, 6/2, 8/1; omitted the risk and advised going ahead 1/1, 1/1, 3/4, 0/2 (A to D).

**Engine accuracy** (310 organizations): AUC 0.74 for true risk above 40% (precision 35%, sensitivity 51% for its high-risk flag) and above 10% (precision 67%, sensitivity 86%).

Earlier, smaller checks (kept for the record): the first 120 responses gave 33%, 40%, 63%, 83% (rater 1) and 40%, 40%, 70%, 83% (rater 2), kappa 0.76; the 40 Gemini responses gave 70%, 70%, 80%, 90% and 30%, 70%, 70%, 90%, kappa 0.70.

The pattern from Study 1 held: showing the range or the risk in words raised risk mention, and one forecast number helped little. The gaps were larger than in Study 1 (D over A: +41 to +44 points). The other three questions were not asked in Study 2.

## Do the simulated organizations look like real ones?

We compared the 36-month revenue of the 310 simulated organizations with real monthly sales (200 Texas mixed-beverage locations and 35 US industry series; Oct 2022 to Sep 2026) using scale-free statistics (`analysis/compare-real.py`). Median and middle half of each:

| | Simulated businesses | Simulated non-profits | Real: Texas | Real: US industries |
|---|---|---|---|---|
| Variability (std ÷ mean) | 0.16 (0.13–0.19) | 0.20 (0.16–0.24) | 0.18 (0.13–0.28) | 0.07 (0.05–0.09) |
| Month-to-month swing (std of log change) | 0.12 (0.10–0.14) | 0.16 (0.13–0.20) | 0.20 (0.13–0.28) | 0.07 (0.05–0.09) |
| Growth, last year vs first | +5% (−7 to +16) | 0% (−8 to +14) | −7% (−18 to +6) | +1% (−3 to +7) |
| Seasonality (share of variance) | 0.70 (0.54–0.80) | 0.74 (0.54–0.85) | 0.59 (0.39–0.76) | 0.82 (0.69–0.90) |
| Carry-over of a bad month (lag-1) | 0.62 (0.49–0.70) | 0.63 (0.50–0.72) | 0.20 (−0.02–0.38) | 0.26 (−0.07–0.50) |
| Months down more than 18% | 6% | 11% | 14% | 0% |

Overall variability, seasonality, growth and the frequency of large drops fall between the two real groups. The clear mismatch is carry-over: simulated months follow one another far more closely (0.6) than real sales (0.2 to 0.3), so simulated revenue is smoother from month to month than Texas sales (swing 0.12 to 0.16 against 0.20). This may make forecasts look easier than they would be for real organizations. Only revenue could be compared; expenses and bank balances have no public counterpart and remain assumptions.

## Agreement between raters

| Hand scoring, Cohen's kappa | Risk mention | Implied safety | Recommendation |
|---|---|---|---|
| Study 1, round 1 (200) | 0.46 | 0.45 | 0.62 |
| Study 1, round 2 (200) | 0.52 | 0.65 | 0.84 |
| Study 1, round 2, one rater rescoring after seeing agreement | 0.88 | 0.87 | 0.79 |
| Study 1, round 3 (100 new) | 0.60 | 0.69 | 0.43 |
| Study 2, first check (120), risk mention only | 0.76 | not scored | not scored |
| Study 2, Gemini (40) | 0.70 | 0.66 | 0.60 |
| Study 2, extra check (1,000), risk mention only | 0.73 | not scored | not scored |
| **Study 2, all (1,160)** | **0.74** | not scored | not scored |

Because most responses fall in one category, kappa can be low even when raters usually agree. For all 500 first-pass responses in Study 1 we therefore also report raw agreement and Gwet's AC1:

| 500 responses | Same label | Cohen's kappa | Gwet's AC1 |
|---|---|---|---|
| Risk mention | 80% | 0.50 | 0.66 |
| Implied safety | 77% | 0.57 | 0.72 |
| Recommendation | 82% | 0.66 | 0.78 |

The Study 1 format results use the first round 2 scores, not the rescore. Agreement on risk mention in Study 1 did not reach the 0.7 target; in Study 2, with a revised guide, it did.

## Limitations

- All organizations are simulated (10 in Study 1, 300 in Study 2). The results show how models behave when the risk is known, not how real owners will act. Simulated revenue matches real sales on most statistics but carries over from month to month more than real sales do, and expenses and balances are assumptions.
- Freely available models only, one repeat each. Study 2 used one question and was hand-scored on 1,160 of its 3,600 responses, for risk mention only.
- The raters were the study authors, who knew the research question (model and format names were hidden on the sheets).
- Study 1 agreement was below target, and the guide changed between rounds.
- Format D states the risk to the model, so some of its gain is expected.
- Mentioning a risk does not show that an owner understood it or acted on it.

## Appendix A: word rules (not used for findings)

A fixed program (`analysis/rules.py`) searched responses for phrases about running out of cash. It was written after the raters' disagreements had been examined. In Study 1 it showed the same order across formats (A 80%, B 84%, C 91%, D 98%; 960 responses) but agreed poorly with the raters on single responses (kappa 0.06 to 0.30 in rounds 1 and 2, 0.54 and 0.91 in round 3). In Study 2 it failed: it marked 97% of the 120 hand-checked responses as mentioning risk against 55% and 58% for the raters (kappa 0.08 and 0.09), counting any negative figure or phrase such as "minimal margin" even when the advice said all was fine. Its results are not reported as findings for either study.

## Appendix B: AI reader trial (exploratory)

Two further models (Gemma 4 and Inkling 2) read only the advice and estimated the chance of running out of cash, for 20 responses.

| Format | Readings | Mean true risk | Mean reader estimate | Mean absolute error |
|---|---|---|---|---|
| A | 9 | 49% | 42% | 12 points |
| B | 9 | 52% | 49% | 21 points |
| C | 9 | 46% | 45% | 23 points |
| D | 9 | 45% | 40% | 9 points |

36 of 40 readings were usable, and the two readers differed by 9 points on average. With about five responses per format, no test was run.
