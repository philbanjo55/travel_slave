#!/usr/bin/env python3
"""When to chase a Yosemite snow storm: the storm watch tested on what the trip is for.

The prize ("payoff day") = a day the cliffs can be seen with fresh snow on the floor: 3 in or more of new snow in the
three station reports ending that morning (some of it in the last two), and the day itself clear: reanalysis low cloud
9 AM-3 PM <= 50%, no more than 1 mm of rain or snow 9 AM-4 PM, and the camera archive (2007 on) showing the cliffs
where it has the day. In practice: the last morning of a storm, or the morning after.
A forecast version ("member") calls a payoff day when its own snow for those report days is 3 in or more and its
own late morning and afternoon are dry. The watch number for a day = the share of versions that call it.

Three forecast sets, all as they were issued:
  reforecast  NOAA GEFS v12 reforecast, 5 versions, winters 2000-2019        (reforecast/*.csv.gz)
  gefs        NOAA GEFS as run, 31 versions, Nov 2020 on                      (gefs/*.csv.gz)
  ecmwf       ECMWF open data, 51 versions = what the live watch reads, Nov 2023 on   (ecmwf/*.csv.gz)

  python3 chase.py <source> [train|test|all] [--scale S] [--json out.json]
train = odd winters, test = even winters (winter 2001 = Nov 2000 - Mar 2001). The wet-bias scale is fitted on the train
winters only; with `test` it is fitted on train and scored on test."""
import sys, os, csv, gzip, glob, json, collections, datetime as dt
D = dt.date; day = dt.timedelta(days=1)
here = os.path.dirname(os.path.abspath(__file__))
RATIO = [(-2, 7.0), (-1, 5.5), (0, 5.3), (1, 3.7), (2, 1.5), (3, 1.0), (4, 0.67), (5, 0.0)]   # in snow per in water by T850 (C)
MIN_IN = 2.99          # NOAA stores 3 in as 76 mm = 2.992 in
DRY_PM = float(os.environ.get('DRY_PM', '0.3'))     # mm allowed 10 AM - 4 PM for a "dry" day
DRY_AM = float(os.environ.get('DRY_AM', '2.0'))     # mm allowed 4 AM - 10 AM
CLEAR_LOW = float(os.environ.get('CLEAR_LOW', '50'))
TRIP = int(os.environ.get('TRIP', '2'))             # days on site

def ratio(t):
    if t <= RATIO[0][0]: return RATIO[0][1]
    for (a, ra), (b, rb) in zip(RATIO, RATIO[1:]):
        if t <= b: return ra + (rb - ra) * (t - a) / (b - a)
    return 0.0
def wyear(d): return d.year + (d.month >= 7)
def pd(s): return D(int(s[:4]), int(s[4:6]), int(s[6:8]))

# ---------------------------------------------------------------- truth
def load_station(sid):
    out = {}
    for r in csv.reader(gzip.open(os.path.join(here, 'stations', sid + '.csv.gz'), 'rt')):
        if r[0] == 'ID' or r[4] == 'P' or r[5] or r[1] < '19991001': continue      # P = "missing, presumed zero"
        if sid == 'USC00049855' and '20240102' <= r[1] <= '20240114': continue     # another site's reports filed under the valley (minimums to -25 C, 24 in on the ground while Hetch Hetchy had 0-7; three checkers, 23 Dec 2026); Hetch Hetchy stands in
        out.setdefault(pd(r[1]), {})[r[2]] = int(r[3])
    return out
VAL, HET = load_station('USC00049855'), load_station('USC00043939')
TRUTH_END = max(d for S in (VAL, HET) for d, x in S.items() if 'SNOW' in x)
def usable(i):
    """a start day counts only if the station record reaches past everything it forecasts (the record runs months behind)"""
    return i.month in (11, 12, 1, 2, 3) and i + 9 * day <= TRUTH_END
def snow1(S, d):
    x = S.get(d)
    if x is None: return None
    if 'SNOW' in x:
        s = x['SNOW'] / 25.4
        # 3 in+ of snow on almost no water (more than 25 to 1) is a typing slip (15.0 for 1.5): treat as unknown
        if s >= 2.99 and 'PRCP' in x and x['PRCP'] / 10 * 25 < x['SNOW']: return None
        if s == 0 and 'SNWD' in x and 'SNWD' in S.get(d - day, {}): s = max(0.0, (x['SNWD'] - S[d - day]['SNWD']) / 25.4)
        return s
    if 'SNWD' in x and 'SNWD' in S.get(d - day, {}): return max(0.0, (x['SNWD'] - S[d - day]['SNWD']) / 25.4)
    if x.get('PRCP') == 0: return 0.0
    return None
TRUTH = os.environ.get('TRUTH', 'both')
def snow(d):
    if TRUTH == 'valley': return snow1(VAL, d)
    if TRUTH == 'hetch': return snow1(HET, d)
    v = snow1(VAL, d)
    return v if v is not None else snow1(HET, d)
ERA = {}
for r in csv.DictReader(gzip.open(os.path.join(here, 'truth', 'era5_daily.csv.gz'), 'rt')):
    ERA[D.fromisoformat(r['date'])] = (float(r['sun_share']), float(r['low_cloud_9_15']), float(r['tmax_c'] or 'nan'), float(r['precip_9_16_mm']))
CAM = {}
_cam = os.path.join(here, 'truth', 'camera_open_daily.csv.gz')
if os.path.exists(_cam) and os.environ.get('NO_CAM') != '1':
    for r in csv.DictReader(gzip.open(_cam, 'rt')):
        CAM[D.fromisoformat(r['date'])] = r['open'] == '1'
DRY_TRUTH = float(os.environ.get('DRY_TRUTH', '1.0'))
def clear(d):
    """the cliffs can be seen: low cloud 9 AM-3 PM <= 50%, no more than 1 mm of rain or snow 9 AM-4 PM (a lull in the
    middle of a storm is not a clear day; checker, 22 Dec 2026), and, where the camera archive has the day, it shows them"""
    e = ERA.get(d)
    if e is None: return None
    ok = e[1] <= CLEAR_LOW and e[3] <= DRY_TRUTH
    if ok and d in CAM: ok = CAM[d]
    return ok
def s48(d):
    a, b = snow(d), snow(d - day)
    if a is None and b is None: return None
    if a is None or b is None:
        v = a if a is not None else b
        return v if v >= MIN_IN else None
    return a + b
def fresh(d):
    """inches of new snow in the three reports ending the morning of d, if any of it came in the last two; else 0"""
    v = [snow(d - k * day) for k in range(3)]
    if v[0] is None and v[1] is None: return None
    if not ((v[0] or 0) > 0 or (v[1] or 0) > 0): return 0.0 if None not in v[:2] else None
    t = sum(x or 0 for x in v)
    return t if (None not in v or t >= MIN_IN) else None
STRICT = os.environ.get('STRICT') == '1'
CONS = os.environ.get('CONS') == '1'    # with STRICT: Hetch Hetchy stands in only at 6 in+
def payoff_strict(d):
    """the strict prize (audit, 23 Dec 2026): the FIRST clear day after the snow: 3 in+ in the two reports ending that
    morning, and either some of it in this morning's report or the day before was not clear"""
    c = clear(d)
    if c is None: return None
    if not c: return False
    a, b = snow(d), snow(d - day)
    if a is None and b is None: return None
    t = (a or 0) + (b or 0)
    if CONS and t < 6 and any(snow1(VAL, x) is None and (snow1(HET, x) or 0) > 0 for x in (d, d - day)):
        return False     # Hetch Hetchy standing in with under 6 in: the valley had 3 in+ only 58% of such days (audit 2)
    if t < MIN_IN: return False if None not in (a, b) else None
    if (a or 0) > 0: return True
    p = clear(d - day)
    return None if p is None else not p
def payoff(d):
    """the prize: a day the cliffs can be seen, with 3 in+ of new snow in the three reports ending that morning
    (some of it in the last two): the last morning of a storm or the one after. None = unknown"""
    if STRICT: return payoff_strict(d)
    c = clear(d)
    if c is None: return None
    if not c: return False
    s = fresh(d)
    return None if s is None else s >= MIN_IN
def storm(d):
    s = s48(d)
    return None if s is None else s >= MIN_IN
def any_in(fn, X, n):
    v = [fn(X + k * day) for k in range(n)]
    if any(x for x in v if x): return True
    return None if any(x is None for x in v) else False

# ---------------------------------------------------------------- forecasts
def load_fc(src):
    F = {}
    for f in sorted(glob.glob(os.path.join(here, src, '*.csv.gz'))):
        if 'summary' in f: continue
        for r in csv.DictReader(gzip.open(f, 'rt')):
            m = F.setdefault(pd(r['init']), {}).setdefault(r['member'], ({}, {}))
            m[0 if r['kind'] == 'p' else 1][int(r['hour'])] = float(r.get('value') or r.get('near'))
    if src == 'ecmwf':
        # to 28 Feb 2024 the open data is on a 0.4 degree grid; its nearest point gave 0.89 of the 0.25 degree
        # point's water in 5 wet runs where both exist (checker, 22 Dec 2026), so those runs are brought to the same footing
        for i, mem in F.items():
            if i < D(2024, 2, 29):
                for P, T in mem.values():
                    for h in P: P[h] /= 0.89
    return F
def t_at(T, h):
    if h in T: return T[h]
    a, b = T.get(h - 6), T.get(h + 6)
    if a is not None and b is not None: return (a + b) / 2
    return a if a is not None else b
class Member:
    """per report day n days after the start: water-equivalent snow (in, before the wet-bias scale) and dryness"""
    __slots__ = ('snow', 'dry')
    def __init__(self, P, T):
        self.snow = {}; self.dry = {}
        for n in range(1, 10):
            s = 0.0; ok = True
            for h in (n * 24, n * 24 + 6, n * 24 + 12, n * 24 + 18):
                p = P.get(h); t = t_at(T, h)
                if p is None or t is None: ok = False; break
                s += p / 25.4 * ratio(t - 273.15)
            if ok: self.snow[n] = s
            am, pm = P.get(n * 24 + 18), P.get(n * 24 + 24)
            if am is not None and pm is not None: self.dry[n] = (am <= DRY_AM and pm <= DRY_PM)
def build(F):
    return {init: {m: Member(P, T) for m, (P, T) in mem.items()} for init, mem in F.items()}

def member_hit(mem, j, scale, need=MIN_IN, kind='payoff'):
    """does this version call the event on report day j (days after the start)? None = not covered"""
    a = mem.snow.get(j)
    if a is None: return None
    b = mem.snow.get(j - 1); c = mem.snow.get(j - 2)
    if (b is None and j > 1) or (c is None and j > 2): return None
    b = b or 0.0; c = c or 0.0
    if kind == 'storm': return (a + b) * scale >= need
    d = mem.dry.get(j)
    if d is None: return None
    return d and (a + b) * scale >= 0.1 and (a + b + c) * scale >= need

def frac(M, n, scale, kind='payoff', trip=TRIP, need=MIN_IN):
    """share of versions that call the event on any of the `trip` days starting n days after the start; None if not covered"""
    k = tot = 0
    for mem in M.values():
        hit = False; ok = True
        for j in range(n, n + trip):
            h = member_hit(mem, j, scale, need, kind)
            if h is None: ok = False; break
            hit = hit or h
        if not ok: continue
        tot += 1; k += hit
    return (k / tot, tot) if tot else None

def fit_scale(B, inits):
    """wet-bias scale: the forecast for two days ahead should call 3 in+ in two reports as often as the station had it"""
    obs = n = 0
    for i in inits:
        t = storm(i + 2 * day)
        if t is None: continue
        n += 1; obs += t
    lo, hi = 0.2, 2.5
    for _ in range(30):
        mid = (lo + hi) / 2; c = 0
        for i in inits:
            if storm(i + 2 * day) is None: continue
            vals = sorted((m.snow.get(2, 0) + m.snow.get(1, 0)) * mid for m in B[i].values())
            if vals and vals[len(vals) // 2] >= MIN_IN: c += 1
        if c > obs: hi = mid
        else: lo = mid
    return round((lo + hi) / 2, 3), obs, n

def main():
    src = sys.argv[1]; which = sys.argv[2] if len(sys.argv) > 2 else 'all'
    arg = dict(zip(sys.argv[3::2], sys.argv[4::2]))
    B = build(load_fc(src))
    months = (11, 12, 1, 2, 3)
    allin = sorted(i for i in B if usable(i))
    def split(i, w): return w == 'all' or (wyear(i) % 2 == 1) == (w == 'train')
    train = [i for i in allin if split(i, 'train' if which != 'all' else 'all')]
    score = [i for i in allin if split(i, which)]
    scale, obs, n = fit_scale(B, train)
    if '--scale' in arg: scale = float(arg['--scale'])
    sizes = collections.Counter(len(B[i]) for i in score)
    nver = sizes.most_common(1)[0][0]
    winters = sorted({wyear(i) for i in score})
    out = dict(source=src, which=which, scale=scale, versions=nver, start_days=len(score), winters=winters,
               base=dict(), leads={}, trip_days=TRIP)
    print(f'{src} {which}: {len(score)} start days, winters {winters[0]}-{winters[-1]} ({len(winters)}), versions {nver}, '
          f'scale {scale} (fit on {len(train)} train days: {obs} of {n} two-day-ahead days had a storm)')
    # truth episodes among covered days
    days = sorted({i + k * day for i in score for k in range(1, 9)})
    pay = [d for d in days if payoff(d)]
    eps = []
    for d in pay:
        if eps and (d - eps[-1][-1]).days <= 2: eps[-1].append(d)
        else: eps.append([d])
    st = [d for d in days if storm(d)]
    known = [d for d in days if payoff(d) is not None]
    out['base'] = dict(days=len(known), payoff_days=len(pay), payoff_episodes=len(eps), storm_days=len(st),
                       trip_chance=sum(1 for d in known if any_in(payoff, d, TRIP)) / max(1, len(known)),
                       per_winter=len(eps) / len(winters))
    print(f'  truth: {len(pay)} payoff days in {len(eps)} episodes ({len(eps) / len(winters):.1f} a winter); '
          f'a random {TRIP}-day trip hits one {100 * out["base"]["trip_chance"]:.1f}% of the time')
    grid = [0.2, 0.4, 0.6, 0.8, 1.0] if nver <= 6 else [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]
    for kind in ('payoff', 'storm'):
        tfn = payoff if kind == 'payoff' else storm
        out['leads'][kind] = {}
        for L in range(1, 9):
            rows = []
            for f in grid:
                al = hit = unk = 0; first = fhit = 0; prev = None
                for i in score:
                    r = frac(B[i], L, scale, kind)
                    if r is None or r[1] < nver * 0.8: continue
                    if r[0] + 1e-9 < f: continue
                    t = any_in(tfn, i + L * day, TRIP)
                    if t is None: unk += 1; continue
                    al += 1; hit += t
                    if prev is None or (i - prev).days > 2: first += 1; fhit += t
                    prev = i
                # episodes flagged: L days before the first payoff day, does the watch flag a trip that contains it
                E = eps if kind == 'payoff' else None
                caught = tot = 0
                if E is not None:
                    for e in E:
                        i = e[0] - L * day
                        if i not in B: continue
                        best = None
                        for n0 in range(L - TRIP + 1, L + 1):        # trip windows that contain the day
                            if n0 < 1: continue
                            r = frac(B[i], n0, scale, kind)
                            if r is not None and r[1] >= nver * 0.8: best = r[0] if best is None else max(best, r[0])
                        if best is None: continue
                        tot += 1; caught += best + 1e-9 >= f
                rows.append(dict(f=f, alerts=al, right=hit, episodes=first, ep_right=fhit, unknown=unk, caught=caught, of=tot))
            out['leads'][kind][L] = rows
    def show(kind):
        print(f'\n  {kind}: days ahead | share of versions needed: alert days (right %), separate alerts a winter' + (' | payoff episodes flagged' if kind == 'payoff' else ''))
        for L in range(1, 9):
            parts = []
            for r in out['leads'][kind][L]:
                if r['f'] not in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0): continue
                if not r['alerts']: parts.append(f"{r['f']:.1f}: -"); continue
                s = f"{r['f']:.1f}: {r['alerts']} ({100 * r['right'] / r['alerts']:.0f}%) {r['episodes'] / len(winters):.1f}/w"
                if kind == 'payoff' and r['of']: s += f" {100 * r['caught'] / r['of']:.0f}%"
                parts.append(s)
            print(f'   {L}d  ' + ' | '.join(parts))
    show('payoff'); show('storm')
    if '--json' in arg: json.dump(out, open(arg['--json'], 'w'))

if __name__ == '__main__':
    main()
