"""Robustness checks on the pilot: does the format pattern hold when the data is cut different ways?

  python analysis/robust.py
"""
import contextlib, io, itertools
with contextlib.redirect_stdout(io.StringIO()):
    from rules import answers, by_id, sheet

# Hand labels where both raters gave the same answer (first-pass sheets).
agreed = []
for s in ('', '-r2', '-r3'):
    key = {r['item']: r['id'] for r in sheet(f'key{s}.csv')}
    two = {r['item']: r for r in sheet(f'rater2{s}.csv')}
    agreed += [{**by_id[key[r['item']]], 'hand': r['mentions_risk']} for r in sheet(f'rater1{s}.csv')
               if r['mentions_risk'] == two[r['item']]['mentions_risk']]


def table(title, data, field, group=None):
    print(f'\n{title}')
    for g in sorted({a[group] for a in data}) if group else ['all']:
        rows = [a for a in data if not group or a[group] == g]
        cells = []
        for f in 'ABCD':
            v = [a[field] == 'yes' for a in rows if a['format'] == f]
            cells.append(f'{f} {sum(v) / len(v):4.0%} (n={len(v)})')
        print(f'  {str(g):24}', '  '.join(cells))


table('Answers where both raters agree', agreed, 'hand')
orgs = sorted({a['org'] for a in agreed})
rate = lambda o, f: (lambda v: sum(v) / len(v))([a['hand'] == 'yes' for a in agreed if a['org'] == o and a['format'] == f])
d = [rate(o, 'D') - rate(o, 'A') for o in orgs]
flips = [abs(sum(s * v for s, v in zip(signs, d))) for signs in itertools.product((1, -1), repeat=len(d))]
print(f'  D minus A: {sum(d) / len(d):+.0%}, p = {sum(v >= abs(sum(d)) - 1e-9 for v in flips) / len(flips):.3f}')
for group in ('model', 'question', 'trueBand'):
    table(f'Agreed hand labels by {group}', agreed, 'hand', group)
    table(f'Word rules by {group}', answers, 'rule', group)
