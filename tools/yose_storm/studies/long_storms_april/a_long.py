#!/usr/bin/env python3
"""A. Long-storm rule (plan and pass marks: PLAN.md, written first).
  python3 a_long.py [--json out.json]
Reads the stored forecasts through the test harness (arrive.py / ab.py / chase.py, read-only)."""
import sys, os, json, math, csv, random, collections, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'audit_src2', 'tools', 'yose_storm')
os.environ.setdefault('ARRIVE_CACHE', os.path.join(HERE, 'cache'))
os.makedirs(os.environ['ARRIVE_CACHE'], exist_ok=True)
sys.dont_write_bytecode = True
sys.path.insert(0, SRC)
_argv = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR
sys.argv = _argv
day = C.day; D = C.D
P = ab.TR['strict']
CL = [(D.fromisoformat(r['from']), D.fromisoformat(r['to']), r['lodge_guests']) for r in csv.DictReader(open(os.path.join(SRC, 'truth', 'closures.csv')))]
def closed(d, guest=False): return any(a <= d <= b and not (guest and g.startswith('allowed')) for a, b, g in CL)

# ------------------------------------------------------------------ forecast reading
def spell(run, i, N, K):
    """(share of versions with N in+ in the reports of D+2 .. D+K+1, versions counted, middle version's spell snow)"""
    k = tot = 0; vals = []
    for snow, am, pm, tw in run.M[i]:
        v = [snow.get(n) for n in range(2, K + 2)]
        if None in v: continue
        s = sum(v); tot += 1; k += s + 1e-9 >= N; vals.append(s)
    if not tot: return None
    vals.sort()
    return k / tot, tot, vals[len(vals) // 2]
def need(run, share):
    return math.ceil(share * 5 - 1e-9) / 5 if run.nver <= 6 else share
def long_at(run, i, N, K, entry, share=0.9):
    r = spell(run, i, N, K)
    if r is None or r[1] < run.nver * 0.8 or r[0] + 1e-9 < need(run, share): return None
    if not AR.fdry(run, i, 1): return None
    if entry == 'E1':
        w = AR.wetshare(run, i, 2)
        if w is None or w + 1e-9 < 0.5: return None
    return r
STRONG = AR.rule(0.9, (3, 8))
def strong_at(run, i):
    """the present strong call on morning i (no 'busy' test): (share, L) or None"""
    best = None
    for L in range(3, 9):
        s = AR.fires(run, i, L, STRONG)
        if s is None: continue
        sf = AR.fstart(run, i, L); sf = L if sf is None else sf
        if sf != 2 or not AR.fdry(run, i, 1): continue
        if best is None or s > best[0] + 1e-9: best = (s, L)
    return best

# ------------------------------------------------------------------ truth helpers
def prizes(first, n): return [first + k * day for k in range(n) if P.get(first + k * day)]
def unknown(first, n): return any(P.get(first + k * day) is None for k in range(n))
def lull_entry(a):
    """1 in+ of floor snow fell in the unbroken wet days right before the travel day"""
    k = 1
    while k < 10 and AR.wet_t(a - k * day):
        if AR.fsnow(a - k * day) >= 1.0: return True
        k += 1
    return False
def mk(src, i, kind, first, last, M, share, med):
    """a trip record: on site first..last (S1 end), the M-day window for S2"""
    a = i + day; n = (last - first).days + 1
    pz = prizes(first, n); pzM = prizes(first, M)
    out = 'prize' if pz else (None if unknown(first, n) else ab.outcome(first, n))
    site = [first + k * day for k in range(n)]
    return dict(src=src, i=i, kind=kind, fly=a, first=first, last=last, wy=C.wyear(i), out=out, prize_days=pz, prize_days_M=pzM,
                to_first=((pz[0] - first).days + 1) if pz else None, days=n, travel_snow=AR.fsnow(a), lull=lull_entry(a), travel_wet=AR.wet_t(a),
                closed_days=sum(closed(d) for d in [a] + site), closed_arrival=closed(a), reach=[d for d in pz if not closed(d)], reach_guest=[d for d in pz if not closed(d, True)],
                share=share, med=med)

def long_trip(run, i, r, M, stay):
    first = i + 2 * day
    pz = prizes(first, M)
    last = first + (M - 1) * day if (stay == 'S2' or not pz) else min(pz[0] + day, first + (M - 1) * day)
    return mk(run.src, i, 'long', first, last, M, r[0], r[2])
def strong_trip(run, i, s, L):
    """as arrive: on site D+2 .. the aimed clear day + 1; with no prize yet, up to 3 more days"""
    first = i + 2 * day; n = L                      # days D+2 .. D+L+1
    if not prizes(first, n):
        for extra in (1, 2, 3):
            if P.get(first + (n + extra - 1) * day): n += extra; break
        else: n += 3
    return mk(run.src, i, 'strong', first, first + (n - 1) * day, n, s, None)

def simulate(run, rule=None, with_strong=False, stay='S1'):
    """rule = (N, K, M, entry[, share]) or None. One traveller: a trip can start only on a morning after he has left."""
    trips = []; end = None
    for i in run.inits:
        if end is not None and i <= end: continue          # still on site this morning (or leaves today)
        t = None
        if with_strong:
            s = strong_at(run, i)
            if s: t = strong_trip(run, i, *s)
        if t is None and rule is not None:
            r = long_at(run, i, rule[0], rule[1], rule[3], rule[4] if len(rule) > 4 else 0.9)
            if r: t = long_trip(run, i, r, rule[2], stay)
        if t is None: continue
        if t['out'] is None: t['out'] = 'unknown'
        trips.append(t); end = t['last']
    return trips

# ------------------------------------------------------------------ tallies
GROUPS = (('big', ('gefs', 'gefs11')), ('R5', ('reforecast',)))
def W(srcs): return sum(len(AR.RUNS[s].inits) for s in srcs) / 151.0
def winters(srcs): return sorted({C.wyear(i) for s in srcs for i in AR.RUNS[s].inits})
_T = {}
def get(srcs, rule, with_strong=False, stay='S1'):
    k = (srcs, rule, with_strong, stay)
    if k not in _T: _T[k] = [t for s in srcs for t in simulate(AR.RUNS[s], rule, with_strong, stay) if t['out'] != 'unknown']
    return _T[k]
def tally(tr, w):
    n = len(tr); p = [t for t in tr if t['out'] == 'prize']
    tf = sorted(t['to_first'] for t in p)
    return dict(trips=n, per_w=round(n / w, 2), prize=len(p), empty=n - len(p), nothing=sum(t['out'] == 'nothing' for t in tr),
                prize_open=sum(bool(t['reach']) for t in tr), prize_guest=sum(bool(t['reach_guest']) for t in tr), closed_stays=sum(t['closed_days'] > 0 for t in tr),
                in_first=sum(t['travel_snow'] < 1.0 for t in tr), lull=sum(t['lull'] for t in tr),
                days_to_first_med=tf[len(tf) // 2] if tf else None, days_to_first_max=tf[-1] if tf else None,
                days_mean=round(sum(t['days'] for t in tr) / n, 1) if n else None,
                prizes_M=sum(len(t['prize_days_M']) for t in tr))
def fmt(d):
    if not d['trips']: return '  0 trips'
    return (f"{d['trips']:3} trips ({d['per_w']:.1f}/w) prize {d['prize']:2} empty {d['empty']:2} (nothing {d['nothing']}) | park open on prize day {d['prize_open']:2} (lodge guest {d['prize_guest']}) closed during stay {d['closed_stays']} | "
            f"travel day <1 in {d['in_first']}/{d['trips']}, lull entries {d['lull']} | first prize day {d['days_to_first_med']} (max {d['days_to_first_max']}), days on site {d['days_mean']}")
def show(t):
    pz = ', '.join(x.strftime('%d %b') for x in t['prize_days']) or '-'
    more = [x for x in t['prize_days_M'] if x not in t['prize_days']]
    return (f"    {t['kind']:6} decided {t['i']} ({t['src']}, {t['share']:.0%}" + (f", middle {t['med']:.0f} in" if t['med'] is not None else '') + f") fly {t['fly'].strftime('%d %b')} "
            f"(travel-day snow {t['travel_snow']:.1f} in{', LULL: snow before it' if t['lull'] else ''}) on site {t['first'].strftime('%d %b')}-{t['last'].strftime('%d %b')} ({t['days']} d) | "
            f"{t['out']}: {pz}" + (f" (day {t['to_first']})" if t['to_first'] else '') + (f" | more if he stays: {', '.join(x.strftime('%d %b') for x in more)}" if more else '')
            + (f" | PARK CLOSED {t['closed_days']} of his days{' incl. arrival' if t['closed_arrival'] else ''}; prize with park open: {'yes' if t['reach'] else 'no'}" if t['closed_days'] else ''))

GRID = [(N, K, M, e) for N in (8.0, 12.0, 16.0) for K in (5, 7) for M in (7, 10, 14) for e in ('E1', 'E2')]
EXTRA = [(5.0, K, M, e) for K in (5, 7) for M in (7, 10, 14) for e in ('E1', 'E2')] + \
        [(N, K, 10, e, sh) for N in (8.0, 12.0, 16.0) for K in (5, 7) for e in ('E1', 'E2') for sh in (0.6, 0.8)]

def by_w(tr, key=lambda t: t['out'] == 'prize'):
    d = collections.defaultdict(lambda: [0, 0])
    for t in tr: d[t['wy']][0] += 1; d[t['wy']][1] += bool(key(t))
    return d
def lowo(srcs, c=1.0, with_strong=False, grid=GRID):
    ws = winters(srcs); held = []; picks = collections.Counter()
    bw = {r: by_w(get(srcs, r, with_strong)) for r in grid}
    for w in ws:
        best = None
        for r in grid:
            sc = sum(p - c * (n - p) for ww, (n, p) in bw[r].items() if ww != w)
            if best is None or sc > best[0] + 1e-9: best = (sc, r)
        picks[best[1]] += 1; held += [t for t in get(srcs, best[1], with_strong) if t['wy'] == w]
    return held, picks
def boot(srcs, tr, n=5000, seed=7):
    """resample whole winters: 90% range of the prize share and of trips a winter"""
    b = by_w(tr); ws = winters(srcs); rng = random.Random(seed); sh = []; pw = []
    for _ in range(n):
        pick = [rng.choice(ws) for _ in ws]; t = sum(b[w][0] for w in pick); p = sum(b[w][1] for w in pick)
        pw.append(p / len(ws));
        if t: sh.append(p / t)
    sh.sort(); pw.sort()
    q = lambda v, f: v[int(f * (len(v) - 1))] if v else float('nan')
    return dict(share_lo=round(q(sh, .05), 2), share_hi=round(q(sh, .95), 2), prize_w_lo=round(q(pw, .05), 2), prize_w_hi=round(q(pw, .95), 2))
def boot_diff(srcs, a, b, n=5000, seed=7):
    A = by_w(a); B = by_w(b); ws = winters(srcs); rng = random.Random(seed); dif = []
    for _ in range(n):
        pick = [rng.choice(ws) for _ in ws]
        dif.append((sum(B[w][1] for w in pick) - sum(A[w][1] for w in pick)) / len(ws))
    dif.sort()
    return dict(p_more=round(sum(x > 1e-9 for x in dif) / n, 3), mean=round(sum(dif) / n, 2), lo=round(dif[int(.05 * n)], 2), hi=round(dif[int(.95 * n)], 2))
def rn(r): return f"N {r[0]:.0f} in, K {r[1]} d, M {r[2]} d, {r[3]}" + (f", share {r[4]}" if len(r) > 4 else '')
def new_vs_strong(tr, strong):
    """long-rule trips that no strong-call trip covers: no shared prize day and no overlap of the stays"""
    out = []
    for t in tr:
        hit = False
        for s in strong:
            if s['src'] != t['src'] and not (s['src'] in ('gefs', 'gefs11') and t['src'] in ('gefs', 'gefs11')): continue
            if set(t['prize_days_M']) & set(s['prize_days_M']) or not (t['last'] < s['fly'] or s['last'] < t['fly']): hit = True
        if not hit: out.append(t)
    return out

def main():
    AR.runs(); J = {}
    for g, srcs in GROUPS:
        w = W(srcs); print(f'\n================ {g}: {w:.1f} winters ({", ".join(srcs)}), winters {winters(srcs)[0]}-{winters(srcs)[-1]}')
        strong = get(srcs, None, True)
        d = tally(strong, w); print(f'  the present strong call alone:        {fmt(d)}'); J[f'{g}|strong'] = d
        for t in strong: print(show(t))
        print('  --- the grid, long rule alone (S1: leave the day after the first prize; no prize: leave after M days)')
        for r in GRID:
            tr = get(srcs, r); d = tally(tr, w); nw = new_vs_strong(tr, strong); d['new'] = len(nw); d['new_prize'] = sum(t['out'] == 'prize' for t in nw)
            s2 = get(srcs, r, False, 'S2'); d['S2_trips'] = len(s2); d['S2_prizes'] = sum(len(t['prize_days_M']) for t in s2); d['S2_trips_with_prize'] = sum(bool(t['prize_days_M']) for t in s2)
            J[f'{g}|{rn(r)}'] = d
            print(f"  {rn(r):28} {fmt(d)} | new vs strong {d['new']} (prize {d['new_prize']}) | staying the full M: {d['S2_trips']} trips, {d['S2_trips_with_prize']} with a prize, {d['S2_prizes']} prize days")
        print('  --- union: one traveller, the strong call first, the long rule on the other mornings')
        for r in GRID:
            u = get(srcs, r, True); d = tally(u, w); bd = boot_diff(srcs, strong, u); J[f'{g}|union|{rn(r)}'] = dict(d, boot=bd)
            print(f"  {rn(r):28} {fmt(d)} | vs strong alone: +{d['prize'] - J[f'{g}|strong']['prize']} trips with a prize, more in {bd['p_more']:.0%} of winter resamples ({bd['lo']} to {bd['hi']} a winter)")
        print('  --- exploratory (outside the grid, not eligible)')
        for r in EXTRA:
            tr = get(srcs, r); d = tally(tr, w); nw = new_vs_strong(tr, strong); J[f'{g}|extra|{rn(r)}'] = d
            print(f"  {rn(r):40} {fmt(d)} | new vs strong {len(nw)} (prize {sum(t['out'] == 'prize' for t in nw)})")
        print('  --- leave one winter out (pick on the other winters by trips-with-prize minus c x empty trips)')
        for c in (0.5, 1.0, 2.0):
            held, picks = lowo(srcs, c); d = tally(held, w); bt = boot(srcs, held); nw = new_vs_strong(held, strong)
            print(f"  long rule alone, c={c}: {fmt(d)} | prize share range {bt['share_lo']:.0%}-{bt['share_hi']:.0%} | new vs strong {len(nw)} (prize {sum(t['out'] == 'prize' for t in nw)})")
            print(f"      picked: {[(rn(r), n) for r, n in picks.most_common(4)]}")
            J[f'{g}|lowo|{c}'] = dict(d, boot=bt, picks=[(rn(r), n) for r, n in picks.most_common(6)], new=len(nw))
            if c == 1.0:
                for t in sorted(held, key=lambda t: t['i']): print(show(t))
            heldu, picksu = lowo(srcs, c, True); du = tally(heldu, w); bd = boot_diff(srcs, strong, heldu)
            print(f"  union, c={c}:           {fmt(du)} | vs strong alone: {du['prize'] - J[f'{g}|strong']['prize']:+d} trips with a prize ({(du['prize'] - J[f'{g}|strong']['prize']) / w:+.2f} a winter), more in {bd['p_more']:.0%} of resamples ({bd['lo']} to {bd['hi']})")
            print(f"      picked: {[(rn(r), n) for r, n in picksu.most_common(4)]}")
            J[f'{g}|lowo_union|{c}'] = dict(du, boot=bd, picks=[(rn(r), n) for r, n in picksu.most_common(6)])
            if c == 1.0:
                for t in sorted(heldu, key=lambda t: t['i']): print(show(t))
    if '--json' in _argv: json.dump(J, open(_argv[_argv.index('--json') + 1], 'w'), indent=1, default=str)

if __name__ == '__main__':
    main()
