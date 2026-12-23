#!/usr/bin/env python3
"""Park closures against the tested trips (found by a checker, 23 Dec 2026; dates checked on the web, truth/closures.csv;
the list holds the closures found, it is not a complete record).   python3 closures.py
A prize counts as reachable only if the park was open on the prize day.
LODGE_GUEST=1: closures in which guests with a room inside were allowed to stay do not count (Feb 2026)."""
import sys, os, csv
sys.argv = ['x', 'x']
import ab, chase as C, arrive as AR
day = C.day; here = os.path.dirname(os.path.abspath(__file__))
ROWS = list(csv.DictReader(open(os.path.join(here, 'truth', 'closures.csv'))))
CL = [(C.D.fromisoformat(r['from']), C.D.fromisoformat(r['to'])) for r in ROWS if not (os.environ.get('LODGE_GUEST') and r['lodge_guests'].startswith('allowed'))]
def closed(d): return any(a <= d <= b for a, b in CL)
P = ab.TR['strict']
def prize_days(first, n): return [first + k * day for k in range(n) if P.get(first + k * day)]
AR.runs()
print('== rule B (be in first), big forecasts')
n = ok = 0
for t in sorted(AR.get('big', AR.BIG, AR.B), key=lambda t: t['i']):
    first = t['i'] + (t['A'] + 1) * day; pd = prize_days(first, t['nights']); stay = [first + k * day for k in range(t['nights'])]
    shut = [d for d in [t['i'] + t['A'] * day] + stay if closed(d)]
    reach = [d for d in pd if not closed(d)]
    n += 1; ok += bool(reach)
    print(f"  fly {t['i'] + t['A'] * day} to {stay[-1]} | {t['out']:12} | prize days {[str(d) for d in pd]} | park closed on {len(shut)} of his days{' (incl. arrival day)' if closed(t['i'] + t['A'] * day) else ''} | reachable prize: {'yes' if reach else 'no'}")
print(f'  B: {n} trips, strict prize on paper {sum(t["out"] == "prize" for t in AR.get("big", AR.BIG, AR.B))}, with the park open on the prize day {ok}')
for name, r in (('A0 (9 in 10 under the travel rule)', AR.A0),):
    tr = AR.get('big', AR.BIG, r); k = 0
    for t in tr:
        first = t['i'] + (t['A'] + 1) * day; k += any(not closed(d) for d in prize_days(first, t['nights']))
    print(f'== {name}: {len(tr)} trips, prize on paper {sum(t["out"] == "prize" for t in tr)}, park open on the prize day {k}')
RR = {r.src: r for r in ab.runs()}; n = p = k = 0
for s in ab.BIG:
    for (X, L, o, i) in ab.sim(RR[s], dict(ab.BASE, win=(2, 7))):
        n += 1; p += o == 'prize'; k += any(not closed(d) for d in prize_days(X, 2))
print(f'== rule A, arrive on the storm\'s last day (the audit): {n} trips, prize on paper {p}, park open on the prize day {k}')
