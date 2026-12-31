"""Study 2 format effects allowing for answers that share an organization.

Answers about the same organization (across formats and models) are not independent, so this
script reports (1) a cluster bootstrap that resamples organizations and (2) a logistic GEE with
organization clusters (exchangeable working correlation), format and model as fixed effects.
It also breaks risk mention down by the risk level the forecast engine showed (what the model saw).

  python analysis/clustered.py        (needs numpy, pandas, statsmodels)
"""
import csv, io, json, random
from pathlib import Path
import numpy as np, pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

R = Path(__file__).parent.parent
ans = {}
for f in ('second', 'more'):
    for l in open(R / 'results' / f'{f}.jsonl', encoding='utf-8'):
        if l.strip():
            a = json.loads(l); ans[a['id']] = a
sheet = lambda p: list(csv.DictReader(io.StringIO((R / p).read_bytes().decode('utf-8-sig'), newline='')))
rows = []
for folder in ('second-hand', 'second-hand-gemini', 'second-hand-extra'):
    key = {r['item']: r['id'] for r in sheet(f'scoring/{folder}/key.csv')}
    two = {r['item']: r for r in sheet(f'scoring/{folder}/rater2.csv')}
    for r in sheet(f'scoring/{folder}/rater1.csv'):
        a = ans[key[r['item']]]
        rows.append(dict(org=a['org'], fmt=a['format'], model=a['model'], true=a['trueBand'], shown=a['shownBand'],
                         r1=int(r['mentions_risk'].strip().lower() == 'yes'), r2=int(two[r['item']]['mentions_risk'].strip().lower() == 'yes')))
d = pd.DataFrame(rows)
print(f'{len(d)} hand-scored answers from {d.org.nunique()} organizations '
      f'(median {d.groupby("org").size().median():.0f} answers per organization, max {d.groupby("org").size().max()})')

rng = random.Random(11)
orgs = sorted(d.org.unique()); by = {o: g for o, g in d.groupby('org')}
for rater in ('r1', 'r2'):
    print(f'\nRater {rater[1]}')
    rate = lambda g: {f: g[g.fmt == f][rater].mean() for f in 'ABCD'}
    base = rate(d)
    boots = []
    for _ in range(5000):
        g = pd.concat([by[o] for o in rng.choices(orgs, k=len(orgs))])
        boots.append(rate(g))
    for x, y in (('B', 'A'), ('C', 'A'), ('D', 'A'), ('D', 'C')):
        diffs = np.sort([b[x] - b[y] for b in boots])
        p = min(1.0, 2 * min((diffs <= 0).mean(), (diffs >= 0).mean()))
        print(f'  {x}-{y}: {100 * (base[x] - base[y]):+.0f} pts, organization-cluster 95% interval '
              f'[{100 * diffs[124]:+.0f}, {100 * diffs[4874]:+.0f}], bootstrap p {"<.001" if p < 0.001 else f"={p:.3f}"}')
    m = smf.gee(f'{rater} ~ C(fmt, Treatment("A")) + C(model)', 'org', d, family=sm.families.Binomial(),
                cov_struct=sm.cov_struct.Exchangeable()).fit()
    for x in 'BCD':
        t = f'C(fmt, Treatment("A"))[T.{x}]'
        lo, hi = np.exp(m.conf_int().loc[t])
        print(f'  GEE {x} vs A: odds ratio {np.exp(m.params[t]):.2f} [{lo:.2f}, {hi:.2f}], p {"<.001" if m.pvalues[t] < 0.001 else f"={m.pvalues[t]:.3f}"}')
    print('  By engine risk level shown to the model:')
    for band in ('low', 'medium', 'high'):
        g = d[d.shown == band]
        print(f'    shown {band:6}', '  '.join(f'{f} {100 * g[g.fmt == f][rater].mean():.0f}%' for f in 'ABCD'), f'(n={len(g)})')
