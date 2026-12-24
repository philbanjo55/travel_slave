#!/usr/bin/env python3
"""The LIVE watcher's own code (watch.py, version 3) run on every stored start day, against the test harness
(arrive.py): the level of every (day, days-ahead) cell and the fly-tomorrow days. Only the download is replaced by the
stored files.   python3 replay_fly.py [--json out.json]"""
import sys, os, io, json, csv, gzip, glob, collections, contextlib
argv0 = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR
import watch
day = C.day; here = os.path.dirname(os.path.abspath(__file__))
def rows(src):
    d = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(here, src, '*.csv.gz'))):
        for r in csv.DictReader(gzip.open(f, 'rt')):
            d[r['init']].append((r['member'], r['kind'], int(r['hour']), float(r['value'])))
    return d
watch.setup(); watch.PROBE = False; watch.nws = lambda: {}; watch.alerts = lambda: []
AR.runs(); AR.RUNS['ecmwf'], AR.PM0['ecmwf'] = AR.load('ecmwf')
OUT = {}
for src, slot, nver in (('gefs', 'gefs', 31), ('gefs11', 'gefs', 21), ('ecmwf', 'ecmwf', 50)):
    R = rows(src); run = AR.RUNS[src]
    watch.F.gefs_day = (lambda d: R.get(d.strftime('%Y%m%d'), [])) if slot == 'gefs' else (lambda d: [])
    watch.F.ecmwf_day = (lambda d: R.get(d.strftime('%Y%m%d'), [])) if slot == 'ecmwf' else (lambda d: [])
    watch.NOMINAL[slot] = nver; watch.NEED_N[slot] = int(nver * 0.8); watch.RULE['scale'][slot] = ab.SCALE[src]
    cells = same = 0; diffs = []; lv = collections.Counter(); flydays = set(); posdays = set(); stale = 0
    for i in run.inits:
        watch.argv = ['watch.py', '--date', str(i)]; watch.NOTES.clear(); watch.RAWP.clear()
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf): watch.main()
        except SystemExit: pass
        t = buf.getvalue(); o = json.loads(t[:t.rindex('VERDICT')])
        if o['run_days_old'][slot] != 0: stale += 1; continue          # the watcher fell back to the day before: not the same forecast
        lv[o['verdict']] += 1
        if o['verdict'] == 'FLY TOMORROW': flydays.add(i)
        if o['verdict'] in ('FLY TOMORROW', 'POSSIBLE'): posdays.add(i)
        dry = AR.fdry(run, i, 1)
        for row in o['days']:
            L = row['days_ahead']
            if L < 3: continue
            s = {x: AR.fires(run, i, L, AR.rule(x, (3, 8))) is not None for x in (0.9, 0.6, 0.5)}
            sf = AR.fstart(run, i, L); sf = L if sf is None else sf
            exp = 'FLY TOMORROW' if s[0.9] and sf == 2 and dry else 'POSSIBLE' if s[0.6] and sf == 2 and dry else 'LATE' if s[0.6] and (sf < 2 or (sf == 2 and not dry)) else 'HEADS-UP' if s[0.5] else 'low'
            got = {'none': 'low', 'WATCHING': 'low', 'UNDER THE BAR': 'HEADS-UP'}.get(row['level'], row['level'])
            cells += 1; same += got == exp
            if got != exp: diffs.append((str(i), L, 'watcher ' + got, 'test ' + exp, row[slot]['payoff_5in'], row.get('why')))
    strong = {t.i for t in AR.simulate(run, AR.rule(0.9, (3, 8)), 'last')}; b = {t.i for t in AR.simulate(run, AR.rule(0.6, (3, 8)), 'last')}
    OUT[src] = dict(days=len(run.inits), day_old_fallback=stale, cells=cells, same=same, verdicts=dict(lv), differences=diffs[:30],
                    test_strong_trips=len(strong), strong_trip_mornings_called_FLY=len(strong & flydays), test_B_trips=len(b), B_trip_mornings_called_FLY_or_POSSIBLE=len(b & posdays),
                    watcher_FLY_days=len(flydays), watcher_FLY_or_POSSIBLE_days=len(posdays))
    print(src, json.dumps({k: v for k, v in OUT[src].items() if k != 'differences'})); [print('   DIFF', d) for d in diffs[:12]]
if '--json' in argv0: json.dump(OUT, open(argv0[argv0.index('--json') + 1], 'w'), indent=1, default=str)
# pass / fail (reviewer, 23 Dec 2026): the American sets must agree on every cell and every trip morning must be called;
# the European set may differ only on runs before 29 Feb 2024 (older grid, which the test rescales and the live watcher never reads)
bad = []
for src in ('gefs', 'gefs11'):
    o = OUT[src]
    if o['same'] != o['cells']: bad.append(f"{src}: {o['cells'] - o['same']} cells differ")
    if o['strong_trip_mornings_called_FLY'] != o['test_strong_trips']: bad.append(f'{src}: a strong trip morning is not called FLY TOMORROW')
    if o['B_trip_mornings_called_FLY_or_POSSIBLE'] != o['test_B_trips']: bad.append(f'{src}: a possible trip morning is not called')
    if o['watcher_FLY_days'] != o['test_strong_trips']: bad.append(f"{src}: {o['watcher_FLY_days']} FLY TOMORROW mornings against {o['test_strong_trips']} tested trips")
late = [d for d in OUT['ecmwf']['differences'] if d[0] >= '2024-02-29']
if late: bad.append(f'ecmwf: {len(late)} cells differ on the present grid')
print('REPLAY', 'FAIL: ' + '; '.join(bad) if bad else 'PASS')
sys.exit(1 if bad else 0)
