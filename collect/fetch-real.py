# Usage: python collect/fetch-real.py <folder with permits.csv and the FRED CSVs> data/real/sales.csv
# permits.csv: locations with all 48 months, from https://data.texas.gov/d/naix-2893 (columns tabc_permit_number, n).
# FRED files: https://fred.stlouisfed.org/graph/fredgraph.csv?id=<series>&cosd=2022-10-01
# Picks 200 Texas locations, fetches their 48 months, and merges both sources with anonymous IDs.
import csv, io, random, sys, urllib.parse, urllib.request
raw, out = sys.argv[1], sys.argv[2]
permits = sorted(r['tabc_permit_number'] for r in csv.DictReader(open(raw + '/permits.csv', encoding='utf-8')) if r['tabc_permit_number'])
pick = random.Random(2026).sample(permits, 200)
rows = {}
for i in range(0, 200, 50):
    inside = ','.join("'%s'" % p.replace("'", '') for p in pick[i:i+50])
    q = urllib.parse.urlencode({'$select': 'tabc_permit_number, obligation_end_date_yyyymmdd as d, total_receipts', '$limit': 50000,
        '$where': "obligation_end_date_yyyymmdd between '2022-10-01T00:00:00' and '2026-09-30T23:59:59' AND tabc_permit_number in(%s)" % inside})
    text = urllib.request.urlopen('https://data.texas.gov/resource/naix-2893.csv?' + q, timeout=120).read().decode()
    for r in csv.DictReader(io.StringIO(text)):
        m = rows.setdefault(r['tabc_permit_number'], {})
        m[r['d'][:7]] = m.get(r['d'][:7], 0) + float(r['total_receipts'])
months = ['%d-%02d' % divmod_ for divmod_ in [(2022 + (9 + k) // 12, (9 + k) % 12 + 1) for k in range(48)]]
lines = []
n = 0
for p in pick:
    if all(rows.get(p, {}).get(m, 0) > 0 for m in months):
        n += 1
        lines += [('tx-%03d' % n, 'texas', m, round(rows[p][m])) for m in months]
codes = 'U11 U12 U13 U15 U21 U22 U23 U24 U25 U26 U27 U31 U33 U34 U36 U37 U39'.split()
ids = [c + 'SVS' for c in codes] + ['S42%sSM144NCEN' % c for c in '31 32 33 34 35 36 37 38 39 41 42 43 44 45 46 47 48 49'.split()]
k = 0
for sid in ids:
    d = {r['observation_date'][:7]: r[sid] for r in csv.DictReader(open('%s/%s.csv' % (raw, sid)))}
    if all(m in d and float(d[m]) > 0 for m in months):
        k += 1
        lines += [(sid, 'census-industry', m, d[m]) for m in months]
with open(out, 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(['id', 'source', 'month', 'sales']); w.writerows(lines)
print('texas locations', n, '| industries', k, '| months', months[0], 'to', months[-1])
