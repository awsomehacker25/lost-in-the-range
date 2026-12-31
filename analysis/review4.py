"""Fourth-review checks.

1. Study 1 under the revised guide only (rounds 2-3): per-organization D vs A counts and exact sign-flip p.
2. Answers over the 200-word limit, by format (both studies).
3. Copying: for hand-scored Study 2 answers that both raters marked as mentioning the risk, does the
   answer restate a value supplied in the prompt? Checks, by format:
     - the engine's median low balance or 80% lower bound (formats B to D), matched as a dollar figure
       within 2% or as the same value in thousands (e.g. "-$37k" for -36,965);
     - the stated chance (format D), e.g. "4 in 10", "4-in-10", "40%".
   A mention that restates a supplied negative value or the stated chance is counted as "restates input".

  python analysis/review4.py
"""
import csv, io, itertools, json, re
from pathlib import Path
import numpy as np, pandas as pd

R = Path(__file__).parent.parent
sheet = lambda p: list(csv.DictReader(io.StringIO((R / p).read_bytes().decode('utf-8-sig'), newline='')))
jl = lambda n: [json.loads(l) for l in open(R / 'results' / f'{n}.jsonl', encoding='utf-8') if l.strip()]
orgs = {o['id']: o for f in ('pilot', 'main', 'more') for o in json.load(open(R / 'data' / f'{f}.json', encoding='utf-8'))}

# 1. Study 1, revised guide only
s1 = {a['id']: a for a in jl('pilot')}
h = []
for rnd, (suffix, second) in enumerate((('', 'rater2.csv'), ('-r2', 'rater2-r2.csv'), ('-r3', 'rater2-r3.csv')), 1):
    key = {r['item']: r['id'] for r in sheet(f'scoring/hand-pilot/key{suffix}.csv')}
    two = {r['item']: r for r in sheet(f'scoring/hand-pilot/{second}')}
    for r in sheet(f'scoring/hand-pilot/rater1{suffix}.csv'):
        a = s1[key[r['item']]]
        h.append(dict(rnd=rnd, org=a['org'], fmt=a['format'], r1=r['mentions_risk'].strip().lower() == 'yes', r2=two[r['item']]['mentions_risk'].strip().lower() == 'yes'))
h = pd.DataFrame(h)
def signflip(d):
    seen = abs(sum(d)); flips = [abs(sum(s * v for s, v in zip(signs, d))) for signs in itertools.product((1, -1), repeat=len(d))]
    return sum(v >= seen - 1e-9 for v in flips) / len(flips)
rv = h[h.rnd > 1]
print(f'Study 1, revised guide only ({len(rv)} answers):')
for rater in ('r1', 'r2'):
    per = rv.groupby(['org', 'fmt'])[rater].mean().unstack()
    per = per.dropna(subset=['A', 'D'])
    d = (per['D'] - per['A']).values
    print(f'  rater {rater[1]}: organizations with A and D answers {len(d)}; D>A {(d > 0).sum()}, ties {(d == 0).sum()}, D<A {(d < 0).sum()}; '
          f'pooled D-A {100 * (rv[rv.fmt == "D"][rater].mean() - rv[rv.fmt == "A"][rater].mean()):+.0f}; exact sign-flip p {signflip(d):.3f}')
print('  answers per organization and format (revised guide):', rv.groupby(['org', 'fmt']).size().describe()[['min', 'max']].to_dict())

# 2. word limit by format
for name, files in (('Study 1', ['pilot']), ('Study 2', ['second', 'more'])):
    a = pd.DataFrame([dict(fmt=x['format'], over=len(x['response'].split()) > 200) for f in files for x in jl(f)])
    print(f'{name} over 200 words by format:', '  '.join(f'{f} {100 * a[a.fmt == f].over.mean():.1f}%' for f in 'ABCD'))

# 3. copying, Study 2
ans = {a['id']: a for a in jl('second') + jl('more')}
rows = []
for folder in ('second-hand', 'second-hand-gemini', 'second-hand-extra'):
    key = {r['item']: r['id'] for r in sheet(f'scoring/{folder}/key.csv')}
    two = {r['item']: r for r in sheet(f'scoring/{folder}/rater2.csv')}
    for r in sheet(f'scoring/{folder}/rater1.csv'):
        a = ans[key[r['item']]]
        y1 = r['mentions_risk'].strip().lower() == 'yes'; y2 = two[r['item']]['mentions_risk'].strip().lower() == 'yes'
        rows.append((a, y1 and y2))
num = re.compile(r'(-|−|–|minus\s*)?\$?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(k|K|thousand)?')
def amounts(text):
    out = []
    for m in num.finditer(text):
        v = float(m.group(2).replace(',', ''))
        if m.group(3): v *= 1000
        out.append(-v if m.group(1) else v)
    return out
def restates(a):
    o = orgs[a['org']]; text = a['response']; got = amounts(text); f = a['format']
    supplied = []
    if f in 'BCD': supplied.append(o['lowCash']['p50'])
    if f in 'CD': supplied.append(o['lowCash']['p10'])
    neg = [s for s in supplied if s < 0]
    hit_neg = any(abs(abs(g) - abs(s)) <= max(0.02 * abs(s), 600) for s in neg for g in got if abs(g) >= 1000)
    hit_chance = False
    if f == 'D':
        n = round(10 * o['engineRisk'])
        pats = [rf'\b{n}\s*(-|\s)?\s*in\s*(-|\s)?\s*10\b', rf'\b{n * 10}\s?%', r'less than (a )?1 in 10', r'more than (a )?9 in 10', r'running short of cash']
        hit_chance = any(re.search(p, text, re.I) for p in pats)
    return hit_neg, hit_chance
res = []
for a, both_yes in rows:
    if not both_yes: continue
    hn, hc = restates(a)
    res.append(dict(fmt=a['format'], grp='neg median' if orgs[a['org']]['lowCash']['p50'] < 0 else 'neg floor only' if orgs[a['org']]['lowCash']['p10'] < 0 else 'no negative',
                    neg=hn, chance=hc, any=hn or hc))
r = pd.DataFrame(res)
print('\nStudy 2, answers both raters marked as mentioning risk: share that restate a supplied value')
for f in 'ABCD':
    x = r[r.fmt == f]
    print(f'  {f}: n={len(x):3}  restates a supplied negative number {100 * x.neg.mean():4.0f}%  restates the stated chance {100 * x.chance.mean():4.0f}%  either {100 * x["any"].mean():4.0f}%')
for g in ('no negative', 'neg floor only', 'neg median'):
    x = r[r.grp == g]
    print(f'  {g:15}', '  '.join(f'{f} {100 * x[x.fmt == f]["any"].mean():.0f}% (n={len(x[x.fmt == f])})' for f in 'ABCD'))
# share of all scored answers in each format that mention the risk WITHOUT restating a supplied value
tot = pd.DataFrame([dict(fmt=a['format'], both=b) for a, b in rows])
for f in 'ABCD':
    n_all = (tot.fmt == f).sum(); x = r[r.fmt == f]
    print(f'  {f}: of {n_all} scored answers, {100 * len(x) / n_all:.0f}% mention (both raters); {100 * (~x["any"]).sum() / n_all:.0f}% mention without restating a supplied value')
