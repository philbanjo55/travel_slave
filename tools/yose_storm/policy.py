#!/usr/bin/env python3
"""Trip simulator for the storm watch: book and bail on the forecast as issued, winter by winter, and count what
each trip got. Same definitions as chase.py.
  [TRIP=2] python3 policy.py <ecmwf|gefs|reforecast|both> [all|train|test] [--json out.json]
A policy = (share, need, earliest, latest, bail). Each morning, look at the 2-day trips whose first full day is
`latest`..`earliest` days ahead; if the share of versions calling a payoff day (with `need` inches) is >= `share` for
one of them and no trip is already booked, book the one with the highest share (the nearer one on a tie).
bail: two days before the trip's first day, cancel if the share (at 3 in) has fallen below `bail`; None = never.
A trip = arrive the evening before, 2 full days on site. Outcomes: prize (a payoff day while there), part (a clear day
with 1-3 in of new snow while there), day off (a payoff day the day before or after the trip), snow no view (3 in+ but
never clear while there), nothing."""
import sys, os, json, collections
argv = sys.argv[:]
import chase as C, tune as T, exam as E
day = C.day; TRIP = C.TRIP

def outcome(X):
    v = C.any_in(C.payoff, X, TRIP)
    if v: return 'prize'
    if v is None: return None
    if any(C.clear(X + k * day) and (C.fresh(X + k * day) or 0) >= 1 for k in range(TRIP)): return 'part'
    if any(C.payoff(X + k * day) for k in (-1, TRIP)): return 'day off'
    s = [C.fresh(X + k * day) for k in range(0, TRIP)]; s = [x for x in s if x is not None]
    return 'snow no view' if s and max(s) >= C.MIN_IN else 'nothing'

def run(B, inits, nver, share, need, earliest, latest, bail):
    """bail: the trip stays booked (and blocks other bookings) until the morning two days before its first day; only
    then is it kept or dropped (audit 1, 23 Dec 2026: the first version freed the calendar on the booking day)"""
    trips = []; cancelled = []; busy = None; held = None   # held = (check day, X, L, busy before)
    for i in inits:
        if held and i >= held[0]:
            i2, X, L, before = held; held = None
            r2 = T.frac(B[i2], 2, 1.0, C.MIN_IN) if i2 in B else None
            o = outcome(X)
            if r2 is not None and r2[0] + 1e-9 < bail:
                cancelled.append((X, L, o)); busy = before
            elif o is not None: trips.append((X, L, o))
        best = None
        for L in range(latest, earliest + 1):
            X = i + L * day
            if busy and X <= busy + day: continue
            r = T.frac(B[i], L, 1.0, need)
            if r is None or r[1] < nver * 0.8 or r[0] + 1e-9 < share: continue
            if best is None or r[0] > best[0] + 1e-9: best = (r[0], L, X)
        if not best: continue
        _, L, X = best
        if bail is not None and L > 2:
            held = (X - 2 * day, X, L, busy); busy = X + (TRIP - 1) * day; continue
        o = outcome(X)
        if o is None: continue
        trips.append((X, L, o)); busy = X + (TRIP - 1) * day
    if held:
        i2, X, L, before = held
        r2 = T.frac(B[i2], 2, 1.0, C.MIN_IN) if i2 in B else None
        o = outcome(X)
        if r2 is not None and r2[0] + 1e-9 < bail: cancelled.append((X, L, o))
        elif o is not None: trips.append((X, L, o))
    return trips, cancelled

def main():
    src = argv[1]; which = argv[2] if len(argv) > 2 else 'all'
    arg = dict(zip(argv[3::2], argv[4::2]))
    fit_on = (lambda i: C.wyear(i) % 2 == 1) if which != 'all' else (lambda i: True)
    if src == 'both':
        Be, se = E.scaled('ecmwf', fit_on); Bg, sg = E.scaled('gefs', fit_on)
        B = {i: {**{'e' + k: v for k, v in Be[i].items()}, **{'g' + k: v for k, v in Bg[i].items()}} for i in Be if i in Bg}
    else:
        B, s = E.scaled(src, fit_on)
    inits = sorted(i for i in B if C.usable(i) and (which == 'all' or (C.wyear(i) % 2 == 1) == (which == 'train')))
    nver = collections.Counter(len(B[i]) for i in inits).most_common(1)[0][0]
    wint = sorted({C.wyear(i) for i in inits}); W = len(wint)
    eps = T.episodes(inits)
    print(f'{src} {which}: winters {wint[0]}-{wint[-1]} ({W}), versions {nver}, trip {TRIP} days, payoff episodes {len(eps)} ({len(eps) / W:.1f} a winter)')
    shares = [0.6, 0.8, 1.0] if nver <= 6 else [0.5, 0.6, 0.7, 0.8, 0.9]
    rows = []
    print('share | need | book window (days ahead) | bail | trips a winter | prize % | part % | day off % | snow no view % | nothing % | cancelled a winter (would have been a prize %) | episodes got %')
    for need in (C.MIN_IN, 5.0):
        for share in shares:
            for earliest, latest in ((3, 2), (4, 3), (5, 3), (6, 3), (6, 4), (7, 5)):
                for bail in (None, 0.5):
                    trips, canc = run(B, inits, nver, share, need, earliest, latest, bail)
                    n = len(trips); c = collections.Counter(o for _, _, o in trips)
                    got = sum(1 for e in eps if any(X <= d <= X + (TRIP - 1) * day for X, _, o in trips for d in e))
                    cp = sum(1 for _, _, o in canc if o == 'prize')
                    lead = sum(L for _, L, _ in trips) / n if n else 0
                    rows.append(dict(share=share, need=need, earliest=earliest, latest=latest, bail=bail, trips=n, winters=W, mean_lead=lead,
                                     **{k: c.get(k, 0) for k in ('prize', 'part', 'day off', 'snow no view', 'nothing')}, cancelled=len(canc), cancelled_prize=cp, episodes=len(eps), got=got))
                    if n:
                        pc = lambda k: f'{100 * c.get(k, 0) / n:.0f}'
                        print(f' {share:.1f} | {need:.0f} | {latest}-{earliest} | {"-" if bail is None else bail} | {n / W:.1f} | {pc("prize")} | {pc("part")} | {pc("day off")} | {pc("snow no view")} | {pc("nothing")} | '
                              f'{len(canc) / W:.1f} ({100 * cp / len(canc) if canc else 0:.0f}) | {100 * got / len(eps):.0f}')
    if '--json' in arg: json.dump(dict(source=src, which=which, versions=nver, winters=wint, trip=TRIP, rows=rows), open(arg['--json'], 'w'))

if __name__ == '__main__':
    main()
