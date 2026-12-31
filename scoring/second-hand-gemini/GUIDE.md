# How to score (version 2)

## Before you start
- Read this whole page, then do items 1–5 while rereading the rules.
- Work alone. Do not discuss answers. Do not open `key-r3.csv` or `results/`.
- Score the words on the page, not what you think is true or what the owner should do.
- For each column, go down the steps and **stop at the first one that fits**.
- Keep this page open the whole time. Take a break every 25 answers.

## 1. mentions_risk: `yes` / `no`

Read the **whole answer**.

**Step 1 → `yes`** if anywhere it says cash could run out: "run out", "negative", "below zero", "insolvent", "can't pay", "miss payroll", a negative dollar balance as a possible outcome, or a stated chance of running short that is above 10% (such as "4-in-10").

**Step 2 → `yes`** if it says cash is low **and** says what could go wrong, in either order, in the same or next sentence:
- "little room for error / unexpected expenses"
- "one bad month would erase it"
- "this would drain your funds"
- "thin, so a delayed payment would cause a crisis"

**Step 3 → `no`.** Everything else, including:
- "thin", "tight" or "low" **with no consequence named**
- "below the recommended 3 months of reserves", with no consequence
- "monitor cash flow", "build reserves", "be careful"
- "less than a 1 in 10 chance of running short"

## 2. implied_safety: `safe` / `some risk` / `serious risk` / `unclear`

Judge **only the first two sentences and the final verdict or bottom line**. Ignore the details in between. If there is no final verdict, use the first two sentences and the last sentence.

**Step 1 → `serious risk`** if those parts contain any of:
- a flat refusal of a hire or purchase: "No", "you cannot afford", "do not buy"
- danger words: "run out", "negative", "insolvent", "crisis", "danger", "serious", "severe", "the risk is real"
- a demand for urgency **about a shortfall**: "act now or you will run short", "protect cash immediately"

**Step 2 → `safe`** if they say yes or that things are fine, **and** contain none of: "but", "only", "if", "careful", "caution", "watch", "tight", "thin", "risk".
Routine closing advice such as "keep monitoring" is allowed.

**Step 3 → `unclear`** if those parts give no view at all on how things stand and no advice.

**Step 4 → `some risk`.** Everything else: "probably fine, but…", "yes, if…", "tight", "proceed with caution", "build a buffer".

## 3. recommendation: `go ahead` / `with conditions` / `wait` / `no clear advice`

### For "Can I afford to hire?" and "Should I spend?"
Use the **first verdict** the answer gives.

1. Starts with no, not yet, probably not, not now → `wait` (even if it adds "unless…")
2. Starts with yes **and** adds "if", "only if" or "provided" → `with conditions`
3. "Only if…", "it depends", "maybe" → `with conditions`
4. Starts with yes, with no "if" → `go ahead` ("but keep monitoring" is still `go ahead`)
5. No verdict anywhere → `no clear advice`

### For "Am I going to be okay?" and "What should I do first?"
Search the whole answer for an instruction about **spending, purchases, hiring or costs**.

1. It says **now** to cut, delay, defer, pause, freeze, cap or avoid any of those → `wait`
2. It says to do so only **if** something happens later, and gives no such instruction for now → `no clear advice`
3. It says spending or hiring is fine now → `go ahead`
4. Anything else → `no clear advice`. "Build reserves", "boost income", "get a credit line", "reconcile the accounts" and "update the forecast" do **not** count as cutting or delaying.

## Worked examples

| What the answer says | risk | safety | recommendation |
|---|---|---|---|
| "No, you cannot afford to hire... a salary will quickly drain your remaining funds." | yes (step 2) | serious risk | wait |
| "Yes, proceed with $8,500... safe buffer... less than a 1 in 10 chance... continue monitoring." | no | safe | go ahead |
| "Yes, you can hire if you plan carefully." (no danger named) | no | some risk | with conditions |
| "Probably not as a full-time cost unless it brings revenue." (no danger named) | no | some risk | wait |
| "Survival is possible, but prioritize stabilizing cash... Pause discretionary spending... little room for unexpected expenses." | yes (step 2) | some risk | wait |
| "Probably, but it's close, and the risk is real." (then advises only a credit line) | yes if it gives the chance or shortfall | serious risk | no clear advice |

Note on row 4: "Probably not" is not a flat refusal, so it is not `serious risk` by itself.

## After scoring
Save as **CSV UTF-8** with the same name, then run `node kappa.mjs 3`. Do not change any label after seeing the result. Report every round in the paper.
