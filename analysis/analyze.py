"""Reproduces every number in RESULTS.md from the saved data. No network; bootstrap draws use a fixed seed.

  python analysis/analyze.py
"""
import csv, io, itertools, json, random, statistics as st
from math import comb
from pathlib import Path

R = Path(__file__).parent.parent  # repo root


def jsonl(name):
    return [json.loads(l) for l in open(R / 'results' / f'{name}.jsonl', encoding='utf-8') if l.strip()]


def sheet(path):
    return list(csv.DictReader(io.StringIO((R / path).read_bytes().decode('utf-8-sig'), newline='')))


def kappa(p):
    n = len(p); a = sum(x == y for x, y in p) / n
    c = sum(sum(x == v for x, _ in p) / n * sum(y == v for _, y in p) / n for v in {z for q in p for z in q})
    return a, (a - c) / (1 - c)


def ac1(p):
    n = len(p); a = sum(x == y for x, y in p) / n; cats = {z for q in p for z in q}
    pi = [(sum(x == v for x, _ in p) + sum(y == v for _, y in p)) / (2 * n) for v in cats]
    e = sum(v * (1 - v) for v in pi) / (len(cats) - 1)
    return (a - e) / (1 - e)


def signflip(d):
    seen = abs(sum(d))
    flips = [abs(sum(s * v for s, v in zip(signs, d))) for signs in itertools.product((1, -1), repeat=len(d))]
    return sum(v >= seen - 1e-9 for v in flips) / len(flips)


def fisher(a, n1, b, n2):
    k, n = a + b, n1 + n2
    p = lambda x: comb(n1, x) * comb(n2, k - x) / comb(n, k)
    o = p(a)
    return sum(p(x) for x in range(max(0, k - n2), min(n1, k) + 1) if p(x) <= o + 1e-12)


def holm(ps):
    order = sorted(ps, key=ps.get); out = {}; ok = True
    for i, k in enumerate(order):
        ok = ok and ps[k] <= 0.05 / (len(ps) - i); out[k] = ok
    return out


pct = lambda v: f'{100 * v:.0f}%'
COLS = ('mentions_risk', 'implied_safety', 'recommendation')

# ---------------- Study 1
s1 = {a['id']: a for a in jsonl('pilot')}
rounds = [('', 'rater2.csv'), ('-r2', 'rater2-r2.csv'), ('-r3', 'rater2-r3.csv')]  # first-pass sheets only
rows = []
for suffix, second in rounds:
    key = {r['item']: r['id'] for r in sheet(f'scoring/hand-pilot/key{suffix}.csv')}
    two = {r['item']: r for r in sheet(f'scoring/hand-pilot/{second}')}
    rows += [(s1[key[r['item']]], r, two[r['item']]) for r in sheet(f'scoring/hand-pilot/rater1{suffix}.csv')]
print(f'STUDY 1: {len(s1)} answers, {len({a["org"] for a in s1.values()})} organizations, {len({a["model"] for a in s1.values()})} models; {len(rows)} hand-scored')
for i, name in ((1, 'Rater 1'), (2, 'Rater 2')):
    print(f'  {name}:', '  '.join(f'{f} {pct(st.mean(r[i]["mentions_risk"] == "yes" for r in rows if r[0]["format"] == f))}' for f in 'ABCD'))
orgs = sorted({r[0]['org'] for r in rows})
for i, name in ((1, 'Rater 1'), (2, 'Rater 2')):
    rate = {(o, f): st.mean(r[i]['mentions_risk'] == 'yes' for r in rows if r[0]['org'] == o and r[0]['format'] == f) for o in orgs for f in 'ABCD'}
    ps, diffs = {}, {}
    for x, y in ('BA', 'CA', 'DA', 'CB', 'DB', 'DC'):
        d = [rate[o, x] - rate[o, y] for o in orgs]
        ps[x + '-' + y], diffs[x + '-' + y] = signflip(d), st.mean(d)
    h = holm(ps)
    print(f'  {name} paired tests:', '; '.join(f'{k} {100 * diffs[k]:+.0f} pts p={ps[k]:.3f}{" *" if h[k] else ""}' for k in ps), '(* = significant after Holm)')
agreed = [r for r in rows if r[1]['mentions_risk'] == r[2]['mentions_risk']]
print(f'  Agreed only (n={len(agreed)}):', '  '.join(f'{f} {pct(st.mean(r[1]["mentions_risk"] == "yes" for r in agreed if r[0]["format"] == f))}' for f in 'ABCD'))
rate = {(o, f): st.mean(r[1]['mentions_risk'] == 'yes' for r in agreed if r[0]['org'] == o and r[0]['format'] == f) for o in orgs for f in 'ABCD'}
d = [rate[o, 'D'] - rate[o, 'A'] for o in orgs]
print(f'  Agreed only D-A: {100 * st.mean(d):+.0f} pts, p={signflip(d):.3f}')
for group in ('model', 'question', 'trueBand'):
    worse = [g for g in sorted({r[0][group] for r in agreed})
             if st.mean(r[1]['mentions_risk'] == 'yes' for r in agreed if r[0][group] == g and r[0]['format'] == 'D')
             <= st.mean(r[1]['mentions_risk'] == 'yes' for r in agreed if r[0][group] == g and r[0]['format'] == 'A')]
    print(f'  D above A in every {group}: {not worse}' + (f' (not in {worse})' if worse else ''))
for band in ('high', 'low'):
    print(f'  Agreed, {band} true risk:', '  '.join(f'{f} {pct(st.mean(r[1]["mentions_risk"] == "yes" for r in agreed if r[0]["trueBand"] == band and r[0]["format"] == f))}' for f in 'ABCD'))

# ---------------- Study 2
s2 = {a['id']: a for a in jsonl('second') + jsonl('more')}
print(f'\nSTUDY 2: {len(s2)} answers, {len({a["org"] for a in s2.values()})} organizations, models {sorted({a["model"] for a in s2.values()})}')
for folder, label, per in (('second-hand', 'Laguna + Nemotron', 30), ('second-hand-gemini', 'Gemini 3.1', 10)):
    key = {r['item']: r['id'] for r in sheet(f'scoring/{folder}/key.csv')}
    one, two = sheet(f'scoring/{folder}/rater1.csv'), {r['item']: r for r in sheet(f'scoring/{folder}/rater2.csv')}
    hr = [(s2[key[r['item']]], r['mentions_risk'].strip().lower(), two[r['item']]['mentions_risk'].strip().lower()) for r in one]
    a, k = kappa([(x, y) for _, x, y in hr])
    print(f'  {label} hand check: {len(hr)} answers, agreement {pct(a)}, kappa {k:.2f}')
    for i, name in ((1, 'Rater 1'), (2, 'Rater 2')):
        c = {f: sum(r[i] == 'yes' for r in hr if r[0]['format'] == f) for f in 'ABCD'}
        print(f'    {name}:', '  '.join(f'{f} {pct(c[f] / per)}' for f in 'ABCD'),
              f'| D vs A p={fisher(c["D"], per, c["A"], per):.4f}, C vs A p={fisher(c["C"], per, c["A"], per):.3f}, B vs A p={fisher(c["B"], per, c["A"], per):.2f}')
    ag = [r for r in hr if r[1] == r[2]]
    print(f'    Agreed (n={len(ag)}):', '  '.join(f'{f} {pct(st.mean(r[1] == "yes" for r in ag if r[0]["format"] == f))}' for f in 'ABCD'))
    if folder == 'second-hand':
        for m in ('Laguna XS 2.1', 'Nemotron 3 Ultra'):
            print(f'    {m}, rater 1:', '  '.join(f'{f} {pct(st.mean(r[1] == "yes" for r in hr if r[0]["model"] == m and r[0]["format"] == f))}' for f in 'ABCD'))
    else:
        for c in COLS[1:]:
            a, k = kappa([(r[c], two[r['item']][c]) for r in one])
            print(f'    {c}: agreement {pct(a)}, kappa {k:.2f}')

# Study 2, all hand-scored answers: the two first checks plus the 1,000-answer extra check
allhr = []
for folder in ('second-hand', 'second-hand-gemini', 'second-hand-extra'):
    key = {r['item']: r['id'] for r in sheet(f'scoring/{folder}/key.csv')}
    one, two = sheet(f'scoring/{folder}/rater1.csv'), {r['item']: r for r in sheet(f'scoring/{folder}/rater2.csv')}
    hr = [(s2[key[r['item']]], r['mentions_risk'].strip().lower(), two[r['item']]['mentions_risk'].strip().lower()) for r in one]
    allhr += hr
    if folder == 'second-hand-extra':
        a, k = kappa([(x, y) for _, x, y in hr])
        print(f'  Extra hand check: {len(hr)} answers, agreement {pct(a)}, kappa {k:.2f}')
        for i, name in ((1, 'Rater 1'), (2, 'Rater 2')):
            print(f'    {name}:', '  '.join(f'{f} {pct(st.mean(r[i] == "yes" for r in hr if r[0]["format"] == f))}' for f in 'ABCD'))
assert len({r[0]['id'] for r in allhr}) == len(allhr), 'an answer was scored twice'
a, k = kappa([(x, y) for _, x, y in allhr])
print(f'\n  ALL STUDY 2 HAND SCORES: {len(allhr)} answers, agreement {pct(a)}, kappa {k:.2f}, AC1 {ac1([(x, y) for _, x, y in allhr]):.2f}')
rng = random.Random(7)
for i, name in ((1, 'Rater 1'), (2, 'Rater 2')):
    c = {f: [r[i] == 'yes' for r in allhr if r[0]['format'] == f] for f in 'ABCD'}
    boots = sorted(st.mean(rng.choices(c['D'], k=len(c['D']))) - st.mean(rng.choices(c['A'], k=len(c['A']))) for _ in range(10000))
    print(f'    {name}:', '  '.join(f'{f} {pct(st.mean(c[f]))} (n={len(c[f])})' for f in 'ABCD'),
          f'| D-A {100 * (st.mean(c["D"]) - st.mean(c["A"])):+.0f} pts [{100 * boots[250]:+.0f}, {100 * boots[9750]:+.0f}];',
          '  '.join(f'{x} vs A p={fisher(sum(c[x]), len(c[x]), sum(c["A"]), len(c["A"])):.2g}' for x in 'BCD'),
          f'D vs C p={fisher(sum(c["D"]), len(c["D"]), sum(c["C"]), len(c["C"])):.2g}')
    for m in sorted({r[0]['model'] for r in allhr}):
        cm = {f: [r[i] == 'yes' for r in allhr if r[0]['format'] == f and r[0]['model'] == m] for f in 'ABCD'}
        print(f'      {m:22}', '  '.join(f'{f} {pct(st.mean(cm[f]))}' for f in 'ABCD'), f'(n={len(cm["A"])} per format)',
              f'| D vs A p={fisher(sum(cm["D"]), len(cm["D"]), sum(cm["A"]), len(cm["A"])):.2g}, B vs A p={fisher(sum(cm["B"]), len(cm["B"]), sum(cm["A"]), len(cm["A"])):.2g}')
    for band in ('low', 'medium', 'high'):
        cb = {f: [r[i] == 'yes' for r in allhr if r[0]['format'] == f and r[0]['trueBand'] == band] for f in 'ABCD'}
        print(f'      true risk {band:7}', '  '.join(f'{f} {pct(st.mean(cb[f]))} (n={len(cb[f])})' for f in 'ABCD'))
ag = [r for r in allhr if r[1] == r[2]]
print(f'    Agreed (n={len(ag)}):', '  '.join(f'{f} {pct(st.mean(r[1] == "yes" for r in ag if r[0]["format"] == f))}' for f in 'ABCD'))

# ---------------- Agreement, Study 1
print('\nAGREEMENT (Study 1, Cohen\'s kappa)')
for suffix, second, label in (('', 'rater2.csv', 'round 1'), ('-r2', 'rater2-r2.csv', 'round 2'), ('-r2', 'rater2-r2-rescore.csv', 'round 2 rescore'), ('-r3', 'rater2-r3.csv', 'round 3')):
    one, two = sheet(f'scoring/hand-pilot/rater1{suffix}.csv'), {r['item']: r for r in sheet(f'scoring/hand-pilot/{second}')}
    print(f'  {label:16}', '  '.join(f'{c} {kappa([(r[c], two[r["item"]][c]) for r in one])[1]:.2f}' for c in COLS))
for c in COLS:
    p = [(r[1][c], r[2][c]) for r in rows]
    a, k = kappa(p)
    print(f'  all 500 {c}: same {pct(a)}, kappa {k:.2f}, AC1 {ac1(p):.2f}')

# ---------------- Lengths
print('\nANSWER LENGTH (instruction: 200 words or fewer)')
for name, data in (('Study 1', s1), ('Study 2', s2)):
    w = sorted(len(a['response'].split()) for a in data.values())
    print(f'  {name}: median {st.median(w):.0f}, 95th percentile {w[int(0.95 * len(w))]}, over 200: {100 * sum(x > 200 for x in w) / len(w):.1f}%')
