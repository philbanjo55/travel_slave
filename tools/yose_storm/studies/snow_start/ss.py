#!/usr/bin/env python3
"""Snow-start timing library (investigation, 24 Dec 2026). Read-only use of the audited source.
Plan and pass marks: PLAN_prereg.md in this folder."""
import sys, os, csv, collections, random
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = '/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
os.environ['ARRIVE_CACHE'] = HERE
sys.dont_write_bytecode = True
sys.path.insert(0, SRC)
_a = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR
sys.argv = _a
day = C.day
BIG = ('gefs', 'gefs11')
GROUPS = (('big', BIG), ('R5', ('reforecast',)))

def setup(ecmwf=False):
    AR.runs()
    if ecmwf and 'ecmwf' not in AR.RUNS: AR.RUNS['ecmwf'], AR.PM0['ecmwf'] = AR.load('ecmwf')
    return AR.RUNS

# ------------------------------------------------------------- forecast readings
def sshare(run, i, n, a):
    """share of versions with a in+ of snow for day n (the report of the morning of day n+1)"""
    k = tot = 0
    for (snow, am, pm, tw) in run.M[i]:
        s = snow.get(n + 1)
        if s is None: continue
        tot += 1; k += s + 1e-9 >= a
    return k / tot if tot else None
def S(run, i, n, a, q):
    w = sshare(run, i, n, a)
    return None if w is None else w + 1e-9 >= q
def W(run, i, n, thr=0.5):
    w = AR.wetshare(run, i, n)
    return None if w is None else w + 1e-9 >= thr
def start(fn, L):
    """the live storm_start search with any day test fn(n) -> True / False / None"""
    e = None
    for n in (L - 1, L - 2, L):
        if n < 0 or n > 8: continue
        if fn(n): e = n; break
    if e is None: return L
    while e - 1 >= 0:
        if not fn(e - 1): break
        e -= 1
    return e
def present_ok(run, i, L):
    sf = start(lambda n: W(run, i, n), L)
    return sf == 2 and W(run, i, 1) is False, sf
def snow_ok(run, i, L, a=1.0, q=0.5, form='S0'):
    f = lambda n: S(run, i, n, a, q)
    sf = start(f, L)
    ok = sf == 2 and f(1) is False
    if ok and form in ('S0', 'S-dry'): ok = f(0) is False
    if ok and form == 'S-dry': ok = W(run, i, 1) is False
    return ok, sf

# ------------------------------------------------------------- the simulator (arrive.simulate, 'last', timing pluggable)
def simulate(run, share, mode, a=1.0, q=0.5, form='S0', win=(3, 8), need=5.0, inits=None):
    """mode: 'P' present timing, 'S' snow timing alone, 'E' either. Returns arrive-style trip dicts + which timing fired."""
    R = AR.rule(share, win, need)
    trips = []; busy = None; lo, hi = win
    for i in (run.inits if inits is None else inits):
        best = None
        for L in range(lo, hi + 1):
            X = i + L * day
            if busy and X <= busy + day: continue
            s = AR.fires(run, i, L, R)
            if s is None: continue
            p, sfp = present_ok(run, i, L) if mode in ('P', 'E') else (False, None)
            sn, sfs = snow_ok(run, i, L, a, q, form) if mode in ('S', 'E') else (False, None)
            if not (p or sn): continue
            if best is None or s > best[0] + 1e-9: best = (s, L, X, 1, sfp, sfs, 'both' if p and sn else 'present' if p else 'snow')
        if not best: continue
        s, L, X, A, sfp, sfs, by = best
        if trips and busy and i + A * day <= busy + day:
            p = trips[-1]; L2 = (X - p['i']).days
            out = AR.grade(p['i'], L2, p['A'])[0]; o2 = ab.outcome(X, 2)
            if out is None or o2 is None: continue
            p.update(L=L2, X=X, merged=p['merged'] + 1); busy = X + day
            continue
        out, out2, inb, nostorm, adry, prevwet, st = AR.grade(i, L, A)
        if out is None or out2 is None: continue
        trips.append(dict(src=run.src, i=i, L=L, L0=L, X=X, A=A, wy=C.wyear(X), share=s, by=by, sfp=sfp, sfs=sfs, inb=inb, merged=0, st=st))
        busy = X + day
    for t in trips:
        T = AR.Trip(t['src'], t['i'], t['L'], t['X'], t['A'], None, None, None, t['inb'], None, None, None, t['st'], t['L'] + 1 - t['A'], t['wy'], t['share'], t['merged'])
        o, n = AR.stay(T)
        a_ = t['i'] + t['A'] * day
        first = a_ + day
        t.update(out=o, nights=n, inf=AR.in_first_floor(T), fly=a_, snow_fly=AR.fsnow(a_), snow_before=AR.fsnow(a_ - day),
                 snow_3before=sum(AR.fsnow(a_ - k * day) for k in (1, 2, 3)), rain_fly=(C.ERA.get(a_) or (None,) * 4)[3],
                 prize_days=[first + k * day for k in range(n) if ab.TR['strict'].get(first + k * day)], last=first + (n - 1) * day)
        t['open'] = any(not closed(d) for d in t['prize_days'])
    return trips

CL = [(C.D.fromisoformat(r['from']), C.D.fromisoformat(r['to'])) for r in csv.DictReader(open(os.path.join(SRC, 'truth', 'closures.csv')))]
def closed(d): return any(a <= d <= b for a, b in CL)

def trips(srcs, share, mode, **kw):
    out = []
    for s in srcs: out += simulate(AR.RUNS[s], share, mode, **kw)
    return sorted(out, key=lambda t: t['i'])
def winters(srcs): return sum(len(AR.RUNS[s].inits) for s in srcs) / 151.0
def wlist(srcs): return sorted({C.wyear(i) for s in srcs for i in AR.RUNS[s].inits})
def tally(tr, Wn):
    n = len(tr); p = sum(t['out'] == 'prize' for t in tr)
    return dict(trips=n, per_w=round(n / Wn, 2), prize=p, miss=n - p, nothing=sum(t['out'] == 'nothing' for t in tr), open=sum(t['open'] for t in tr),
                in_first=sum(t['inf'] for t in tr), snow_fly_1in=sum(t['snow_fly'] >= 1 for t in tr), snow_before_1in=sum(t['snow_before'] >= 1 for t in tr),
                nights=round(sum(t['nights'] for t in tr) / n, 1) if n else 0)
def fmt(d):
    return (f"{d['trips']:3} trips ({d['per_w']:.2f}/w) | prize {d['prize']:3} | miss {d['miss']:2} (nothing {d['nothing']}) | prize with park open {d['open']:3} | "
            f"in before 1st inch {d['in_first']:3} | 1 in+ on travel day {d['snow_fly_1in']}, day before {d['snow_before_1in']} | nights {d['nights']}")
def line(t):
    return (f"decided {t['i']} ({t['src']}, {t['share']:.0%}) clear day +{t['L']} {t['X']} | fly {t['fly']} | by {t['by']:7} (present start {t['sfp']}, snow start {t['sfs']}) | "
            f"{t['out']:12} {[str(d)[5:] for d in t['prize_days']]} | park open on prize day {'yes' if t['open'] else 'no' if t['prize_days'] else '-'} | nights {t['nights']} | "
            f"floor snow: travel day {t['snow_fly']:.1f} in, day before {t['snow_before']:.1f}, 3 days before {t['snow_3before']:.1f}; daytime precip travel day {t['rain_fly']} mm | in first {'yes' if t['inf'] else 'NO'}")
def key(t): return (t['src'], t['i'])
def diff(base, new):
    kb = {key(t): t for t in base}; kn = {key(t): t for t in new}
    # a trip is "the same" if decided within 2 days for a clear day within 2 days
    def match(t, pool):
        for u in pool.values():
            if u['src'] == t['src'] and abs((u['X'] - t['X']).days) <= 2 and abs((u['i'] - t['i']).days) <= 6: return u
        return None
    added = [t for t in new if match(t, kb) is None]
    lost = [t for t in base if match(t, kn) is None]
    moved = [(match(t, kb), t) for t in new if match(t, kb) is not None and key(match(t, kb)) != key(t)]
    return added, lost, moved
def by_w(tr):
    d = collections.defaultdict(lambda: [0, 0])
    for t in tr: d[t['wy']][0] += 1; d[t['wy']][1] += t['out'] == 'prize'
    return d
def boot(srcs, ta, tb, n=5000, seed=7):
    """whole winters resampled: tb against ta. P(prizes >=), P(prizes >), P(misses <=), mean and 90% range of the differences a winter"""
    a, b = by_w(ta), by_w(tb); ws = wlist(srcs); rng = random.Random(seed); Wn = winters(srcs)
    dp = []; dm = []
    for _ in range(n):
        pick = [rng.choice(ws) for _ in ws]
        pa = sum(a[w][1] for w in pick); pb = sum(b[w][1] for w in pick); ma = sum(a[w][0] - a[w][1] for w in pick); mb = sum(b[w][0] - b[w][1] for w in pick)
        dp.append((pb - pa) / Wn); dm.append((mb - ma) / Wn)
    sp, sm = sorted(dp), sorted(dm)
    return dict(p_prize_ge=round(sum(x >= 0 for x in dp) / n, 3), p_prize_gt=round(sum(x > 0 for x in dp) / n, 3), p_miss_le=round(sum(x <= 0 for x in dm) / n, 3),
                d_prize=round(sum(dp) / n, 3), d_prize_90=(round(sp[int(.05 * n)], 2), round(sp[int(.95 * n)], 2)),
                d_miss=round(sum(dm) / n, 3), d_miss_90=(round(sm[int(.05 * n)], 2), round(sm[int(.95 * n)], 2)))
