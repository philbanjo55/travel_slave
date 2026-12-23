#!/usr/bin/env python3
"""Gauntlet item: the LIVE watcher's own code (watch.py, untouched) run on every stored start day, against the test
harness (ab.py). Only the download is replaced by the stored files; completeness checks, rounding, scales, the rule and
the verdict are watch.py's.   python3 replay_watch.py [--json out.json]
Compared from 1 Mar 2024 (before that the European files are on the older grid, which the test rescales and the
watcher, reading today's grid, does not need to)."""
import sys, os, io, json, csv, gzip, glob, collections, contextlib, datetime as dt
argv0 = sys.argv[:]; sys.argv = ['x', 'x']
import ab, chase as C
import watch
day = C.day; here = os.path.dirname(os.path.abspath(__file__))
ROWS = {}
for src in ('ecmwf', 'gefs'):
    d = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(here, src, '*.csv.gz'))):
        for r in csv.DictReader(gzip.open(f, 'rt')):
            d[r['init']].append((r['member'], r['kind'], int(r['hour']), float(r['value'])))
    ROWS[src] = d
def fake(src):
    return lambda d: ROWS[src].get(d.strftime('%Y%m%d'), ROWS[src].get(str(d), []))
k0 = next(iter(ROWS['ecmwf'])); print('init key looks like', k0, file=sys.stderr)
watch.F.ecmwf_day = fake('ecmwf'); watch.F.gefs_day = fake('gefs'); watch.nws = lambda: {}
E_run, G_run = ab.load('ecmwf'), ab.load('gefs')
A27 = dict(ab.BASE)
days = sorted(i for i in E_run.M if i in G_run.M and i >= C.D(2024, 3, 1))
cells = same = 0; diffs = []; verd = collections.Counter(); go_w = go_t = 0
for i in days:
    watch.argv = ['watch.py', '--date', str(i)]; watch.NOTES.clear()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): watch.main()
    except SystemExit: pass
    t = buf.getvalue(); o = json.loads(t[:t.rindex('VERDICT')])
    verd[o['verdict']] += 1
    for row in o['days']:
        L = row['days_ahead']
        if not 2 <= L <= 7: continue
        w = row['verdict'] == 'GO'
        e = ab.fires(E_run, i, L, A27, lost_as_no=True) is not None; g = ab.fires(G_run, i, L, A27, lost_as_no=True) is not None
        t_ = e or g
        cells += 1; same += w == t_; go_w += w; go_t += t_
        if w != t_: diffs.append((str(i), L, 'watcher GO' if w else 'watcher not GO', row['ecmwf']['payoff_5in'], row['gefs']['payoff_5in'], 'test: ecmwf %s gefs %s' % (e, g)))
out = dict(days=len(days), cells=cells, same=same, watcher_go_cells=go_w, test_go_cells=go_t, verdicts=dict(verd), differences=diffs[:40])
print(json.dumps(out, indent=1))
if '--json' in argv0: json.dump(out, open(argv0[argv0.index('--json') + 1], 'w'), indent=1)
