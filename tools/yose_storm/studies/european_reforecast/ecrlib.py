"""European reforecast study library. Backtest only. The reading of a version, the count, the trigger, the travel timing, the
merge, the grading and the stay are the project's own (chase / ab / arrive, copied unchanged into proj/). New here: only how the
ecrefc files become (P, T) per version, the closure and camera look-ups, and look-up tables that make repeated runs quick
(checked equal to the originals in s2_main.py)."""
import sys, os, csv, json, pickle, collections, random
S = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.join(S, 'proj', 'tools', 'yose_storm')
os.environ['ARRIVE_CACHE'] = os.path.join(S, 'cache', 'arrive'); sys.dont_write_bytecode = True
sys.path.insert(0, PROJ); _a = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR
sys.argv = _a
import numpy as np
day = C.day; D = C.D; P = ab.TR['strict']; WIN = (3, 8); BIG = ('gefs11', 'gefs')
FIRST = D(1999, 11, 1)
OFF_R5 = (-0.87, -0.76, 0.06); OFF_WB2 = (-0.41, -0.15, 0.01); OFF_0 = (0., 0., 0.)

def raw():
    """{(cell, set, init): (P[10,40], T[10,11])}"""
    out = {}
    for y in range(2016, 2023): out.update(pickle.load(open(f'{S}/cache/ecr_{y}.pkl', 'rb')))
    return out
_RAW = None
def fc(cell='a', off=OFF_R5, shift=0.0, versions='newest'):
    """the project's forecast dict {init: {member: (P by hour, T by hour)}}. cell: 'a','b','c' or a list to average"""
    global _RAW
    if _RAW is None: _RAW = raw()
    cells = list(cell); by = collections.defaultdict(list)
    for (c, s, i) in _RAW:
        if c == cells[0]: by[i].append(s)
    F = {}
    for i, sets in by.items():
        sets = sorted(sets); use = sets[-1:] if versions == 'newest' else sets[:1] if versions == 'oldest' else sets
        mem = {}
        for s in use:
            p = np.mean([_RAW[(c, s, i)][0] for c in cells], 0); t = np.mean([_RAW[(c, s, i)][1] for c in cells], 0) + shift
            for m in range(10):
                T = {24 * k: float(t[m, k]) for k in range(11)}
                for k in range(10):
                    for j in (1, 2, 3): T[24 * k + 6 * j] = float(t[m, k] + (t[m, k + 1] - t[m, k]) * j / 4 + off[j - 1])
                mem[f'{s}_{m}'] = ({6 * (h + 1): float(p[m, h]) for h in range(40)}, T)
        F[C.pd(i)] = mem
    return F
def fit(F, half=None):
    """chase.fit_scale on the graded start days; half 'odd' / 'even' winters or None = all. Returns (scale, storm days, days)"""
    B = C.build(F); ii = sorted(i for i in B if i >= FIRST and C.usable(i) and (half is None or (C.wyear(i) % 2 == 1) == (half == 'odd')))
    return C.fit_scale(B, ii)
def make(F, scale, name='ecr', nver=10):
    ab.SCALE[name] = scale; ab.NVER[name] = nver
    orig = C.load_fc; C.load_fc = lambda s: F
    try: r = ab.load(name, scale)
    finally: C.load_fc = orig
    r.inits = [i for i in r.inits if i >= FIRST]
    AR.RUNS[name] = r; AR.PM0[name] = {i: [Pp.get(24) for Pp, T in mem.values()] for i, mem in F.items()}
    TAB.pop(name, None)
    return r
def stored(name):
    if name not in AR.RUNS: AR.RUNS[name], AR.PM0[name] = AR.load(name)
    return AR.RUNS[name]

# ---------------------------------------------------------------- look-up tables: per morning, versions x report day
TAB = {}
def table(name, R=None):
    """hit[i] = {L: (k, tot)} for the 2-day target, wet[i] = {n: share}: the project's own functions, stored"""
    if name in TAB: return TAB[name]
    run = AR.RUNS[name]; R = R or AR.rule(0.9, WIN); hit = {}; wet = {}
    for i in run.inits:
        h = {}
        for L in range(1, 10):
            r = ab.share(run, i, L, dict(R, trip=2 if L + 1 <= 9 else 1))
            h[L] = None if r is None else (int(round(r[0] * r[1])), r[1])
        hit[i] = h; wet[i] = {n: AR.wetshare(run, i, n) for n in range(0, 9)}
    TAB[name] = (hit, wet); return TAB[name]

def cell(name, i, L):
    """one forecast's reading on morning i for the target L days ahead, with its own travel timing; None = no run / not judged"""
    hit, wet = table(name)
    if i not in hit: return None
    c = hit[i].get(L); run = AR.RUNS[name]
    if c is None or c[1] < run.nver * 0.8: return None
    sf = fstart_t(wet[i], L); sf = L if sf is None else sf
    dry1 = wet[i][1] is not None and wet[i][1] + 1e-9 < 0.5
    return dict(L=L, k=c[0], tot=c[1], share=c[0] / c[1], sf=sf, dry1=dry1, ok=sf == 2 and dry1)
def fstart_t(w, L, thr=0.5):
    e = None
    for n in (L - 1, L - 2, L):
        if n < 0 or n > 8: continue
        if w[n] is not None and w[n] + 1e-9 >= thr: e = n; break
    if e is None: return None
    s = e
    while s - 1 >= 0 and w[s - 1] is not None and w[s - 1] + 1e-9 >= thr: s -= 1
    return s
def rows(name, i): return [r for r in (cell(name, i, L) for L in range(WIN[0], WIN[1] + 1)) if r]
def best(rr): return max(rr, key=lambda r: (r['share'], -r['L'])) if rr else None
def best_ok(name, i): return best([r for r in rows(name, i) if r['ok']])
def best_any(name, i): return best(rows(name, i))

# ---------------------------------------------------------------- closures, camera
CL = [(D.fromisoformat(r['from']), D.fromisoformat(r['to'])) for r in csv.DictReader(open(PROJ + '/truth/closures.csv'))]
def closed(d): return any(a <= d <= b for a, b in CL)
CAM = {D.fromisoformat(r['date']): r for r in csv.DictReader(open(PROJ + '/studies/camera_truth/merged_all.csv'))}
def lab(d):
    r = CAM.get(d)
    return None if r is None else r['prize'] if r['usable'] in ('yes', 'late') else 'nopic'
def fly(t): return t['i'] + t['A'] * day
def stay_days(t): return [t['i'] + (t['A'] + 1 + k) * day for k in range(t['nights'])]
def prize_days(t): return [d for d in stay_days(t) if P.get(d)]
def reach(t): return any(not closed(d) for d in prize_days(t))
def camera(t):
    v = [lab(d) for d in stay_days(t)]
    return 'yes' if 'yes' in v else 'no' if None not in v else 'unknown'
def period(w): return '2000-2006' if w <= 2006 else '2007-2015' if w <= 2015 else '2016-2022' if w <= 2022 else '2023+'

# ---------------------------------------------------------------- trips
def conv(t, ungr=None):
    o, n = AR.stay(t)
    return dict(src=t.src, i=t.i, X=t.X, L=t.L, A=t.A, wy=t.wy, out=o, out2=t.out, nights=n, inf=bool(AR.in_first_floor(t)), inb=bool(t.inb), share=round(t.share, 3), merged=t.merged)
def sim(name, share, need=5.0, inits=None, fast=True):
    """arrive.simulate, policy `last`. fast = the same functions fed from the tables. Returns (trips, mornings the truth cannot grade)"""
    run = AR.RUNS[name]; ung = []; og, of, os_, od = AR.grade, AR.fires, AR.fstart, AR.fdry
    def grade(i, L, A):
        r = og(i, L, A)
        if r[0] is None or r[1] is None: ung.append(str(i))
        return r
    AR.grade = grade
    if fast:
        hit, wet = table(name)
        import math
        bar = math.ceil(share * 5 - 1e-9) / 5 if run.nver <= 6 else share
        def fires(r_, i, L, R):
            c = hit[i].get(L)
            if c is None or c[1] < run.nver * 0.8: return None
            s = c[0] / c[1]; return s if s + 1e-9 >= bar else None
        AR.fires = fires; AR.fstart = lambda r_, i, L, thr=0.5: fstart_t(wet[i], L, thr)
        AR.fdry = lambda r_, i, n, thr=0.5: wet[i][n] is not None and wet[i][n] + 1e-9 < thr
    try: tr = [conv(t) for t in AR.simulate(run, AR.rule(share, WIN, need), 'last', inits=inits)]
    finally: AR.grade, AR.fires, AR.fstart, AR.fdry = og, of, os_, od
    return tr, sorted(set(ung))
def hypo(i, L, share=0.0, name='hypo'):
    """a trip flown on morning i for the target L days ahead, graded as a stored trip. None = the truth cannot grade it"""
    out, out2, inb, nostorm, adry, prevwet, st = AR.grade(i, L, 1)
    if out is None or out2 is None: return None
    return conv(AR.Trip(name, i, L, i + L * day, 1, 2, out, out2, inb, nostorm, adry, prevwet, st, L, C.wyear(i + L * day), share, 0))
def once(cands):
    """[(i, L, share)] in date order -> trips, flown only when not still on site from the one before"""
    out = []; busy = None
    for i, L, s in sorted(cands):
        t = hypo(i, L, s)
        if t is None or (busy is not None and fly(t) <= busy): continue
        out.append(t); busy = stay_days(t)[-1]
    return out
def tally(tr):
    n = len(tr); p = sum(t['out'] == 'prize' for t in tr); c11 = [t for t in tr if stay_days(t)[0] >= D(2010, 11, 1)]
    cam = collections.Counter(camera(t) for t in tr if stay_days(t)[0] >= D(2006, 11, 1))
    return dict(trips=n, prize=p, rate=round(p / n, 3) if n else None, nothing=sum(t['out'] == 'nothing' for t in tr), part=sum(t['out'] == 'part' for t in tr),
                other=sum(t['out'] in ('day off', 'snow no view') for t in tr), in_first=sum(t['inf'] for t in tr), days=round(sum(t['nights'] for t in tr) / n, 1) if n else None,
                open_of=len(c11), open_prize=sum(reach(t) for t in c11), cam_yes=cam['yes'], cam_no=cam['no'], cam_unknown=cam['unknown'])
def wilson(k, n, z=1.645):
    if not n: return None
    p = k / n; d = 1 + z * z / n; m = (p + z * z / 2 / n) / d; h = z * ((p * (1 - p) / n + z * z / 4 / n / n) ** .5) / d
    return [round(m - h, 2), round(m + h, 2)]
def snow_in(S, a, b):
    """inches in the reports of mornings a..b at station S, and how many reports are missing"""
    v = [C.snow1(S, a + k * day) for k in range((b - a).days + 1)]
    return round(sum(x or 0 for x in v), 1), sum(x is None for x in v)
def dump(o, f): json.dump(o, open(os.path.join(S, f), 'w'), indent=1, default=str)
