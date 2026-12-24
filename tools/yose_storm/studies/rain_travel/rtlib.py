#!/usr/bin/env python3
"""Rain on the travel day: study library (24 Dec 2026). BACKTEST ONLY: nothing outside this folder is written.

Read-only use of the project's code, all by import: the truth and the per-version test (chase.py, ab.py), the trigger
(arrive.fires, unchanged), the forecast readings of the stored timing (arrive.fstart, arrive.fdry, arrive.wetshare),
the grading and the stay (arrive.grade, arrive.stay, arrive.in_first_floor), the closure list (closures.py through
window_count/wclib.py) and wclib's trip helpers.

What is new here is ONLY the travel timing. arrive.simulate hard-codes the timing of its policy 'last' (forecast:
tomorrow dry, first snow day the day after; fly tomorrow), so `simulate` below is a copy of that loop with the
timing test handed in as a function. s0_reproduce.py shows the copy gives arrive.py's own trips, trip for trip, when
the timing handed in is the stored one, and stops if it does not.

Forecast day classes = watch.py `day_kind`, re-stated on the stored forecast files (arrive.Run):
  real snow   at least half the versions put 1 in+ of snow in the next morning's report
  dusting     at least half put 0.1 in+ (but not 1 in+ in half)
  rain        a wet day by the watcher's test (arrive.wetshare >= 0.5: 0.1 in+ of snow by the next morning's report or
              over 1 mm 10 AM-4 PM, in half the versions) with under half giving any snow
  dry         none of these
`rstart` = watch.py `real_snow_start`: the first of the unbroken real-snow days that end at the last real-snow day
before the aimed clear day (searched at L-1, L-2, L, as the watcher does). None = no real-snow day there.

Timings (each returns the travel day A in days after the decision morning, or None):
  P    stored: wet-day start (arrive.fstart) is the day after tomorrow and tomorrow is dry (arrive.fdry). A = 1
  V1   tomorrow is not 'real snow' and rstart is the day after tomorrow. A = 1          (today is not tested)
  V2   tomorrow is not 'real snow' and rstart is the day after tomorrow or one day later. A = 1
  V3   fly today: today is not 'real snow' and rstart is tomorrow. A = 0 (decide 7 AM, arrive this evening)
  P3   the earlier fly-today reading (drive_in_late): wet-day start is tomorrow, today dry. A = 0
  the suffix r (V1r, V2r, V3r) = the travel day must be 'dry' or 'rain' (a forecast dusting is not allowed)
  the suffix t (V1t, V2t; added after the first look at the trips) = today must not be 'real snow' either, which is
       what the watcher's early_weather block asks (no storm already under way on the decision morning)
A policy is a list of tiers; on a morning the first tier with any workable target day wins, and inside a tier the
target with the highest share (first of equals), exactly as arrive.simulate picks."""
import sys, os, csv, json, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__))
STUDIES = os.path.dirname(HERE)
SRC = os.path.dirname(STUDIES)
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(STUDIES, 'window_count'))
import wclib as W                      # sets ARRIVE_CACHE (read-only pickles of the stored forecasts), imports chase / ab / arrive
C, ab, AR = W.C, W.ab, W.AR
day = C.day
BIG = W.BIG
GROUPS = W.GROUPS
P_STRICT = ab.TR['strict']

def setup():
    return W.setup()

# ------------------------------------------------------------------ forecast day classes (watch.day_kind)
_K = {}
def snow_share(run, i, n, a):
    """share of versions with a in+ of snow for day n (in the report of the morning of day n+1); None = not covered"""
    v = [m[0].get(n + 1) for m in run.M[i]]; v = [x for x in v if x is not None]
    return (sum(x + 1e-9 >= a for x in v) / len(v)) if v else None
def kind(run, i, n):
    key = (run.src, i, n)
    if key in _K: return _K[key]
    r1 = snow_share(run, i, n, 1.0)
    if r1 is None: k = None
    elif r1 + 1e-9 >= 0.5: k = 'real snow'
    elif snow_share(run, i, n, 0.1) + 1e-9 >= 0.5: k = 'dusting'
    else:
        ws = AR.wetshare(run, i, n)
        k = 'rain' if ws is not None and ws + 1e-9 >= 0.5 else 'dry'
    _K[key] = k
    return k
def rstart(run, i, L):
    e = next((n for n in (L - 1, L - 2, L) if 0 <= n <= 8 and kind(run, i, n) == 'real snow'), None)
    if e is None: return None
    while e - 1 >= 0 and kind(run, i, e - 1) == 'real snow': e -= 1
    return e
def pstart(run, i, L):
    """arrive's own start: the first wet day of the storm; the clear day itself when no wet day is called before it"""
    sf = AR.fstart(run, i, L, 0.5)
    return L if sf is None else sf

NOSNOW = ('dry', 'rain', 'dusting'); NODUST = ('dry', 'rain')
def t_P(run, i, L):
    return 1 if (pstart(run, i, L) == 2 and AR.fdry(run, i, 1, 0.5)) else None
def t_P3(run, i, L):
    return 0 if (pstart(run, i, L) == 1 and AR.fdry(run, i, 0, 0.5)) else None
def mk(travel, starts, allow, today=False):
    def f(run, i, L):
        if today and kind(run, i, 0) not in NOSNOW: return None
        return travel if (kind(run, i, travel) in allow and rstart(run, i, L) in starts) else None
    return f
TIMING = dict(P=t_P, P3=t_P3,
              V1=mk(1, (2,), NOSNOW), V2=mk(1, (2, 3), NOSNOW), V3=mk(0, (1,), NOSNOW),
              V1r=mk(1, (2,), NODUST), V2r=mk(1, (2, 3), NODUST), V3r=mk(0, (1,), NODUST),
              V1t=mk(1, (2,), NOSNOW, today=True), V2t=mk(1, (2, 3), NOSNOW, today=True))

# policies: tiers of timing names. '|' inside a tier = either; '>' between tiers = the earlier tier goes first
POLICIES = collections.OrderedDict([
    ('P', 'stored timing: tomorrow dry, first wet day the day after (fly tomorrow)'),
    ('V1', 'V1 alone: tomorrow no real snow, first REAL snow day the day after (fly tomorrow)'),
    ('V2', 'V2 alone: as V1, real snow may start the day after tomorrow or one day later'),
    ('P|V1', 'stored timing OR V1 (no stored call can fail on timing)'),
    ('P|V2', 'stored timing OR V2'),
    ('V1t', 'ADDED AFTER THE FIRST LOOK: V1 and today is not real snow either (the watcher\'s own early_weather test: no storm already under way)'),
    ('V2t', 'ADDED AFTER THE FIRST LOOK: V2 and today is not real snow either'),
    ('P|V1t', 'stored timing OR V1t'),
    ('P|V2t', 'stored timing OR V2t'),
    ('V1r', 'V1 with a forecast dusting not allowed on the travel day (dry or rain only)'),
    ('V2r', 'V2 with a forecast dusting not allowed on the travel day'),
    ('P|V1r', 'stored timing OR V1r'),
    ('P|V2r', 'stored timing OR V2r'),
    ('V3', 'V3 alone, FLY TODAY: today no real snow, first real snow day tomorrow'),
    ('V3r', 'V3 with a forecast dusting not allowed today'),
    ('P3', 'the earlier fly-today reading alone: wet-day start tomorrow, today dry'),
    ('P>V3', 'stored fly-tomorrow first; V3 fly-today only when no fly-tomorrow works that morning'),
    ('P>P3', 'stored fly-tomorrow first; the earlier fly-today reading as the fallback'),
    ('P|V1>V3', 'stored OR V1 first; V3 fly-today as the fallback'),
    ('P|V1r>V3r', 'the same with no forecast dusting on any travel day'),
])
def tiers(pol):
    return [t.split('|') for t in pol.split('>')]

# ------------------------------------------------------------------ the simulator (arrive.simulate 'last', timing handed in)
def count(run, i, L, R):
    """(versions calling it, versions counted) as arrive.fires counts them"""
    trip = R['trip'] if L + R['trip'] - 1 <= 9 else 1
    r = ab.share(run, i, L, dict(R, trip=trip))
    return (round(r[0] * r[1]), r[1]) if r else (None, None)

def simulate(run, R, pol, inits=None, ungraded=None):
    T = tiers(pol); trips = []; busy = None; lo, hi = R['win']
    for i in (run.inits if inits is None else inits):
        best = None
        for tier in T:
            for L in range(lo, hi + 1):
                X = i + L * day
                if busy and X <= busy + day: continue
                s = AR.fires(run, i, L, R)
                if s is None: continue
                A = by = None
                for name in tier:
                    a = TIMING[name](run, i, L)
                    if a is not None: A, by = a, name; break
                if A is None: continue
                if best is None or s > best[0] + 1e-9: best = (s, L, X, A, by)
            if best: break
        if not best: continue
        s, L, X, A, by = best
        if trips and busy and i + A * day <= busy + day:
            # he is still in the valley (or would leave the day before): the new call lengthens that stay (as arrive.simulate)
            p = trips[-1]; L2 = (X - p['i']).days
            out = AR.grade(p['i'], L2, p['A'])[0]; o2 = ab.outcome(X, 2)
            if out is None or o2 is None:
                if ungraded is not None: ungraded.append((str(i), L, A, 'merge'))
                continue
            p.update(L=L2, X=X, merged=p['merged'] + 1, merged_calls=p['merged_calls'] + [(str(i), by)]); busy = X + day
            continue
        out, out2, inb, nostorm, adry, prevwet, st = AR.grade(i, L, A)
        if out is None or out2 is None:
            if ungraded is not None: ungraded.append((str(i), L, A, 'new'))
            continue
        k, tot = count(run, i, L, R)
        trips.append(dict(src=run.src, i=i, L=L, L0=L, X=X, X0=X, A=A, by=by, wy=C.wyear(X), share=s, k=k, tot=tot, inb=inb, st=st, merged=0, merged_calls=[]))
        busy = X + day
    for t in trips:
        tt = AR.Trip(t['src'], t['i'], t['L'], t['X'], t['A'], None, None, None, t['inb'], None, None, None, t['st'], t['L'] + 1 - t['A'], t['wy'], t['share'], t['merged'])
        o, n = AR.stay(tt)
        t.update(out=o, nights=n, base_nights=t['L'] - t['A'] + 1, inf=AR.in_first_floor(tt))
    return trips

def run_policy(pol, share, win, srcs, need=5.0):
    R = AR.rule(share, win, need); out = []; ung = []
    for s in srcs: out += simulate(AR.RUNS[s], R, pol, ungraded=ung)
    return sorted(out, key=lambda t: t['i']), ung

# ------------------------------------------------------------------ truth facts for one trip
def el(S, d, k):
    x = S.get(d)
    return None if x is None or k not in x else x[k]
def mm(x): return None if x is None else round(x / 10.0, 1)          # PRCP is stored in tenths of a mm
def degc(x): return None if x is None else round(x / 10.0, 1)
def inch(x): return None if x is None else round(x, 1)

_ERAH = None
def erah():
    """hourly reanalysis precipitation at the valley point, local time (a cache outside the repo; None if absent).
    Supplementary only: it places precipitation inside the travel day; it does not tell rain from snow."""
    global _ERAH
    if _ERAH is None:
        _ERAH = {}
        base = os.environ.get('ERA_HOURLY_DIR', '/tmp/claude-0/s/812067163339/scratchpad/stormbt')
        for f in sorted(glob.glob(os.path.join(base, 'erah_*.json'))):
            h = json.load(open(f))['hourly']
            for t, p in zip(h['time'], h['precipitation']):
                if p is not None: _ERAH[t] = p
    return _ERAH
def era_block(d, h0, h1):
    """mm in local hours h0 <= h < h1 of day d (h1 may pass 24 into the next day); None if not covered"""
    E = erah(); tot = 0.0; n = 0
    for h in range(h0, h1):
        dd = d + (h // 24) * day; key = f'{dd.isoformat()}T{h % 24:02d}:00'
        if key in E: tot += E[key]; n += 1
    return round(tot, 1) if n == h1 - h0 else None

REAL_IN = 0.98        # "real snow" in the truth = a report of 1 in or more. NOAA stores 1 in as 25 mm = 0.984 in, so a
                      # plain ">= 1.0" test lets a report of exactly 1 in pass as "under an inch" (see RESULTS.md, what looked wrong)
def floor_first(t):
    """arrive.in_first_floor re-stated with REAL_IN: under 1 in fell from the travel morning to the next morning, and
    none of the unbroken wet days right before the travel day had 1 in+. None = the travel-day report is missing"""
    a = fly(t)
    if C.snow(a + day) is None: return None
    if AR.fsnow(a) >= REAL_IN: return False
    k = 1
    while k < 10 and AR.wet_t(a - k * day):
        if AR.fsnow(a - k * day) >= REAL_IN: return False
        k += 1
    return True

def fly(t): return t['i'] + t['A'] * day
def stay_days(t): return W.stay_days(t)
def prize_days(t): return W.prize_days_of(t)

def travel_truth(t):
    """what the stations reported around the travel day a. The reports are read at 8 AM: the report of day d covers
    about 8 AM d-1 to 8 AM d. So 'before' (report of a) = the 24 h up to the travel morning, and 'on' (report of a+1)
    = the travel day itself, the evening of arrival and that night."""
    a = fly(t); e = C.ERA.get(a)
    d = dict(fly=str(a),
             snow_before_in=inch(C.snow(a)), snow_on_in=inch(C.snow(a + day)),
             val_snow_before_in=inch(C.snow1(C.VAL, a)), val_snow_on_in=inch(C.snow1(C.VAL, a + day)),
             het_snow_before_in=inch(C.snow1(C.HET, a)), het_snow_on_in=inch(C.snow1(C.HET, a + day)),
             val_water_before_mm=mm(el(C.VAL, a, 'PRCP')), val_water_on_mm=mm(el(C.VAL, a + day, 'PRCP')),
             het_water_on_mm=mm(el(C.HET, a + day, 'PRCP')),
             val_depth_morning_in=None if el(C.VAL, a, 'SNWD') is None else round(el(C.VAL, a, 'SNWD') / 25.4, 1),
             val_tmax_on_c=degc(el(C.VAL, a + day, 'TMAX')), val_tmin_on_c=degc(el(C.VAL, a + day, 'TMIN')),
             era_daytime_mm=None if e is None else round(e[3], 1), era_tmax_c=None if e is None else round(e[2], 1),
             era_mm_00_08=era_block(a, 0, 8), era_mm_08_20=era_block(a, 8, 20), era_mm_20_32=era_block(a, 20, 32),
             snow_3days_before_in=inch(sum(AR.fsnow(a - k * day) for k in (1, 2, 3))),
             in_first_floor=bool(t['inf']), in_before_strict=bool(t['inb']))
    on = C.snow(a + day); bf = C.snow(a)
    d['real_snow_on_travel_day'] = None if on is None else bool(on >= REAL_IN)
    d['real_snow_before_travel_morning'] = None if bf is None else bool(bf >= REAL_IN)
    d['in_before_real_snow'] = floor_first(t)
    return d

def travel_forecast(t):
    """what the forecast of the decision morning put on the travel day and around it"""
    run = AR.RUNS[t['src']]; i, A, L = t['i'], t['A'], t['L0']
    ms = sorted(m[0].get(A + 1) for m in run.M[i] if m[0].get(A + 1) is not None)
    tw = [m[3].get(A + 1) for m in run.M[i] if m[3].get(A + 1) is not None]
    water = sorted(x[1] for x in tw); temp = sorted(x[0] / x[1] for x in tw if x[1] >= 1.0)
    ws = AR.wetshare(run, i, A)
    return dict(kinds=[kind(run, i, n) for n in range(0, 4)], travel_day_kind=kind(run, i, A),
                wet_share=None if ws is None else round(ws, 2),
                share_any_snow=None if not ms else round(snow_share(run, i, A, 0.1), 2), share_1in=None if not ms else round(snow_share(run, i, A, 1.0), 2),
                median_snow_in=round(ms[len(ms) // 2], 1) if ms else None, max_snow_in=round(ms[-1], 1) if ms else None,
                median_water_mm=round(water[len(water) // 2], 1) if water else None,
                median_850_temp_c=round(temp[len(temp) // 2], 1) if temp else None,
                real_snow_start=rstart(run, i, L), wet_start=pstart(run, i, L))

# ------------------------------------------------------------------ cameras, closures
_CAM = None
def cam():
    global _CAM
    if _CAM is None:
        _CAM = {}
        for r in csv.DictReader(open(os.path.join(STUDIES, 'camera_truth', 'merged_all.csv'))):
            _CAM[C.D.fromisoformat(r['date'])] = (r['prize'], r['usable'])
    return _CAM
def camera(t):
    c = cam(); sd = stay_days(t)
    have = [d for d in sd if d in c]
    return dict(shot=any(c[d][0] == 'yes' for d in have), yes=[str(d) for d in have if c[d][0] == 'yes'], near=[str(d) for d in have if c[d][0] == 'near'],
                unusable=[str(d) for d in have if c[d][1] != 'yes'], missing=[str(d) for d in sd if d not in c], days=len(sd), graded=len(have))

_FULL = None
def full_closures():
    """studies/closures/closures_full.csv: whole-park, valley, de facto and road-only closures (wider than truth/closures.csv)"""
    global _FULL
    if _FULL is None:
        _FULL = [(C.D.fromisoformat(r['from']), C.D.fromisoformat(r['to']), r['what'], r['cause']) for r in csv.DictReader(open(os.path.join(STUDIES, 'closures', 'closures_full.csv')))]
    return _FULL
def road(t):
    cl = W.closures(); a = fly(t); sd = stay_days(t)
    shut = [d for d in [a] + sd if cl.closed(d)]
    rows = [dict(frm=str(f), to=str(to), what=what[:230], cause=cause, on_travel_day=bool(f <= a <= to)) for f, to, what, cause in full_closures() if f <= sd[-1] and to >= a]
    return dict(park_closed_on_travel_day=bool(cl.closed(a)), park_closed_days=[str(d) for d in shut], park_closed_whole_stay=bool(shut and all(cl.closed(d) for d in sd)),
                prize_with_park_open=bool(W.reachable(t)), full_list_rows=rows)

# ------------------------------------------------------------------ comparing trip lists
def same_storm(a, b):
    """two trips are the same storm if they come from the same forecast set and aim within 2 days of each other, share a
    strict prize day, or one's travel day falls inside the other's time away"""
    if (a['src'] in BIG) != (b['src'] in BIG): return False
    if abs((a['X'] - b['X']).days) <= 2 or abs((a['X0'] - b['X0']).days) <= 2: return True
    if set(prize_days(a)) & set(prize_days(b)): return True
    la, lb = stay_days(a)[-1], stay_days(b)[-1]
    return fly(b) <= fly(a) <= lb or fly(a) <= fly(b) <= la
def diff(base, new):
    added = [t for t in new if not any(same_storm(t, u) for u in base)]
    lost = [u for u in base if not any(same_storm(t, u) for t in new)]
    return added, lost

def describe(t):
    sd = stay_days(t); pd = prize_days(t)
    return dict(src=t['src'], decided=str(t['i']), count=f"{t['k']} of {t['tot']}", share=round(t['share'], 3), by=t['by'], fly=str(fly(t)), travel=('today' if t['A'] == 0 else 'tomorrow'),
                aimed_clear_day=str(t['X0']), final_clear_day=str(t['X']), stay_from=str(sd[0]), stay_to=str(sd[-1]), days_on_site=t['nights'], planned_days=t['base_nights'],
                out=t['out'], prize_days=[str(d) for d in pd], winter=t['wy'], merged=t['merged'], merged_calls=t['merged_calls'],
                forecast=travel_forecast(t), truth=travel_truth(t), camera=camera(t), road=road(t))

def tally(tr):
    n = len(tr); c = collections.Counter(t['out'] for t in tr)
    tt = [travel_truth(t) for t in tr]; cm = [camera(t) for t in tr]; rd = [road(t) for t in tr]
    days = sum(t['nights'] for t in tr)
    return dict(trips=n, prize=c['prize'], open=sum(r['prize_with_park_open'] for r in rd), wasted=n - c['prize'],
                wasted_by={k: v for k, v in c.items() if k != 'prize'},
                days=days, days_per_trip=round(days / n, 1) if n else None,
                fly_today=sum(t['A'] == 0 for t in tr),
                in_first_floor=sum(t['inf'] for t in tr),
                in_before_real_snow=sum(bool(x['in_before_real_snow']) for x in tt), in_before_unknown=sum(x['in_before_real_snow'] is None for x in tt),
                snow_on_travel_day_1in=sum(bool(x['real_snow_on_travel_day']) for x in tt),
                snow_before_travel_morning_1in=sum(bool(x['real_snow_before_travel_morning']) for x in tt),
                snow_on_travel_day_any=sum((x['snow_on_in'] or 0) >= 0.1 for x in tt),
                travel_truth_unknown=sum(x['snow_on_in'] is None for x in tt),
                most_snow_on_travel_day_in=max([x['snow_on_in'] or 0 for x in tt], default=0),
                wet_travel_day_truth=sum(((x['val_water_on_mm'] or 0) >= 1.0 or (x['era_daytime_mm'] or 0) > 1.0) for x in tt),
                camera_shot=sum(x['shot'] for x in cm), camera_fully_graded=sum(not x['missing'] for x in cm), camera_no_days=sum(x['graded'] == 0 for x in cm),
                park_closed_on_travel_day=sum(r['park_closed_on_travel_day'] for r in rd),
                park_closed_in_stay=sum(bool(r['park_closed_days']) for r in rd))

def halves(tr, big):
    cut = 2021 if big else 2009
    a = [t for t in tr if t['wy'] <= cut]; b = [t for t in tr if t['wy'] > cut]
    f = lambda v: f"{sum(t['out'] == 'prize' for t in v)}/{len(v)}"
    return f(a), f(b)

def jdump(obj, name):
    json.dump(obj, open(os.path.join(HERE, name), 'w'), indent=1, default=str)
