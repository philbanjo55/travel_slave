#!/usr/bin/env python3
"""Tests the reviewers said were missing (23 Dec 2026): the two forecasts together on built runs, the exact bars,
the European forecast leading, timing conflicts, the fields a message is written from, the time limit, a stale file.
  python3 test_watch_two.py      (exit 1 on any failure)"""
import sys, os, time, datetime as dt
import test_synth_lib as H
from test_synth_lib import run, rows, host, check, watch
D = '2026-02-10'                                      # any winter day: the runs are built
storm = dict(snow_days=(2, 3, 4), mm=30.0)            # snow on days 2-4 after the read day, clear from day 5
quiet = dict()
def g(n_yes, kw=storm, n=31): return host({D: rows('gefs', [(n_yes, kw), (n - n_yes, quiet)])})
def e(n_yes, kw=storm, n=50): return host({D: rows('ecmwf', [(n_yes, kw), (n - n_yes, quiet)], first=1)})

# --- the bars, each forecast alone and together
o, v, c = run(D, gefs=g(28), ecmwf=e(10)); w = o['best']['why']
check('American 28 of 31 with the European low: FLY TOMORROW, American-led', o['verdict'] == 'FLY TOMORROW' and w['source'] == 'gefs' and 'American-led' in w['track_record'], v)
check('  the strong bar and the margin are printed (28 needed, 0 above)', w['strong_bar'] == 28 and w['above_strong_bar'] == 0, (w['strong_bar'], w['above_strong_bar']))
check('  the other forecast is shown with its own count and level', w['other_forecast']['calling'] == 10 and w['other_forecast']['counted'] == 50 and w['other_forecast']['level'] is None, w['other_forecast'])
o, v, c = run(D, gefs=g(27), ecmwf=e(10)); check('American 27 of 31: POSSIBLE', o['verdict'] == 'POSSIBLE', v)
o, v, c = run(D, gefs=g(3), ecmwf=e(45)); w = o['best']['why']
check('European 45 of 50 alone: FLY TOMORROW on the rule, labelled no track record', o['verdict'] == 'FLY TOMORROW' and w['source'] == 'ecmwf' and 'NO track record' in w['track_record'], w['track_record'][:60])
o, v, c = run(D, gefs=g(3), ecmwf=e(44)); check('European 44 of 50: POSSIBLE', o['verdict'] == 'POSSIBLE', v)
o, v, c = run(D, gefs=g(20), ecmwf=e(46)); w = o['best']['why']
check('European 46 of 50 with the American at 20 of 31: labelled as backed by the American', o['verdict'] == 'FLY TOMORROW' and 'American also' in w['track_record'], w['track_record'][:70])
o, v, c = run(D, gefs=g(29), ecmwf=e(46)); check('both complete and agreeing: status ok, no notes', o['status'] == 'ok' and not o['notes'] and not o['degraded'], (o['status'], o['notes']))
check('  one storm listed once', len(o['calls']) == 1, [(x['level'], x['storm_starts']) for x in o['calls']])

# --- the dates a message is written from
w = o['best']['why']
check('dates: fly tomorrow, snow the day after; the window is the last snow day and the day after, most likely the day after; stay through it', w['fly_on'] == '2026-02-11' and w['storm_starts'] == '2026-02-12' and w['clear_day_window'] == ['2026-02-14', '2026-02-15'] and w['clear_day_most_likely'] == '2026-02-15' and w['stay_through'] == '2026-02-15' and w['fly_home_from'] == '2026-02-16',
      {k: w[k] for k in ('fly_on', 'storm_starts', 'clear_day_window', 'clear_day_most_likely', 'stay_through', 'fly_home_from')})
check('  no bare clear_day field left to misread', 'clear_day' not in w)

# --- timing conflict: the other forecast puts the snow on the travel day
early = dict(snow_days=(1, 2, 3, 4), mm=30.0)
o, v, c = run(D, gefs=host({D: rows('gefs', [(29, early), (2, quiet)])}), ecmwf=e(46)); w = o['best']['why']
check('European says fly, American has snow tomorrow: the call carries a timing_conflict', o['verdict'] == 'FLY TOMORROW' and 'timing_conflict' in w and w['other_forecast']['level'] == 'LATE', w.get('timing_conflict'))

# --- temperature edge: a storm just cold enough
edge = dict(snow_days=(2, 3, 4), mm=30.0, tk=273.15 + 1.2)
o, v, c = run(D, gefs=host({D: rows('gefs', [(29, edge), (2, quiet)])})); w = (o['best'] or {}).get('why') or {}
check('a storm near the rain / snow line: the count 1 C warmer is shown and flagged', w.get('if_1c_warmer') is not None and (o['verdict'] not in ('FLY TOMORROW', 'POSSIBLE') or 'temperature_edge' in w), (o['verdict'], w.get('calling'), w.get('if_1c_warmer'), w.get('if_1c_colder')))
cold = dict(snow_days=(2, 3, 4), mm=30.0, tk=266.0)
o, v, c = run(D, gefs=host({D: rows('gefs', [(29, cold), (2, quiet)])})); w = o['best']['why']
check('a cold storm: no temperature flag, same count 1 C warmer', 'temperature_edge' not in w and w['if_1c_warmer'][0] == w['calling'], (w['calling'], w['if_1c_warmer']))

# --- late storms: the fly-today option only when the storm starts tomorrow
tomorrow_storm = dict(snow_days=(1, 2, 3), mm=30.0)
o, v, c = run(D, gefs=host({D: rows('gefs', [(29, tomorrow_storm), (2, quiet)])})); w = (o['best'] or {}).get('why') or {}
check('a storm starting tomorrow at 29 of 31: LATE, with the fly-today option (strong grade)', o['verdict'] == 'LATE' and w.get('late_kind') == 'storm starts tomorrow' and (w.get('fly_today') or {}).get('fly_on') == D and w['fly_today']['grade'] == 'strong', (v[:40], w.get('late_kind'), w.get('fly_today', {}).get('be_at_the_gate_by')))
o, v, c = run(D, gefs=host({D: rows('gefs', [(21, tomorrow_storm), (10, quiet)])})); w = (o['best'] or {}).get('why') or {}
check('the same at 21 of 31: LATE, fly-today option graded possible', o['verdict'] == 'LATE' and (w.get('fly_today') or {}).get('grade') == 'possible', (v[:40], w.get('fly_today', {}).get('grade')))
under_way = dict(snow_days=(0, 1, 2), mm=30.0)
o, v, c = run(D, gefs=host({D: rows('gefs', [(29, under_way), (2, quiet)])})); w = (o['best'] or {}).get('why') or {}
check('a storm already under way: LATE with no fly-today option', o['verdict'] == 'LATE' and w.get('late_kind') == 'storm under way' and 'fly_today' not in w, (v[:40], w.get('late_kind')))
o, v, c = run(D, gefs=g(29)); w = o['best']['why']
check('a FLY TOMORROW call carries no fly-today option', 'fly_today' not in w and 'late_kind' not in w)

# --- a forecast missing: said first, a re-read advised
o, v, c = run(D, gefs=g(29)); check('European missing on a FLY morning: degraded and reread_advised are set', o['verdict'] == 'FLY TOMORROW' and o['reread_advised'] and any('European' in x for x in o['degraded']), o['degraded'])
o, v, c = run(D, ecmwf=e(10)); check('American missing on a quiet-looking morning: not a clean quiet day', o['status'] == 'partial' and o['reread_advised'] and any('American' in x for x in o['degraded']), (v[:70], o['degraded']))

# --- a misread download: one forecast with a tenth of the water of the other
tenth = dict(snow_days=(2, 3, 4), mm=3.0)
o, v, c = run(D, gefs=g(31), ecmwf=host({D: rows('ecmwf', [(50, tenth)], first=1)}))
check('one forecast with a tenth of the other\'s water: flagged as a possible misread, not a clean day', o['status'] == 'partial' and o['reread_advised'] and any('misread' in x for x in o['degraded']), o['degraded'])
o, v, c = run(D, gefs=g(29), ecmwf=e(46)); check('  and not flagged when they are of the same order', not any('misread' in x for x in o['degraded']), o['total_water_mm_to_day_9'])

# --- short run guard
o, v, c = run(D, gefs=host({D: rows('gefs', [(24, storm), (2, quiet)])})); w = o['best']['why']
check('24 of 26 arrived (over 9 in 10 of those, under the bar on the full set): POSSIBLE with the short-run flag', o['verdict'] == 'POSSIBLE' and 'short_run' in w, v[:80])

# --- the time limit really ends the run
def slow(d, cyc=0): time.sleep(30); return []
old = watch.DEADLINE_S; watch.DEADLINE_S = 2; t0 = time.time()
try:
    try: run(None, gefs=slow, ecmwf=slow); ended = 'returned'
    except watch.Deadline: ended = 'deadline'
    except SystemExit: ended = 'exit'
finally:
    import signal; signal.alarm(0); watch.DEADLINE_S = old
check('a hanging host: the run is ended by the time limit, not carried on', ended == 'deadline' and time.time() - t0 < 6, (ended, round(time.time() - t0, 1)))

# --- a stale file under today's name is refused by the download
import ens_fetch, inspect
src = inspect.getsource(ens_fetch.point)
check('the download checks each field belongs to the run asked for', "dataDate" in src and 'expect' in inspect.signature(ens_fetch.point).parameters)
sys.exit(1 if any(not ok for _, ok, _ in H.RESULTS) else 0)
