#!/usr/bin/env python3
"""Step 1: every timing variant, both bars (9 in 10, 6 in 10; on the 5-version set 5 of 5 and 3 of 5 as arrive.fires
maps them), target day 3-8 and 2-8 days ahead, on the big forecasts (gefs + gefs11, winters 2017-2026) and on the
5-version reforecast (2000-2019). Runs s0 first and stops if the stored results do not reproduce.
Writes results_variants.json (every trip of every variant, with forecast, truth, camera and road facts) and prints
one line per variant."""
import sys, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
r = subprocess.run([sys.executable, os.path.join(HERE, 's0_reproduce.py')], capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
if r.returncode != 0 or 'REPRODUCED' not in r.stdout.splitlines()[-1] or 'NOT' in r.stdout.splitlines()[-1]:
    print(r.stdout[-2000:], r.stderr[-2000:]); print('STOP: the stored results did not reproduce'); sys.exit(1)
print('step 0: stored results reproduced (8 / 8, 15 / 12; 5 / 5, 38 / 30; day classes)')
import rtlib as RT
RT.setup()
BARS = (0.9, 0.6); WINS = ((3, 8), (2, 8))
OUT = dict(policies=dict(RT.POLICIES), runs={})
for g, srcs in RT.GROUPS:
    big = g == 'big'
    strong, _ = RT.run_policy('P', 0.9, (3, 8), srcs)
    b, _ = RT.run_policy('P', 0.6, (3, 8), srcs)
    for sh in BARS:
        stored = strong if sh == 0.9 else b
        for win in WINS:
            for pol in RT.POLICIES:
                tr, ung = RT.run_policy(pol, sh, win, srcs)
                t = RT.tally(tr); h = RT.halves(tr, big)
                new_s, _ = RT.diff(strong, tr); new_b, _ = RT.diff(b, tr); _, lost = RT.diff(stored, tr)
                nb = set(id(x) for x in new_b); ns = set(id(x) for x in new_s)
                rows = []
                for x in tr:
                    d = RT.describe(x); d['new_vs_strong'] = id(x) in ns; d['new_vs_B'] = id(x) in nb
                    if win != (3, 8):       # the 2-8 runs are kept short: the full facts of a trip are in its 3-8 twin
                        d = {k: d[k] for k in ('src', 'decided', 'count', 'by', 'fly', 'travel', 'aimed_clear_day', 'final_clear_day', 'stay_to', 'days_on_site', 'out', 'prize_days', 'new_vs_strong', 'new_vs_B')}
                    rows.append(d)
                key = f'{g}|{sh}|{win[0]}-{win[1]}|{pol}'
                OUT['runs'][key] = dict(group=g, bar=sh, win=list(win), policy=pol, tally=t, first_half=h[0], second_half=h[1],
                                        new_vs_strong=len(new_s), new_vs_B=len(new_b),
                                        new_vs_strong_prize=sum(x['out'] == 'prize' for x in new_s), new_vs_B_prize=sum(x['out'] == 'prize' for x in new_b),
                                        lost_vs_stored_same_bar=[{k: v for k, v in RT.describe(x).items() if k in ('src', 'decided', 'count', 'fly', 'out', 'prize_days')} for x in lost], ungraded=ung, trips=rows)
                w = ', '.join(f'{v} {k}' for k, v in sorted(t['wasted_by'].items())) or '-'
                print(f"{g:3} {sh} {win[0]}-{win[1]} {pol:10} trips {t['trips']:3} prize {t['prize']:3} open {t['open']:3} wasted {t['wasted']:2} ({w}) | days {t['days_per_trip']} | "
                      f"1 in+ on travel day {t['snow_on_travel_day_1in']} before {t['snow_before_travel_morning_1in']} (most {t['most_snow_on_travel_day_in']}) | in first {t['in_first_floor']} | "
                      f"new vs strong {len(new_s)} ({sum(x['out'] == 'prize' for x in new_s)} prize) vs B {len(new_b)} ({sum(x['out'] == 'prize' for x in new_b)} prize) lost {len(lost)} | halves {h[0]} {h[1]} | "
                      f"camera shot {t['camera_shot']} | closed on travel day {t['park_closed_on_travel_day']} in stay {t['park_closed_in_stay']} | ungraded {len(ung)}")
import json
json.dump(OUT, open(os.path.join(HERE, 'results_variants.json'), 'w'), separators=(',', ':'), default=str)     # compact: it is large
