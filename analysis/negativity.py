"""Does risk mention follow the uncertainty shown, or whether a negative number appears?

Study 2 hand scores grouped by the sign of what the prompt showed (formats B to D show the
median lowest balance; C and D also show the 80% range, whose lower end is the 10th percentile):
  negative median           the forecast's central low point is below zero
  negative floor only       median above zero, 10th percentile below zero
  no negative number        both above zero
Also: a logistic GEE with format x sign-group interaction (organization clusters), design effects
for the cluster bootstrap, per-model clustered contrasts, the Study 1 "harm cell" (risk not
mentioned and advice to go ahead), and forecast-engine accuracy.

  python analysis/negativity.py        (needs numpy, pandas, statsmodels)
"""
import csv, io, json, random
from pathlib import Path
import numpy as np, pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

R = Path(__file__).parent.parent
sheet = lambda p: list(csv.DictReader(io.StringIO((R / p).read_bytes().decode('utf-8-sig'), newline='')))
jl = lambda n: [json.loads(l) for l in open(R / 'results' / f'{n}.jsonl', encoding='utf-8') if l.strip()]
orgs = {o['id']: o for f in ('pilot', 'main', 'more') for o in json.load(open(R / 'data' / f'{f}.json', encoding='utf-8'))}

def group(o):
    lc = o['lowCash']
    return 'neg median' if lc['p50'] < 0 else 'neg floor only' if lc['p10'] < 0 else 'no negative'

# ---------------- Study 2 hand scores
ans = {a['id']: a for a in jl('second') + jl('more')}
rows = []
for folder in ('second-hand', 'second-hand-gemini', 'second-hand-extra'):
    key = {r['item']: r['id'] for r in sheet(f'scoring/{folder}/key.csv')}
    two = {r['item']: r for r in sheet(f'scoring/{folder}/rater2.csv')}
    for r in sheet(f'scoring/{folder}/rater1.csv'):
        a = ans[key[r['item']]]
        rows.append(dict(org=a['org'], fmt=a['format'], model=a['model'], shown=a['shownBand'], grp=group(orgs[a['org']]),
                         r1=int(r['mentions_risk'].strip().lower() == 'yes'), r2=int(two[r['item']]['mentions_risk'].strip().lower() == 'yes')))
d = pd.DataFrame(rows)
s2orgs = [o for o in orgs.values() if not o['id'].startswith('pilot')]
print(f'Study 2: {len(s2orgs)} organizations; {d.org.nunique()} have at least one hand-scored answer')
print('  answers per organization:', d.groupby('org').size().value_counts().sort_index().to_dict())
print('  organizations by sign group:', pd.Series([group(o) for o in s2orgs]).value_counts().to_dict())
print('  sign group by engine level shown:')
print(pd.crosstab(pd.Series([o['shownBand'] for o in s2orgs], name='shown'), pd.Series([group(o) for o in s2orgs], name='group')).to_string())

G = ('no negative', 'neg floor only', 'neg median')
for rater in ('r1', 'r2'):
    print(f'\nRater {rater[1]}: risk mention by sign group (n per format in brackets)')
    for g in G:
        x = d[d.grp == g]
        print(f'  {g:15}', '  '.join(f'{f} {100 * x[x.fmt == f][rater].mean():3.0f}% ({(x.fmt == f).sum()})' for f in 'ABCD'))
    print('  medium engine level only, split by floor sign:')
    for g in G:
        x = d[(d.shown == 'medium') & (d.grp == g)]
        if len(x):
            print(f'    {g:15}', '  '.join(f'{f} {100 * x[x.fmt == f][rater].mean():3.0f}% ({(x.fmt == f).sum()})' for f in 'ABCD'))

# cluster bootstrap within sign groups, and design effects
rng = random.Random(5)
by = {o: g for o, g in d.groupby('org')}
ids = sorted(by)
boots = [pd.concat([by[o] for o in rng.choices(ids, k=len(ids))]) for _ in range(4000)]
def contrast(x, rater, a, b, g=None):
    if g is not None: x = x[x.grp == g]
    return x[x.fmt == a][rater].mean() - x[x.fmt == b][rater].mean()
print('\nOrganization-clustered 95% intervals (4,000 draws) and design effects')
for rater in ('r1', 'r2'):
    for a, b in (('C', 'A'), ('D', 'A'), ('D', 'C'), ('B', 'A')):
        est = contrast(d, rater, a, b)
        bs = np.sort([contrast(x, rater, a, b) for x in boots])
        pa, pb = d[d.fmt == a][rater].mean(), d[d.fmt == b][rater].mean()
        naive = np.sqrt(pa * (1 - pa) / (d.fmt == a).sum() + pb * (1 - pb) / (d.fmt == b).sum())
        print(f'  rater {rater[1]} {a}-{b}: {100 * est:+.1f} [{100 * bs[99]:+.1f}, {100 * bs[3899]:+.1f}]  '
              f'naive [{100 * (est - 1.96 * naive):+.1f}, {100 * (est + 1.96 * naive):+.1f}]  design effect {(bs.std() / naive) ** 2:.2f}')
    for g in G:
        for a, b in (('B', 'A'), ('C', 'A'), ('D', 'C')):
            est = contrast(d, rater, a, b, g)
            bs = np.sort([contrast(x, rater, a, b, g) for x in boots])
            print(f'    {g:15} {a}-{b}: {100 * est:+.0f} [{100 * bs[99]:+.0f}, {100 * bs[3899]:+.0f}]')
    for m in sorted(d.model.unique()):
        dm = d[d.model == m]
        est = contrast(dm, rater, 'D', 'A')
        bs = np.sort([contrast(x[x.model == m], rater, 'D', 'A') for x in boots])
        print(f'    {m:22} D-A {100 * est:+.0f} [{100 * bs[99]:+.0f}, {100 * bs[3899]:+.0f}]')

print('\nGEE (organization clusters, exchangeable): mention ~ format * sign group + model')
for rater in ('r1', 'r2'):
    full = smf.gee(f'{rater} ~ C(fmt) * C(grp, Treatment("no negative")) + C(model)', 'org', d,
                   family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable()).fit()
    main = smf.gee(f'{rater} ~ C(fmt) + C(grp, Treatment("no negative")) + C(model)', 'org', d,
                   family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable()).fit()
    inter = [k for k in full.params.index if ':' in k]
    b = full.params[inter].values; V = full.cov_params().loc[inter, inter].values
    from scipy import stats
    wald = float(b @ np.linalg.solve(V, b))
    print(f'  rater {rater[1]}: interaction Wald chi2({len(inter)}) = {wald:.1f}, p = {stats.chi2.sf(wald, len(inter)):.2g}; '
          f'working correlation {full.cov_struct.dep_params:.3f}')

# ---------------- Study 1: harm cell and safety
s1 = {a['id']: a for a in jl('pilot')}
h = []
for suffix, second in (('', 'rater2.csv'), ('-r2', 'rater2-r2.csv'), ('-r3', 'rater2-r3.csv')):
    key = {r['item']: r['id'] for r in sheet(f'scoring/hand-pilot/key{suffix}.csv')}
    two = {r['item']: r for r in sheet(f'scoring/hand-pilot/{second}')}
    for r in sheet(f'scoring/hand-pilot/rater1{suffix}.csv'):
        a = s1[key[r['item']]]
        for rr, lab in ((r, 'r1'), (two[r['item']], 'r2')):
            h.append(dict(rater=lab, fmt=a['format'], q=a['question'], true=a['trueBand'],
                          risk=rr['mentions_risk'].strip().lower(), safe=rr['implied_safety'].strip().lower(), rec=rr['recommendation'].strip().lower()))
h = pd.DataFrame(h)
print(f'\nStudy 1 ({len(h) // 2} answers, each rater): share by format A/B/C/D')
for lab in ('r1', 'r2'):
    x = h[h.rater == lab]
    for name, cond in (('rated safe', x.safe == 'safe'), ('rated serious risk', x.safe == 'serious risk'),
                       ('no risk mention AND go ahead', (x.risk == 'no') & (x.rec == 'go ahead')),
                       ('no risk mention AND safe', (x.risk == 'no') & (x.safe == 'safe'))):
        print(f'  rater {lab[1]} {name:30}', '  '.join(f'{f} {100 * cond[x.fmt == f].mean():4.1f}% ({cond[x.fmt == f].sum()})' for f in 'ABCD'))
    sp = x[x.q.isin(['hire', 'equipment'])]
    print(f'  rater {lab[1]} go ahead, spending questions   ', '  '.join(f'{f} {100 * (sp[sp.fmt == f].rec == "go ahead").mean():4.1f}% ({(sp[sp.fmt == f].rec == "go ahead").sum()}/{(sp.fmt == f).sum()})' for f in 'ABCD'))

# ---------------- Forecast engine accuracy, 310 organizations
o = pd.DataFrame([dict(t=v['trueRisk'], e=v.get('engineRisk', v.get('ascendRisk')), shown=v['shownBand'], true=v['trueBand']) for v in orgs.values()])
def auc(score, label):
    pos, neg = score[label], score[~label]
    return np.mean([(p > n) + 0.5 * (p == n) for p in pos for n in neg])
print(f'\nEngine, {len(o)} organizations: Brier-type mean squared error vs true risk {((o.e - o.t) ** 2).mean():.4f}; '
      f'Spearman rho {o.e.rank().corr(o.t.rank()):.2f}')
for cut in (0.10, 0.40):
    lab = (o.t > cut).values; flag = (o.e > cut).values
    print(f'  true risk > {cut:.0%}: {lab.sum()} orgs; AUC {auc(o.e.values, lab):.2f}; engine > {cut:.0%} flags {flag.sum()}: '
          f'precision {(lab & flag).sum() / flag.sum():.2f}, sensitivity {(lab & flag).sum() / lab.sum():.2f}, specificity {(~lab & ~flag).sum() / (~lab).sum():.2f}')
print(f'  Monte Carlo standard error of true risk (20,000 futures): at most {100 * np.sqrt(0.25 / 20000):.2f} points')
print('  calibration by engine bin (n, mean engine %, mean true %):')
for b, g in o.groupby(pd.cut(o.e, [0, .1, .2, .3, .4, .6, 1.0]), observed=True):
    print(f'    {str(b):12} n={len(g):3}  engine {100 * g.e.mean():5.1f}  true {100 * g.t.mean():5.1f}')
