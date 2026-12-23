#!/usr/bin/env python3
"""How Yosemite Valley snow storms unfold (truth only, winters 2000-2026): length, how soon the first clear day comes,
how long the snow stays. Feeds the question of when to arrive and how long to stay."""
import sys, json, collections, statistics as st
sys.argv = [sys.argv[0], 'x']
import chase as C
day = C.day
days = sorted(d for d in C.ERA if d.month in (11, 12, 1, 2, 3))
storms = []; cur = None
for d in days:
    s = C.snow(d)
    if s:
        if cur and (d - cur['last']).days <= 1: cur['last'] = d; cur['in'] += s; cur['n'] += 1
        else: cur = dict(first=d, last=d, n=1); cur['in'] = s; storms.append(cur)
storms = [s for s in storms if s['in'] >= C.MIN_IN]
print('storms of 3 in+:', len(storms), 'in', len({C.wyear(s['first']) for s in storms}), 'winters')
def depth(d):
    x = C.VAL.get(d, {}).get('SNWD'); return None if x is None else x / 25.4
out = []
for s in storms:
    L = s['last']
    # report day L = snow fell until about the morning of L. first clear day at or after L
    fc = None
    for k in range(0, 8):
        c = C.clear(L + k * day)
        if c is None: break
        if c: fc = k; break
    # clear days during the storm (between snowy reports)
    s['first_clear'] = fc
    s['month'] = s['first'].month
    s['clear_run'] = 0
    if fc is not None:
        k = fc
        while C.clear(L + k * day): s['clear_run'] += 1; k += 1
    s['depth'] = [depth(L + k * day) for k in range(0, 5)]
    s['tmax'] = [C.ERA.get(L + k * day, (None, None, None, None))[2] for k in range(0, 4)]
    # new storm before the clear day?
    out.append(s)
print('\nlength in snowy report days:', collections.Counter(min(s['n'], 5) for s in out).most_common())
c = collections.Counter('none in a week' if s['first_clear'] is None else min(s['first_clear'], 4) for s in out)
print('first clear day, counted from the morning the last snow was reported (0 = that same day):')
for k in (0, 1, 2, 3, 4, 'none in a week'): print(f'   {k}: {c[k]} ({100 * c[k] / len(out):.0f}%)')
print('  by month (share clear the same day / by next day / by day 2):')
for m in (11, 12, 1, 2, 3):
    x = [s for s in out if s['month'] == m]
    if not x: continue
    f = lambda k: 100 * sum(1 for s in x if s['first_clear'] is not None and s['first_clear'] <= k) / len(x)
    print(f'   month {m}: {len(x)} storms, {f(0):.0f}% / {f(1):.0f}% / {f(2):.0f}%, median total {st.median(s["in"] for s in x):.1f} in')
print('  how long the clear spell lasts once it comes (days):', collections.Counter(min(s['clear_run'], 5) for s in out if s['first_clear'] is not None).most_common())
# snow staying: depth on the floor on the first clear day and after
print('\nsnow depth on the valley floor (in), storms with depth readings:')
for m in ((11, 12), (1,), (2,), (3,)):
    x = [s for s in out if s['month'] in m and s['depth'][0] is not None]
    if not x: continue
    row = []
    for k in range(0, 4):
        v = [s['depth'][k] for s in x if s['depth'][k] is not None]
        row.append(f'day {k}: median {st.median(v):.0f}, bare {100 * sum(1 for a in v if a < 1) / len(v):.0f}%' if v else '-')
    tm = [s['tmax'][1] for s in x if s['tmax'][1] is not None]
    print(f'   months {m}: {len(x)} storms | ' + ' | '.join(row) + f' | afternoon high next day median {st.median(tm):.0f} C')
# payoff days per winter and by month
pay = [d for d in days if C.payoff(d)]
pw = collections.Counter(C.wyear(d) for d in pay)
wint = sorted({C.wyear(d) for d in days})
print('\npayoff days (clear, 3 in+ new in the two reports):', len(pay), 'by month', sorted(collections.Counter(d.month for d in pay).items()))
print('  per winter:', [pw.get(w, 0) for w in wint], 'winters with none:', sum(1 for w in wint if not pw.get(w)))
# how big storms differ
for lo, hi in ((2.99, 6), (6, 12), (12, 99)):
    x = [s for s in out if lo <= s['in'] < hi]
    f = lambda k: 100 * sum(1 for s in x if s['first_clear'] is not None and s['first_clear'] <= k) / max(1, len(x))
    print(f'  storms {lo}-{hi} in: {len(x)}, clear same day {f(0):.0f}%, by next day {f(1):.0f}%; median snowy days {st.median(s["n"] for s in x)}')
json.dump([dict(first=str(s['first']), last=str(s['last']), inches=round(s['in'], 1), days=s['n'], first_clear=s['first_clear'], clear_run=s['clear_run'], depth=s['depth']) for s in out], open('truth/storms.json', 'w'))
