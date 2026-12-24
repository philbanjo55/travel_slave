#!/usr/bin/env python3
"""Step 1: reproduce before anything new. Exit code 1 (and nothing else is run) if any of these fails.
 (1) station truth: strong (9 in 10, 3-8) 8 trips / 8 strict prizes; lower bar (6 in 10) 15 / 12; with the park open 7 and 9
 (2) the harness gives arrive.py's own trips, trip for trip, on the big sets and on the 5-version set
 (3) camera: strong 7 of 8 trips with a shot morning, lower bar 13 of 15; reforecast 5-of-5 2 of 2, lower 21 of 25
     (stays from 1 Jan 2007) -- and the same trips, day for day, as camera_truth/trips.csv
 (4) storms: 128, 115 seen, 71 with a shot morning; winters 2017-2026: 40 (26 of 5 in+); strong stays cover 7, lower bar 13
     (and 7 / 13 of the 26)"""
import sys, csv, os
import crlib as L
AR, W, day = L.AR, L.W, L.day
L.setup()
ok = True; J = {}
def chk(name, got, want):
    global ok
    good = got == want; ok = ok and good
    print(f"  {'ok ' if good else 'BAD'} {name}: {got}" + ('' if good else f'   <-- expected {want}')); J[name] = dict(got=got, want=want, ok=good)
def same(a, b):
    ka = [(t['src'], t['i'], t['X'], t['A'], t['out'], t['nights']) for t in sorted(a, key=lambda t: t['i'])]
    kb = [(t['src'], t['i'], t['X'], t['A'], t['out'], t['nights']) for t in sorted(b, key=lambda t: t['i'])]
    return ka == kb
T = list(csv.DictReader(open(os.path.join(L.CT, 'trips.csv'))))
def stored(rule): return sorted((t['decision'], t['first_day'], t['last_day'], t['outcome']) for t in T if t['rule'] == rule)
def mine(tr): return sorted((str(t['i']), str(L.stay_days(t)[0]), str(L.stay_days(t)[-1]), t['out']) for t in tr)
print('== station truth and the harness')
RES = {}
for g, srcs in (('big', L.BIG), ('R5', ('reforecast',))):
    for name, sh in (('strong', 0.9), ('lower', 0.6)):
        ref = AR.trips(srcs, sh, (3, 8), 'last'); tr, ung = L.run_cell(srcs, sh, (3, 8), 5.0)
        RES[(g, name)] = tr
        chk(f'{g} {name}: harness = arrive.py trip for trip', same(ref, tr), True)
        n, p = len(tr), sum(t['out'] == 'prize' for t in tr)
        if g == 'big':
            chk(f'big {name}: trips / strict prizes', (n, p), (8, 8) if name == 'strong' else (15, 12))
            chk(f'big {name}: prize with the park open', sum(W.reachable(t) for t in tr), 7 if name == 'strong' else 9)
        else:
            chk(f'R5 {name}: trips / strict prizes', (n, p), (5, 5) if name == 'strong' else (38, 30))
print('== camera')
for name, rule, want in (('strong', 'A0_live', (7, 8)), ('lower', 'B', (13, 15))):
    tr = RES[('big', name)]
    chk(f'big {name}: same stays as camera_truth/trips.csv ({rule})', mine(tr) == stored(rule), True)
    c = [L.cam_trip(t) for t in tr]
    chk(f'big {name}: trips with a shot morning / trips', (sum(x['grade'] == 'yes' for x in c), len(tr)), want)
    chk(f'big {name}: stay days not in the camera file', sum(len(x['missing']) for x in c), 0)
for name, rule, want in (('strong', 'A0_R5', (2, 2)), ('lower', 'B_R5', (21, 25))):
    tr = [t for t in RES[('R5', name)] if L.first_day(t) >= L.D(2007, 1, 1)]
    chk(f'R5 {name}: same stays as camera_truth/trips.csv ({rule})', mine(tr) == stored(rule), True)
    c = [L.cam_trip(t) for t in tr]
    chk(f'R5 {name}, stays from 2007: trips with a shot morning / trips', (sum(x['grade'] == 'yes' for x in c), len(tr)), want)
print('== storms')
S = L.STORMS
chk('storms / seen by the valley camera / with a shot morning', (len(S), sum(bool(s['seen']) for s in S), sum(bool(s['yes']) for s in S if s['seen'])), (128, 115, 71))
era = L.shot_storms(2017, 2026)
chk('winters 2017-2026: shot storms / of 5 in+', (len(era), sum(s['tot'] >= 5 for s in era)), (40, 26))
for name, want in (('strong', (7, 7)), ('lower', (13, 13))):
    t = L.tally(RES[('big', name)], L.winters(L.BIG), 2017, 2026)
    chk(f'big {name}: shot storms inside a stay (of 40) / of the 26 of 5 in+', (t['shot_storms_covered'], t['shot_storms_5in_covered']), want)
print('== the strong and lower-bar trips by camera')
for name in ('strong', 'lower'):
    print(' ', name)
    for t in RES[('big', name)]:
        r = L.trip_row(t)
        print(f"    decided {r['decided']} ({r['share']:.0%}) fly {r['fly']} aimed {r['aimed_clear_day']} stay to {r['stay_to']} | station {r['station']:12} | camera {r['camera']:3} shot {[d[5:] for d in r['shot_mornings']]} {'' if r['camera'] == 'yes' else '| ' + r['why_no_shot']}")
J = {k: v for k, v in J.items()}; J['ok'] = ok
L.jdump(J, 'results_s0_reproduce.json')
print('REPRODUCED' if ok else 'NOT REPRODUCED'); sys.exit(0 if ok else 1)
