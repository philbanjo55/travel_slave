#!/usr/bin/env python3
"""'Drive in late' fallback (LD), arrive.py-style. Plan: PREREG.md.
  python3 late.py main | sens | r5 [--json f]
Run with PYTHONDONTWRITEBYTECODE=1 ARRIVE_CACHE=<this folder>; reads the audit_src2 tree, writes nothing there."""
import sys, os, json, csv, collections, random, math
SRC = '/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
sys.path.insert(0, SRC)
_argv = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR
sys.argv = _argv
day = C.day; D = C.D
HEREDIR = os.path.dirname(os.path.abspath(__file__))

CLROWS = list(csv.DictReader(open(os.path.join(SRC, 'truth', 'closures.csv'))))
CL_ALL = [(D.fromisoformat(r['from']), D.fromisoformat(r['to']), r) for r in CLROWS]
def closed(d, guest=False):
    for a, b, r in CL_ALL:
        if a <= d <= b and not (guest and r['lodge_guests'].startswith('allowed')): return True
    return False
P = ab.TR['strict']

def base_rule(): return AR.rule(0.9, (3, 8))

def sim(run, share=0.9, lwin=(2, 5), fly=0, hold=False, base=True, late_only=True, need=5.0):
    """chronological: base FLY TOMORROW trips first (live rule 9 in 10, 3-8, last workable morning), LD beside it.
    fly: 0 = fly the day of the call, 1 = the day after. hold: fly the day before the clear day (the reviewer's version).
    Returns list of dict trips, kind 'base' or 'LD'."""
    trips = []; busy = None
    Rb = base_rule(); Rl = AR.rule(share, lwin, need)
    for i in run.inits:
        # ---- base
        best = None
        if base:
            for L in range(3, 9):
                X = i + L * day
                if busy and X <= busy + day: continue
                s = AR.fires(run, i, L, Rb)
                if s is None: continue
                sf = AR.fstart(run, i, L, 0.5)
                if sf is None: sf = L
                if not (sf == 2 and AR.fdry(run, i, 1, 0.5)): continue
                if best is None or s > best[0] + 1e-9: best = (s, L, X, 1, sf, 'base')
        if best is None:
            for L in range(lwin[0], lwin[1] + 1):
                X = i + L * day
                if busy and X <= busy + day: continue
                s = AR.fires(run, i, L, Rl)
                if s is None: continue
                sf = AR.fstart(run, i, L, 0.5)
                if sf is None: sf = L
                timing_ok = (sf == 2 and AR.fdry(run, i, 1, 0.5))
                if sf > 2 and late_only: continue          # storm 3+ days off: not LATE (a heads-up; the base rule's morning is still ahead)
                if timing_ok: continue                      # that is a FLY TOMORROW / POSSIBLE morning, not LATE
                A = (L - 1) if hold else fly
                if A > L: continue
                if best is None or s > best[0] + 1e-9: best = (s, L, X, A, sf, 'LD')
        if not best: continue
        s, L, X, A, sf, kind = best
        if trips and busy and i + A * day <= busy + day:
            # still there: the new call lengthens the stay (as arrive.simulate)
            p = trips[-1]; p['X'] = X; p['L'] = (X - p['i']).days; p['merged'] += 1; busy = X + day
            continue
        trips.append(dict(src=run.src, i=i, L=L, X=X, A=A, sf=sf, share=s, kind=kind, merged=0, wy=C.wyear(X)))
        busy = X + day
    out = []
    for t in trips:
        g = grade(t)
        if g is None: continue
        t.update(g); out.append(t)
    return out

def grade(t, cap=3, first_off=1):
    """on site from the drive-in day (travel day + first_off) through X+1, up to cap more days if no strict prize"""
    i, L, A = t['i'], t['L'], t['A']
    first = i + (A + first_off) * day; last = t['X'] + day
    n = (last - first).days + 1
    if n < 1: return None
    o = ab.outcome(first, n)
    if o is None: return None
    nn = n
    if o != 'prize':
        for extra in range(1, cap + 1):
            o2 = ab.outcome(first, n + extra)
            if o2 is None: break
            if o2 == 'prize': o = o2; nn = n + extra; break
        else: nn = n + cap
    stay = [first + k * day for k in range(nn)]
    pd = [d for d in stay if P.get(d)]
    fly = i + A * day
    return dict(out=o, days=nn, first=first, last=stay[-1], prize_days=pd, fly=fly,
                snow_fly=AR.fsnow(fly), snow_in=AR.fsnow(first), snow_before=sum(AR.fsnow(fly - k * day) for k in (1, 2, 3)),
                closed_in=closed(first), closed_any=[d for d in [fly] + stay if closed(d)],
                reach=[d for d in pd if not closed(d)], reach_guest=[d for d in pd if not closed(d, True)])

def tally(tr, W):
    n = len(tr); p = sum(t['out'] == 'prize' for t in tr)
    return dict(trips=n, per_w=round(n / W, 2), prize=p, prize_w=round(p / W, 2), miss=n - p, nothing=sum(t['out'] == 'nothing' for t in tr),
                closed_in=sum(t['closed_in'] for t in tr), closed_any=sum(bool(t['closed_any']) for t in tr),
                reach=sum(bool(t['reach']) for t in tr), reach_guest=sum(bool(t['reach_guest']) for t in tr),
                after_snow=sum((t['snow_fly'] >= 1 or t['snow_before'] >= 1) for t in tr),
                days=round(sum(t['days'] for t in tr) / n, 1) if n else 0)
def fmt(d):
    return (f"{d['trips']:3} trips ({d['per_w']:.2f}/w) | strict prize {d['prize']:3} ({d['prize_w']:.2f}/w) miss {d['miss']} nothing {d['nothing']} | "
            f"drive-in day shut {d['closed_in']}, any day shut {d['closed_any']} | prize with park open {d['reach']} (lodge guest {d['reach_guest']}) | "
            f"after snow had fallen {d['after_snow']} | days on site {d['days']}")
def line(t):
    return (f"  {t['kind']:4} call {t['i']} {t['src']} {t['share']:.0%} clear day +{t['L']} ({t['X']}) sf {t['sf']} | fly {t['fly']} | in {t['first']}..{t['last']} ({t['days']} d) | "
            f"{t['out']:12} {[str(d)[5:] for d in t['prize_days']]} | snow fly day {t['snow_fly']:.1f} in, drive-in day {t['snow_in']:.1f}, 3 d before {t['snow_before']:.1f} | "
            f"shut: drive-in {'YES' if t['closed_in'] else 'no'}, days {len(t['closed_any'])} | prize reachable {'yes' if t['reach'] else 'no'}")

def winters(srcs): return sum(len(AR.RUNS[s].inits) for s in srcs) / 151.0
def allws(srcs): return sorted({C.wyear(i) for s in srcs for i in AR.RUNS[s].inits})
def boot(tr, srcs, key=lambda t: t['out'] == 'prize', n=5000, seed=11):
    ws = allws(srcs); W = winters(srcs); rng = random.Random(seed)
    by = collections.defaultdict(lambda: [0, 0])
    for t in tr: by[t['wy']][0] += 1; by[t['wy']][1] += bool(key(t))
    rate = []; share = []
    for _ in range(n):
        pick = [rng.choice(ws) for _ in ws]
        a = sum(by[w][0] for w in pick); b = sum(by[w][1] for w in pick)
        rate.append(b / W); share.append(b / a if a else float('nan'))
    rate.sort(); sh = sorted(x for x in share if x == x)
    q = lambda v, f: v[min(len(v) - 1, int(f * len(v)))]
    return dict(rate=(round(q(rate, .05), 2), round(q(rate, .95), 2)), share=(round(q(sh, .05), 2), round(q(sh, .95), 2)))

def run_set(srcs, **kw):
    out = []
    for s in srcs: out += sim(AR.RUNS[s], **kw)
    return sorted(out, key=lambda t: t['i'])

def main(J):
    srcs = AR.BIG; W = winters(srcs)
    print(f'big forecasts (gefs11 2017-2020 + gefs 2020-): {W:.1f} winters; winters {allws(srcs)}')
    base = run_set(srcs, lwin=(9, 8))          # no LD: empty window
    print('\n== base alone (live FLY TOMORROW rule)'); print('  ' + fmt(tally(base, W)))
    for t in base: print(line(t))
    J['base'] = tally(base, W)
    for name, kw in (('S fly the day of the call, L 2-5', dict(fly=0)), ('N fly the day after the call, L 2-5', dict(fly=1))):
        tr = run_set(srcs, **kw); ld = [t for t in tr if t['kind'] == 'LD']; b2 = [t for t in tr if t['kind'] == 'base']
        print(f'\n== {name}')
        print('  base beside it: ' + fmt(tally(b2, W)))
        print('  LD trips:       ' + fmt(tally(ld, W)))
        bp = boot(ld, srcs); br = boot(ld, srcs, key=lambda t: bool(t['reach']))
        print(f"  winters resampled: LD strict prizes a winter {bp['rate'][0]}-{bp['rate'][1]}, prize share {bp['share'][0]:.0%}-{bp['share'][1]:.0%}; prize with park open a winter {br['rate'][0]}-{br['rate'][1]}, share {br['share'][0]:.0%}-{br['share'][1]:.0%}")
        byw = collections.Counter(t['wy'] for t in ld); pw = collections.Counter(t['wy'] for t in ld if t['out'] == 'prize')
        print('  per winter (trips/prizes): ' + ', '.join(f"{w}: {byw[w]}/{pw[w]}" for w in allws(srcs)))
        for t in tr: print(line(t))
        J[name[0]] = dict(ld=tally(ld, W), base=tally(b2, W), boot_prize=bp, boot_reach=br, trips=[{k: (str(v) if not isinstance(v, (int, float, bool, list)) else ([str(x) for x in v] if isinstance(v, list) else v)) for k, v in t.items()} for t in ld])

def sens(J):
    srcs = AR.BIG; W = winters(srcs)
    rows = [('S L 2-5 (primary)', dict(fly=0)), ('N L 2-5 (primary)', dict(fly=1)),
            ('S L 2-8', dict(fly=0, lwin=(2, 8))), ('N L 2-8', dict(fly=1, lwin=(2, 8))),
            ('S L 2-3', dict(fly=0, lwin=(2, 3))), ('N L 2-3', dict(fly=1, lwin=(2, 3))),
            ('hold: fly the day before the clear day, L 2-5', dict(hold=True)), ('hold, L 2-8', dict(hold=True, lwin=(2, 8))),
            ('S 8 in 10', dict(fly=0, share=0.8)), ('N 8 in 10', dict(fly=1, share=0.8)),
            ('S 6 in 10', dict(fly=0, share=0.6)), ('N 6 in 10', dict(fly=1, share=0.6)),
            ('S need 4 in', dict(fly=0, need=4.0)), ('S need 6 in', dict(fly=0, need=6.0)),
            ('S, storm 3+ days off allowed too (any 9 in 10 without the timing)', dict(fly=0, late_only=False))]
    for name, kw in rows:
        tr = run_set(srcs, **kw); ld = [t for t in tr if t['kind'] == 'LD']; b2 = [t for t in tr if t['kind'] == 'base']
        print(f'{name:48} LD: {fmt(tally(ld, W))}   [base {len(b2)}/{sum(t["out"] == "prize" for t in b2)}]'); J[name] = tally(ld, W)
    # the drive-in day not counted as a photo day (arrives too late in the day)
    for name, kw in (('S, drive-in day not a photo day', dict(fly=0)), ('N, drive-in day not a photo day', dict(fly=1))):
        tr = run_set(srcs, **kw); ld = []
        for t in tr:
            if t['kind'] != 'LD': continue
            g = grade(t, first_off=2)
            if g is None: continue
            t2 = dict(t); t2.update(g); ld.append(t2)
        print(f'{name:48} LD: {fmt(tally(ld, W))}'); J[name] = tally(ld, W)
    # no extension past clear day + 1
    for name, kw in (('S, leave after clear day + 1 (no extension)', dict(fly=0)), ('N, no extension', dict(fly=1))):
        tr = run_set(srcs, **kw); ld = []
        for t in tr:
            if t['kind'] != 'LD': continue
            t2 = dict(t); t2.update(grade(t, cap=0)); ld.append(t2)
        print(f'{name:48} LD: {fmt(tally(ld, W))}'); J[name] = tally(ld, W)

def r5(J):
    srcs = ('reforecast',); W = winters(srcs)
    print(f'5-version reforecast: {W:.1f} winters (no closure record before 2010: closure columns are a floor)')
    for name, kw in (('base alone', dict(lwin=(9, 8))), ('S L 2-5', dict(fly=0)), ('N L 2-5', dict(fly=1)), ('hold L 2-5', dict(hold=True)), ('S L 2-8', dict(fly=0, lwin=(2, 8)))):
        tr = run_set(srcs, **kw); ld = [t for t in tr if t['kind'] == 'LD']; b2 = [t for t in tr if t['kind'] == 'base']
        if name == 'base alone': print(f'{name:12} base: {fmt(tally(b2, W))}'); continue
        bp = boot(ld, srcs)
        print(f'{name:12} LD: {fmt(tally(ld, W))}  [base {len(b2)}/{sum(t["out"] == "prize" for t in b2)}] prize share range {bp["share"][0]:.0%}-{bp["share"][1]:.0%}, per winter {bp["rate"]}'); J[name] = tally(ld, W)
        if name in ('S L 2-5', 'N L 2-5'):
            c = collections.Counter(t['out'] for t in ld); print('     outcomes:', dict(c))
            for t in ld: print(line(t))

if __name__ == '__main__':
    AR.runs(); J = {}
    cmd = _argv[1] if len(_argv) > 1 else 'main'
    {'main': main, 'sens': sens, 'r5': r5}[cmd](J)
    if '--json' in _argv: json.dump(J, open(_argv[_argv.index('--json') + 1], 'w'), indent=1, default=str)
