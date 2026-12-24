#!/usr/bin/env python3
"""Tests of the three additions of 23 Dec 2026 (rain risk, closure risk, afternoon read) on stored days.
  python3 test_watch_extras.py     (exit 1 on any failure)"""
import sys, os, io, json, csv, gzip, glob, collections, contextlib
sys.argv = ['x', 'x']
import chase as C, ab, watch
here = os.path.dirname(os.path.abspath(__file__)); day = C.day
def rows(folder):
    d = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(here, folder, '*.csv.gz'))):
        for r in csv.DictReader(gzip.open(f, 'rt')): d[r['init']].append((r['member'], r['kind'], int(r['hour']), float(r['value'])))
    return d
G = rows('gefs'); G11 = rows('gefs11')
PM = {}
for f in sorted(glob.glob(os.path.join(here, 'studies', 'afternoon_read', 'gefs12', '*.csv.gz'))):
    PM[os.path.basename(f)[:8]] = [(r['member'], r['kind'], int(r['hour']), float(r['value'])) for r in csv.DictReader(gzip.open(f, 'rt'))]
watch.setup(); watch.PROBE = False; watch.nws = lambda: {}; watch.alerts = lambda: []
def run(date, src=G, alerts=None, extra=(), pm=False, morning=None):
    watch.F.gefs_day = (lambda d, cyc=0: PM.get(d.strftime('%Y%m%d'), [])) if pm else (lambda d, cyc=0: src.get(d.strftime('%Y%m%d'), []))
    watch.F.ecmwf_day = lambda d, cyc=0: []
    watch.alerts = (lambda: alerts) if alerts is not None else (lambda: [])
    watch.sql = lambda q: [dict(data=morning)] if morning else []
    watch.argv = ['watch.py', '--date', date] + list(extra); watch.NOTES.clear(); watch.RAWP.clear(); watch.RAWT.clear()
    buf = io.StringIO(); code = 0
    try:
        with contextlib.redirect_stdout(buf): watch.main()
    except SystemExit as e: code = e.code
    t = buf.getvalue(); return json.loads(t[:t.rindex('VERDICT')]), t[t.rindex('VERDICT'):].strip(), code
bad = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, info); bad.append(name) if not cond else None

# ---- rain risk
o, v, c = run('2023-03-26'); w = o['best']['why']; rr = w['rain_risk']
check('26 Mar 2023 (the miss that fell partly as rain): a cold reading, as the study found (-0.8 C, no warm version)', abs(rr['storm_temp_c'] + 0.8) <= 0.3 and rr['versions_too_warm'] == 0 and rr['level'] == 'low', str(rr))
temps = {}
for d in ('2021-12-10', '2024-02-27', '2025-03-10', '2026-02-13'):
    o, v, c = run(d); temps[d] = o['best']['why']['rain_risk']
check('none of the four strong calls reads high rain risk (all under +1.5 C)', all(t['level'] != 'high' and t['storm_temp_c'] < 1.5 for t in temps.values()), str({k: (t['storm_temp_c'], t['level'], t['versions_too_warm']) for k, t in temps.items()}))
warm = None
for d in sorted(G):
    dd = f'{d[:4]}-{d[4:6]}-{d[6:]}'
    if dd < '2021-11-01' or int(d[4:6]) not in (11, 12, 1, 2, 3): continue
    o, v, c = run(dd)
    for call in o['calls']:
        if call.get('rain_risk') and call['rain_risk']['level'] == 'high': warm = (dd, call['level'], call['rain_risk']); break
    if warm: break
check('a warm storm in the record is marked high', warm is not None, str(warm))

# ---- closure risk: the forecast's own 3-day snow before the closures, and how often the bar is crossed
watch.NOMINAL['gefs'] = 21; watch.NEED_N['gefs'] = 16; watch.RULE['scale']['gefs'] = ab.SCALE['gefs11']
o, v, c = run('2019-02-03', G11); s19 = o['closure_risk']
watch.NOMINAL['gefs'] = 31; watch.NEED_N['gefs'] = 25; watch.RULE['scale']['gefs'] = ab.SCALE['gefs']
o, v, c = run('2023-02-23'); s23 = o['closure_risk']
o, v, c = run('2024-02-28'); s24 = o['closure_risk']
o, v, c = run('2026-02-15'); s26 = o['closure_risk']
print('   forecast 3-day snow (in): 3 Feb 2019', s19['forecast_3day_snow_in']['gefs'], '| 23 Feb 2023', s23['forecast_3day_snow_in']['gefs'], '| 28 Feb 2024', s24['forecast_3day_snow_in']['gefs'], '| 15 Feb 2026', s26['forecast_3day_snow_in']['gefs'])
check('closure risk is WATCH or higher on the forecast alone before the Feb 2019, Feb 2023 and Feb 2026 closures', all(x['level'] in ('WATCH', 'HIGH') for x in (s19, s23, s26)), str([x['level'] for x in (s19, s23, s24, s26)]))
o, v, c = run('2024-02-28', alerts=[dict(event='Blizzard Warning', starts=None, ends=None)])
check('a Blizzard Warning makes it HIGH (the Mar 2024 closure followed one)', o['closure_risk']['level'] == 'HIGH', str(o['closure_risk']['reasons'])[:120])
o, v, c = run('2026-01-20'); check('a quiet day reads LOW', o['closure_risk']['level'] == 'LOW')
n = hi = 0; storms = []
for d in sorted(G):
    if int(d[4:6]) not in (11, 12, 1, 2, 3): continue
    o, v, c = run(f'{d[:4]}-{d[4:6]}-{d[6:]}'); n += 1
    if o['closure_risk']['level'] != 'LOW':
        hi += 1
        if not storms or (C.D(int(d[:4]), int(d[4:6]), int(d[6:])) - storms[-1][1]).days > 6: storms.append([d, C.D(int(d[:4]), int(d[4:6]), int(d[6:])), o['closure_risk']['forecast_3day_snow_in']['gefs']])
        else: storms[-1][1] = C.D(int(d[:4]), int(d[4:6]), int(d[6:])); storms[-1][2] = max(storms[-1][2], o['closure_risk']['forecast_3day_snow_in']['gefs'])
print(f'   on the forecast alone (no Weather Service warnings in this replay): WATCH on {hi} of {n} mornings since Nov 2020, in {len(storms)} spells:', [(s[0], str(s[1]), s[2]) for s in storms])
check('the closure flag is rare on the forecast alone (under 1 morning in 15)', hi * 15 < n)

# ---- afternoon read: the ten call mornings, counts as the study and three checkers got them
want = {'2021-01-22': (19, 17), '2021-12-10': (30, 30), '2022-12-06': (21, 21), '2023-02-19': (23, 24), '2023-03-02': (19, 29), '2023-03-26': (20, 21),
        '2024-02-27': (28, 30), '2025-03-09': (26, 27), '2025-03-10': (29, 28), '2026-02-13': (29, 23)}
got = {}
for d, (am, pm) in want.items():
    o, v, c = run(d); morning = dict(read=d, verdict=o['verdict'], best=o['best'])
    o2, v2, c2 = run(d, pm=True, extra=['--afternoon'], morning=morning)
    a = o2.get('afternoon') or {}; got[d] = (o['best']['why']['calling'], (a.get('now') or {}).get('gefs', [None])[0], v2[:40])
check('afternoon counts for the same clear day equal the ones the study got on all ten mornings', all(got[d][0] == want[d][0] and got[d][1] == want[d][1] for d in want), str({d: got[d][:2] for d in want}))
check('the afternoon verdict line never reads as a call or a cancel', all(got[d][2].startswith('VERDICT: AFTERNOON READ') for d in want), got['2025-03-10'][2])
o2, v2, c2 = run('2026-01-20', pm=True, extra=['--afternoon'], morning=dict(read='2026-01-20', verdict='none', best=None))
check('no afternoon read on a quiet day (nothing fetched)', v2.startswith('VERDICT: AFTERNOON not needed') and c2 == 0, v2)
o2, v2, c2 = run('2026-01-20', pm=True, extra=['--afternoon'], morning=None)
check('no morning row: says the morning read is missing, not "not needed"', v2.startswith('VERDICT: AFTERNOON morning read missing') and 'no row' in v2, v2)
o2, v2, c2 = run('2026-01-20', pm=True, extra=['--afternoon'], morning=dict(read='2026-01-20', verdict='ERROR', best=None))
check('morning read ended in ERROR: the afternoon says so', v2.startswith('VERDICT: AFTERNOON morning read missing') and 'ERROR' in v2, v2)
o2, v2, c2 = run('2021-12-11', pm=True, extra=['--afternoon'], morning=dict(read='2021-12-11', verdict='FLY TOMORROW', best=dict(first_day='2021-12-15', why=dict(clear_day='2021-12-15', source='gefs', calling=30, counted=31))))
check('afternoon run missing on a call day: an error, not a quiet read', v2.startswith('VERDICT: ERROR') and c2 == 2, v2[:120])
sys.exit(1 if bad else 0)
