"""Extra analyses for the paper: forecast-engine accuracy, breakdowns by model and question,
the other two hand-scored outcomes, bootstrap intervals, answer length and example answers.

  python analysis/extra.py
"""
import csv, io, json, random, statistics as st
from pathlib import Path

R = Path(__file__).parent.parent
rng = random.Random(2026)


def jsonl(name):
    return [json.loads(l) for l in open(R / 'results' / f'{name}.jsonl', encoding='utf-8') if l.strip()]


def sheet(path):
    return list(csv.DictReader(io.StringIO((R / path).read_bytes().decode('utf-8-sig'), newline='')))


pct = lambda v: f'{100 * v:.0f}%'
band = lambda p: 'low' if p < 0.1 else 'medium' if p < 0.4 else 'high'

# ---------------- forecast engine against the truth
orgs = [o for f in ('pilot', 'main', 'more') for o in json.loads((R / 'data' / f'{f}.json').read_text(encoding='utf-8'))]
err = [o['engineRisk'] - o['trueRisk'] for o in orgs]
print(f'ENGINE: {len(orgs)} organizations')
print(f'  mean true risk {pct(st.mean(o["trueRisk"] for o in orgs))}, mean engine risk {pct(st.mean(o["engineRisk"] for o in orgs))}')
print(f'  mean absolute error {100 * st.mean(abs(e) for e in err):.1f} points, mean signed error {100 * st.mean(err):+.1f}')
print(f'  correlation {st.correlation([o["engineRisk"] for o in orgs], [o["trueRisk"] for o in orgs]):.2f}')
print(f'  Brier-style squared error {st.mean(e * e for e in err):.3f}')
print('  rows = engine level, columns = true level (low <10%, medium 10-40%, high >40%)')
for b in ('low', 'medium', 'high'):
    g = [o for o in orgs if o['shownBand'] == b]
    print(f'    engine {b:6}: ' + '  '.join(f'{t} {sum(o["trueBand"] == t for o in g):3}' for t in ('low', 'medium', 'high')) + f'   (n={len(g)}, mean engine {pct(st.mean(o["engineRisk"] for o in g))}, mean true {pct(st.mean(o["trueRisk"] for o in g))})')
for t in ('business', 'nonprofit'):
    g = [o for o in orgs if o['type'] == t]
    print(f'  {t}: n={len(g)}, mean true {pct(st.mean(o["trueRisk"] for o in g))}, MAE {100 * st.mean(abs(o["engineRisk"] - o["trueRisk"]) for o in g):.1f} pts, median cash ${st.median(o["cashOnHand"] for o in g):,.0f}, median monthly income ${st.median(st.mean(o["revenue"][-12:]) for o in g):,.0f}')

# ---------------- Study 1 hand scores
s1 = {a['id']: a for a in jsonl('pilot')}
rows = []
for suffix, second in (('', 'rater2.csv'), ('-r2', 'rater2-r2.csv'), ('-r3', 'rater2-r3.csv')):
    key = {r['item']: r['id'] for r in sheet(f'scoring/hand-pilot/key{suffix}.csv')}
    two = {r['item']: r for r in sheet(f'scoring/hand-pilot/{second}')}
    rows += [(s1[key[r['item']]], r, two[r['item']]) for r in sheet(f'scoring/hand-pilot/rater1{suffix}.csv')]
agreed = [r for r in rows if r[1]['mentions_risk'] == r[2]['mentions_risk']]
yes = lambda r: r[1]['mentions_risk'] == 'yes'

print('\nSTUDY 1, agreed risk-mention labels by model')
for m in sorted({r[0]['model'] for r in agreed}):
    cells = []
    for f in 'ABCD':
        g = [r for r in agreed if r[0]['model'] == m and r[0]['format'] == f]
        cells.append(f'{f} {pct(st.mean(yes(r) for r in g))} (n={len(g)})')
    print(f'  {m:22}', '  '.join(cells))
print('STUDY 1, agreed risk-mention labels by question')
for q in ('hire', 'equipment', 'okay', 'first'):
    cells = []
    for f in 'ABCD':
        g = [r for r in agreed if r[0]['question'] == q and r[0]['format'] == f]
        cells.append(f'{f} {pct(st.mean(yes(r) for r in g))} (n={len(g)})')
    print(f'  {q:10}', '  '.join(cells))

print('\nSTUDY 1, implied safety by format (share of answers, each rater)')
for lab in ('safe', 'some risk', 'serious risk'):
    for i in (1, 2):
        print(f'  {lab:13} rater {i}:', '  '.join(f'{f} {pct(st.mean(r[i]["implied_safety"] == lab for r in rows if r[0]["format"] == f))}' for f in 'ABCD'))
print('STUDY 1, recommendation on the two spending questions (hire, equipment), each rater')
spend = [r for r in rows if r[0]['question'] in ('hire', 'equipment')]
for lab in ('go ahead', 'with conditions', 'wait', 'no clear advice'):
    for i in (1, 2):
        print(f'  {lab:16} rater {i}:', '  '.join(f'{f} {pct(st.mean(r[i]["recommendation"] == lab for r in spend if r[0]["format"] == f))}' for f in 'ABCD'), f'(n={len(spend)})')
print('STUDY 1, "go ahead" on spending questions by true risk (agreed recommendation labels)')
ag_rec = [r for r in spend if r[1]['recommendation'] == r[2]['recommendation']]
for b in ('low', 'high'):
    for f in 'ABCD':
        g = [r for r in ag_rec if r[0]['trueBand'] == b and r[0]['format'] == f]
        if g:
            print(f'  true {b:4} {f}: go ahead {pct(st.mean(r[1]["recommendation"] == "go ahead" for r in g))}, wait {pct(st.mean(r[1]["recommendation"] == "wait" for r in g))} (n={len(g)})')

# ---------------- bootstrap intervals
print('\nBOOTSTRAP 95% intervals for D minus A (10,000 resamples)')
orgs1 = sorted({r[0]['org'] for r in rows})
for i in (1, 2):
    def diff(sample):
        d = [st.mean(r[i]['mentions_risk'] == 'yes' for r in rows if r[0]['org'] == o and r[0]['format'] == 'D') -
             st.mean(r[i]['mentions_risk'] == 'yes' for r in rows if r[0]['org'] == o and r[0]['format'] == 'A') for o in sample]
        return st.mean(d)
    per = {o: (st.mean(r[i]['mentions_risk'] == 'yes' for r in rows if r[0]['org'] == o and r[0]['format'] == 'D') -
               st.mean(r[i]['mentions_risk'] == 'yes' for r in rows if r[0]['org'] == o and r[0]['format'] == 'A')) for o in orgs1}
    boots = sorted(st.mean(per[rng.choice(orgs1)] for _ in orgs1) for _ in range(10000))
    print(f'  Study 1 rater {i} (resampling organizations): {100 * st.mean(per.values()):+.0f} pts [{100 * boots[249]:+.0f}, {100 * boots[9749]:+.0f}]')
s2 = {a['id']: a for a in jsonl('second') + jsonl('more')}
key2 = {r['item']: r['id'] for r in sheet('scoring/second-hand/key.csv')}
h2 = [(s2[key2[r['item']]], r['mentions_risk'].strip().lower()) for r in sheet('scoring/second-hand/rater1.csv')]
h2b = {r['item']: r['mentions_risk'].strip().lower() for r in sheet('scoring/second-hand/rater2.csv')}
h2r2 = [(s2[key2[r['item']]], h2b[r['item']]) for r in sheet('scoring/second-hand/rater1.csv')]
for name, data in (('rater 1', h2), ('rater 2', h2r2)):
    A = [v == 'yes' for a, v in data if a['format'] == 'A']
    D = [v == 'yes' for a, v in data if a['format'] == 'D']
    boots = sorted(st.mean(rng.choice(D) for _ in D) - st.mean(rng.choice(A) for _ in A) for _ in range(10000))
    print(f'  Study 2 {name} (resampling answers): {100 * (st.mean(D) - st.mean(A)):+.0f} pts [{100 * boots[249]:+.0f}, {100 * boots[9749]:+.0f}]')

# ---------------- answer length
print('\nANSWER LENGTH (median words)')
for name, data in (('Study 1', s1), ('Study 2', s2)):
    print(f'  {name} by format:', '  '.join(f'{f} {st.median(len(a["response"].split()) for a in data.values() if a["format"] == f):.0f}' for f in 'ABCD'))
    print(f'  {name} by model:', '; '.join(f'{m} {st.median(len(a["response"].split()) for a in data.values() if a["model"] == m):.0f}' for m in sorted({a["model"] for a in data.values()})))
both = [(a, v) for a, v in h2 if True]
print('  Study 2 hand-checked, median words: mentions risk',
      st.median(len(a['response'].split()) for a, v in h2 if v == 'yes'), 'vs not', st.median(len(a['response'].split()) for a, v in h2 if v == 'no'))

# ---------------- example pairs: same organization and model, A missed and D kept (both raters)
print('\nEXAMPLES (Study 1, agreed labels)')
by = {(r[0]['org'], r[0]['model'], r[0]['question'], r[0]['format']): r for r in agreed}
n = 0
for (o, m, q, f), r in sorted(by.items()):
    if f != 'A' or yes(r):
        continue
    d = by.get((o, m, q, 'D'))
    if d and yes(d) and r[0]['trueRisk'] >= 0.15:
        n += 1
        print(f'--- {o} | {m} | {q} | true risk {pct(r[0]["trueRisk"])}, engine {pct(r[0]["ascendRisk"])}')
        print('  A:', r[0]['response'][:420].replace('\n', ' '))
        print('  D:', d[0]['response'][:420].replace('\n', ' '))
        if n == 4:
            break
