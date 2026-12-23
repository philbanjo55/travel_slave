#!/usr/bin/env python3
"""Trip simulator for the storm watch: book and bail on the forecast as issued, winter by winter, and count what
each trip got. Same definitions as chase.py.
  [TRIP=2] python3 policy.py <source> [train|test|all] [--json out.json]
A policy: on the morning that is `commit` days before a trip's first full day, book if the share of versions calling a
payoff day on the trip's days is >= `share`. Optional bail: `bail` days before, cancel if the share has dropped below
`keep`; with +move the trip is first re-timed to the best start from a day earlier to two days later. One trip at a time. A trip = `TRIP` full days on site (arrive the evening before).
Outcome of a trip: payoff (a clear day with 3 in+ of new snow while there), late/early (a payoff day within 2 days
outside the trip), storm but no clear day, small snow (1-3 in), bust (under 1 in)."""
import sys, os, json, collections
argv = sys.argv[:]
import chase as C
day = C.day; TRIP = C.TRIP

def outcome(X):
    v = C.any_in(C.payoff, X, TRIP)
    if v: return 'payoff'
    if v is None: return None
    near = [C.payoff(X + k * day) for k in (-2, -1, TRIP, TRIP + 1)]
    if any(near): return 'mistimed'
    s = [C.fresh(X + k * day) for k in range(-1, TRIP + 1)]; s = [x for x in s if x is not None]
    m = max(s) if s else 0
    return 'storm, no clear day' if m >= C.MIN_IN else 'small snow' if m >= 1 else 'bust'

def run(B, score, scale, nver, commit, share, bail=None, keep=None, kind='payoff', shift=False):
    trips = []; busy_until = None; cancelled = []
    for i in score:
        X = i + commit * day
        if busy_until and X <= busy_until: continue
        r = C.frac(B[i], commit, scale, kind)
        if r is None or r[1] < nver * 0.8 or r[0] + 1e-9 < share: continue
        if bail:
            i2 = X - bail * day
            r2 = C.frac(B[i2], bail, scale, kind) if i2 in B else None
            if shift and i2 in B:                    # re-time: the best start within a day earlier .. two days later
                best = (r2[0] if r2 else -1, 0)
                for sh in (-1, 1, 2):
                    r3 = C.frac(B[i2], bail + sh, scale, kind)
                    if r3 is not None and r3[0] > best[0] + 1e-9: best = (r3[0], sh)
                if best[0] >= 0: r2 = (best[0], 0); X0 = X; X = X + best[1] * day
            if r2 is not None and r2[0] + 1e-9 < keep:
                cancelled.append((X, outcome(X))); busy_until = X - day; continue
        o = outcome(X)
        if o is None: continue
        trips.append((X, o)); busy_until = X + (TRIP - 1) * day
    return trips, cancelled

def main():
    src = argv[1]; which = argv[2] if len(argv) > 2 else 'all'
    arg = dict(zip(argv[3::2], argv[4::2]))
    B = C.build(C.load_fc(src))
    allin = sorted(i for i in B if i.month in (11, 12, 1, 2, 3))
    def split(i, w): return w == 'all' or (C.wyear(i) % 2 == 1) == (w == 'train')
    train = [i for i in allin if split(i, 'train' if which != 'all' else 'all')]
    score = [i for i in allin if split(i, which)]
    scale = float(arg['--scale']) if '--scale' in arg else C.fit_scale(B, train)[0]
    nver = collections.Counter(len(B[i]) for i in score).most_common(1)[0][0]
    winters = sorted({C.wyear(i) for i in score}); W = len(winters)
    days = sorted({i + k * day for i in score for k in range(1, 9)})
    eps = []
    for d in (d for d in days if C.payoff(d)):
        if eps and (d - eps[-1][-1]).days <= 2: eps[-1].append(d)
        else: eps.append([d])
    print(f'{src} {which}: winters {winters[0]}-{winters[-1]} ({W}), versions {nver}, scale {scale}, trip {TRIP} days, payoff episodes {len(eps)} ({len(eps) / W:.1f} a winter)')
    grid = [0.6, 0.8, 1.0] if nver <= 6 else [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    rows = []
    print('commit days ahead | share needed | bail | trips a winter | payoff % | mistimed % | storm no clear % | small % | bust % | cancelled a winter (of them would have paid %) | episodes got %')
    for commit in (2, 3, 4, 5, 6, 7):
        for share in grid:
            for bail, keep, shift in ((None, None, False), (2, 0.6, False), (2, 0.6, True), (2, 0.8, True)):
                if bail and commit <= bail: continue
                trips, canc = run(B, score, scale, nver, commit, share, bail, keep, shift=shift)
                n = len(trips)
                c = collections.Counter(o for _, o in trips)
                got = sum(1 for e in eps if any(X <= d <= X + (TRIP - 1) * day for X, o in trips for d in e))
                cp = sum(1 for _, o in canc if o == 'payoff')
                row = dict(commit=commit, share=share, bail=bail, keep=keep, shift=shift, trips=n, per_winter=n / W, **{k: c.get(k, 0) for k in ('payoff', 'mistimed', 'storm, no clear day', 'small snow', 'bust')},
                           cancelled=len(canc), cancelled_paid=cp, episodes=len(eps), got=got)
                rows.append(row)
                if n:
                    pc = lambda k: f'{100 * c.get(k, 0) / n:.0f}'
                    print(f' {commit}d | {share:.1f} | {"-" if not bail else f"{bail}d<{keep:.1f}" + ("+move" if shift else "")} | {n / W:.1f} | {pc("payoff")} | {pc("mistimed")} | {pc("storm, no clear day")} | {pc("small snow")} | {pc("bust")} | '
                          f'{len(canc) / W:.1f} ({100 * cp / len(canc) if canc else 0:.0f}) | {100 * got / len(eps):.0f}')
    if '--json' in arg: json.dump(dict(source=src, which=which, scale=scale, versions=nver, winters=winters, trip=TRIP, rows=rows), open(arg['--json'], 'w'))

if __name__ == '__main__':
    main()
