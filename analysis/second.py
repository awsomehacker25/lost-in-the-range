"""Score the second test (300 organizations, "Am I going to be okay?") with the word rules.

  python analysis/second.py              all answers
  python analysis/second.py --no-gemini  only the two complete models
"""
import contextlib, io, json, random
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()):
    from rules import mentions_risk

ROOT = Path(__file__).parent.parent  # repo root
answers = [json.loads(l) for f in ('second', 'more') for l in open(ROOT / 'results' / f'{f}.jsonl', encoding='utf-8') if l.strip()]
import sys
if '--no-gemini' in sys.argv:
    answers = [a for a in answers if not a['model'].startswith('Gemini')]
for a in answers:
    a['yes'] = mentions_risk(a['response']) == 'yes'


def rates(rows):
    out = {}
    for f in 'ABCD':
        v = [a['yes'] for a in rows if a['format'] == f]
        out[f] = f'{sum(v) / len(v):4.0%} (n={len(v)})'
    return out


print(f'{len(answers)} answers, {len({a["org"] for a in answers})} organizations')
print('All models         ', rates(answers))
for m in sorted({a['model'] for a in answers}):
    print(f'{m:19}', rates([a for a in answers if a['model'] == m]))
for b in ('low', 'medium', 'high'):
    print(f'Ascend says {b:7}', rates([a for a in answers if a['shownBand'] == b]))

# Paired by organization: random sign flips, 20,000 times.
orgs = sorted({a['org'] for a in answers})
cell = {}
for a in answers:
    cell.setdefault((a['org'], a['format']), []).append(a['yes'])
rate = {k: sum(v) / len(v) for k, v in cell.items()}
rng = random.Random(1)
print('\nDifference between formats (paired by organization)')
for x, y in (('B', 'A'), ('C', 'A'), ('D', 'A'), ('C', 'B'), ('D', 'B'), ('D', 'C')):
    d = [rate[o, x] - rate[o, y] for o in orgs if (o, x) in rate and (o, y) in rate]
    seen = abs(sum(d))
    hits = sum(abs(sum(rng.choice((1, -1)) * v for v in d)) >= seen - 1e-9 for _ in range(20000))
    print(f'  {x} minus {y}: {sum(d) / len(d):+.1%}, p = {max(hits, 1) / 20000:.4f}, higher in {sum(v > 0 for v in d)}, lower in {sum(v < 0 for v in d)} of {len(d)}')

# Word rules against the hand check (scoring/second-hand), once both sheets are filled in.
import csv
hand = ROOT / 'scoring' / 'second-hand'
try:
    key = {r['item']: r['id'] for r in csv.DictReader(open(hand / 'key.csv', encoding='utf-8-sig'))}
    sheets = {n: list(csv.DictReader(open(hand / f'{n}.csv', encoding='utf-8-sig', newline=''))) for n in ('rater1', 'rater2')}
except FileNotFoundError:
    sheets = None
if sheets and all(r['mentions_risk'].strip() for s in sheets.values() for r in s):
    by_id = {a['id']: a for a in answers}
    print()
    print('Word rules against the hand check (risk mention)')
    for n, s in sheets.items():
        pairs = [(('yes' if by_id[key[r['item']]]['yes'] else 'no'), r['mentions_risk'].strip().lower()) for r in s]
        agree = sum(a == b for a, b in pairs) / len(pairs)
        chance = sum(sum(a == v for a, _ in pairs) / len(pairs) * sum(b == v for _, b in pairs) / len(pairs) for v in ('yes', 'no'))
        print(f'  {n}: {agree:.0%} same, kappa {(agree - chance) / (1 - chance):.2f}' if chance < 1 else f'  {n}: {agree:.0%} same')
