#!/usr/bin/env python3
"""Storm-watch test on 20 winters: GEFS v12 reforecast (5 versions a day, tools/yose_storm/reforecast/*.csv.gz)
against the Yosemite Valley station's daily snowfall (GHCN USC00049855, report at 8 AM = the 24 h before).
  python3 backtest.py <station csv> [t850 threshold C] [scale]
A 'storm' = 3 in (76 mm) or more of new snow in two report days. For every start day and every days-ahead 1..7 it
counts how many of the 5 versions gave 0.3 in of water as snow (850 hPa temperature at or under the threshold)
in that 2-day window, then scores 'k of 5 agree' as a warning."""
import sys, csv, gzip, glob, os, collections, datetime as dt, json
D = dt.date; day = dt.timedelta(days=1)
here = os.path.dirname(os.path.abspath(__file__))
THR = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
SCALE = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
WET = 7.5; COL = 'near'

# ---- forecasts: F[init][member] = {hour: (p, t)}
F = collections.defaultdict(lambda: collections.defaultdict(dict))
for f in sorted(glob.glob(os.path.join(here, 'reforecast', '*.csv.gz'))):
    for r in csv.DictReader(gzip.open(f, 'rt')):
        d = F[r['init']][r['member']].setdefault(int(r['hour']), [None, None])
        d[0 if r['kind'] == 'p' else 1] = float(r[COL])
def daysnow(init, mem, X):
    """forecast (precip, snow water) for station report day X (16Z X-1 .. 16Z X ~ buckets ending X 00Z..18Z)"""
    I = D(int(init[:4]), int(init[4:6]), int(init[6:])); base = (X - I).days * 24
    hs = [base + k for k in (0, 6, 12, 18)]
    if hs[0] < 6 or hs[-1] > 240: return None
    m = F[init][mem]; p = s = 0.0
    for h in hs:
        v = m.get(h)
        if not v or v[0] is None or v[1] is None: return None
        p += v[0] * SCALE
        if v[1] - 273.15 <= THR: s += v[0] * SCALE
    return p, s

# ---- truth
S = {}
for r in csv.reader(open(sys.argv[1])):
    if r[0] == 'ID' or not ('19991001' <= r[1] <= '20200430'): continue
    S.setdefault(D(int(r[1][:4]), int(r[1][4:6]), int(r[1][6:])), {})[r[2]] = int(r[3])
def snow(d):
    x = S.get(d)
    if x is None: return None
    if 'SNOW' in x: return x['SNOW']
    if x.get('PRCP') == 0: return 0
    return None
def truth(X):
    a, b = snow(X), snow(X + day)
    return None if a is None or b is None else a + b

inits = sorted(F)
print('start days', len(inits), inits[0], inits[-1], '| t850 <=', THR, 'C | scale', SCALE)

# ---- calibration: day-1 forecast (control) vs the station
cal = collections.Counter(); pp = []
for init in inits:
    I = D(int(init[:4]), int(init[4:6]), int(init[6:])); X = I + day
    x = S.get(X); v = daysnow(init, 'c00', X)
    if not x or v is None or 'PRCP' not in x: continue
    pp.append((v[0], x['PRCP'] / 10))
    if x['PRCP'] >= 50 and 'SNOW' in x:
        cal[('snow' if x['SNOW'] >= 13 else 'rain', 'fc_snow' if v[1] >= 0.5 * v[0] and v[0] > 0 else 'fc_rain')] += 1
print('wet station days (0.2 in+), station snow/rain vs day-1 forecast phase:', dict(cal))
big = [(a, b) for a, b in pp if b >= 5]
print('day-1 precip on wet days: forecast mean %.1f mm, station mean %.1f mm, n %d' % (sum(a for a, b in big) / len(big), sum(b for a, b in big) / len(big), len(big)))

# ---- per lead: members agreeing vs truth
res = {}
for lead in range(1, 8):          # days between the forecast and the start of the snow window
    tab = collections.defaultdict(lambda: collections.Counter())
    for init in inits:
        I = D(int(init[:4]), int(init[4:6]), int(init[6:])); X = I + (lead + 1) * day
        if X.month not in (11, 12, 1, 2, 3, 4): continue
        t = truth(X)
        if t is None: continue
        k = 0; n = 0
        for mem in F[init]:
            a, b = daysnow(init, mem, X), daysnow(init, mem, X + day)
            if a is None or b is None: continue
            n += 1; k += (a[1] + b[1]) >= WET
        if n < 5: continue
        cls = 'storm' if t >= 76 else 'small' if t >= 25 else 'none'
        tab[k][cls] += 1
    res[lead] = tab
print('\nRows: days ahead. For "at least k of 5 agree": warnings, of which 3 in+ / 1-3 in / under 1 in; and share of all 3 in+ windows warned')
for lead, tab in res.items():
    tot = sum(tab[k]['storm'] for k in tab)
    line = [f'{lead}d (storm windows {tot})']
    for kmin in (3, 4, 5):
        w = collections.Counter()
        for k in tab:
            if k >= kmin: w.update(tab[k])
        n = sum(w.values())
        line.append(f">={kmin}: {n} warn, {w['storm']} / {w['small']} / {w['none']} ({100 * w['storm'] / n if n else 0:.0f}% right, {100 * w['none'] / n if n else 0:.0f}% bust), caught {100 * w['storm'] / tot if tot else 0:.0f}%")
    print(' | '.join(line))
json.dump({str(l): {str(k): dict(v) for k, v in t.items()} for l, t in res.items()}, open(os.path.join(here, 'reforecast', f'summary_{THR}_{SCALE}.json'), 'w'))
