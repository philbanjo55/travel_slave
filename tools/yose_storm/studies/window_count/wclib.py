#!/usr/bin/env python3
"""Window-count study library (24 Dec 2026). Read-only use of the project's code: the truth (chase.py, ab.outcome),
the per-version test (ab.hit), the forecast reading, the travel logic, the merge and the grading (arrive.simulate,
arrive.stay, arrive.grade, arrive.fstart ...) are all IMPORTED. The only thing replaced is the trigger, arrive.fires,
which arrive.simulate looks up as a module global: we swap in `trigger` below for the length of one simulation.

A variant = dict(
    a, b      the window, in days relative to the target day L: a version counts if it calls a prize day (ab.hit)
              on ANY day L+a .. L+b.  The stored rule (A0, B) is a=0, b=1 (the target day or the day after: ab.share
              with trip=2, the live watcher's clear_day_window).  mode='any' instead: any day in leads lo..hi+1.
    share     share of versions needed (0.9, 0.8, 0.7, 0.6)
    need      inches (5, 4, 3)
    conf      None | 'twice' (the same trigger must also have fired on yesterday's run for the same calendar days)
              | 'pool' (today's and yesterday's versions counted together, same calendar days)
    confbar   for 'twice': the share yesterday's run must reach (default = share)
)
The travel logic is arrive's policy 'last': the forecast has tomorrow dry and the snow starting the day after; fly
tomorrow; stay through the aimed clear day + 1 (arrive.stay then allows up to 3 more days if no prize yet)."""
import sys, os, io, math, contextlib, collections, json
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(os.path.dirname(HERE))
os.environ.setdefault('ARRIVE_CACHE', '/tmp/claude-0/s/812067163339/scratchpad/wc_cache')
sys.dont_write_bytecode = True
sys.path.insert(0, SRC)
_a = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR
sys.argv = _a
day = C.day
BIG = ('gefs', 'gefs11')
GROUPS = (('big', BIG), ('R5', ('reforecast',)))
WIN = (3, 8)
P = ab.TR['strict']

_CL = None
def closures():
    """closures.py is a script (it prints its own tables on import); import it once with the output swallowed and
    reuse its `closed` and `prize_days` unchanged"""
    global _CL
    if _CL is None:
        with contextlib.redirect_stdout(io.StringIO()):
            a = sys.argv[:]; sys.argv = ['x', 'x']
            import closures as CLO
            sys.argv = a
        _CL = CLO
    return _CL

def setup():
    AR.runs()
    return AR.RUNS

# ------------------------------------------------------------------ the trigger
def need_share(nmem_nominal, share):
    """arrive.fires' own mapping: with 5 versions the share is rounded UP to fifths (0.9 -> 5 of 5, 0.8 and 0.7 -> 4 of 5,
    0.6 -> 3 of 5); with a pooled 10 (two 5-version runs) the plain share is used (9, 8, 7, 6 of 10)"""
    return math.ceil(share * 5 - 1e-9) / 5 if nmem_nominal <= 6 else share

def wshare(run, i, days, R, shift=0):
    """(versions that call a prize day on any of `days` (days after i), versions counted). A version is counted only if
    every day of the window is covered (as ab.share). shift = 1 reads the run of i with the days moved one later
    (yesterday's run looked at for the same calendar days)."""
    if i not in run.M: return None
    k = tot = 0
    for m in run.M[i]:
        h = False; ok = True
        for j in days:
            x = ab.hit(m, j + shift, R)
            if x is None: ok = False; break
            h = h or x
        if not ok: continue
        tot += 1; k += h
    return (k, tot) if tot else None

def window_days(V, L):
    if V.get('mode') == 'any':
        lo, hi = V.get('any', (WIN[0], WIN[1] + 1))
        return list(range(lo, hi + 1))
    return [j for j in range(L + V['a'], L + V['b'] + 1) if 1 <= j <= 9]

def trigger_parts(run, i, L, V, R):
    """returns dict(k, tot, share, nom, s2, [yk, ytot, yshare]) or None if not covered. s2 = the stored 2-day share (L, L+1)."""
    days = window_days(V, L)
    conf = V.get('conf')
    r = wshare(run, i, days, R)
    if r is None or r[1] < run.nver * 0.8: return None
    k, tot = r; nom = run.nver
    out = dict(k=k, tot=tot, share=k / tot, k_today=k, tot_today=tot)
    if conf:
        j = i - day
        # yesterday's run, same calendar days (its leads are one longer). Its last stored report day is 9, so a
        # calendar day that is its day 10 is left out of yesterday's window (as arrive.fires reads a day-9 target on
        # that day alone); if nothing of the window is left, yesterday cannot confirm
        ydays = [d for d in days if d + 1 <= 9]
        q = wshare(run, j, ydays, R, shift=1) if (j in run.M and ydays) else None
        qok = q is not None and q[1] >= run.nver * 0.8
        out['yk'], out['ytot'] = (q if q else (None, None))
        out['yshare'] = (q[0] / q[1]) if qok else None
        if conf.startswith('pool') and qok:
            out['pk'] = k + q[0]; out['ptot'] = tot + q[1]; out['pshare'] = out['pk'] / out['ptot']
    out['nom'] = nom
    b = ab.share(run, i, L, dict(R, trip=2 if L + 1 <= 9 else 1))
    out['s2'] = b[0] if b else 0.0
    return out

def passes(run, p, V):
    """conf: None            today's share >= share
             'twice'         today >= share AND yesterday >= confbar (default share)
             'twice_or'      today >= strong (0.9), OR twice
             'pool'          today's and yesterday's versions together >= share (yesterday's run must exist)
             'pool_or'       today >= strong (0.9), OR pool"""
    conf = V.get('conf'); need = need_share(run.nver, V['share'])
    today = p['share'] + 1e-9 >= need
    if not conf: return today
    strong = p['share'] + 1e-9 >= need_share(run.nver, V.get('strong', 0.9))
    if conf.endswith('_or') and strong: return True
    if conf.startswith('twice'):
        bar = need_share(run.nver, V.get('confbar', V['share']))
        return today and p.get('yshare') is not None and p['yshare'] + 1e-9 >= bar
    if conf.startswith('pool'):
        return p.get('pshare') is not None and p['pshare'] + 1e-9 >= need_share(run.nver * 2, V['share'])
    raise ValueError(conf)

def make_trigger(V, log=None):
    def trig(run, i, L, R):
        if V.get('modal'):
            # ADDED AFTER THE FIRST LOOK (see RESULTS.md): the any-day window is tied to the day most versions clear
            # on: the target must be the L (3-8) with the highest stored 2-day share, whether or not its timing works
            bl = None
            for LL in range(WIN[0], WIN[1] + 1):
                b = ab.share(run, i, LL, dict(R, trip=2))
                if b is not None and b[1] >= run.nver * 0.8 and b[0] > 0 and (bl is None or b[0] > bl[0] + 1e-9): bl = (b[0], LL)
            if bl is None or bl[1] != L: return None
        p = trigger_parts(run, i, L, V, R)
        if p is None or not passes(run, p, V): return None
        if log is not None: log[(run.src, i, L)] = p
        # ties in the share are broken by the stored 2-day share (the day most versions clear on), then the earliest
        # day (arrive.simulate keeps the first of equals). 1e-4 is far under one version (1/62 = 0.016).
        sh = p['pshare'] if (V.get('conf') or '').startswith('pool') and p.get('pshare') is not None else p['share']
        return sh + 1e-4 * p['s2']
    return trig

def run_variant(V, srcs, inits=None):
    """trips for one variant on the given sources. Returns (trips, ungraded) where ungraded = mornings the rule fired
    and the timing worked but the truth could not grade the trip (station / reanalysis missing): arrive.simulate drops
    these silently, we count them."""
    R = AR.rule(V['share'], WIN, V.get('need', 5.0))
    log = {}; ungraded = []
    orig_f, orig_g = AR.fires, AR.grade
    def grade(i, L, A):
        r = orig_g(i, L, A)
        if r[0] is None or r[1] is None: ungraded.append((i, L, A))
        return r
    AR.fires = make_trigger(V, log); AR.grade = grade
    out = []
    try:
        for s in srcs:
            run = AR.RUNS[s]
            for t in AR.simulate(run, R, 'last', thr=0.5, inits=(inits or {}).get(s)):
                o, n = AR.stay(t)
                p = log.get((s, t.i, t.L))
                if p is None or t.merged:      # a merged trip (a later call lengthened the stay): show the first morning's best count
                    c = [v for (ss, ii, LL), v in log.items() if ss == s and ii == t.i]
                    p = max(c, key=lambda v: v['share'] + 1e-4 * v['s2']) if c else {}
                out.append(dict(src=s, i=t.i, X=t.X, L=t.L, A=t.A, wy=t.wy, out=o, out2=t.out, nights=n, base_nights=t.L - t.A + 1,
                                inb=t.inb, inf=AR.in_first_floor(t), share=round(t.share, 3), merged=t.merged,
                                k=p.get('k'), tot=p.get('tot'), s2=round(p.get('s2', float('nan')), 3),
                                yk=p.get('yk'), ytot=p.get('ytot'), pk=p.get('pk'), ptot=p.get('ptot')))
    finally:
        AR.fires, AR.grade = orig_f, orig_g
    return out, [(str(i), L, A) for i, L, A in ungraded]

# ------------------------------------------------------------------ trip facts
def stay_days(t):
    first = t['i'] + (t['A'] + 1) * day
    return [first + k * day for k in range(t['nights'])]
def prize_days_of(t):
    return [d for d in stay_days(t) if P.get(d)]
def fly_day(t): return t['i'] + t['A'] * day
def reachable(t):
    cl = closures()
    return any(not cl.closed(d) for d in prize_days_of(t))
def closed_days(t):
    cl = closures()
    return [d for d in [fly_day(t)] + stay_days(t) if cl.closed(d)]
def prize_offset(t):
    """day the first strict prize of the stay came, relative to the aimed clear day X (0 = on it, 1 = the day after ...);
    None = no prize in the stay. covered_base = it fell inside the planned stay (through X + 1), without the 3 extra days."""
    pd = prize_days_of(t)
    if not pd: return None, None
    off = (pd[0] - t['X']).days
    return off, off <= 1

def truth_prize_days(srcs):
    """the truth's strict prize mornings a decision morning of these sets could aim at: 3 to 9 days after a usable
    start day (the stored rule reads the target day 3-8 days ahead and the day after it)"""
    S = set()
    for s in srcs:
        for i in AR.RUNS[s].inits:
            for L in range(WIN[0], WIN[1] + 2):
                d = i + L * day
                if P.get(d): S.add(d)
    return sorted(S)

def tally(tr, srcs, prize_set=None):
    n = len(tr); p = sum(t['out'] == 'prize' for t in tr)
    if prize_set is None: prize_set = truth_prize_days(srcs)
    inside = set()
    for t in tr: inside |= set(stay_days(t))
    caught = [d for d in prize_set if d in inside]
    days = sum(t['nights'] for t in tr)
    return dict(trips=n, prize=p, open=sum(reachable(t) for t in tr), wasted=n - p, nothing=sum(t['out'] == 'nothing' for t in tr),
                in_first=sum(t['inf'] for t in tr), days=days, days_per_trip=round(days / n, 1) if n else None,
                days_per_prize=round(days / p, 1) if p else None, caught=len(caught), of=len(prize_set))

def key(t): return (t['src'], str(t['i']))
def fmt_trip(t):
    off, cov = prize_offset(t)
    sd = stay_days(t)
    return dict(src=t['src'], decided=str(t['i']), fly=str(fly_day(t)), aimed_clear_day=str(t['X']), stay_from=str(sd[0]), stay_to=str(sd[-1]),
                days_on_site=t['nights'], out=t['out'], prize_days=[str(d) for d in prize_days_of(t)], prize_vs_aimed=off, in_planned_stay=cov,
                park_closed_days=len(closed_days(t)), prize_with_park_open=reachable(t), in_first=bool(t['inf']),
                count=f"{t['k']} of {t['tot']}" if t.get('k') is not None else None, share=t['share'], stored_2day_share=t.get('s2'), merged=t['merged'], winter=t['wy'])

def stored_read(src, i, need=5.0):
    """what the stored rule saw on morning i: for each target day 3-8 days ahead the 2-day count, and whether the travel
    timing worked for it (forecast: tomorrow dry, first snow day the day after). Returns (best overall, best workable)
    as (k, tot, L, timing_ok) or None."""
    run = AR.RUNS[src]; R = AR.rule(0.9, WIN, need); best = bw = None
    for L in range(WIN[0], WIN[1] + 1):
        r = wshare(run, i, [L, L + 1], R)
        if r is None or r[1] < run.nver * 0.8: continue
        sf = AR.fstart(run, i, L, 0.5)
        if sf is None: sf = L
        ok = (sf == 2) and AR.fdry(run, i, 1, 0.5)
        c = (r[0], r[1], L, ok, sf)
        if best is None or c[0] / c[1] > best[0] / best[1] + 1e-9: best = c
        if ok and (bw is None or c[0] / c[1] > bw[0] / bw[1] + 1e-9): bw = c
    return best, bw

A0 = dict(a=0, b=1, share=0.9, need=5.0)
B = dict(a=0, b=1, share=0.6, need=5.0)
def jdump(obj, name, indent=1):
    json.dump(obj, open(os.path.join(HERE, name), 'w'), indent=indent, default=str)
