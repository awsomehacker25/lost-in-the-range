"""Extra checks: design effects for single rates and for within-organization contrasts, Holm across the
Study 2 family, Study 1 rates under the revised guide only, Study 1 descriptives, and a precision statement.

  python analysis/review3.py        (needs numpy, pandas, statsmodels, scipy)
"""
import csv, io, json, random
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

R = Path(__file__).parent.parent
sheet = lambda p: list(csv.DictReader(io.StringIO((R / p).read_bytes().decode('utf-8-sig'), newline='')))
jl = lambda n: [json.loads(l) for l in open(R / 'results' / f'{n}.jsonl', encoding='utf-8') if l.strip()]
orgs = {o['id']: o for f in ('pilot', 'main', 'more') for o in json.load(open(R / 'data' / f'{f}.json', encoding='utf-8'))}
group = lambda o: 'neg median' if o['lowCash']['p50'] < 0 else 'neg floor only' if o['lowCash']['p10'] < 0 else 'no negative'

ans = {a['id']: a for a in jl('second') + jl('more')}
rows = []
for folder in ('second-hand', 'second-hand-gemini', 'second-hand-extra'):
    key = {r['item']: r['id'] for r in sheet(f'scoring/{folder}/key.csv')}
    two = {r['item']: r for r in sheet(f'scoring/{folder}/rater2.csv')}
    for r in sheet(f'scoring/{folder}/rater1.csv'):
        a = ans[key[r['item']]]
        rows.append(dict(org=a['org'], fmt=a['format'], model=a['model'], grp=group(orgs[a['org']]),
                         r1=int(r['mentions_risk'].strip().lower() == 'yes'), r2=int(two[r['item']]['mentions_risk'].strip().lower() == 'yes')))
d = pd.DataFrame(rows)
by = {o: g for o, g in d.groupby('org')}; ids = sorted(by)
rng = random.Random(3)
boots = [pd.concat([by[o] for o in rng.choices(ids, k=len(ids))]) for _ in range(4000)]

print('Design effects (cluster-bootstrap variance / independent-binomial variance), Study 2')
for rater in ('r1', 'r2'):
    for f in 'ABCD':
        p = d[d.fmt == f][rater].mean(); n = (d.fmt == f).sum()
        v = np.var([b[b.fmt == f][rater].mean() for b in boots])
        print(f'  rater {rater[1]} rate {f}: {v / (p * (1 - p) / n):.2f}')
    # how often an organization contributes to both formats of a contrast
    for a_, b_ in (('D', 'A'), ('C', 'A'), ('D', 'C')):
        both = sum(1 for o, g in by.items() if (g.fmt == a_).any() and (g.fmt == b_).any())
        print(f'  rater {rater[1]} {a_}-{b_}: organizations with answers in both formats: {both}')

# within-organization correlation between formats (why contrasts can have design effect < 1)
pairs = []
for o, g in by.items():
    fm = g.groupby('fmt').r1.mean()
    for x in fm.index:
        for y in fm.index:
            if x < y: pairs.append((fm[x], fm[y]))
pairs = np.array(pairs)
print(f'  correlation of an organization\'s rate across two different formats (rater 1): {np.corrcoef(pairs.T)[0, 1]:.2f} (n pairs {len(pairs)})')

print('\nHolm across the Study 2 family (cluster-bootstrap two-sided p)')
fam = []
def bp(sub, rater, a_, b_):
    est = sub[sub.fmt == a_][rater].mean() - sub[sub.fmt == b_][rater].mean()
    bs = np.array([x[x.fmt == a_][rater].mean() - x[x.fmt == b_][rater].mean() for x in sub_boots(sub)])
    return est, min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()) + 1 / len(bs))
cache = {}
def sub_boots(sub):
    key = tuple(sorted(sub.index))
    if key not in cache:
        sub_by = {o: g for o, g in sub.groupby('org')}; sid = sorted(sub_by)
        cache[key] = [pd.concat([sub_by[o] for o in rng.choices(sid, k=len(sid))]) for _ in range(2000)]
    return cache[key]
for rater in ('r1', 'r2'):
    for a_, b_ in (('B', 'A'), ('C', 'A'), ('D', 'A'), ('C', 'B'), ('D', 'B'), ('D', 'C')):
        fam.append((f'all {rater} {a_}-{b_}',) + bp(d, rater, a_, b_))
    for m in sorted(d.model.unique()):
        fam.append((f'{m} {rater} D-A',) + bp(d[d.model == m], rater, 'D', 'A'))
fam.sort(key=lambda x: x[2]); k = len(fam); ok = True
for i, (name, est, p) in enumerate(fam):
    thr = 0.05 / (k - i); ok = ok and p <= thr
    print(f'  {name:32} {100 * est:+5.1f}  p={p:.4f}  Holm {"significant" if ok else "not significant"}')

# ---------------- Study 1
s1 = {a['id']: a for a in jl('pilot')}
h = []
for rnd, (suffix, second) in enumerate((('', 'rater2.csv'), ('-r2', 'rater2-r2.csv'), ('-r3', 'rater2-r3.csv')), 1):
    key = {r['item']: r['id'] for r in sheet(f'scoring/hand-pilot/key{suffix}.csv')}
    two = {r['item']: r for r in sheet(f'scoring/hand-pilot/{second}')}
    for r in sheet(f'scoring/hand-pilot/rater1{suffix}.csv'):
        a = s1[key[r['item']]]
        h.append(dict(rnd=rnd, org=a['org'], fmt=a['format'], r1=r['mentions_risk'].strip().lower() == 'yes', r2=two[r['item']]['mentions_risk'].strip().lower() == 'yes'))
h = pd.DataFrame(h)
for label, sub in (('all 500', h), ('rounds 2-3 only (revised guide, 300)', h[h.rnd > 1]), ('round 1 only (200)', h[h.rnd == 1])):
    print(f'\nStudy 1 {label}:', '  '.join(f'{f} {100 * sub[sub.fmt == f].r1.mean():.0f}/{100 * sub[sub.fmt == f].r2.mean():.0f}' for f in 'ABCD'))
for rater in ('r1', 'r2'):
    per = h.groupby(['org', 'fmt'])[rater].mean().unstack()
    for x in 'BCD':
        diff = (per[x] - per['A']).values
        print(f'  rater {rater[1]} {x}-A: pooled {100 * (h[h.fmt == x][rater].mean() - h[h.fmt == "A"][rater].mean()):+.1f}, '
              f'mean of per-organization differences {100 * diff.mean():+.1f}, organizations with {x}>A: {(diff > 0).sum()}, ties {(diff == 0).sum()}')
ag = h[h.r1 == h.r2]
print(f'  agreed only: A {100 * ag[ag.fmt == "A"].r1.mean():.1f}  D {100 * ag[ag.fmt == "D"].r1.mean():.1f}')
pil = [o for o in orgs.values() if o['id'].startswith('pilot')]
tr = sorted(o['trueRisk'] for o in pil); print('  Study 1 true risks:', [round(100 * x, 1) for x in tr], 'median', round(100 * np.median(tr), 1))
cm = lambda os: np.median([o['cashOnHand'] / np.mean(o['expenses'][-12:]) for o in os])
print(f'  cash / average monthly spending (last 12 months), median: Study 1 {cm(pil):.2f}, Study 2 {cm([o for o in orgs.values() if not o["id"].startswith("pilot")]):.2f}')

# ---------------- precision statement
p0 = 0.38; n = 290
for deff in (1.0, 1.1):
    se = np.sqrt(deff * 2 * p0 * (1 - p0) / n)
    print(f'\nMinimum detectable difference (80% power, two-sided 5%) at n={n} per format, base {p0:.0%}, design effect {deff}: {100 * (stats.norm.ppf(.975) + stats.norm.ppf(.8)) * se:.1f} points')
