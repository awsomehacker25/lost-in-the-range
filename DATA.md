# Data guide

What each file is, and which result it feeds. `python analysis/analyze.py` reproduces every number in `RESULTS.md` from these files.

## Organizations (`data/`)
| File | Contents | Used in |
|---|---|---|
| `pilot.json` | 10 simulated organizations (5 businesses, 5 non-profits): 36 months of revenue and expenses, cash, Ascend's forecast and risk, true risk | Study 1 |
| `main.json`, `more.json` | 120 + 180 simulated organizations, same fields | Study 2 |
| `*-risk.csv` | One row per organization: type, true and Ascend risk, cash | Reference |
| `real.json`, `real/sales.csv` | 235 real monthly sales series (200 Texas locations, 35 US industries), anonymized | Realism check only |

## Model responses (`results/`)
One JSON line per response: organization, format (A–D), question, model name and exact version, date, full response, token use, true and Ascend risk.
| File | Contents | Used in |
|---|---|---|
| `pilot.jsonl` | 960 responses: 6 models × 10 organizations × 4 formats × 4 questions | Study 1 |
| `second.jsonl`, `more.jsonl` | 1,440 + 2,160 responses: 3 models × 300 organizations × 4 formats, question "Am I going to be okay?" | Study 2 |
| `reader-trial.jsonl` | 40 AI-reader readings | Appendix B |
| `*-log.jsonl`, `*-run.txt` | Every call, retry and error during the runs | Provenance |
| `archive/` | Responses not used: 21 Gemini 3.8 responses (daily limit), 335 Gemini 3.5 responses from Study 2 (replaced by Gemini 3.1 so each study has one Gemini version), and copies made before relabelling | Not used |

## Hand scores (`scoring/`)
Raters saw only the question and response; `key.csv` in each folder links items to responses.
| Folder | Contents | Used in |
|---|---|---|
| `hand-pilot/` | Study 1: three rounds (200, 200, 100 responses), two raters, three labels each; guides v1 and v2. `rater2-r2-rescore.csv` is a later rescore, reported only in the agreement table | Study 1 results and agreement |
| `second-hand/` | Study 2: 120 Laguna and Nemotron responses, risk mention | Study 2 results |
| `second-hand-gemini/` | Study 2: 40 Gemini responses, three labels | Study 2 Gemini check |
| `second-hand-extra/` | Study 2: 1,000 more responses from all three models, risk mention only | Study 2 results (with the two checks above, 1,160 responses) |

## Checks
- `python analysis/verify-study2.py second` and `... more`: every Study 2 prompt answered once, all responses complete, one Gemini version.
- `python analysis/compare-real.py`: simulated against real revenue.
- Model response text has not been edited. Hand labels were only trimmed and lower-cased on import.
