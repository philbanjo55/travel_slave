#!/usr/bin/env python3
"""Storm-watch test on 20 winters: GEFS v12 reforecast (5 versions a day, tools/yose_storm/reforecast/*.csv.gz)
against station snowfall: Yosemite Valley (GHCN USC00049855) where it has a real value, else Hetch Hetchy
(USC00043939, same elevation, 23 km north; the valley record is mostly 'missing' 2001-2010). A report at 8 AM = the 24 h before.
  [TRUTH=valley|hetch|both] [TCUT=<C>] python3 backtest.py [min storm inches 3] [precip scale 0.67] [winters: all | even | odd]
Forecast snow on the valley floor = forecast water x a snow ratio that depends on the 850 hPa temperature
(fitted on the station: cal.py), x a scale for the model's wet bias at this grid point.
A storm = <min> in or more of new snow in two report days. Days ahead = days from the morning the forecast is read
to the morning the snow window opens. A warning is graded on the snow within a day either side of the two days it
names (you stay several days), and also on the exact two days. A storm counts as caught only by forecasts read at
least that many days ahead. Checked by three independent checkers (docs/tests/yose_storm_watch_2026-12-22.md)."""
import sys, csv, gzip, glob, os, collections, datetime as dt, json
D = dt.date; day = dt.timedelta(days=1)
here = os.path.dirname(os.path.abspath(__file__))
MIN_IN = (float(sys.argv[1]) if len(sys.argv) > 1 else 3.0) - 0.01     # NOAA stores 3 in as 76 mm = 2.992 in
SCALE = float(sys.argv[2]) if len(sys.argv) > 2 else 0.67
WHICH = sys.argv[3] if len(sys.argv) > 3 else 'all'
RATIO = [(-2, 7.0), (-1, 5.5), (0, 5.3), (1, 3.7), (2, 1.5), (3, 1.0), (4, 0.67), (5, 0.0)]   # in of snow per in of water by T850 (C)

TCUT = float(os.environ.get('TCUT', '99'))    # no snow counted above this T850 (C)

def ratio(t):
    if t > TCUT: return 0.0
    if t <= RATIO[0][0]: return RATIO[0][1]
    for (a, ra), (b, rb) in zip(RATIO, RATIO[1:]):
        if t <= b: return ra + (rb - ra) * (t - a) / (b - a)
    return 0.0

def wyear(d): return d.year + (d.month >= 7)
def use(d): return WHICH == 'all' or (wyear(d) % 2 == 0) == (WHICH == 'even')

F = collections.defaultdict(lambda: collections.defaultdict(dict))
for f in sorted(glob.glob(os.path.join(here, 'reforecast', '*.csv.gz'))):
    for r in csv.DictReader(gzip.open(f, 'rt')):
        d = F[r['init']][r['member']].setdefault(int(r['hour']), [None, None])
        d[0 if r['kind'] == 'p' else 1] = float(r['near'])
def P(init): return D(int(init[:4]), int(init[4:6]), int(init[6:]))
def fsnow(init, mem, X):
    """forecast snow (in) for station report day X (16Z X-1 .. 16Z X ~ buckets ending X 00Z, 06Z, 12Z, 18Z)"""
    base = (X - P(init)).days * 24
    m = F[init][mem]; s = 0.0
    for h in (base, base + 6, base + 12, base + 18):
        if h < 6 or h > 240: return None
        v = m.get(h)
        if not v or v[0] is None or v[1] is None: return None
        s += v[0] * SCALE / 25.4 * ratio(v[1] - 273.15)
    return s
def agree(init, X):
    """how many of the 5 versions give MIN_IN or more in report days X, X+1; None when not all 5 are there"""
    k = n = 0
    for mem in ('c00', 'p01', 'p02', 'p03', 'p04'):
        if mem not in F[init]: return None
        a, b = fsnow(init, mem, X), fsnow(init, mem, X + day)
        if a is None or b is None: return None
        n += 1; k += (a + b) >= MIN_IN
    return k

TRUTH = os.environ.get('TRUTH', 'both')      # valley | hetch | both (valley where it has a real value, else Hetch Hetchy)
def load(sid):
    """GHCN daily rows; 'missing, presumed zero' (M flag P) and values that failed a quality check are left out"""
    out = {}
    for r in csv.reader(gzip.open(os.path.join(here, 'stations', sid + '.csv.gz'), 'rt')):
        if r[0] == 'ID' or r[4] == 'P' or r[5] or not ('19991001' <= r[1] <= '20200430'): continue
        out.setdefault(D(int(r[1][:4]), int(r[1][4:6]), int(r[1][6:])), {})[r[2]] = int(r[3])
    return out
VAL, HET = load('USC00049855'), load('USC00043939')      # Yosemite Park HQ (valley floor, 1,225 m), Hetch Hetchy (1,180 m)
def snow1(S, d):
    x = S.get(d)
    if x is None: return None
    if 'SNOW' in x:
        s = x['SNOW'] / 25.4
        if s == 0 and 'SNWD' in x and 'SNWD' in S.get(d - day, {}):      # a depth jump with snowfall written 0
            s = max(0.0, (x['SNWD'] - S[d - day]['SNWD']) / 25.4)
        return s
    if 'SNWD' in x and 'SNWD' in S.get(d - day, {}): return max(0.0, (x['SNWD'] - S[d - day]['SNWD']) / 25.4)
    if x.get('PRCP') == 0: return 0.0
    return None
def snow(d):
    if TRUTH == 'valley': return snow1(VAL, d)
    if TRUTH == 'hetch': return snow1(HET, d)
    v = snow1(VAL, d)
    return v if v is not None else snow1(HET, d)
S = sorted(set(VAL) | set(HET))
def truth(X):
    a, b = snow(X), snow(X + day)
    return None if a is None or b is None else a + b
def truth_near(X):
    """most snow in any 2-day window starting within a day of X; None when all three are unknown"""
    v = [truth(X + k * day) for k in (-1, 0, 1)]; v = [x for x in v if x is not None]
    return max(v) if v else None

inits = [i for i in sorted(F) if use(P(i))]
init_set = set(F)
# real storms: runs of snowy report days, total >= MIN_IN, in the months the forecasts cover
storms = []; cur = None
for d in sorted(S):
    s = snow(d)
    if s:
        if cur and (d - cur['last']).days <= 1: cur['last'] = d; cur['in'] += s
        else: cur = dict(first=d, last=d); cur['in'] = s; storms.append(cur)
storms = [s for s in storms if s['in'] >= MIN_IN and use(s['first']) and (s['first'].month in (11, 12, 1, 2, 3) or (s['first'].month == 4 and s['first'].day <= 5))]
print(f'truth {TRUTH}, winters {WHICH}: start days {len(inits)} ({inits[0]}..{inits[-1]}), storm = {MIN_IN} in+, precip scale {SCALE}, real storms {len(storms)}')

out = {}
print('\ndays ahead | storms with forecasts | caught by >=3, >=4, 5 of 5 | warnings (>=3 / >=4 / 5 of 5): number, % with the storm, % bust (under 1 in)')
for lead in range(1, 8):
    # storms caught
    c = {3: 0, 4: 0, 5: 0}; ns = 0
    for s in storms:
        best = None
        for off in (-1, 0):          # only forecasts read at least `lead` days before the first snowy report day's window
            X = s['first'] + off * day; init = (X - (lead + 1) * day).strftime('%Y%m%d')
            if init in init_set:
                k = agree(init, X)
                if k is not None: best = k if best is None else max(best, k)
        if best is None: continue
        ns += 1
        for kk in c: c[kk] += best >= kk
    # warnings (episodes of consecutive windows) and what followed
    w = {}; exact = {3: [0, 0], 4: [0, 0], 5: [0, 0]}
    for kmin in (3, 4, 5):
        eps = []
        for init in inits:
            X = P(init) + (lead + 1) * day
            k = agree(init, X)
            if k is None or k < kmin: continue
            t = truth_near(X); te = truth(X)
            if te is not None: exact[kmin][0] += 1; exact[kmin][1] += te >= MIN_IN
            if eps and (X - eps[-1]['x1']).days <= 1:
                eps[-1]['x1'] = X
                if t is not None: eps[-1]['t'] = t if eps[-1]['t'] is None else max(eps[-1]['t'], t)
            else: eps.append(dict(x0=X, x1=X, t=t))
        known = [e for e in eps if e['t'] is not None]
        w[kmin] = (len(eps), len(known), sum(e['t'] >= MIN_IN for e in known), sum(1 <= e['t'] < MIN_IN for e in known), sum(e['t'] < 1 for e in known))
    out[lead] = dict(storms=ns, caught=c, warn=w, exact=exact)
    def ws(k):
        n, kn, hit, small, bust = w[k]
        return f'{n} ({100 * hit / kn if kn else 0:.0f}% storm, {100 * bust / kn if kn else 0:.0f}% bust)'
    print(f'{lead}d | {ns} | ' + ', '.join(f'{100 * c[k] / ns:.0f}%' for k in (3, 4, 5)) + ' | ' + ' / '.join(ws(k) for k in (3, 4, 5)) + ' | exact 2 days named: ' + ' / '.join(f'{100 * exact[k][1] / exact[k][0] if exact[k][0] else 0:.0f}%' for k in (3, 4, 5)))
json.dump(out, open(os.path.join(here, 'reforecast', f'summary_{TRUTH}_{WHICH}_{MIN_IN}.json'), 'w'), indent=1)
