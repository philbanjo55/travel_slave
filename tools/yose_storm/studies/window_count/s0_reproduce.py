#!/usr/bin/env python3
"""Step 0: reproduce the stored results before any variant. Stops with exit code 1 if they do not match.
 (1) arrive.py's own trips() for A0 = 9 in 10, 3-8, 'last' and B = 6 in 10: must be 8 / 8 and 15 / 12 on the big sets.
 (2) this study's harness with the stored window (a=0, b=1) must give the SAME trips, trip for trip, on big and R5.
 (3) closures: B 9 of 15 with the park open (results/closures.txt)."""
import sys
import wclib as W
AR = W.AR; day = W.day
W.setup()
ok = True; J = {}
def same(a, b):
    ka = [(t['src'], t['i'], t['X'], t['A'], t['out'], t['nights']) for t in a]; kb = [(t['src'], t['i'], t['X'], t['A'], t['out'], t['nights']) for t in b]
    return ka == kb
for g, srcs in W.GROUPS:
    for name, sh, V, want in (('A0', 0.9, W.A0, (8, 8) if g == 'big' else None), ('B', 0.6, W.B, (15, 12) if g == 'big' else (38, 30))):
        ref = AR.trips(srcs, sh, (3, 8), 'last')
        mine, ung = W.run_variant(V, srcs)
        n, p = len(ref), sum(t['out'] == 'prize' for t in ref)
        t = W.tally(mine, srcs)
        line = f'{g:3} {name:2}: arrive.py {n} trips / {p} prizes | harness {t["trips"]} / {t["prize"]} | same trips: {same(ref, mine)} | park open {t["open"]} | ungraded {len(ung)}'
        if want and (n, p) != want: ok = False; line += f'   <-- stored result is {want}'
        if not same(ref, mine): ok = False; line += '   <-- harness differs'
        print(line); J[f'{g}|{name}'] = dict(arrive=(n, p), harness=t, same=same(ref, mine), ungraded=ung)
        if g == 'big':
            for x in sorted(mine, key=lambda x: x['i']):
                f = W.fmt_trip(x); print(f"      decided {f['decided']} ({f['count']}) fly {f['fly']} aimed {f['aimed_clear_day']} stay to {f['stay_to']} {f['out']} prize {f['prize_days']} open {f['prize_with_park_open']}")
tb = W.tally(W.run_variant(W.B, W.BIG)[0], W.BIG)
if tb['open'] != 9: ok = False; print('B with the park open is', tb['open'], 'stored 9')
pd = W.truth_prize_days(W.BIG); print('truth strict prize mornings, big period:', len(pd)); J['prize_days_big'] = [str(d) for d in pd]
pd5 = W.truth_prize_days(('reforecast',)); print('truth strict prize mornings, R5 period:', len(pd5)); J['prize_days_r5'] = len(pd5)
J['ok'] = ok; W.jdump(J, 'out_s0_reproduce.json')
print('REPRODUCED' if ok else 'NOT REPRODUCED'); sys.exit(0 if ok else 1)
