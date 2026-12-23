#!/usr/bin/env python3
"""My added tests (reviewer 5): the European path, both forecasts together, afternoon + European, day-old + missing
versions, dates, long storms, two storms. Expected values are set by construction of the synthetic runs."""
import sys, json, datetime as dt
import hx
from hx import run, rows, host, check, brief, day
D = '2027-01-12'                       # a plain winter read day (Tue)
def d(n, base=D): return str(dt.date.fromisoformat(base) + n * day)
STORM = dict(snow_days=(2, 3), mm=20.0, tk=270.0)          # snow starts in 2 days, 2 snow days, clear day 4 days ahead
QUIET = dict()

print('--- 1. European alone, American quiet (the first live storm, Dec 2026, was 47 of 50 European, 3 of 31 American)')
ec = host({D: rows('ecmwf', [(46, STORM), (4, QUIET)], first=1)}); ge = host({D: rows('gefs', [(31, QUIET)])})
o, v, c = run(D, ge, ec); b = brief(o); w = o['best']['why']
check('E1 European 46 of 50, American 0 of 31: FLY TOMORROW from the European alone', o['verdict'] == 'FLY TOMORROW' and w['source'] == 'ecmwf', b)
check('E1 status ok with both runs complete (no test has ever produced status ok)', o['status'] == 'ok' and c == 0, v)
check('E1 dates: fly tomorrow, snow the day after', (w['fly_on'], w['storm_starts']) == (d(1), d(2)), b)
print('    clear_day', w['clear_day'], '| most likely', w['clear_day_most_likely'], '| split', w['versions_clear_on_first_day'], w['versions_clear_only_the_day_after'], '| stay_through', w['stay_through'], '| fly_home_from', w['fly_home_from'], '| wet share on clear_day', o['wet_day_share_by_date']['ecmwf'][w['clear_day']], '| storm_snow_in', w['storm_snow_in'])
check('E1 (finding) every version snows on days 2 and 3 and clears on day 4: the field clear_day is day 4', w['clear_day'] == d(4), f"clear_day {w['clear_day']} (a day 92% of versions have snow), most likely {w['clear_day_most_likely']}")
check('E1 (finding) stay_through is the day AFTER the most likely clear day', w['stay_through'] == d(5), f"stay_through {w['stay_through']} = the most likely clear day itself; fly_home_from {w['fly_home_from']}")
check('E1 the American count is carried as other_forecast 0 of 31', w['other_forecast'] == dict(source='gefs', calling=0, counted=31), w['other_forecast'])
check('E1 European scale: one report of 20 mm at -3 C = 5.0 in (x0.907)', abs(o['days'][2]['ecmwf']['median_new_snow_in'] - 20 / 25.4 * 7 * 0.907) < 0.06, o['days'][2]['ecmwf']['median_new_snow_in'])
check('E1 (finding) storm_snow_in is the whole storm (2 snow days = 10.0 in)', abs(w['storm_snow_in'] - 10.0) < 0.1, f"storm_snow_in {w['storm_snow_in']}: the last snow day is left out when the clear day is the second day of the window")
E1 = o

print('--- 2. European alone, American host down')
o, v, c = run(D, None, ec); check('E2 FLY TOMORROW, partial, American named as not read', o['verdict'] == 'FLY TOMORROW' and o['status'] == 'partial' and any('gefs could not be read' in n for n in o['notes']), v[:150])

print('--- 3. exact bars with 50 versions')
for k, want in ((45, 'FLY TOMORROW'), (44, 'POSSIBLE'), (30, 'POSSIBLE'), (29, 'UNDER THE BAR'), (25, 'UNDER THE BAR'), (24, 'WATCHING'), (14, 'none')):
    o, v, c = run(D, ge, host({D: rows('ecmwf', [(k, STORM), (50 - k, QUIET)], first=1)}))
    check(f'E3 European {k} of 50 -> {want}', o['verdict'] == want, brief(o)['verdict'])
print('--- 3b. exact bars with 31 versions (American alone)')
for k, want in ((28, 'FLY TOMORROW'), (27, 'POSSIBLE'), (19, 'POSSIBLE'), (18, 'UNDER THE BAR'), (16, 'UNDER THE BAR'), (15, 'none')):
    o, v, c = run(D, host({D: rows('gefs', [(k, STORM), (31 - k, QUIET)])}), host({D: rows('ecmwf', [(50, QUIET)], first=1)}))
    check(f'E3b American {k} of 31 -> {want}', o['verdict'] == want, brief(o)['verdict'])

print('--- 4. the two forecasts disagree on WHEN: European says snow in 2 days, American says snow tomorrow')
ge_early = host({D: rows('gefs', [(29, dict(snow_days=(1, 2, 3), mm=20.0)), (2, QUIET)])})
o, v, c = run(D, ge_early, ec); w = o['best']['why']
print('   ', brief(o)); print('    calls:', [(x['level'], x['source'], x['storm_starts'], x['clear_day']) for x in o['calls']])
print('    wet tomorrow share:', {s: o['wet_day_share_by_date'][s][d(1)] for s in ('ecmwf', 'gefs')})
check('E4 (design question) European FLY TOMORROW stands although 29 of 31 American versions have snow on the travel day', o['verdict'] == 'FLY TOMORROW', 'headline ' + o['verdict'])
check('E4 the JSON carries the American LATE reading somewhere a message writer would see it (calls list)', any(x['source'] == 'gefs' and x['level'] == 'LATE' for x in o['calls']), [(x['level'], x['source']) for x in o['calls']])
E4 = o

print('--- 5. the two forecasts disagree on WHETHER: American strong, European says rain (warm), same days')
ec_warm = host({D: rows('ecmwf', [(50, dict(snow_days=(2, 3), mm=20.0, tk=279.0))], first=1)})
ge_cold = host({D: rows('gefs', [(31, STORM)])})
o, v, c = run(D, ge_cold, ec_warm); w = o['best']['why']
print('   ', brief(o), '| rain risk', w['rain_risk'])
check('E5 American FLY TOMORROW stands; European 0 of 50 shown as other_forecast', o['verdict'] == 'FLY TOMORROW' and w['source'] == 'gefs' and w['other_forecast']['calling'] == 0, w['other_forecast'])
check('E5 rain risk for the call is read from the calling forecast only (European +5.9 C is NOT in the call)', w['rain_risk']['level'] == 'low', w['rain_risk'])

print('--- 6. both strong on the same storm: which is named, and a tie')
o, v, c = run(D, host({D: rows('gefs', [(31, STORM)])}), host({D: rows('ecmwf', [(50, STORM)], first=1)})); w = o['best']['why']
check('E6 both 10 in 10: European named, American carried as other_forecast 31 of 31', w['source'] == 'ecmwf' and w['other_forecast']['calling'] == 31, brief(o))

print('--- 7. the two forecasts point at different storms')
ecA = host({D: rows('ecmwf', [(46, dict(snow_days=(2,), mm=40.0)), (4, QUIET)], first=1)})          # storm A: snow day 2, clear day 3
geB = host({D: rows('gefs', [(29, dict(snow_days=(5, 6), mm=20.0)), (2, QUIET)])})               # storm B: snow days 5-6, clear day 7
o, v, c = run(D, geB, ecA)
print('   ', brief(o)); print('    calls:', [(x['level'], x['source'], x['storm_starts'], x['clear_day'], f"{x['calling']}/{x['counted']}") for x in o['calls']])
check('E7 headline is the European FLY TOMORROW (storm A, clear day 3 ahead)', o['verdict'] == 'FLY TOMORROW' and o['best']['why']['clear_day'] == d(3), brief(o))
check('E7 the American HEADS-UP for storm B is in calls with its own dates', any(x['level'] == 'HEADS-UP' and x['source'] == 'gefs' and x['storm_starts'] == d(5) and x['clear_day'] == d(6) and x['clear_day_most_likely'] == d(7) for x in o['calls']), '')
hb = next(x for x in o['calls'] if x['level'] == 'HEADS-UP')
check('E7 HEADS-UP dates: fly on the last dry day (4 ahead), decide the morning before (3 ahead)', hb['fly_on'] == d(4) and hb['decision_morning'] == d(3) and hb['last_dry_day'] == d(4), (hb['fly_on'], hb['decision_morning']))

print('--- 8. clear day 8 days ahead: needs hour 240 of the European run (the stored files stop at 234)')
LONG = dict(snow_days=(2, 3, 4, 5, 6, 7, 8), mm=8.0)        # clears on day 9: only the 8-days-ahead row covers it
o, v, c = run(D, ge, host({D: rows('ecmwf', [(46, LONG), (4, QUIET)], first=1)}))
check('E8 live layout (to hour 240): FLY TOMORROW from the 8-days-ahead row', o['verdict'] == 'FLY TOMORROW' and o['best']['days_ahead'] == 8 and o['best']['why']['clear_day_most_likely'] == d(9), brief(o))
o2, v2, c2 = run(D, ge, host({D: rows('ecmwf234', [(46, LONG), (4, QUIET)], first=1)}))
check('E8 stored layout (to hour 234): the same storm is NOT judged, so no stored European day can test the 8-days-ahead row', o2['verdict'] != 'FLY TOMORROW' and any('reach' in n for n in o2['notes']), v2[:200])
Y_ = d(-1)
o3, v3, c3 = run(D, ge, host({Y_: rows('ecmwf', [(46, dict(LONG, shift=24)), (4, dict(shift=24))], first=1)}))
check('E8c (limit) the same storm on a day-old European run: the 8-days-ahead row is not read, no FLY TOMORROW that morning', o3['verdict'] != 'FLY TOMORROW', v3[:160])

print('--- 9. a storm too long for the window: snow from day 2 through day 9, clear day 10 ahead; then the next mornings')
seq = []
for k in range(0, 4):
    sd = tuple(n - k for n in range(2, 10) if n - k >= 0)
    dk = d(k)
    o, v, c = run(dk, host({dk: rows('gefs', [(31, dict(snow_days=sd, mm=8.0))])}), host({dk: rows('ecmwf', [(50, dict(snow_days=sd, mm=8.0))], first=1)}))
    seq.append((dk, o['verdict'], (o['best'] or {}).get('why', {}).get('storm_starts') if o['best'] else None))
print('   ', seq)
check('E9 (design limit) an 8-snow-day storm that every version calls never gets FLY TOMORROW', all(s[1] != 'FLY TOMORROW' for s in seq), [s[1] for s in seq])

print('--- 10. two storms in the window, same forecast')
TWO = dict(snow_days=(2, 5, 6), mm=40.0)
o, v, c = run(D, ge, host({D: rows('ecmwf', [(46, TWO), (4, QUIET)], first=1)}))
print('    calls:', [(x['level'], x['storm_starts'], x['clear_day'], x['fly_on']) for x in o['calls']])
check('E10 storm 1 (snow day 2, clear 3) is FLY TOMORROW; storm 2 (snow 5-6, clear 7) is a HEADS-UP of its own', o['verdict'] == 'FLY TOMORROW' and o['best']['why']['clear_day'] == d(3) and any(x['level'] == 'HEADS-UP' and x['storm_starts'] == d(5) for x in o['calls']), brief(o))
TWO2 = dict(snow_days=(0, 1, 4, 5), mm=30.0)       # storm 1 under way, storm 2 later
o, v, c = run(D, ge, host({D: rows('ecmwf', [(46, TWO2), (4, QUIET)], first=1)}))
print('    calls:', [(x['level'], x['storm_starts'], x['clear_day'], x['fly_on']) for x in o['calls']])
check('E10b storm under way (LATE) + a second storm 4 days off: headline is the HEADS-UP, LATE also listed', o['verdict'] == 'HEADS-UP' and any(x['level'] == 'LATE' for x in o['calls']), brief(o))

print('--- 11. day-old fallback with missing versions (European)')
Y = d(-1)
old = rows('ecmwf', [(41, dict(STORM, shift=24)), (3, dict(shift=24))], first=1)       # yesterday's run: 44 of 50 arrived, 41 call
ec_late = host({D: rows('ecmwf', [(20, STORM)], first=1), Y: old})                      # today's: only 20 versions so far
o, v, c = run(D, ge, ec_late); w = (o['best'] or {}).get('why') or {}
print('   ', brief(o)); print('    notes:', o['notes'])
check('E11 falls back to yesterday (44 of 50), says both things, dates still from today', o['run_days_old']['ecmwf'] == 1 and o['status'] == 'partial' and any('not complete' in n for n in o['notes']) and any('44 of 50' in n for n in o['notes']) and w.get('storm_starts') == d(2) and w.get('clear_day') == d(3) and w.get('clear_day_most_likely') == d(4), brief(o))
check('E11 41 of 44 on a day-old run is FLY TOMORROW (93% of those read, 82% of the full set): is that what the test flew on?', o['verdict'] == 'FLY TOMORROW', o['verdict'])
old2 = rows('ecmwf', [(40, dict(STORM, shift=24)), (4, dict(shift=24))], first=1)
o, v, c = run(D, ge, host({Y: old2})); w = (o['best'] or {}).get('why') or {}
check('E11b 40 of 44 (91% of read, exactly 8 in 10 of the full set) on a day-old run -> FLY TOMORROW', o['verdict'] == 'FLY TOMORROW', brief(o))
old3 = rows('ecmwf', [(39, dict(STORM, shift=24)), (3, dict(shift=24))], first=1)
o, v, c = run(D, ge, host({Y: old3})); w = (o['best'] or {}).get('why') or {}
check('E11c 39 of 42 (93% of read, under 8 in 10 of the full set) -> POSSIBLE with the short-run flag', o['verdict'] == 'POSSIBLE' and 'too few arrived' in w.get('short_run', ''), (o['verdict'], w.get('short_run', '')[:60]))
print('--- 11d. day-old American + today European (mixed ages), same storm')
ge_old = host({Y: rows('gefs', [(31, dict(STORM, shift=24))])})
o, v, c = run(D, ge_old, ec); w = o['best']['why']
check('E11d mixed ages: both name the same clear day', w['clear_day'] == d(3) and o['days'][3]['gefs']['payoff_5in'] == [31, 31] and o['days'][3]['ecmwf']['payoff_5in'] == [46, 50], (o['days'][3]['gefs']['payoff_5in'], o['days'][3]['ecmwf']['payoff_5in'], o['run_days_old']))
check('E11d wet-day table lines up between a day-old and a same-day run', all(o['wet_day_share_by_date']['gefs'][d(n)] == (1.0 if n in (2, 3) else 0.0) for n in range(0, 8)), o['wet_day_share_by_date']['gefs'])

print('--- 12. afternoon read with the European forecast')
morning = dict(read=D, verdict=E1['verdict'], best=E1['best'])
sqlm = lambda q: [dict(data=morning)]
ec_pm = host({D: rows('ecmwf_pm', [(44, dict(STORM, shift=-12)), (6, dict(shift=-12))], first=1)})
ge_pm = host({D: rows('gefs_pm', [(3, dict(STORM, shift=-12)), (28, dict(shift=-12))])})
o, v, c = run(D, ge_pm, ec_pm, extra=['--afternoon'], sql=sqlm); a = o.get('afternoon') or {}
print('    afternoon:', json.dumps({k: a.get(k) for k in ('morning', 'now', 'wet_tomorrow_share')})); print('   ', v[:160])
check('E12 European afternoon run read on the same local days: 44 of 50 for the same clear day', (a.get('now') or {}).get('ecmwf') == [44, 50] and (a.get('now') or {}).get('gefs') == [3, 31], a.get('now'))
check('E12 verdict line says AFTERNOON READ, status ok', v.startswith('VERDICT: AFTERNOON READ') and o['status'] == 'ok', v[:80])
check('E12 storm start read the same from the afternoon run', (a.get('now') or {}).get('storm_starts') == d(2) and (a.get('now') or {}).get('tomorrow_dry') is True, a.get('now'))
# the afternoon run now says the storm starts tomorrow
ec_pm2 = host({D: rows('ecmwf_pm', [(46, dict(snow_days=(1, 2, 3), shift=-12)), (4, dict(shift=-12))], first=1)})
o, v, c = run(D, ge_pm, ec_pm2, extra=['--afternoon'], sql=sqlm); a = o.get('afternoon') or {}
print('    afternoon (storm a day early):', json.dumps(a.get('now')), '| verdict field in JSON:', o['verdict'], '|', v[:60])
check('E12b afternoon run a day early: level_on_this_run LATE, wet tomorrow 0.92, top-level JSON verdict is LATE too', a['now']['level_on_this_run'] == 'LATE' and o['verdict'] == 'LATE' and a['wet_tomorrow_share']['ecmwf'] == 0.92, (a['now']['level_on_this_run'], o['verdict']))
# afternoon with only the European on the host
o, v, c = run(D, None, ec_pm, extra=['--afternoon'], sql=sqlm); a = o.get('afternoon') or {}
check('E12c afternoon, American 12 UTC run not there yet: European still read, partial', (a.get('now') or {}).get('ecmwf') == [44, 50] and o['status'] == 'partial', v[:120])
# the morning read was ERROR
o, v, c = run(D, ge_pm, ec_pm, extra=['--afternoon'], sql=lambda q: [dict(data=dict(read=D, verdict='ERROR', status='ERROR'))])
check('E12d (design gap) morning read was ERROR: the afternoon read says "not needed"', 'not needed' in v, v)

print('--- 13. dates: year end, 29 February, daylight-saving weekends')
for base, label in (('2026-12-29', 'year end'), ('2028-02-26', '29 Feb 2028'), ('2027-03-12', 'clocks forward 14 Mar 2027'), ('2027-11-04', 'clocks back 7 Nov 2027'), ('2027-02-26', 'Feb to Mar, no leap day')):
    o, v, c = run(base, host({base: rows('gefs', [(31, QUIET)])}), host({base: rows('ecmwf', [(46, STORM), (4, QUIET)], first=1)})); w = o['best']['why']
    want = tuple(d(n, base) for n in (1, 2, 3, 4, 5))
    check(f'E13 {label}: dates {want}', (w['fly_on'], w['storm_starts'], w['clear_day'], w['stay_through'], w['fly_home_from']) == want and o['best']['weekday'] == dt.date.fromisoformat(d(3, base)).strftime('%a'), (w['fly_on'], w['storm_starts'], w['clear_day'], w['stay_through'], w['fly_home_from'], o['best']['weekday']))

print('--- 14. the live clock (no --date): what day does it read at 12:07 UTC, and after 4 PM Pacific?')
import watch
class FakeDT(dt.datetime):
    _now = None
    @classmethod
    def now(cls, tz=None): return cls._now
class _M:        # stands in for the datetime module inside watch
    datetime = FakeDT; timezone = dt.timezone; timedelta = dt.timedelta; date = dt.date; time = dt.time
real_dt = watch.dt; watch.dt = _M
import signal
try:
    for now, want in (((2027, 1, 12, 12, 7), '2027-01-12'), ((2027, 3, 14, 12, 7), '2027-03-14'), ((2027, 1, 12, 17, 30), '2027-01-12'), ((2027, 1, 13, 0, 30), '2027-01-12'), ((2027, 1, 13, 7, 59), '2027-01-12'), ((2027, 1, 13, 8, 1), '2027-01-13')):
        FakeDT._now = FakeDT(*now, tzinfo=dt.timezone.utc)
        e = host({want: rows('ecmwf', [(46, dict(snow_days=(2, 3))), (4, QUIET)], first=1)}); g = host({want: rows('gefs', [(31, QUIET)])})
        o, v, c = run(None, g, e); signal.alarm(0)
        check(f'E14 clock {now[:3]} {now[3]:02d}:{now[4]:02d} UTC reads the runs of {want}', o['read'] == want and o['verdict'] == 'FLY TOMORROW', (o['read'], o['verdict'], o.get('run_age_hours')))
    # a stale run: now is 12:07 UTC on the 14th, only the run of the 13th is there, and for the European only the 12th -> not reachable (fallback is one day)
    FakeDT._now = FakeDT(2027, 1, 14, 12, 7, tzinfo=dt.timezone.utc)
    g = host({'2027-01-13': rows('gefs', [(31, dict(shift=24))])})
    o, v, c = run(None, g, None); signal.alarm(0)
    check('E14b day-old American run at 12:07 UTC: age 36 h noted', o['run_age_hours']['gefs'] == 36 and any('36 hours old' in n for n in o['notes']), (o['run_age_hours'], o['notes'][:2]))
finally:
    watch.dt = real_dt; signal.alarm(0)

print('--- 15. tracking the mornings after a call (stubbed log), both forecasts present')
call = dict(read=D, level='FLY TOMORROW', why=dict(fly_on=d(1), clear_day=d(3), stay_through=d(4)))
sqle = lambda q: [call]
D1 = d(1); st1 = dict(snow_days=(1, 2), mm=20.0)
o, v, c = run(D1, host({D1: rows('gefs', [(31, QUIET)])}), host({D1: rows('ecmwf', [(46, st1), (4, QUIET)], first=1)}), extra=['--earlier'], sql=sqle)
print('    morning after:', o['verdict'], '| earlier_call:', o.get('earlier_call'), '| tracking:', o['tracking'], '|', v[:70])
check('E15 the morning after a FLY TOMORROW the headline verdict is LATE (the JSON does not turn it into "tracking")', o['verdict'] == 'LATE' and 'earlier_call' in o, v[:60])
check('E15 tracking names the clear morning to aim at (4 days after the call)', (o['tracking']['first_dry_day_after_snow'] or {}).get('ecmwf', {}).get('day') == d(4), o['tracking']['first_dry_day_after_snow'])
# storm slips a day
st2 = dict(snow_days=(2, 3), mm=20.0)
o, v, c = run(D1, host({D1: rows('gefs', [(31, QUIET)])}), host({D1: rows('ecmwf', [(46, st2), (4, QUIET)], first=1)}), extra=['--earlier'], sql=sqle)
print('    morning after, storm slipped a day:', o['verdict'], '| best fly_on', (o['best'] or {}).get('why', {}).get('fly_on'), '| earlier_call fly_on', o['earlier_call']['fly_on'])
check('E15b storm slips a day: the watcher says FLY TOMORROW again (a second, different fly date) while the earlier call says fly today', o['verdict'] == 'FLY TOMORROW' and o['best']['why']['fly_on'] == d(2) and o['earlier_call']['fly_on'] == d(1), '')
# the storm vanishes
o, v, c = run(D1, host({D1: rows('gefs', [(31, QUIET)])}), host({D1: rows('ecmwf', [(50, QUIET)], first=1)}), extra=['--earlier'], sql=sqle)
print('    morning after, storm gone:', o['verdict'], '| tracking:', o['tracking'], '|', v)
check('E15c storm gone from the forecast the morning he flies: verdict none, earlier_call still carried, nothing says "the storm you flew for is gone"', o['verdict'] == 'none' and 'earlier_call' in o and o['tracking']['first_dry_day_after_snow'] is None, '')

print('--- 16. bad values and odd inputs')
bad = rows('ecmwf', [(46, STORM), (4, QUIET)], first=1); bad[5] = (bad[5][0], 'p', bad[5][2], 5000.0)
o, v, c = run(D, ge, host({D: bad})); check('E16 one impossible amount in the European run: the run is refused loudly, not used', o['run_days_old']['ecmwf'] is None and any('not a sane value' in n for n in o['notes']), v[:140])
celsius = [(m, k, h, (x - 273.15 if k == 't' else x)) for m, k, h, x in rows('ecmwf', [(46, STORM), (4, QUIET)], first=1)]
o, v, c = run(D, ge, host({D: celsius})); check('E16b temperatures in Celsius: refused loudly', o['run_days_old']['ecmwf'] is None, v[:140])
metres = [(m, k, h, (x / 1000 if k == 'p' else x)) for m, k, h, x in rows('ecmwf', [(46, STORM), (4, QUIET)], first=1)]
o, v, c = run(D, ge, host({D: metres})); check('E16c (blind spot) European amounts in metres instead of mm (a units slip in the fetch): reads as a quiet, complete, status-ok day', o['verdict'] == 'none' and o['status'] == 'ok', v)
o, v, c = run(D, ge, host({D: rows('ecmwf', [(46, STORM), (4, QUIET)], first=0)}))
check('E16d European versions numbered from 0 (control + 49): same answer', o['verdict'] == 'FLY TOMORROW', v[:60])
o, v, c = run(D, ge, host({D: rows('ecmwf', [(46, STORM), (5, QUIET)], first=0)}))
check('E16e 51 European versions (as before May 2026): share is of 51', o['best']['why']['counted'] == 51 and o['verdict'] == 'FLY TOMORROW', brief(o)['call'])

print('--- 17. closure and rain risk with both forecasts')
o, v, c = run(D, ge, host({D: rows('ecmwf', [(46, dict(snow_days=(2, 3, 4), mm=22.0)), (4, QUIET)], first=1)}), alerts=[dict(event='Winter Storm Warning', starts=None, ends=None)])
check('E17 16 in+ in 3 days on the European + a Winter Storm Warning: closure HIGH (never run by any stored test)', o['closure_risk']['level'] == 'HIGH', o['closure_risk']['forecast_3day_snow_in'])
o, v, c = run(D, ge, host({D: rows('ecmwf', [(46, dict(snow_days=(2, 3), mm=20.0, tk=276.5)), (4, QUIET)], first=1)}))
w = (o['best'] or {}).get('why') or {}
print('    warm storm (+3.35 C):', o['verdict'], w.get('rain_risk'), 'snow', w.get('storm_snow_in'))
o, v, c = run(D, ge, host({D: rows('ecmwf', [(46, dict(snow_days=(2, 3), mm=60.0, tk=275.0)), (4, QUIET)], first=1)}))
w = (o['best'] or {}).get('why') or {}
check('E17b a warm, very wet storm (+1.85 C, 120 mm) that still clears the 5 in bar: FLY TOMORROW carries rain risk high', o['verdict'] == 'FLY TOMORROW' and w['rain_risk']['level'] == 'high', (o['verdict'], w.get('rain_risk'), w.get('storm_snow_in')))
o, v, c = run(D, ge, host({D: rows('ecmwf', [(46, STORM), (4, QUIET)], first=1)}), alerts=[{'error': 'timeout'}])
check('E17c Weather Service warnings unreadable: said so, closure reason carries it', any('warnings could not be read' in n for n in o['notes']) and any('could not be read' in r for r in o['closure_risk']['reasons']), o['closure_risk']['level'])

n_fail = sum(1 for r in hx.RESULTS if not r[1])
print(f'\n{len(hx.RESULTS)} checks, {n_fail} failed')
import os
json.dump([(n, ok) for n, ok, info in hx.RESULTS], open(os.environ.get('MINE_OUT', hx.RV + '/test_mine_results.json'), 'w'), indent=1)
