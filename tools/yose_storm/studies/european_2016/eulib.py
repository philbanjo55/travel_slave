#!/usr/bin/env python3
"""European 2016 study library (24 Dec 2026). Backtest only: nothing outside this folder is written.

Everything that decides a result is IMPORTED from the project: the file reader (chase.load_fc), the per-version snow
and dryness (ab.load -> chase.t_at, chase.ratio), the per-version test (ab.hit), the count (ab.share), the trigger
(arrive.fires), the travel timing, merge and grading (arrive.simulate, arrive.grade, arrive.stay), the truth
(ab.TR / chase), closures (closures.py through wclib). What is new here is only (1) which files make up the European
set and (2) triggers that look at two forecasts on the same morning.

The European set, source name 'ecmwf':
  WB2      tools/yose_storm/wb2/out on branch claude/wb2-data (copied to ./wb2data), Jan 2016 - Mar 2023, members 1..50,
           0.25 degree grid point: read with chase.load_fc(<absolute path>), so NO 0.4-degree correction is applied
  stored   tools/yose_storm/ecmwf, Nov 2023 on: chase.load_fc('ecmwf') exactly as the project reads it (51 members to
           May 2026, /0.89 on precipitation before 29 Feb 2024)
There is no overlap: the stored files start in Nov 2023 (not Jan 2023), the WB2 months end in Mar 2023.
Snow scale: ab.SCALE['ecmwf'] = 0.907 for the whole set (the project's number; fitted on Nov 2023 - Mar 2026).
"""
import sys, os, io, glob, json, contextlib, collections, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(os.path.dirname(HERE))
CACHE = os.environ.setdefault('ARRIVE_CACHE', '/tmp/claude-0/s/812067163339/scratchpad/eu16/cache')
os.makedirs(CACHE, exist_ok=True)
sys.dont_write_bytecode = True
sys.path.insert(0, SRC); sys.path.insert(1, os.path.join(SRC, 'studies', 'window_count'))
_a = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR
import wclib as WC
sys.argv = _a
day = C.day; D = C.D
WB2DIR = os.path.join(HERE, 'wb2data', 'tools', 'yose_storm', 'wb2', 'out')
WIN = (3, 8)
P = ab.TR['strict']
BIG = ('gefs11', 'gefs')
_FSTART, _FDRY = AR.fstart, AR.fdry      # the stored timing functions (simulate() below swaps the module's names while it runs)

# ------------------------------------------------------------------ loading
def read_wb2(dirs=None):
    """the WB2 months through the project's own reader. chase.load_fc joins its folder with the name given; an absolute
    path wins the join, and the 'ecmwf' grid correction is keyed on the name, so it is not applied (right: 0.25 degree)"""
    F = {}
    for d in (dirs or [WB2DIR]):
        F.update(C.load_fc(os.path.abspath(d)))
    return F

def make_run(F, scale=None, nver=None):
    """ab.Run + the afternoon of the decision day, exactly as arrive.load builds them (without its pickle cache)"""
    orig = C.load_fc
    C.load_fc = lambda s: F
    try: r = ab.load('ecmwf', scale)
    finally: C.load_fc = orig
    if nver: r.nver = nver
    pm0 = {i: [Pp.get(24) for Pp, T in mem.values()] for i, mem in F.items()}
    return r, pm0

TFILL = os.path.join(HERE, 'tfill')
def european(part='all', scale=None, drop_control=False, cut234=False, fill_t=False, tfill=True):
    """part: 'all' = WB2 + stored, 'stored' = the project's own set, 'wb2' = the new months only.
    drop_control: leave member 0 out of the stored runs (WB2 has none). cut234: drop hour 240 from WB2 (the stored
    files end at hour 234). fill_t: SENSITIVITY ONLY, not the project's handling: a missing 12-hourly temperature is
    filled from the leads 12 h either side (mean, or the one that exists), where no temperature 6 h away is at hand. tfill: use the extra temperatures 6 h either
    side of a missing lead fetched by tfill_fetch.py (the project's own fill, chase.t_at, then works)."""
    F = {}
    if part in ('all', 'wb2'):
        W = read_wb2()
        if tfill and glob.glob(os.path.join(TFILL, '*.csv.gz')):
            # extra temperatures 6 h either side of a missing 12-hourly lead (tfill_fetch.py): chase.t_at uses them
            for i, mem in C.load_fc(TFILL).items():
                for k, (Pp, T) in mem.items():
                    if i in W and k in W[i]: W[i][k][1].update(T)
        if cut234:
            for mem in W.values():
                for Pp, T in mem.values(): Pp.pop(240, None)
        if fill_t:
            for mem in W.values():
                for Pp, T in mem.values():
                    for h in range(24, 229, 12):
                        if h not in T and (h - 6) not in T and (h + 6) not in T:
                            a, b = T.get(h - 12), T.get(h + 12)
                            if a is not None and b is not None: T[h] = (a + b) / 2
                            elif a is not None or b is not None: T[h] = a if a is not None else b
        F.update(W)
    if part in ('all', 'stored'):
        S = C.load_fc('ecmwf')
        if drop_control:
            for mem in S.values(): mem.pop('0', None)
        F.update(S)
    return make_run(F, scale)

def install(run, pm0, name='ecmwf'):
    AR.RUNS[name] = run; AR.PM0[name] = pm0

def american():
    """the project's big American sets through arrive.load (its own cache format, in this study's cache folder)"""
    for s in BIG:
        if s not in AR.RUNS: AR.RUNS[s], AR.PM0[s] = AR.load(s)
    return {s: AR.RUNS[s] for s in BIG}

def am_src(i):
    """which American set holds morning i (gefs11 = 21 versions Jan 2017 - Mar 2020, gefs = 31 versions Nov 2020 on)"""
    for s in BIG:
        if i in AR.RUNS[s].M: return s
    return None

# ------------------------------------------------------------------ one morning, one forecast
def timing(run, i, L, thr=0.5):
    """arrive.simulate's policy 'last' with margin 1: forecast storm start on D+2 and D+1 dry. Returns (ok, sf)."""
    sf = _FSTART(run, i, L, thr)
    if sf is None: sf = L
    return (sf == 2 and _FDRY(run, i, 1, thr)), sf

def count(run, i, L, need=5.0):
    """(k, tot) for the stored 2-day window (target day L or the day after), or None when under 8 in 10 of the nominal
    set can be counted (as arrive.fires)."""
    if i not in run.M: return None
    R = AR.rule(0.9, WIN, need)
    trip = 2 if L + 1 <= 9 else 1
    r = ab.share(run, i, L, dict(R, trip=trip))
    if r is None or r[1] < run.nver * 0.8: return None
    return (int(round(r[0] * r[1])), r[1])

def read_morning(run, i, need=5.0):
    """per target lead 3..8: dict(L, k, tot, share, ok (timing), sf). Leads that cannot be judged are left out."""
    out = []
    if i not in run.M: return out
    for L in range(WIN[0], WIN[1] + 1):
        c = count(run, i, L, need)
        if c is None: continue
        ok, sf = timing(run, i, L)
        out.append(dict(L=L, k=c[0], tot=c[1], share=c[0] / c[1], ok=ok, sf=sf))
    return out

def best(rows, ok_only=False):
    rows = [r for r in rows if (r['ok'] or not ok_only)]
    return max(rows, key=lambda r: (r['share'], -r['L'])) if rows else None

def level(share):
    if share is None: return 'not read'
    return 'strong' if share + 1e-9 >= 0.9 else 'possible' if share + 1e-9 >= 0.6 else 'heads-up' if share + 1e-9 >= 0.5 else 'under'

def cnt(r): return None if r is None else f"{r['k']} of {r['tot']}"

# ------------------------------------------------------------------ trips for one source with a custom trigger
def run_trigger(src, trig, share=0.9, need=5.0, inits=None):
    """arrive.simulate (policy 'last') on AR.RUNS[src] with arrive.fires swapped for `trig(run, i, L, R)`.
    Returns (trips as dicts in wclib's shape, ungraded mornings)."""
    R = AR.rule(share, WIN, need); run = AR.RUNS[src]
    orig_f, orig_g = AR.fires, AR.grade; ungraded = []
    def grade(i, L, A):
        r = orig_g(i, L, A)
        if r[0] is None or r[1] is None: ungraded.append((str(i), L, A))
        return r
    if trig is not None: AR.fires = trig
    AR.grade = grade
    out = []
    try:
        for t in AR.simulate(run, R, 'last', thr=0.5, inits=inits):
            o, n = AR.stay(t)
            out.append(dict(src=src, i=t.i, X=t.X, L=t.L, A=t.A, wy=t.wy, out=o, out2=t.out, nights=n, base_nights=t.L - t.A + 1,
                            inb=t.inb, inf=AR.in_first_floor(t), share=round(t.share, 3), merged=t.merged))
    finally:
        AR.fires, AR.grade = orig_f, orig_g
    return out, ungraded

def facts(t):
    sd = WC.stay_days(t); pd = WC.prize_days_of(t)
    return dict(decided=str(t['i']), fly=str(WC.fly_day(t)), aimed_clear_day=str(t['X']), lead=t['L'], stay_from=str(sd[0]), stay_to=str(sd[-1]),
                days_on_site=t['nights'], out=t['out'], prize_days=[str(d) for d in pd], park_open_prize=WC.reachable(t),
                park_closed_days=[str(d) for d in WC.closed_days(t)], in_first=bool(t['inf']), share=t['share'], merged=t['merged'], winter=t['wy'], src=t['src'])

def tally(tr):
    n = len(tr); p = sum(t['out'] == 'prize' for t in tr)
    return dict(trips=n, prize=p, open=sum(WC.reachable(t) for t in tr), wasted=n - p, nothing=sum(t['out'] == 'nothing' for t in tr),
                in_first=sum(bool(t['inf']) for t in tr), days=sum(t['nights'] for t in tr), under10=n < 10)

def jdump(obj, name):
    json.dump(obj, open(os.path.join(HERE, name), 'w'), indent=1, default=str)


# ================================================================== two forecasts on one morning
_ROW = {}
def reset(): _ROW.clear()
def runof(kind, i):
    if kind == 'E': return AR.RUNS['ecmwf'] if i in AR.RUNS['ecmwf'].M else None
    s = am_src(i)
    return AR.RUNS[s] if s else None
def row(kind, i, L, need=5.0):
    """kind 'A' (American: gefs11 or gefs, whichever holds the morning) or 'E' (European). The stored 2-day count for a
    target L days ahead + that forecast's own timing. None = no run that morning or the lead cannot be judged."""
    key = (kind, i, L, need)
    if key in _ROW: return _ROW[key]
    run = runof(kind, i); r = None
    if run is not None:
        c = count(run, i, L, need)
        if c is not None:
            sf = _FSTART(run, i, L, 0.5)
            if sf is None: sf = L
            dry1 = _FDRY(run, i, 1, 0.5)
            r = dict(L=L, k=c[0], tot=c[1], share=c[0] / c[1], sf=sf, dry1=dry1, ok=(sf == 2 and dry1), src=run.src)
    _ROW[key] = r
    return r
def live_level(r, L=None):
    """watch.py's per-forecast level for one target day (the fly reading; the older GO / LIKELY levels left out)"""
    if r is None: return 'not read'
    L = r['L'] if L is None else L; s = r['share'] + 1e-9; inwin = WIN[0] <= L <= WIN[1]
    if inwin and r['ok'] and s >= 0.9: return 'FLY TOMORROW'
    if inwin and r['ok'] and s >= 0.6: return 'POSSIBLE'
    if s >= 0.6 and (r['sf'] < 2 or (r['sf'] == 2 and not r['dry1'])): return 'LATE'
    if inwin and s >= 0.5: return 'HEADS-UP' if r['sf'] >= 3 else 'UNDER THE BAR'
    return 'none'
def rows(kind, i, need=5.0):
    return [r for r in (row(kind, i, L, need) for L in range(WIN[0], WIN[1] + 1)) if r is not None]
def best_any(kind, i):
    rr = rows(kind, i)
    return max(rr, key=lambda r: (r['share'], -r['L'])) if rr else None
def best_ok(kind, i):
    rr = [r for r in rows(kind, i) if r['ok']]
    return max(rr, key=lambda r: (r['share'], -r['L'])) if rr else None
def near(kind, i, L, d=1):
    """the forecast's best count for a target within d days of L (3..8 only)"""
    rr = [row(kind, i, LL) for LL in range(max(WIN[0], L - d), min(WIN[1], L + d) + 1)]
    rr = [r for r in rr if r is not None]
    return max(rr, key=lambda r: (r['share'], -abs(r['L'] - L))) if rr else None
def brief(r):
    return None if r is None else dict(count=f"{r['k']} of {r['tot']}", share=round(r['share'], 3), L=r['L'], timing_ok=r['ok'], storm_start=r['sf'], tomorrow_dry=r['dry1'], level=live_level(r))

# ---- pooled reading: every version of both forecasts counted together
def pooled_row(i, L):
    a, e = row('A', i, L), row('E', i, L)
    if a is None or e is None: return None
    ra, re_ = runof('A', i), runof('E', i)
    def wet(n):
        k = tot = 0
        for run in (ra, re_):
            p0 = AR.PM0[run.src][i]
            for idx, (snow, am, pm, tw) in enumerate(run.M[i]):
                s = snow.get(n + 1); p = pm.get(n) if n >= 1 else p0[idx]
                if s is None or p is None: continue
                tot += 1; k += (s >= AR.WET_IN or p > 1.0)
        return k / tot if tot else None
    orig = AR.wetshare
    AR.wetshare = lambda run, ii, n: wet(n)
    try:
        sf = _FSTART(None, i, L, 0.5)
        if sf is None: sf = L
        dry1 = _FDRY(None, i, 1, 0.5)
    finally: AR.wetshare = orig
    k = a['k'] + e['k']; tot = a['tot'] + e['tot']
    return dict(L=L, k=k, tot=tot, share=k / tot, sf=sf, dry1=dry1, ok=(sf == 2 and dry1), src='pooled')

# ---- rules: f(i, L) -> (score, info) or None. The travel timing is enforced inside the rule.
def info(i, L, lead):
    return dict(lead=lead, A=row('A', i, L), E=row('E', i, L))
def r_single(kind, share, hi=None):
    def f(i, L):
        r = row(kind, i, L)
        if r is None or not r['ok'] or r['share'] + 1e-9 < share: return None
        if hi is not None and r['share'] + 1e-9 >= hi: return None
        return r['share'], info(i, L, kind)
    return f
def r_either(sa, se):
    fa, fe = r_single('A', sa), r_single('E', se)
    def f(i, L):
        a, e = fa(i, L), fe(i, L)
        if a is None and e is None: return None
        if e is None or (a is not None and a[0] + 1e-9 >= e[0]): return a[0], info(i, L, 'A' if e is None else 'A+E')
        return e[0], info(i, L, 'E' if a is None else 'E+A')
    return f
def r_both(share, d=1):
    """both fire, each on its own timing, on target days within d days of each other"""
    fa, fe = r_single('A', share), r_single('E', share)
    def f(i, L):
        a = fa(i, L)
        if a is None: return None
        e = [fe(i, LL) for LL in range(max(WIN[0], L - d), min(WIN[1], L + d) + 1)]
        e = [x for x in e if x is not None]
        if not e: return None
        return min(a[0], max(x[0] for x in e)), info(i, L, 'both')
    return f
def r_both_count(share):
    """the American forecast fires on its own timing and the European count for the same target day is at the bar too
    (its own timing not asked)"""
    fa = r_single('A', share)
    def f(i, L):
        a = fa(i, L); e = row('E', i, L)
        if a is None or e is None or e['share'] + 1e-9 < share: return None
        return min(a[0], e['share']), info(i, L, 'both')
    return f
def r_pooled(share, timing='pooled'):
    def f(i, L):
        p = pooled_row(i, L)
        if p is None or p['share'] + 1e-9 < share: return None
        if timing == 'pooled':
            if not p['ok']: return None
        else:
            a, e = row('A', i, L), row('E', i, L)
            if not (a['ok'] or e['ok']): return None
        d = info(i, L, 'pooled'); d['P'] = p
        return p['share'], d
    return f
def r_confirmed(lo=0.6, hi=0.9, eu=0.9, with_strong=True):
    """American strong call, OR American in the possible band (own timing) with the European count for the same target
    day at `eu` or more"""
    fs, fp = r_single('A', hi), r_single('A', lo, hi)
    def f(i, L):
        a = fs(i, L) if with_strong else None
        if a is not None: return a[0], info(i, L, 'A')
        p = fp(i, L); e = row('E', i, L)
        if p is None or e is None or e['share'] + 1e-9 < eu: return None
        return p[0], info(i, L, 'A possible + E')
    return f

class _V: pass
def simulate(rule_fn, inits, name='combo'):
    """arrive.simulate (policy 'last', merge and grading as stored) with the trigger and the timing supplied by
    rule_fn. Returns (trips, ungraded). Each trip carries `info` = the reading on its decision morning."""
    v = _V(); v.src = name; v.inits = list(inits); v.nver = 50; v.M = {}
    log = collections.defaultdict(list); ungraded = []
    def trig(run, i, L, R):
        r = rule_fn(i, L)
        if r is None: return None
        log[i].append((r[0], L, r[1])); return r[0]
    orig = (AR.fires, AR.fstart, AR.fdry, AR.grade)
    def grade(i, L, A):
        r = orig[3](i, L, A)
        if r[0] is None or r[1] is None: ungraded.append((str(i), L, A))
        return r
    AR.fires = trig; AR.fstart = lambda run, i, L, thr=0.5: 2; AR.fdry = lambda run, i, n, thr=0.5: True; AR.grade = grade
    out = []
    try:
        for t in AR.simulate(v, AR.rule(0.9, WIN), 'last', thr=0.5, inits=v.inits):
            o, n = AR.stay(t)
            c = log.get(t.i, [])
            b = None
            for x in c:          # the candidate arrive.simulate kept: the highest score, the earliest day of equals
                if b is None or x[0] > b[0] + 1e-9: b = x
            out.append(dict(src=name, i=t.i, X=t.X, L=t.L, A=t.A, wy=t.wy, out=o, out2=t.out, nights=n, base_nights=t.L - t.A + 1,
                            inb=t.inb, inf=AR.in_first_floor(t), share=round(t.share, 3), merged=t.merged, L0=b[1] if b else None, info=b[2] if b else None))
    finally:
        AR.fires, AR.fstart, AR.fdry, AR.grade = orig
    return out, ungraded

def hypo(i, L, share=0.0, name='hypo'):
    """a trip flown on morning i for a target L days ahead, graded exactly as a stored trip (fly tomorrow, stay through
    the target day + 1, up to 3 more days). None when the truth cannot grade it."""
    out, out2, inb, nostorm, adry, prevwet, st = AR.grade(i, L, 1)
    if out is None or out2 is None: return None
    t = AR.Trip(name, i, L, i + L * day, 1, 2, out, out2, inb, nostorm, adry, prevwet, st, L, C.wyear(i + L * day), share, 0)
    o, n = AR.stay(t)
    return dict(src=name, i=i, X=t.X, L=L, A=1, wy=t.wy, out=o, out2=out, nights=n, base_nights=L, inb=inb, inf=AR.in_first_floor(t), share=round(share, 3), merged=0)

def mornings(which='common'):
    e = set(AR.RUNS['ecmwf'].inits); a = set()
    for s in BIG: a |= set(AR.RUNS[s].inits)
    return sorted({'common': e & a, 'E': e, 'A': a, 'union': e | a}[which])

def overlaps(t, others):
    """does this trip's time on site (fly day to last day) overlap any of the others'?"""
    a0, a1 = WC.fly_day(t), WC.stay_days(t)[-1]
    return [o for o in others if not (WC.stay_days(o)[-1] < a0 or WC.fly_day(o) > a1)]

def tfacts(t):
    d = facts(t); inf = t.get('info') or {}
    i, L = t['i'], t.get('L0') or t['L']
    d['target_lead_on_decision_morning'] = L
    d['led_by'] = inf.get('lead')
    d['american'] = brief(row('A', i, L)); d['european'] = brief(row('E', i, L))
    d['american_best_that_morning'] = brief(best_any('A', i)); d['european_best_that_morning'] = brief(best_any('E', i))
    if inf.get('P'): d['pooled'] = brief(inf['P'])
    return d
