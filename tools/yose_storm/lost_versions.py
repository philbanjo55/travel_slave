#!/usr/bin/env python3
"""Gauntlet item: forecast versions that do not arrive. Three ways to count, big forecasts, many random losses.
  python3 lost_versions.py
 no      = a missing version counts as a no (watch.py since the 23 Dec audit fix)
 arrived = share over the versions that arrived, run used if 80% arrived (how every tested number was made)
 guard   = arrived, and the versions calling it must also be 8 in 10 of the full set (checker's middle design)"""
import sys, random
sys.argv = ['x', 'x']
import ab, chase as C
RR = {r.src: r for r in ab.runs()}; A = ab.BASE; day = C.day
full = {s: [t[0] for t in ab.sim(RR[s], A)] for s in ab.BIG}
def sim_guard(run, fr, seed):
    trips = []; busy = None; rng = random.Random(seed)
    for i in run.inits:
        n = len(run.M[i]); drop = set(rng.sample(range(n), int(round(fr * n)))); best = None
        for L in range(3, 7):
            X = i + L * day
            if busy and X <= busy + day: continue
            r = ab.share(run, i, L, A, drop)
            if r is None or r[1] < run.nver * 0.8 or r[0] + 1e-9 < 0.9 or r[0] * r[1] + 1e-9 < 0.8 * run.nver: continue
            if best is None or r[0] > best[0] + 1e-9: best = (r[0], L, X)
        if not best: continue
        o = ab.outcome(best[2], 2)
        if o is None: continue
        trips.append((best[2], best[1], o, i)); busy = best[2] + day
    return trips
print('big forecasts, complete data:', sum(len(v) for v in full.values()), 'GO trips')
print('lost | design | GO trips (mean of 40 random losses) | prizes | GO trips complete data would not have called')
for fr in (0.04, 0.1, 0.15, 0.2):
    for name in ('no', 'arrived', 'guard'):
        T = []; P = []; N = []
        for seed in range(1, 41):
            t = []
            for s in ab.BIG:
                x = sim_guard(RR[s], fr, seed) if name == 'guard' else ab.sim(RR[s], A, drop_frac=fr, seed=seed, lost_as_no=(name == 'no'))
                t += [(s, y) for y in x]
            T.append(len(t)); P.append(sum(y[2] == 'prize' for s, y in t)); N.append(sum(1 for s, y in t if not any(abs((y[0] - d).days) <= 1 for d in full[s])))
        m = lambda v: sum(v) / len(v)
        print(f'{int(fr * 100):3}% | {name:8} | {m(T):5.1f} | {m(P):5.1f} | {m(N):.2f}')
