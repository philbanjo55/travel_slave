#!/usr/bin/env python3
"""Storm chase under Phil's constraint (23 Dec 2026): be IN the valley before the snow starts; nights do not matter.
Plan and pass marks: docs/tests/yose_storm_arrive_prereg.md. The forecast reading and the simulator started from
checker B's library (first look, 23 Dec); grading by floor snow, the open-ended stay, the grid, leave-one-winter-out and
the gauntlet are added here.
  python3 arrive.py main | grid | gauntlet [--json out.json]"""
import sys, os, math, pickle, collections, random, json
_argv = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C
import ab
sys.argv = _argv
HERE = os.path.dirname(os.path.abspath(__file__))
day = C.day
BIG = ('gefs', 'gefs11')
GROUPS = (('big', BIG), ('R5', ('reforecast',)))
CACHE = os.environ.get('ARRIVE_CACHE', '/tmp/claude-0/s/812067163339/scratchpad/stormbt')

# ---------------------------------------------------------------- forecasts (ab.Run + the afternoon of the decision day)
def load(src, scale=None):
    f = os.path.join(CACHE, 'arr_' + src + ('' if scale is None else '_%s' % scale) + '.pkl')
    if os.path.exists(f):
        M, inits, pm0 = pickle.load(open(f, 'rb'))
        r = ab.Run(); r.src = src; r.nver = ab.NVER[src]; r.M = M; r.inits = inits
        return r, pm0
    F = C.load_fc(src)
    orig = C.load_fc
    C.load_fc = lambda s: F
    try: r = ab.load(src, scale)
    finally: C.load_fc = orig
    pm0 = {i: [P.get(24) for P, T in mem.values()] for i, mem in F.items()}
    pickle.dump((r.M, r.inits, pm0), open(f, 'wb'))
    return r, pm0

RUNS = {}; PM0 = {}
def runs(mult=None):
    for s in ('reforecast', 'gefs', 'gefs11'):
        RUNS[s], PM0[s] = load(s, None if mult is None else round(ab.SCALE[s] * mult, 4))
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


# ================================================================= added for the full test (23 Dec 2026)
def fsnow(d):
    """inches of new snow that fell on day d on the valley floor (the next morning's report)"""
    return C.snow(d + day) or 0.0
def in_first_floor(t):
    """floor-snow reading: under 1 in fell on the travel day, and none of the unbroken wet days right before it had 1 in+"""
    a = t.i + t.A * day
    if fsnow(a) >= 1.0: return False
    k = 1
    while k < 10 and wet_t(a - k * day):
        if fsnow(a - k * day) >= 1.0: return False
        k += 1
    return True
def stay(t, cap=3):
    """nights do not matter: stay through the aimed-at clear day + 1; if no strict prize yet, up to `cap` more days.
    Returns (outcome over the whole stay, nights)."""
    first = t.i + (t.A + 1) * day; n = t.L - t.A + 1
    o = ab.outcome(first, n)
    if o == 'prize' or o is None: return o, n
    for extra in range(1, cap + 1):
        o2 = ab.outcome(first, n + extra)
        if o2 is None: break
        if o2 == 'prize': return o2, n + extra
    return o, n + cap
def rule(share, win, need=5.0):
    return dict(ab.BASE, share=share, win=win, need=need)
def winters(srcs):
    return sum(len(RUNS[s].inits) for s in srcs) / 151.0
def trips(srcs, share, win, pol, need=5.0, thr=0.5, inits=None, stale=False):
    out = []
    for s in srcs:
        run = RUNS[s]
        for t in simulate(run, rule(share, win, need), pol, thr=thr, inits=(inits or {}).get(s)):
            o, n = stay(t)
            out.append(dict(src=s, i=t.i, X=t.X, L=t.L, A=t.A, wy=t.wy, out=o, out2=t.out, nights=n, inb=t.inb, inf=in_first_floor(t), share=t.share))
    return out
def tally(tr, W):
    n = len(tr); p = sum(t['out'] == 'prize' for t in tr)
    return dict(trips=n, per_w=round(n / W, 2), prize=p, prize_w=round(p / W, 2), miss=n - p, nothing=sum(t['out'] == 'nothing' for t in tr),
                in_floor=sum(t['inf'] for t in tr), in_strict=sum(t['inb'] for t in tr), prize_in=sum(t['out'] == 'prize' and t['inf'] for t in tr),
                nights=round(sum(t['nights'] for t in tr) / n, 1) if n else 0)
def fmt(d):
    return f"{d['trips']:3} trips ({d['per_w']:.1f}/w) prize {d['prize']:3} ({d['prize_w']:.2f}/w) nothing {d['nothing']} | in first: floor {d['in_floor']:3} strict {d['in_strict']:3} | nights {d['nights']}"
A0 = (0.9, (2, 7), 'last', 5.0, 0.5); B = (0.6, (3, 8), 'last', 5.0, 0.5)
GRID = [(sh, win, pol, need, thr) for sh in (0.5, 0.6, 0.7, 0.8, 0.9) for win in ((2, 7), (3, 8)) for pol in ('last', 'now', 'hold') for need in (4.0, 5.0, 6.0) for thr in (0.5, 0.3)]
_T = {}
def get(g, srcs, r):
    if (g, r) not in _T: _T[(g, r)] = trips(srcs, r[0], r[1], r[2], r[3], r[4])
    return _T[(g, r)]
def by_winter(tr):
    d = collections.defaultdict(lambda: [0, 0])
    for t in tr: d[t['wy']][0] += 1; d[t['wy']][1] += t['out'] == 'prize'
    return d
def boot(g, srcs, ra, rb, n=5000, seed=7):
    """resample whole winters: P(rb has more strict prizes a winter than ra), mean difference and 90% range, and rb's prize share range"""
    a = by_winter(get(g, srcs, ra)); b = by_winter(get(g, srcs, rb))
    ws = sorted({C.wyear(i) for s in srcs for i in RUNS[s].inits}); rng = random.Random(seed); W = winters(srcs)
    diffs = []; shares = []
    for _ in range(n):
        pick = [rng.choice(ws) for _ in ws]
        da = sum(a[w][1] for w in pick); db = sum(b[w][1] for w in pick); tb = sum(b[w][0] for w in pick)
        diffs.append((db - da) / W); shares.append(db / tb if tb else float('nan'))
    diffs.sort(); sh = sorted(x for x in shares if x == x)
    return dict(p_more=round(sum(d > 0 for d in diffs) / n, 3), mean=round(sum(diffs) / n, 2), lo=round(diffs[int(.05 * n)], 2), hi=round(diffs[int(.95 * n)], 2),
                share_lo=round(sh[int(.05 * len(sh))], 2), share_hi=round(sh[int(.95 * len(sh))], 2))
def lowo(g, srcs, miss_cost=1.0):
    """pick the grid rule with the best (prizes - miss_cost x misses) on the other winters, grade it on the winter left out"""
    ws = sorted({C.wyear(i) for s in srcs for i in RUNS[s].inits}); held = []; picks = collections.Counter()
    bw = {r: by_winter(get(g, srcs, r)) for r in GRID}
    for w in ws:
        best = None
        for r in GRID:
            sc = sum(p - miss_cost * (n - p) for ww, (n, p) in bw[r].items() if ww != w)
            if best is None or sc > best[0] + 1e-9: best = (sc, r)
        picks[best[1]] += 1; held += [t for t in get(g, srcs, best[1]) if t['wy'] == w]
    return held, picks

def main(J):
    for g, srcs in GROUPS:
        W = winters(srcs); print(f'===== {g}: {W:.1f} winters')
        free = [t for s in srcs for t in simulate(RUNS[s], rule(0.9, (2, 7)), 'free')]
        print(f"  rule A, no travel limit (arrive the day before the clear day, 2 days): {len(free)} trips, strict prize {sum(t.out == 'prize' for t in free)}")
        for name, r in (('A0 the GO of today under the constraint', A0), ('B  6 in 10, 3-8, last workable morning', B)):
            d = tally(get(g, srcs, r), W); print(f'  {name:40} {fmt(d)}'); J[f'{g}|{name[:2].strip()}'] = d
        bt = boot(g, srcs, A0, B); print(f'  B against A0, winters resampled: more prizes a winter in {bt["p_more"]:.0%}, +{bt["mean"]} ({bt["lo"]} to {bt["hi"]}); B prize share 90% range {bt["share_lo"]:.0%}-{bt["share_hi"]:.0%}'); J[f'{g}|boot'] = bt
        for mc in (0.5, 1.0, 2.0):
            held, picks = lowo(g, srcs, mc); d = tally(held, W)
            print(f'  leave one winter out, a miss costs {mc} prize: {fmt(d)}'); print(f'      picked: {[(r, n) for r, n in picks.most_common(3)]}')
            J[f'{g}|lowo{mc}'] = dict(d, picks=[(list(map(str, r)), n) for r, n in picks.most_common(4)])
    print('===== B trips, big forecasts')
    for t in sorted(get('big', BIG, B), key=lambda t: t['i']):
        print(f"  decided {t['i']} ({t['share']:.0%} of versions) | fly {t['i'] + t['A'] * day} | aimed clear day {t['X']} | nights {t['nights']} | in first: floor {'yes' if t['inf'] else 'NO'} strict {'yes' if t['inb'] else 'no'} | {t['out']}")

def grid(J):
    for g, srcs in GROUPS:
        W = winters(srcs); print(f'===== {g}: need 5 in, snow day called by half the versions')
        for pol in ('last', 'now', 'hold'):
            for sh in (0.9, 0.8, 0.7, 0.6, 0.5):
                for win in ((2, 7), (3, 8)):
                    d = tally(get(g, srcs, (sh, win, pol, 5.0, 0.5)), W); print(f'  {pol:4} {int(sh * 10)} in 10 {win[0]}-{win[1]} {fmt(d)}'); J[f'{g}|{pol}|{sh}|{win}'] = d

def gauntlet(J):
    W = {g: winters(srcs) for g, srcs in GROUPS}
    def both(name, f):
        row = {}
        for g, srcs in GROUPS: row[g] = tally(f(g, srcs), W[g])
        print(f'  {name:46} big: {fmt(row["big"])}'); print(f'  {"":46} R5:  {fmt(row["R5"])}'); J['g|' + name] = row
    print('===== gauntlet on B')
    both('B as tested', lambda g, s: get(g, s, B))
    both('need 4 in', lambda g, s: get(g, s, (0.6, (3, 8), 'last', 4.0, 0.5)))
    both('need 6 in', lambda g, s: get(g, s, (0.6, (3, 8), 'last', 6.0, 0.5)))
    both('snow day called by 3 in 10 versions', lambda g, s: get(g, s, (0.6, (3, 8), 'last', 5.0, 0.3)))
    both('5 in 10', lambda g, s: get(g, s, (0.5, (3, 8), 'last', 5.0, 0.5)))
    both('7 in 10', lambda g, s: get(g, s, (0.7, (3, 8), 'last', 5.0, 0.5)))
    both('window 2-7', lambda g, s: get(g, s, (0.6, (2, 7), 'last', 5.0, 0.5)))
    both('fly the day after the first call (now)', lambda g, s: get(g, s, (0.6, (3, 8), 'now', 5.0, 0.5)))
    both('commit at first call, fly last dry day (hold)', lambda g, s: get(g, s, (0.6, (3, 8), 'hold', 5.0, 0.5)))
    tb = get('big', BIG, B)
    print('  by month (big):', {m: f"{sum(t['out'] == 'prize' for t in tb if t['X'].month == m)}/{sum(1 for t in tb if t['X'].month == m)}" for m in (11, 12, 1, 2, 3, 4)})
    print('  nights (big):', sorted(t['nights'] for t in tb))
    print('  misses (big):', [(str(t['i']), str(t['X']), t['out'], 'in first' if t['inf'] else 'not in first') for t in tb if t['out'] != 'prize'])
    # heads-up: the first morning 5 in 10 called this clear day (within a day), up to 9 days ahead, before the decision morning
    hu = []
    for t in tb:
        run = RUNS[t['src']]; first = 0
        for back in range(1, 8):
            j = t['i'] - back * day
            if j not in run.M: continue
            if any(abs((j + n * day - t['X']).days) <= 1 and fires(run, j, n, rule(0.5, (2, 9))) is not None for n in range(2, 10)): first = back
        hu.append(first)
    print('  heads-up (5 in 10) days before the decision morning (0 = none):', sorted(hu)); J['g|headsup'] = sorted(hu)
    for mult, name in ((0.85, 'snow scale x 0.85'), (1.15, 'snow scale x 1.15')):
        runs(mult); _T.clear(); both(name, lambda g, s: get(g, s, B))
    runs(); _T.clear()
    # a day-old run: decide on morning D with the run of D-1 (leads shift by one)
    def stale(g, srcs):
        out = []
        for s in srcs:
            run = RUNS[s]; keep = [i for i in run.inits if i - day in run.M]
            class V: pass
            v = V(); v.src = run.src; v.nver = run.nver; v.inits = keep; v.M = {i: [({k - 1: x for k, x in sn.items()}, {k - 1: x for k, x in am.items()}, {k - 1: x for k, x in pm.items()}, {k - 1: x for k, x in tw.items()}) for (sn, am, pm, tw) in run.M[i - day]] for i in keep}
            PM0[s + '_stale'] = None
            old = PM0[s]; PM0[s] = {i: [pm.get(1) for (sn, am, pm, tw) in run.M[i - day]] for i in keep}
            try:
                for t in simulate(v, rule(0.6, (3, 8)), 'last'):
                    o, n = stay(t); out.append(dict(src=s, i=t.i, X=t.X, L=t.L, A=t.A, wy=t.wy, out=o, out2=t.out, nights=n, inb=t.inb, inf=in_first_floor(t), share=t.share))
            finally: PM0[s] = old
        return out
    both('a day-old run', stale)

if __name__ == '__main__':
    runs(); J = {}
    cmd = _argv[1] if len(_argv) > 1 else 'main'
    {'main': main, 'grid': grid, 'gauntlet': gauntlet}[cmd](J)
    if '--json' in _argv: json.dump(J, open(_argv[_argv.index('--json') + 1], 'w'), indent=1, default=str)
