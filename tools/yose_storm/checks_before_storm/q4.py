"""Q4: cost of travelling on every get-ready spell (big forecasts), against GO only. Own sim on ab's fires()/outcome()."""
from common import *
import collections, random
W = {s: ab.winters_of(RR[s]) for s in ab.BIG}; WB = sum(W.values())
print('winters:', {k: round(v, 2) for k, v in W.items()}, 'big', round(WB, 2))
def show(lab, trips):
    c = collections.Counter(t[2] for t in trips); n = len(trips)
    lo, hi = wilson(c['prize'], n)
    print(f"  {lab:58s} trips {n:3d} ({n / WB:.1f} a winter) | strict prize {c['prize']:2d} ({100 * c['prize'] / n:.0f}%, {100*lo:.0f}-{100*hi:.0f}) = {c['prize'] / WB:.1f} a winter | nothing {c['nothing']} ({100 * c['nothing'] / n:.0f}%) | part {c['part']} day off {c['day off']} snow no view {c['snow no view']}")
    return c
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; m = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return m - h, m + h
def boot(tr, n=4000, seed=3):
    rng = random.Random(seed); by = collections.defaultdict(list)
    for t in tr: by[(t[4], C.wyear(t[0]))].append(t[2] == 'prize')
    for s in ab.BIG:
        for i in RR[s].inits: by.setdefault((s, C.wyear(i)), [])
    keys = sorted(by); out = []
    for _ in range(n):
        ks = [rng.choice(keys) for _ in keys]; v = [x for k in ks for x in by[k]]
        if v: out.append(sum(v) / len(v))
    out.sort(); return out[int(0.025 * len(out))], out[int(0.975 * len(out))]
res = {}
for lab, R in (('GO only (9 in 10), 2 days on site, book 2-7 ahead', GO), ('every get-ready (6 in 10), 2 days, book 2-7 ahead', RDY),
               ('GO only, book 3-6 ahead', dict(GO, win=(3, 6))), ('every get-ready, book 3-6 ahead', dict(RDY, win=(3, 6))),
               ('every get-ready, arrive a day early, 3 days', dict(RDY, early=1, grow=True)),
               ('every get-ready, 3 days from the forecast day', dict(RDY, trip=3)),
               ('GO only, arrive a day early, 3 days', dict(GO, early=1, grow=True))):
    tr = [(X, L, o, i, s) for s in ab.BIG for (X, L, o, i) in ab.sim(RR[s], R)]
    c = show(lab, tr); b = boot(tr); print(f'      resampling winters: strict prize rate {100*b[0]:.0f}-{100*b[1]:.0f}%')
    res[lab] = tr
# which get-ready trips are the GO storms
go = res['GO only (9 in 10), 2 days on site, book 2-7 ahead']; rd = res['every get-ready (6 in 10), 2 days, book 2-7 ahead']
def near(t, pool, tol=2): return [u for u in pool if u[4] == t[4] and abs((u[0] - t[0]).days) <= tol]
print('\nget-ready trips that are a GO storm (first day within 2 days of a GO trip):')
a = [t for t in rd if near(t, go)]; b = [t for t in rd if not near(t, go)]
show('  get-ready trip, GO followed', a); show('  get-ready trip, never a GO', b)
print('  GO storms with no get-ready trip near:', [str(t[0]) for t in go if not near(t, rd)])
print('  never-GO get-ready trips:', [(t[4], str(t[3]), t[1], str(t[0]), t[2]) for t in b])
print('  GO-storm get-ready trips with a different result from the GO trip:', [(str(t[3]), str(t[0]), t[2], [(str(u[3]), str(u[0]), u[2]) for u in near(t, go)]) for t in a if t[2] != near(t, go)[0][2]])
# flexible stay: travel at the get-ready morning's next day at the latest by storm, stay until the first strict prize day; cap N days on site
print('\nflexible stay on a get-ready: arrive the day after the alert (or 2 days before the forecast clear day if later), stay until the first strict prize day, at most N days on site')
def flex(R, cap, arrive='alert'):
    out = []
    for s in ab.BIG:
        run = RR[s]; busy = None
        for i in run.inits:
            best = None
            for L in range(2, 8):
                X = i + L * day
                s_ = ab.fires(run, i, L, R)
                if s_ is None: continue
                if best is None or s_ > best[0] + 1e-9: best = (s_, L, X)
            if not best: continue
            _, L, X = best
            a0 = i + day if arrive == 'alert' else max(i + day, X - 2 * day)
            if busy and a0 <= busy + day: continue
            pz = None; unk = False
            for k in range(cap):
                v = ab.TR['strict'].get(a0 + k * day)
                if v: pz = k; break
                if v is None: unk = True
            if pz is None and unk: continue
            stay = (pz + 1) if pz is not None else cap
            out.append((a0, L, 'prize' if pz is not None else 'no prize', i, s, stay)); busy = a0 + (stay - 1) * day
    return out
for lab, R in (('GO', GO), ('get-ready', RDY)):
    for arrive in ('alert', 'late'):
        for cap in (4, 6, 8):
            tr = flex(R, cap, arrive); n = len(tr); p = sum(t[2] == 'prize' for t in tr); days = sum(t[5] for t in tr)
            print(f"  {lab:9s} arrive {'day after alert' if arrive == 'alert' else '2 days before forecast clear day'} cap {cap}: trips {n} ({n / WB:.1f}/winter) prize {p} ({100 * p / n:.0f}%) no prize {n - p} | days on site {days} = {days / n:.1f} a trip, {days / WB:.0f} a winter, {days / max(1, p):.1f} per prize")
