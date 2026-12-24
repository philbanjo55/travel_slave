#!/usr/bin/env python3
"""Step 0: reproduce the stored results before any variant. Exit code 1 (and nothing else is run) if they do not match.
 (1) arrive.py's own trips(): strong (9 in 10, clear day 3-8 ahead, 'last') must be 8 trips / 8 strict prizes and
     B (6 in 10) 15 / 12 on the big forecasts; 5-version set 5 / 5 and 38 / 30.
 (2) this folder's simulator with the stored timing 'P' must give the SAME trips, trip for trip (start day, clear day,
     travel day, outcome, days), on both sets, for the windows 3-8 and 2-8.
 (3) with the park open: strong 7, B 9 (results/closures.txt, window_count).
 (4) the forecast day classes (watch.day_kind re-stated here) must give the earlier study's table of what fell on a
     day forecast as dry / rain only / dusting / real snow (snow_start, out_t13_rainonly.txt)."""
import sys, collections
import rtlib as RT
AR, C, W, day = RT.AR, RT.C, RT.W, RT.day
RT.setup()
ok = True; J = {}
def keyof(t): return (t['src'], t['i'], t['X'], t['A'], t['out'], t['nights'])
WANT = {('big', 0.9, (3, 8)): (8, 8), ('big', 0.6, (3, 8)): (15, 12), ('R5', 0.9, (3, 8)): (5, 5), ('R5', 0.6, (3, 8)): (38, 30)}
for g, srcs in RT.GROUPS:
    for sh in (0.9, 0.6):
        for win in ((3, 8), (2, 8)):
            ref = sorted(AR.trips(srcs, sh, win, 'last'), key=lambda t: t['i'])
            mine, ung = RT.run_policy('P', sh, win, srcs)
            n, p = len(ref), sum(t['out'] == 'prize' for t in ref)
            same = [keyof(t) for t in ref] == [keyof(t) for t in mine]
            opn = sum(RT.road(t)['prize_with_park_open'] for t in mine)
            line = f'{g:3} {sh} {win}: arrive.py {n} trips / {p} prizes | this harness {len(mine)} / {sum(t["out"] == "prize" for t in mine)} | same trips: {same} | park open {opn} | ungraded {len(ung)}'
            want = WANT.get((g, sh, win))
            if want and (n, p) != want: ok = False; line += f'   <-- stored result is {want}'
            if not same: ok = False; line += '   <-- harness differs'
            print(line); J[f'{g}|{sh}|{win}'] = dict(arrive=(n, p), mine=(len(mine), sum(t['out'] == 'prize' for t in mine)), same=same, park_open=opn, ungraded=ung)
            if g == 'big' and win == (3, 8):
                if opn != {0.9: 7, 0.6: 9}[sh]: ok = False; print('   <-- park-open count differs from the stored', {0.9: 7, 0.6: 9}[sh])
                for t in mine:
                    print(f"      decided {t['i']} ({t['k']} of {t['tot']}) fly {RT.fly(t)} aimed {t['X']} stay to {RT.stay_days(t)[-1]} {t['out']} prize {[str(d) for d in RT.prize_days(t)]}")
# (4) the day classes against the earlier table: {set: {class: (days, days with 1 in+)}}
EARLIER = dict(gefs={'dry': (677, 0), 'rain': (37, 0), 'dusting': (109, 5), 'real snow': (80, 54)},
               gefs11={'dry': (393, 2), 'rain': (18, 0), 'dusting': (76, 9), 'real snow': (56, 27)},
               reforecast={'dry': (2096, 9), 'rain': (153, 0), 'dusting': (408, 36), 'real snow': (293, 157)})
J['day_classes'] = {}
for src in ('gefs', 'gefs11', 'reforecast'):
    run = AR.RUNS[src]; T = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0])
    for i in run.inits:
        k = RT.kind(run, i, 1); s = C.snow(i + 2 * day)
        if k is None or s is None: continue
        T[k][0] += 1; T[k][1] += s >= 1.0; T[k][2] += s >= 0.1; T[k][3] = max(T[k][3], s); T[k][4] += s >= RT.REAL_IN
    got = {k: (v[0], v[1]) for k, v in T.items()}
    m = got == EARLIER[src]
    if not m: ok = False
    print(f'{src:10} forecast for tomorrow -> days, days with 1 in+ on the floor: ' + ' | '.join(f'{k} {v[0]}, {v[1]} (most {v[3]:.1f} in)' for k, v in sorted(T.items())) + f' | matches the earlier table: {m}')
    print(f'{"":10} the same with a report of exactly 1 in (stored as 25 mm = 0.98 in) counted as 1 in+: ' + ' | '.join(f'{k} {v[4]} of {v[0]}' for k, v in sorted(T.items())))
    J['day_classes'][src] = {k: dict(days=v[0], with_1in=v[1], with_1in_incl_exact=v[4], any_snow=v[2], most_in=v[3]) for k, v in T.items()}
J['ok'] = ok; RT.jdump(J, 'out_s0_reproduce.json')
print('REPRODUCED' if ok else 'NOT REPRODUCED'); sys.exit(0 if ok else 1)
