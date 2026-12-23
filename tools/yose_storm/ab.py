#!/usr/bin/env python3
"""A/B harness for the storm watcher (plan and pass marks: docs/tests/yose_storm_ab_prereg.md).
A rule is a dict of knobs; `sim` books trips on the forecasts as issued and grades them on the strict prize.
  python3 ab.py base                 the baseline on every set, three prize readings (must match audit_table.py)
  python3 ab.py one  [--json f]      every knob, one at a time, against the baseline
  python3 ab.py grid [--json f]      the grid + leave-one-winter-out
Import: ab.SETS, ab.load(src), ab.sim(run, rule), ab.BASE."""
import sys, os, json, collections, random, itertools
argv = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C
day = C.day
SCALE = {'reforecast': 0.740, 'gefs': 0.725, 'gefs11': 1.348, 'ecmwf': 0.907}
NVER = {'reforecast': 5, 'gefs': 31, 'gefs11': 21, 'ecmwf': 50}     # ECMWF: 51 to May 2026, 50 since (as watch.NOMINAL)
BIG = ('gefs', 'gefs11')
BASE = dict(need=5.0, share=0.9, twice=False, dry_pm=0.3, dry_am=2.0, tmax=None, two=False, win=(3, 6), trip=2, early=0)

# ------------------------------------------------------------------ truth, three readings, computed once
def _truth():
    out = {}
    d0, d1 = C.D(1999, 10, 1), C.TRUTH_END + 12 * day
    days = [d0 + k * day for k in range((d1 - d0).days + 1)]
    for name, st, co in (('loose', False, False), ('strict', True, False), ('floor', True, True)):
        C.STRICT, C.CONS = st, co
        out[name] = {d: C.payoff(d) for d in days}
    C.STRICT = C.CONS = False
    out['clear'] = {d: C.clear(d) for d in days}; out['fresh'] = {d: C.fresh(d) for d in days}
    return out
TR = _truth()

def outcome(X, trip, reading='strict'):
    P = TR[reading]; v = [P.get(X + k * day) for k in range(trip)]
    if any(x for x in v if x): return 'prize'
    if any(x is None for x in v): return None
    if any(TR['clear'].get(X + k * day) and (TR['fresh'].get(X + k * day) or 0) >= 1 for k in range(trip)): return 'part'
    if any(P.get(X + k * day) for k in (-1, trip)): return 'day off'
    s = [TR['fresh'].get(X + k * day) for k in range(trip)]; s = [x for x in s if x is not None]
    return 'snow no view' if s and max(s) >= C.MIN_IN else 'nothing'

# ------------------------------------------------------------------ forecasts: per start day, per version, per report day
class Run:
    __slots__ = ('src', 'M', 'inits', 'nver')
def load(src, scale=None):
    F = C.load_fc(src); sc = SCALE[src] if scale is None else scale
    r = Run(); r.src = src; r.nver = NVER[src]; r.M = {}
    for init, mem in F.items():
        L = []
        for P, T in mem.values():
            snow = {}; am = {}; pm = {}; tw = {}
            for n in range(1, 10):
                s = 0.0; ok = True; wsum = 0.0; tsum = 0.0
                for h in (n * 24, n * 24 + 6, n * 24 + 12, n * 24 + 18):
                    p = P.get(h); t = C.t_at(T, h)
                    if p is None or t is None: ok = False; break
                    s += p / 25.4 * C.ratio(t - 273.15); wsum += p; tsum += p * (t - 273.15)
                if ok:
                    snow[n] = s * sc; tw[n] = (tsum, wsum)
                a, b = P.get(n * 24 + 18), P.get(n * 24 + 24)
                if a is not None and b is not None: am[n] = a; pm[n] = b
            L.append((snow, am, pm, tw))
        r.M[init] = L
    r.inits = sorted(i for i in r.M if C.usable(i))
    return r

def hit(m, j, R):
    snow, am, pm, tw = m
    a = snow.get(j)
    if a is None: return None
    b = snow.get(j - 1); c = snow.get(j - 2)
    if (b is None and j > 1) or (c is None and j > 2): return None
    b = b or 0.0; c = c or 0.0
    if j not in am: return None
    if not (am[j] <= R['dry_am'] and pm[j] <= R['dry_pm']): return False
    if (a + b) < 0.1: return False
    if ((a + b) if R['two'] else (a + b + c)) < R['need']: return False
    if R['tmax'] is not None:
        ts = tw[j][0] + (tw[j - 1][0] if j - 1 in tw else 0); ws = tw[j][1] + (tw[j - 1][1] if j - 1 in tw else 0)
        if ws > 0 and ts / ws > R['tmax']: return False
    return True

def share(run, i, n, R, drop=None):
    """(share, versions counted) for a trip whose first day is n days after start day i"""
    k = tot = 0
    for idx, m in enumerate(run.M[i]):
        if drop is not None and idx in drop: continue
        h = False; ok = True
        for j in range(n, n + R['trip']):
            x = hit(m, j, R)
            if x is None: ok = False; break
            h = h or x
        if not ok: continue
        tot += 1; k += h
    return (k / tot, tot) if tot else None

def need_share(run, R):
    s = R['share']
    if run.nver <= 6: return {0.6: 0.6, 0.7: 0.8, 0.8: 0.8, 0.9: 1.0, 1.0: 1.0}[s]     # 5 versions: 0.9 means all 5
    return s

def fires(run, i, n, R, drop=None, lost_as_no=False):
    r = share(run, i, n, R, drop)
    if r is None or r[1] < run.nver * 0.8: return None
    s = r[0] if not lost_as_no else r[0] * r[1] / max(r[1], run.nver)
    if s + 1e-9 < need_share(run, R): return None
    if R['twice']:
        j = i - day
        if j not in run.M: return None
        q = share(run, j, n + 1, R)
        if q is None or q[1] < run.nver * 0.8 or q[0] + 1e-9 < need_share(run, R) - 0.1: return None
    return s

def sim(run, R, inits=None, reading='strict', stale=0, drop_frac=0.0, lost_as_no=False, seed=1):
    """trips = [(first day there, days ahead when booked, outcome, start day)]. stale: read a run that many days old."""
    trips = []; busy = None; lo, hi = R['win']; rng = random.Random(seed)
    for i in (run.inits if inits is None else inits):
        src_i = i - stale * day
        if src_i not in run.M: continue
        drop = None
        if drop_frac: drop = set(rng.sample(range(len(run.M[src_i])), int(round(drop_frac * len(run.M[src_i])))))
        best = None
        for L in range(lo, hi + 1):
            X = i + L * day
            if busy and X - R['early'] * day <= busy + day: continue
            s = fires(run, src_i, L + stale, R, drop, lost_as_no)
            if s is None: continue
            if best is None or s > best[0] + 1e-9: best = (s, L, X)
        if not best: continue
        _, L, X = best
        X0 = X - R['early'] * day; stay = R['trip'] + R['early'] if R.get('grow') else R['trip']
        o = outcome(X0, stay, reading)
        if o is None: continue
        trips.append((X0, L, o, i)); busy = X0 + (stay - 1) * day
    return trips

def tally(trips, winters):
    c = collections.Counter(o for _, _, o, _ in trips); n = len(trips)
    return dict(trips=n, per_winter=round(n / winters, 2) if winters else None, prize=c['prize'], good=c['prize'] + c['part'], nothing=c['nothing'],
                day_off=c['day off'], no_view=c['snow no view'], prize_pct=round(100 * c['prize'] / n) if n else None,
                prizes_per_winter=round(c['prize'] / winters, 2) if winters else None)

def winters_of(run, inits=None):
    """winter-equivalents: Nov-Mar start days / 151"""
    return len(run.inits if inits is None else inits) / 151.0

RUNS = {}
def runs(names=('reforecast', 'gefs', 'gefs11')):
    for s in names:
        if s not in RUNS: RUNS[s] = load(s)
    return [RUNS[s] for s in names]

def evaluate(R, inits_by=None, reading='strict'):
    """per set and pooled (R5, Big) tallies; inits_by = {src: [start days]} to restrict"""
    out = {}
    for run in runs():
        ii = None if inits_by is None else inits_by[run.src]
        out[run.src] = dict(tally(sim(run, R, ii, reading), winters_of(run, ii)), trips_list=sim(run, R, ii, reading))
    b = [t for s in BIG for t in out[s]['trips_list']]; wb = sum(winters_of(RUNS[s], None if inits_by is None else inits_by[s]) for s in BIG)
    out['big'] = dict(tally(b, wb), trips_list=b)
    return out

def score(ev):
    r5, big = ev['reforecast'], ev['big']
    if not r5['trips'] or not big['trips'] or r5['per_winter'] < 1.2 or big['per_winter'] < 1.0: return None
    return ((r5['prize'] / r5['trips'] + big['prize'] / big['trips']) / 2, r5['trips'] + big['trips'])

def strip(ev): return {k: {a: b for a, b in v.items() if a != 'trips_list'} for k, v in ev.items()}

def main():
    cmd = argv[1] if len(argv) > 1 else 'base'
    if cmd == 'one':
        rows = one()
        if '--json' in argv: json.dump(rows, open(argv[argv.index('--json') + 1], 'w'), indent=1)
    if cmd == 'grid':
        out, res = grid()
        if '--json' in argv: json.dump(out, open(argv[argv.index('--json') + 1], 'w'), indent=1)
    if cmd == 'base':
        for run in runs(('reforecast', 'gefs', 'gefs11', 'ecmwf')):
            w = winters_of(run)
            print(run.src, f'{w:.1f} winters', {rd: {k: v for k, v in tally(sim(run, BASE, reading=rd), w).items() if k in ('trips', 'prize', 'good', 'nothing', 'per_winter')} for rd in ('loose', 'strict', 'floor')})
VARIANTS = [('need 4 in', dict(need=4.0)), ('need 6 in', dict(need=6.0)), ('need 7 in', dict(need=7.0)), ('need 8 in', dict(need=8.0)),
            ('share 8 in 10 (4 of 5)', dict(share=0.8)), ('share 10 in 10', dict(share=1.0)), ('said twice', dict(twice=True)),
            ('dry afternoon 0.1 mm', dict(dry_pm=0.1)), ('dry afternoon 1.0 mm', dict(dry_pm=1.0)), ('dry morning 0.5 mm', dict(dry_am=0.5)),
            ('cold guard +1 C', dict(tmax=1.0)), ('cold guard 0 C', dict(tmax=0.0)), ('cold guard -1 C', dict(tmax=-1.0)),
            ('two-report amount', dict(two=True)),
            ('window 2-4', dict(win=(2, 4))), ('window 3-5', dict(win=(3, 5))), ('window 4-7', dict(win=(4, 7))), ('window 2-7', dict(win=(2, 7))),
            ('trip 3 days', dict(trip=3)), ('arrive a day earlier, 2 days', dict(early=1)), ('arrive a day earlier, 3 days', dict(early=1, grow=True))]

def boot(evA, evB, keys, n=4000, seed=7):
    """resample winters: (mean difference in strict prize rate B - A, share of resamples where B > A, where B >= A)"""
    rng = random.Random(seed)
    def by_w(ev):
        d = collections.defaultdict(lambda: [0, 0])
        for k in keys:
            for X, L, o, i in ev[k]['trips_list']: d[C.wyear(X)][0] += 1; d[C.wyear(X)][1] += o == 'prize'
        return d
    a, b = by_w(evA), by_w(evB); W = sorted(set(a) | set(b)); gt = ge = 0; diffs = []
    for _ in range(n):
        s = [rng.choice(W) for _ in W]
        na = sum(a[w][0] for w in s); pa = sum(a[w][1] for w in s); nb = sum(b[w][0] for w in s); pb = sum(b[w][1] for w in s)
        if not na or not nb: continue
        d = pb / nb - pa / na; diffs.append(d); gt += d > 1e-9; ge += d > -1e-9
    return round(100 * sum(diffs) / len(diffs), 1), round(gt / len(diffs), 2), round(ge / len(diffs), 2)

def one():
    A = evaluate(BASE); rows = []
    def line(name, ev, bt=None):
        r, b = ev['reforecast'], ev['big']
        return dict(name=name, r5=strip({'x': r})['x'], big=strip({'x': b})['x'], gefs=strip({'x': ev['gefs']})['x'], gefs11=strip({'x': ev['gefs11']})['x'], boot=bt)
    rows.append(line('A: the live rule', A))
    for name, ch in VARIANTS:
        ev = evaluate(dict(BASE, **ch))
        rows.append(line(name, ev, boot(A, ev, ('reforecast', 'gefs', 'gefs11'))))
    print('variant | R5: trips, strict prize %, good %, nothing | Big: trips, strict prize %, good %, nothing | strict prizes a winter R5 / Big | vs A pooled: points, P(better), P(not worse)')
    for r in rows:
        a, b = r['r5'], r['big']
        f = lambda x: f"{x['trips']:3} {x['prize_pct'] if x['prize_pct'] is not None else '-':>3}% {round(100 * x['good'] / x['trips']) if x['trips'] else '-':>3}% {x['nothing']}"
        print(f"{r['name']:30} | {f(a)} | {f(b)} | {a['prizes_per_winter']} / {b['prizes_per_winter']} | {r['boot'] if r['boot'] else ''}")
    return rows

GRID = dict(need=[5.0, 6.0, 7.0], two=[False, True], win=[(2, 4), (3, 6), (2, 7), (4, 7)], stay=['2', '3early', '3'],
            twice=[False, True], share=[0.8, 0.9, 1.0], tmax=[None, 1.0])
def grid_rules():
    for need, two, win, stay, twice, share, tmax in itertools.product(*[GRID[k] for k in ('need', 'two', 'win', 'stay', 'twice', 'share', 'tmax')]):
        R = dict(BASE, need=need, two=two, win=win, twice=twice, share=share, tmax=tmax)
        if stay == '3early': R.update(early=1, grow=True)
        if stay == '3': R.update(trip=3)
        yield (need, two, win, stay, twice, share, tmax), R

def grid():
    """every rule once on all winters; then leave one winter out: pick on the rest, grade on the one left out"""
    rr = runs(); W = {r.src: collections.Counter(C.wyear(i) for i in r.inits) for r in rr}
    allw = sorted({w for r in rr for w in W[r.src]})
    res = {}
    for key, R in grid_rules():
        res[key] = {r.src: [(C.wyear(X), o) for X, L, o, i in sim(r, R)] for r in rr}
    def sc(key, skip=None):
        t = res[key]
        def part(srcs):
            tr = [o for s_ in srcs for w, o in t[s_] if w != skip]
            wn = sum(n for s_ in srcs for w, n in W[s_].items() if w != skip) / 151.0
            return tr, wn
        r5, w5 = part(('reforecast',)); bg, wb = part(BIG)
        if not r5 or not bg or len(r5) / w5 < 1.2 or len(bg) / wb < 1.0: return None
        return ((sum(o == 'prize' for o in r5) / len(r5) + sum(o == 'prize' for o in bg) / len(bg)) / 2, len(r5) + len(bg))
    out = {}
    for cls, stays in (('2-day stay', ('2',)), ('3-day stay', ('3early', '3')), ('any', ('2', '3early', '3'))):
        keys = [k for k in res if k[3] in stays]
        full = sorted(((sc(k), k) for k in keys if sc(k)), reverse=True)
        cv = {s_: [] for s_ in ('reforecast', 'gefs', 'gefs11')}; picks = collections.Counter()
        for w in allw:
            cand = [(sc(k, w), k) for k in keys]; cand = [c for c in cand if c[0]]
            if not cand: continue
            best = max(cand)[1]; picks[best] += 1
            for s_ in cv: cv[s_] += [o for ww, o in res[best][s_] if ww == w]
        def tl(v): return dict(trips=len(v), prize=sum(o == 'prize' for o in v), good=sum(o in ('prize', 'part') for o in v), nothing=sum(o == 'nothing' for o in v))
        out[cls] = dict(best_in_sample=[dict(rule=list(map(str, k)), score=round(100 * s_[0], 1), trips=s_[1], r5=tl([o for w, o in res[k]['reforecast']]), big=tl([o for b in BIG for w, o in res[k][b]])) for s_, k in full[:12]],
                        cv=dict(r5=tl(cv['reforecast']), big=tl(cv['gefs'] + cv['gefs11']), picks=[(list(map(str, k)), n) for k, n in picks.most_common(6)]),
                        rules=len(keys), eligible=len(full))
        print('==', cls, f'{len(keys)} rules, {len(full)} meet the trips-a-winter floor')
        print('  best on all winters (need, two-report, window, stay, twice, share, cold guard): score, R5 prize/trips, Big prize/trips')
        for s_, k in full[:8]:
            a = tl([o for w, o in res[k]['reforecast']]); b = tl([o for bb in BIG for w, o in res[k][bb]])
            print('   ', k, round(100 * s_[0], 1), f"R5 {a['prize']}/{a['trips']} nothing {a['nothing']}", f"Big {b['prize']}/{b['trips']} nothing {b['nothing']}")
        c = out[cls]['cv']
        print('  leave one winter out:', f"R5 {c['r5']['prize']}/{c['r5']['trips']} ({100 * c['r5']['prize'] / max(1, c['r5']['trips']):.0f}%) nothing {c['r5']['nothing']}", f"| Big {c['big']['prize']}/{c['big']['trips']} ({100 * c['big']['prize'] / max(1, c['big']['trips']):.0f}%) nothing {c['big']['nothing']}", '| picked:', c['picks'][:3])
    return out, res

if __name__ == '__main__':
    main()
