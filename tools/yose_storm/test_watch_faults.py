#!/usr/bin/env python3
"""Fault tests for watch.py version 3 on stored days (no download): lost versions, a late run, no forecast at all.
  python3 test_watch_faults.py     (exit 1 on any failure)"""
import sys, os, io, json, csv, gzip, glob, collections, contextlib, random
sys.argv = ['x', 'x']
import chase as C, ab, watch
here = os.path.dirname(os.path.abspath(__file__)); day = C.day
R = collections.defaultdict(list)
for f in sorted(glob.glob(os.path.join(here, 'gefs', '*.csv.gz'))):
    for r in csv.DictReader(gzip.open(f, 'rt')): R[r['init']].append((r['member'], r['kind'], int(r['hour']), float(r['value'])))
watch.setup(); watch.PROBE = False; watch.nws = lambda: {}; watch.alerts = lambda: []
def run(date, gefs, ecmwf=lambda d: []):
    watch.F.gefs_day = gefs; watch.F.ecmwf_day = ecmwf; watch.argv = ['watch.py', '--date', date]; watch.NOTES.clear(); watch.RAWP.clear()
    buf = io.StringIO(); code = 0
    try:
        with contextlib.redirect_stdout(buf): watch.main()
    except SystemExit as e: code = e.code
    t = buf.getvalue(); return json.loads(t[:t.rindex('VERDICT')]), t[t.rindex('VERDICT'):].strip(), code
full = lambda d: R.get(d.strftime('%Y%m%d'), [])
def lose(k, seed=1):
    def f(d):
        rows = full(d); mem = sorted({r[0] for r in rows}); drop = set(random.Random(seed).sample(mem, k))
        return [r for r in rows if r[0] not in drop]
    return f
bad = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, info); bad.append(name) if not cond else None
FLY = ['2021-12-10', '2024-02-27', '2026-02-13']          # mornings the test flew on with 9 in 10 (stored GEFS)
for d in FLY:
    o, v, c = run(d, full); check(f'{d} complete run says FLY TOMORROW', o['verdict'] == 'FLY TOMORROW' and o['status'] == 'partial', v[:60])   # partial: no European run in this test
    for k in (1, 3, 6):
        res = [run(d, lose(k, s))[0] for s in range(1, 11)]
        fly = sum(o['verdict'] == 'FLY TOMORROW' for o in res); shown = sum(o['verdict'] in ('FLY TOMORROW', 'POSSIBLE') for o in res)
        said = all(any('arrived' in n for n in o['notes']) and o['status'] == 'partial' for o in res)
        short = all(o['verdict'] == 'FLY TOMORROW' or any('too few arrived' in n for n in o['notes']) or o['best']['why']['share'] < 0.9 for o in res)
        check(f'{d} with {k} of 31 versions lost: never silent (FLY {fly}, FLY or POSSIBLE {shown} of 10), says how many arrived, flags a short run', shown == 10 and said and short)
    o, v, c = run(d, lose(8)); check(f'{d} with 8 of 31 lost: run not used, falls back or errors loudly', o['verdict'] != 'none' or c == 2, v[:110])
o, v, c = run('2026-02-13', lambda d: [], lambda d: []); check('no forecast at all: ERROR and exit code 2', o['verdict'] == 'ERROR' and c == 2, v[:80])
late = lambda d: [] if str(d) == '2026-02-14' else full(d)
o, v, c = run('2026-02-14', late); check('today\'s run missing: reads yesterday\'s and says so', o['run_days_old']['gefs'] == 1 and any('not complete' in n for n in o['notes']), v[:120] + ' level ' + o['verdict'])
half = lambda d: [r for r in full(d) if r[2] <= 120]
o, v, c = run('2026-02-13', half); check('half-uploaded run (hours to 120 only): not used', o['run_days_old']['gefs'] in (1, None), v[:120])
# ---- added after the code review (23 Dec 2026)
def tcut(keep):                     # temperatures only at the hours `keep` allows
    return lambda d: [r for r in full(d) if r[1] != 't' or keep(r[2])]
o, v, c = run('2026-02-13', tcut(lambda h: h % 24 == 0)); check('temperatures only every 24 h: never a quiet day', o['verdict'] == 'ERROR' and c == 2, v[:90])
o, v, c = run('2021-12-10', tcut(lambda h: h not in (54, 60, 66))); check('no temperature within 6 h of one step, every version: run not used, said so', o['verdict'] == 'ERROR' or o['run_days_old']['gefs'] == 1, v[:90])
def tcut_some(d):
    rows = full(d); mem = sorted({r[0] for r in rows})[:5]
    return [r for r in rows if not (r[1] == 't' and r[2] in (78, 84, 90) and r[0] in mem)]
o, v, c = run('2021-12-10', tcut_some); check('a temperature hole in 5 of 31 versions: those count as not arrived, and the message says so', o['versions']['gefs'] == 26 and any('26 of 31 versions arrived' in n for n in o['notes']) and o['status'] == 'partial', v[:120] + ' | level ' + o['verdict'])
def pcut(k):
    def f(d):
        rows = full(d); mem = sorted({r[0] for r in rows})[:k]
        return [r for r in rows if not (r[0] in mem and r[2] > 216)]
    return f
o, v, c = run('2021-01-22', pcut(3)); check('3 of 31 versions stop at hour 216: the far days say how many versions reach them', any('reach' in n for n in o['notes']) and o['status'] == 'partial', v[:140])
o, v, c = run('2021-01-22', pcut(31)); check('every version stops at hour 216: the 8-days-ahead call is not made quietly', any('reach' in n for n in o['notes']) or o['status'] != 'ok', v[:140] + ' | level ' + o['verdict'])
o, v, c = run('2021-12-10', full); w = o['best']['why']
check('FLY TOMORROW dates: fly tomorrow, storm the day after, clear day and stay as in the test', w['fly_on'] == '2021-12-11' and w['storm_starts'] == '2021-12-12' and w['clear_day_window'][0] == '2021-12-15' and w['stay_through'] == '2021-12-16' and w['decision_morning'] == '2021-12-10', str({k: w[k] for k in ('fly_on', 'storm_starts', 'clear_day_window', 'clear_day_most_likely', 'stay_through', 'fly_home_from')}))
o, v, c = run('2021-12-11', full); check('the morning after, no log read: LATE row carries the storm start, no fly_on', o['verdict'] == 'LATE' and o['best']['why']['fly_on'] is None, v[:60])
import subprocess, tempfile, shutil
tmp = tempfile.mkdtemp(); shutil.copy(os.path.join(here, 'watch.py'), tmp); shutil.copy(os.path.join(here, 'rule.json'), tmp)
r = subprocess.run([sys.executable, os.path.join(tmp, 'watch.py')], capture_output=True, text=True)
check('a broken install (modules missing): VERDICT: ERROR and exit code 2', r.returncode == 2 and 'VERDICT: ERROR' in r.stdout, r.stdout.strip().split('\n')[-1][:100])
def boom(d): raise RuntimeError('host unreachable')
o, v, c = run('2026-02-13', full, boom); check('one forecast host down: the other is read, status partial, said so', o['verdict'] == 'FLY TOMORROW' and o['status'] == 'partial' and any('ecmwf could not be read' in n for n in o['notes']), v[:120])
# ---- the mornings after a call: the watcher remembers it (reads its own log) and tracks the storm
watch.sql = lambda q: [dict(read='2021-12-10', level='FLY TOMORROW', why=dict(fly_on='2021-12-11', clear_day='2021-12-15', stay_through='2021-12-16'))]
watch.argv = ['watch.py', '--earlier']
def run_e(date):
    watch.F.gefs_day = full; watch.F.ecmwf_day = lambda d: []; watch.argv = ['watch.py', '--date', date, '--earlier']; watch.NOTES.clear(); watch.RAWP.clear()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): watch.main()
    except SystemExit: pass
    s = buf.getvalue(); return json.loads(s[:s.rindex('VERDICT')])
for d, want in (('2021-12-11', True), ('2021-12-14', True), ('2021-12-19', True), ('2021-12-21', False)):
    o = run_e(d); got = 'earlier_call' in o
    if want: check(f'{d}: the verdict is TRACKING, never LATE or quiet (the forecast level today is kept: {o.get("forecast_level_today")})', o['verdict'] == 'TRACKING')
    check(f'{d}: earlier call {"carried" if want else "dropped (over)"}; first dry day after snow: {o["tracking"]["first_dry_day_after_snow"]}', got == want)
o = run_e('2021-12-14'); check('the morning before the clear day: tracking names it (not silence)', ((o['tracking']['first_dry_day_after_snow'] or {}).get('gefs') or {}).get('day') in ('2021-12-15', '2021-12-16'), str(o['tracking']))
o, v, c = run('2026-01-20', full); check('a quiet day stays quiet', o['verdict'] in ('none', 'WATCHING'), v)
sys.exit(1 if bad else 0)
