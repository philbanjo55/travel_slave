#!/usr/bin/env python3
"""The travel simulator for the NWS study. It is arrive.simulate's policy 'last' rewritten with two plug-in points, so
that an NWS condition can be put on the trigger or on the travel timing:

   cand(run, i) -> list of (score, L, A, sf) for morning i: every way the rule would fly on that morning
                   (L = aimed clear day, days after i; A = travel day, days after i, here always 1)

Everything else is the project's own code: the busy / merge logic is copied line for line from arrive.simulate, the
grading is arrive.grade, the open-ended stay arrive.stay, the prize ab.TR['strict'], closures truth/closures.csv.
`stored_cand(share)` is the stored rule; with it the simulator must reproduce A0 (8 / 8) and B (15 / 12) trip for
trip: s5_combined.py checks that first and stops if not.
"""
import sys, os, math, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'window_count')); sys.path.insert(0, HERE)
import wclib as W
import nwlib as N
AR = W.AR; ab = W.ab; C = W.C; day = W.day
WIN = (3, 8)

def share_of(run, i, L, need=5.0):
    """the stored 2-day count on morning i for a first clear day L days ahead: (share, versions) or None"""
    R = AR.rule(0.9, WIN, need)
    r = ab.share(run, i, L, dict(R, trip=2 if L + 1 <= 9 else 1))
    if r is None or r[1] < run.nver * 0.8: return None
    return r
def passes(run, sh, share):
    need = math.ceil(share * 5 - 1e-9) / 5 if run.nver <= 6 else share
    return sh + 1e-9 >= need
def ens_timing(run, i, L, thr=0.5):
    """the stored travel test: the forecast has tomorrow dry and the first snow day the day after. Returns sf or None"""
    sf = AR.fstart(run, i, L, thr)
    if sf is None: sf = L
    if not (2 <= sf <= 2) or not AR.fdry(run, i, 1, thr): return None
    return sf

def stored_cand(share, gate=None, timing=None, lo_share=None, lo_gate=None):
    """cand() for: count >= share (and gate(i, L) if given), travel timing = the stored test (or timing(run, i, L)).
    lo_share / lo_gate: ALSO fire at the lower count lo_share when lo_gate(i, L) holds (e.g. strong = 9 in 10, or
    6 in 10 with a watch out)."""
    def cand(run, i):
        out = []
        for L in range(WIN[0], WIN[1] + 1):
            r = share_of(run, i, L)
            if r is None: continue
            ok = passes(run, r[0], share) and (gate is None or gate(i, L))
            if not ok and lo_share is not None: ok = passes(run, r[0], lo_share) and lo_gate(i, L)
            if not ok: continue
            sf = (timing or ens_timing)(run, i, L)
            if sf is None: continue
            out.append((r[0], L, 1, sf))
        return out
    return cand

def simulate(inits, cand, run=None, src='x', merge=True):
    """arrive.simulate (policy 'last'), with the candidates supplied by cand(run, i)"""
    trips = []; busy = None
    for i in inits:
        best = None
        for s, L, A, sf in cand(run, i):
            X = i + L * day
            if busy and X <= busy + day: continue
            if best is None or s > best[0] + 1e-9: best = (s, L, X, A, sf)
        if not best: continue
        s, L, X, A, sf = best
        if merge and trips and busy and i + A * day <= busy + day:
            p = trips[-1]; L2 = (X - p.i).days
            out, out2n, _, _, _, _, _ = AR.grade(p.i, L2, p.A)
            o2 = ab.outcome(X, 2)
            if out is None or o2 is None: continue
            trips[-1] = p._replace(L=L2, X=X, out=out, out2=('prize' if 'prize' in (p.out2, o2) else p.out2), nights=L2 + 1 - p.A, merged=p.merged + 1)
            busy = X + day
            continue
        out, out2, inb, nostorm, adry, prevwet, st = AR.grade(i, L, A)
        if out is None or out2 is None: continue
        trips.append(AR.Trip(src, i, L, X, A, sf, out, out2, inb, nostorm, adry, prevwet, st, L + 1 - A, C.wyear(X), s, 0))
        busy = X + day
    return trips

def as_dict(t):
    o, n = AR.stay(t)
    return dict(src=t.src, i=t.i, X=t.X, L=t.L, A=t.A, wy=t.wy, out=o, out2=t.out, nights=n, inb=t.inb, inf=AR.in_first_floor(t), share=round(t.share, 3), merged=t.merged)
def run_big(cand_maker):
    """trips on the big forecasts (gefs11 Jan 2017 - Mar 2020, gefs Nov 2020 - Mar 2026)"""
    out = []
    for s in W.BIG:
        run = AR.RUNS[s]
        out += [as_dict(t) for t in simulate(run.inits, cand_maker, run=run, src=s)]
    return out

def facts(t, closures=True):
    """one trip, graded three ways: strict prize on paper, a strict prize day with the park open, a camera shot morning"""
    sd = W.stay_days(t); pd = W.prize_days_of(t)
    yes, seen = N.cam_days(sd)
    return dict(decided=str(t['i']), fly=str(W.fly_day(t)), aimed_clear_day=str(t['X']), stay_from=str(sd[0]), stay_to=str(sd[-1]), days_on_site=t['nights'],
                out=t['out'], prize_days=[str(d) for d in pd], park_open_prize=(W.reachable(t) if closures else None), park_closed_days=(len(W.closed_days(t)) if closures else None),
                camera_yes=[str(d) for d in yes], camera_seen=len(seen), in_first=bool(t['inf']), share=t['share'], winter=t['wy'], merged=t['merged'], src=t['src'])
def tally(tr, closures=True):
    F = [facts(t, closures) for t in tr]
    n = len(F)
    return dict(trips=n, prize=sum(f['out'] == 'prize' for f in F), park_open=(sum(bool(f['park_open_prize']) for f in F) if closures else None),
                camera_shot=sum(bool(f['camera_yes']) for f in F),
                camera_unseen=sum(1 for f in F if not f['camera_yes'] and f['camera_seen'] * 2 < f['days_on_site']),     # no shot morning seen, but under half of the stay has a usable picture
                camera_no=sum(1 for f in F if not f['camera_yes'] and f['camera_seen'] * 2 >= f['days_on_site']),
                nothing=sum(f['out'] == 'nothing' for f in F), in_first=sum(f['in_first'] for f in F), days=sum(f['days_on_site'] for f in F))
def key(t): return str(t['i'])
