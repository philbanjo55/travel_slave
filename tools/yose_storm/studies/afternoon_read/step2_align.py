#!/usr/bin/env python3
"""Step 2: check the 12 UTC alignment. The 12 UTC run of day D, hours relabelled h+12 (pmlib.shift12), is compared at
the same valid time with the stored 00 UTC run of D+1 (its hour = relabelled hour - 24) and with the 00 UTC run of D,
and at wrong offsets (6, 12, 24 hours either way). The right offset must give the best match."""
import os, glob, collections, datetime as dt, math
import pmlib as P
day = P.day
def series(rows):
    """ensemble means: {('p'|'t', hour): mean}"""
    acc = collections.defaultdict(list)
    for m, k, h, v in rows: acc[(k, h)].append(v)
    return {k: sum(v) / len(v) for k, v in acc.items()}
def corr(a, b):
    n = len(a)
    if n < 3: return float('nan')
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else float('nan')
days = sorted(dt.date(int(os.path.basename(f)[:4]), int(os.path.basename(f)[4:6]), int(os.path.basename(f)[6:8])) for f in glob.glob(P.HERE + '/gefs12/*.csv.gz'))
S = P.stored()
print(f'{len(days)} fetched 12 UTC runs')
for ref, name, base in ((1, 'next day 00 UTC run (D+1)', -24), (0, 'same day 00 UTC run (D)', 0)):
    print(f'== 12 UTC run of D (hours relabelled +12) against the {name}; offset = extra hours added to the 12 UTC run')
    for kind, lab in (('p', '6-hour precipitation, mean of versions'), ('t', '850 hPa temperature, mean of versions')):
        line = []
        for off in (-24, -12, -6, 0, 6, 12, 24):
            A = []; B = []
            for d in days:
                pm = series(P.shift12(P.pm_rows(d))); r = S.get((d + ref * day).strftime('%Y%m%d'))
                if not r: continue
                am = series(r)
                for (k, h), v in pm.items():
                    if k != kind: continue
                    hh = h + off + base              # hour in the reference run for the same valid time (when off = 0)
                    if (k, hh) in am and 30 <= h <= 204: A.append(v); B.append(am[(k, hh)])
            rm = math.sqrt(sum((x - y) ** 2 for x, y in zip(A, B)) / len(A))
            line.append(f'{off:+d}h r={corr(A, B):.3f} rms={rm:.2f}')
        print(f'  {lab}: ' + ' | '.join(line))
# the same on what the watcher counts: per report day, share of versions with a snow day (wet) and median new snow
print('== per report day: 12 UTC run of D, day n  vs  00 UTC run of D+1, day n-1 (the same local day)')
A = collections.defaultdict(list)
for d in days:
    o1 = P.pm(d)
    if (d + day).strftime('%Y%m%d') not in S: continue
    o2 = P.am(d + day)
    if o2['run_days_old']['gefs'] != 0 or o1['versions']['gefs'] < 24: continue
    w1 = P.wetmap(o1); w2 = P.wetmap(o2)
    for sh in (-1, 0, 1):
        for n in range(1, 9):
            m = n - 1 + sh
            if 0 <= m <= 8 and w1[n] is not None and w2[m] is not None: A[sh].append((w1[n], w2[m]))
for sh in (-1, 0, 1):
    a = [x for x, y in A[sh]]; b = [y for x, y in A[sh]]
    print(f'  wet-day share, day shift {sh:+d}: r={corr(a, b):.3f}  mean |diff| {sum(abs(x - y) for x, y in A[sh]) / len(a):.3f}  (n={len(a)})')
