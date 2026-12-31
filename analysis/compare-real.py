"""Do the simulated organizations' monthly revenue look like real monthly sales?

  python analysis/compare-real.py

Compares scale-free statistics of 36-month revenue series: simulated organizations (data/pilot, main, more)
against the real series (data/real.json: Texas locations and US industries).
"""
import json, math, statistics as st
from pathlib import Path

D = Path(__file__).parent.parent / 'data'
load = lambda f: json.loads((D / f).read_text(encoding='utf-8'))
sim = [o for f in ('pilot.json', 'main.json', 'more.json') for o in load(f)]
real = load('real.json')
groups = {
    'Simulated businesses': [o['revenue'] for o in sim if o['type'] == 'business'],
    'Simulated non-profits': [o['revenue'] for o in sim if o['type'] == 'nonprofit'],
    'Real: Texas locations': [o['revenue'] for o in real if o['source'] == 'texas'],
    'Real: US industries': [o['revenue'] for o in real if o['source'] == 'census-industry'],
}


def stats(x):
    n = len(x)
    lg = [math.log(max(v, 1)) for v in x]
    mean = st.mean(x)
    cv = st.pstdev(x) / mean                                             # overall variability
    ch = [lg[i] - lg[i - 1] for i in range(1, n)]
    vol = st.pstdev(ch)                                                  # month-to-month swing
    growth = sum(x[-12:]) / sum(x[:12]) - 1                              # last year over first year
    # seasonality: share of detrended variance explained by month of the year
    t = list(range(n)); tm = st.mean(t); lm = st.mean(lg)
    slope = sum((a - tm) * (b - lm) for a, b in zip(t, lg)) / sum((a - tm) ** 2 for a in t)
    res = [b - (lm + slope * (a - tm)) for a, b in zip(t, lg)]
    by = [st.mean(res[m::12]) for m in range(12)]
    season = st.pvariance([by[i % 12] for i in range(n)]) / st.pvariance(res)
    r = [v - st.mean(res) for v in res]
    ac1 = sum(r[i] * r[i - 1] for i in range(1, n)) / sum(v * v for v in r)  # does a bad month carry over
    drops = sum(c < -0.2 for c in ch) / len(ch)                          # share of months falling more than ~18%
    return [cv, vol, growth, season, ac1, drops]


names = ['Variability (CV)', 'Month-to-month swing', 'Growth, last vs first year', 'Seasonality (share)', 'Carry-over (lag-1)', 'Months down >18%']
print('Median (and middle 50%) of each statistic, 36-month revenue series')
print(f'{"":24}' + ''.join(f'{n[:19]:>22}' for n in groups))
rows = {g: [stats(s) for s in v] for g, v in groups.items()}
for i, n in enumerate(names):
    cells = []
    for g in groups:
        v = sorted(r[i] for r in rows[g])
        q1, med, q3 = v[len(v) // 4], v[len(v) // 2], v[3 * len(v) // 4]
        cells.append(f'{med:6.2f} ({q1:5.2f}-{q3:5.2f})')
    print(f'{n:24}' + ''.join(f'{c:>22}' for c in cells))
print({g: len(v) for g, v in groups.items()})
