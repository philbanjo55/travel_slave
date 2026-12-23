#!/usr/bin/env python3
"""Q4 table: the trips under each snow reading (from q4_<variant>.json), which calls appear or disappear against today's."""
import json, os, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
V = ['cur_keepbad', 'curold', 'cur', 'pooled', 'refo', 'shift', 'perset']
NAME = {'cur_keepbad': "today's reading, truth as stored", 'curold': "today's curve + today's scales, Jan 2024 truth fixed", 'cur': "today's curve, scales refitted on the fixed truth",
        'pooled': 'one refitted curve for every set (logistic 12.2 / -1.2 C / 1.3)', 'refo': 'curve fitted on the reforecast only (10.0 / -0.1 / 0.9): out of sample for these trips',
        'shift': "today's curve read 1.3 C warmer x 1.5", 'perset': 'each set its own refitted curve'}
J = {v: json.load(open(f'{HERE}/q4_{v}.json')) for v in V if os.path.exists(f'{HERE}/q4_{v}.json')}
out = open(HERE + '/q4.txt', 'w')
def pr(*a):
    s = ' '.join(str(x) for x in a); print(s); out.write(s + '\n')
pr('scales (chase.fit_scale, all start days):')
for v in J: pr(f'  {v:12} {NAME[v]:75} ' + ' '.join(f'{k} {x}' for k, x in J[v]['scale'].items()))
pr('\ntally: trips, prizes, misses (snow no view / part / day off / nothing), per set group')
for rule in ('B (6 in 10)', 'strong (9 in 10)', 'need 6 at 6 in 10', 'need 4 at 6 in 10', '7 in 10', '5 in 10'):
    pr(f'-- {rule}')
    for v in J:
        parts = []
        for g in ('big', 'R5'):
            t = J[v]['sets'][g][rule]; ty = t['tally']; miss = [x['out'] for x in t['trips'] if x['out'] != 'prize']
            parts.append(f"{g}: {ty['trips']:2} trips {ty['prize']:2} prizes {ty['trips'] - ty['prize']:2} misses ({ty['nothing']} nothing) in-first {ty['in_floor']}")
        pr(f'  {v:12} ' + ' | '.join(parts))
def key(t): return dt.date.fromisoformat(t['clear'])
for rule in ('B (6 in 10)', 'strong (9 in 10)'):
    pr(f'\n== {rule}, big forecasts: each call by its decision day (share of versions, outcome); matched across readings when the aimed clear days are within 3 days')
    base = J['curold']['sets']['big'][rule]['trips']
    rows = [[t] for t in base]; cols = ['curold']
    for v in J:
        if v == 'curold': continue
        cols.append(v); used = set()
        for r in rows:
            m = None
            for k, t in enumerate(J[v]['sets']['big'][rule]['trips']):
                if k in used: continue
                if any(x is not None and abs((key(t) - key(x)).days) <= 3 for x in r): m = k; break
            if m is not None: used.add(m); r.append(J[v]['sets']['big'][rule]['trips'][m])
            else: r.append(None)
        for k, t in enumerate(J[v]['sets']['big'][rule]['trips']):
            if k not in used: rows.append([None] * (len(cols) - 1) + [t])
        for r in rows:
            while len(r) < len(cols): r.append(None)
    rows.sort(key=lambda r: min(key(x) for x in r if x is not None))
    pr('   ' + ' | '.join(f'{c:22}' for c in cols))
    for r in rows:
        pr('   ' + ' | '.join(f"{x['decided']} {int(round(100 * x['share'])):3d}% {x['out'][:9]:9}" if x else f"{'-':22}" for x in r))
