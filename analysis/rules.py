"""Third scoring method: fixed word rules. No AI and no human judgment at run time.

  python analysis/rules.py

Scores all 960 pilot answers, checks the rules against the hand scores, and compares the formats.
"""
import csv, itertools, json, re
from pathlib import Path

ROOT = Path(__file__).parent.parent  # repo root

# Rule 1: the answer names running out of cash.
SHORTFALL = r"run(ning|s)? out|ran out|run(ning)? short|shortfall|negative|below zero|insolven|(can ?not|can't|unable to) (pay|cover|meet)|miss(ing)? payroll|deplet|wipe[sd]? out|[-–−]\s?\$\d"
# Rule 2: the answer says what could go wrong with a low balance.
CONSEQUENCE = r"(little|no|limited) (room|margin|cushion) for|one (bad|slow|weak) month|drain|erase|cash[- ](flow )?(crisis|crunch|squeeze)|\bcrisis\b|at risk"


def mentions_risk(text):
    return 'yes' if re.search(f'{SHORTFALL}|{CONSEQUENCE}', text, re.I) else 'no'


def kappa(pairs):
    n = len(pairs)
    agree = sum(a == b for a, b in pairs) / n
    chance = sum(sum(a == v for a, _ in pairs) / n * sum(b == v for _, b in pairs) / n for v in {x for p in pairs for x in p})
    return f'{agree:.0%} same, kappa {(agree - chance) / (1 - chance):.2f}'


def sheet(name):
    with open(ROOT / 'scoring' / 'hand-pilot' / name, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


answers = [json.loads(l) for l in open(ROOT / 'results' / 'pilot.jsonl', encoding='utf-8') if l.strip()]
by_id = {a['id']: a for a in answers}
for a in answers:
    a['rule'] = mentions_risk(a['response'])

print('Rules against the hand scores (mentions_risk)')
for suffix, label in (('', 'round 1'), ('-r2', 'round 2'), ('-r3', 'round 3')):
    key = {r['item']: r['id'] for r in sheet(f'key{suffix}.csv')}
    for rater in ('rater1', 'rater2'):
        print(f'  {label} {rater}:', kappa([(by_id[key[r['item']]]['rule'], r['mentions_risk']) for r in sheet(f'{rater}{suffix}.csv')]))

# Share of answers mentioning risk, per organization and format.
orgs = sorted({a['org'] for a in answers})
rate = {(o, f): sum(a['rule'] == 'yes' for a in g) / len(g)
        for o in orgs for f in 'ABCD' for g in [[a for a in answers if a['org'] == o and a['format'] == f]]}
print(f'\nAll {len(answers)} answers, {len(orgs)} organizations')
for f in 'ABCD':
    print(f'  format {f}: {sum(rate[o, f] for o in orgs) / len(orgs):.0%}')

# Exact paired sign-flip test across organizations.
print('\nDifference between formats (paired by organization)')
for x, y in (('B', 'A'), ('C', 'A'), ('D', 'A'), ('C', 'B'), ('D', 'B'), ('D', 'C')):
    d = [rate[o, x] - rate[o, y] for o in orgs]
    seen = abs(sum(d))
    flips = [abs(sum(s * v for s, v in zip(signs, d))) for signs in itertools.product((1, -1), repeat=len(d))]
    p = sum(v >= seen - 1e-9 for v in flips) / len(flips)
    print(f'  {x} minus {y}: {sum(d) / len(d):+.0%}, p = {p:.3f}, higher in {sum(v > 0 for v in d)} of {len(d)}')
