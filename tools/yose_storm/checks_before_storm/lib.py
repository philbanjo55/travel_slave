#!/usr/bin/env python3
"""bs2: 'be in the valley before the snow' analysis. Own code; reads audit_src2 only (no bytecode written there)."""
import sys, os, math, pickle, collections, random
sys.dont_write_bytecode = True
SRC = '/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SRC)
_argv = sys.argv[:]
sys.argv = ['x', 'x']
import chase as C
import ab
sys.argv = _argv
day = C.day
BIG = ('gefs', 'gefs11')
GROUPS = (('big', BIG), ('5-version', ('reforecast',)))

# ---------------------------------------------------------------- forecasts (ab.Run + the afternoon of the decision day)
def load(src):
    f = os.path.join(HERE, 'cache_' + src + '.pkl')
    if os.path.exists(f):
        M, inits, pm0 = pickle.load(open(f, 'rb'))
        r = ab.Run(); r.src = src; r.nver = ab.NVER[src]; r.M = M; r.inits = inits
        return r, pm0
    F = C.load_fc(src)
    orig = C.load_fc
    C.load_fc = lambda s: F
    try: r = ab.load(src)
    finally: C.load_fc = orig
    pm0 = {i: [P.get(24) for P, T in mem.values()] for i, mem in F.items()}
    pickle.dump((r.M, r.inits, pm0), open(f, 'wb'))
    return r, pm0

RUNS = {}; PM0 = {}
def runs():
    for s in ('reforecast', 'gefs', 'gefs11'):
        if s not in RUNS: RUNS[s], PM0[s] = load(s)
    return RUNS

# ---------------------------------------------------------------- truth
WET_IN = 0.1        # new snow in the NEXT morning's report (the report of d+1 covers about 10 AM d to 10 AM d+1)
def wet_t(d):
    """truth: day d is a snow day = next morning's report has 0.1 in+ of new snow, or the day had over 1 mm 9 AM-4 PM"""
    s = C.snow(d + day); e = C.ERA.get(d)
    return (s or 0) >= WET_IN or (e is not None and e[3] > C.DRY_TRUTH)
def new_snow_next(d):
    return C.snow(d + day)

# ---------------------------------------------------------------- forecast reading on morning D (= start day i)
def wetshare(run, i, n):
    """share of versions with a snow day n days after i (n = 0 is the decision day itself): the version's report of
    day n+1 has 0.1 in+ of snow (after the wet-bias scale), or its 10 AM-4 PM of day n has over 1 mm"""
    k = tot = 0
    p0 = PM0[run.src][i]
    for idx, (snow, am, pm, tw) in enumerate(run.M[i]):
        s = snow.get(n + 1); p = pm.get(n) if n >= 1 else p0[idx]
        if s is None or p is None: continue
        tot += 1; k += (s >= WET_IN or p > 1.0)
    return k / tot if tot else None

def fstart(run, i, L, thr=0.5):
    """forecast storm start (days after i) for a first clear day L days ahead: the first of the unbroken days, ending
    at the last one before the clear day, on which `thr` of the versions have a snow day. None = no such day found"""
    e = None
    for n in (L - 1, L - 2, L):
        if n < 0 or n > 8: continue
        w = wetshare(run, i, n)
        if w is not None and w + 1e-9 >= thr: e = n; break
    if e is None: return None
    s = e
    while s - 1 >= 0:
        w = wetshare(run, i, s - 1)
        if w is None or w + 1e-9 < thr: break
        s -= 1
    return s

def fdry(run, i, n, thr=0.5):
    w = wetshare(run, i, n)
    return w is not None and w + 1e-9 < thr

def fires(run, i, L, R):
    """as ab.fires, plus: 5 in 10 allowed (5 versions: 3 of 5), and a first day 9 days ahead is read on that day alone
    (the stored forecasts end at hour 240, so day 10 does not exist)"""
    trip = R['trip'] if L + R['trip'] - 1 <= 9 else 1
    r = ab.share(run, i, L, dict(R, trip=trip))
    if r is None or r[1] < run.nver * 0.8: return None
    need = math.ceil(R['share'] * 5 - 1e-9) / 5 if run.nver <= 6 else R['share']
    return r[0] if r[0] + 1e-9 >= need else None

# ---------------------------------------------------------------- the simulator
Trip = collections.namedtuple('Trip', 'src i L X A sf out out2 inb nostorm adry prevwet st nights wy share merged')

def grade(i, L, A):
    """A = travel day (days after i). On site the full days A+1 .. L+1.
    Truth storm start st = the first of the unbroken snow days that end at the last snow day up to the aimed-at clear
    day X (None = no snow day from the decision day to X). in-before = the travel day is itself dry and comes before st."""
    X = i + L * day
    out = ab.outcome(i + (A + 1) * day, L - A + 1)        # anything on the days he is there
    out2 = ab.outcome(X, 2)                                # the two days the rule aimed at (as the earlier tests)
    adry = not wet_t(i + A * day)
    prevwet = wet_t(i + (A - 1) * day)
    w = None
    for k in range(L, -1, -1):
        if wet_t(i + k * day): w = k; break
    st = None
    if w is not None:
        st = w
        while wet_t(i + (st - 1) * day) and st > -15: st -= 1
    inb = adry and st is not None and A < st
    return out, out2, inb, st is None, adry, prevwet, st
def simulate(run, R, policy, thr=0.5, margin=1, inits=None, merge=True):
    """policy:
       free  no travel limit: arrive the day before the first clear day (the earlier tests)
       now   travel the day after the first GO; only if the forecast storm start is later than that day
       hold  commit at the first GO, travel on the last forecast day before the storm (if D+1 or later)
       last  GO counts only on the last morning that still works: the forecast storm starts on D+2 .. D+1+margin; travel D+1"""
    trips = []; busy = None; lo, hi = R['win']
    for i in (run.inits if inits is None else inits):
        best = None
        for L in range(lo, hi + 1):
            X = i + L * day
            if busy and X <= busy + day: continue
            s = fires(run, i, L, R)
            if s is None: continue
            sf = None
            if policy == 'free': A = L - 1
            else:
                sf = fstart(run, i, L, thr)
                if sf is None: sf = L          # nothing called before the clear day: take the clear day itself as the start
                if policy == 'now':
                    if sf < 2 or not fdry(run, i, 1, thr): continue
                    A = 1
                elif policy == 'hold':
                    if sf < 2: continue
                    A = sf - 1
                elif policy == 'last':
                    if not (2 <= sf <= 1 + margin) or not fdry(run, i, 1, thr): continue
                    A = 1
            if best is None or s > best[0] + 1e-9: best = (s, L, X, A, sf)
        if not best: continue
        s, L, X, A, sf = best
        if merge and trips and busy and i + A * day <= busy + day and policy != 'free':
            # he is still in the valley (or would leave the day before): the new GO lengthens that stay instead
            p = trips[-1]; L2 = (X - p.i).days
            out, out2n, _, _, _, _, _ = grade(p.i, L2, p.A)
            o2 = ab.outcome(X, 2)
            if out is None or o2 is None: continue
            trips[-1] = p._replace(L=L2, X=X, out=out, out2=('prize' if 'prize' in (p.out2, o2) else p.out2), nights=L2 + 1 - p.A, merged=p.merged + 1)
            busy = X + day
            continue
        out, out2, inb, nostorm, adry, prevwet, st = grade(i, L, A)
        if out is None or out2 is None: continue
        trips.append(Trip(run.src, i, L, X, A, sf, out, out2, inb, nostorm, adry, prevwet, st, L + 1 - A, C.wyear(X), s, 0))
        busy = X + day
    return trips

def winters(srcs):
    return sum(len(RUNS[s].inits) for s in srcs) / 151.0

def rule(share, win):
    return dict(ab.BASE, share=share, win=win)

def tally(tr, W):
    n = len(tr)
    inb = [t for t in tr if t.inb]
    return dict(trips=n, per_w=n / W if W else 0, inb=len(inb), nostorm=sum(1 for t in tr if t.nostorm), late=sum(1 for t in tr if not t.inb and not t.nostorm),
                wet_travel=sum(1 for t in tr if not t.adry), lull=sum(1 for t in inb if t.prevwet),
                prize_in=sum(1 for t in inb if t.out == 'prize'), prize_all=sum(1 for t in tr if t.out == 'prize'),
                prize2_in=sum(1 for t in inb if t.out2 == 'prize'), nothing=sum(1 for t in tr if t.out == 'nothing'),
                nothing_in=sum(1 for t in inb if t.out == 'nothing'), dayoff=sum(1 for t in tr if t.out == 'day off'),
                noview=sum(1 for t in tr if t.out == 'snow no view'), part=sum(1 for t in tr if t.out == 'part'),
                nights=(sum(t.nights for t in tr) / n) if n else 0, nights_tot=sum(t.nights for t in tr), merged=sum(t.merged for t in tr),
                strict_in=sum(1 for t in inb if not t.prevwet), strict_prize=sum(1 for t in inb if not t.prevwet and t.out == 'prize'))
