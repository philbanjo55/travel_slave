#!/usr/bin/env python3
"""Shared pieces for the afternoon-read study. Runs the LIVE watcher's own code (watch.py v3, read-only source) on
stored 00 UTC runs and on fetched 12 UTC runs. Nothing in the source folder is written."""
import sys, os, io, json, csv, gzip, glob, collections, contextlib, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = '/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
os.environ.setdefault('ARRIVE_CACHE', os.path.join(HERE, 'cache'))
os.makedirs(os.environ['ARRIVE_CACHE'], exist_ok=True)
sys.dont_write_bytecode = True
sys.path.insert(0, SRC)
_argv = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR
import watch
sys.argv = _argv
day = C.day
watch.setup(); watch.PROBE = False; watch.nws = lambda: {}; watch.alerts = lambda: []
watch.NOMINAL['gefs'] = 31; watch.NEED_N['gefs'] = 24; watch.RULE['scale']['gefs'] = ab.SCALE['gefs']
watch.F.ecmwf_day = lambda d: []

_STORED = None
def stored():
    """stored 00 UTC GEFS runs: {YYYYMMDD: [(member, kind, hour, value)]}"""
    global _STORED
    if _STORED is None:
        _STORED = collections.defaultdict(list)
        for f in sorted(glob.glob(os.path.join(SRC, 'gefs', '*.csv.gz'))):
            for r in csv.DictReader(gzip.open(f, 'rt')):
                _STORED[r['init']].append((r['member'], r['kind'], int(r['hour']), float(r['value'])))
    return _STORED

def pm_rows(d):
    """the fetched 12 UTC run of day d, hours as stored (6..240 from 12 UTC); None if not fetched"""
    f = os.path.join(HERE, 'gefs12', d.strftime('%Y%m%d') + '.csv.gz')
    if not os.path.exists(f): return None
    return [(r['member'], r['kind'], int(r['hour']), float(r['value'])) for r in csv.DictReader(gzip.open(f, 'rt'))]

def shift12(rows):
    """THE ALIGNMENT. A 12 UTC run's hour h is valid at (day d 12 UTC + h) = (day d 00 UTC + h + 12). The watcher reads
    report day n from hours n*24 .. n*24+18 counted from 00 UTC of the read day, so every hour of the 12 UTC run is
    relabelled h + 12 (the same as subtracting 12 from the hours the reading asks for): its hours 12, 18, 24, 30 become
    24, 30, 36, 42 = report day 1 = 10 AM local today to 10 AM tomorrow, exactly as for the morning run."""
    return [(m, k, h + 12, v) for m, k, h, v in rows]

def read(d, rows):
    """watch.py's own main() for read day d on the given GEFS rows (already on the 00 UTC hour scale)"""
    watch.F.gefs_day = lambda dd: rows if dd == d else []
    watch.argv = ['watch.py', '--date', str(d)]; watch.NOTES.clear(); watch.RAWP.clear()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): watch.main()
    except SystemExit: pass
    t = buf.getvalue(); o = json.loads(t[:t.rindex('VERDICT')])
    return o

def am(d):
    return read(d, stored().get(d.strftime('%Y%m%d'), []))
def pm(d):
    r = pm_rows(d)
    return None if r is None else read(d, shift12(r))

def wetmap(o):
    w = o['wet_day_share_by_date']['gefs']; t = dt.date.fromisoformat(o['read'])
    return [w.get(str(t + n * day)) for n in range(9)]
def storm_start(o, L, thr=0.5):
    """watch.storm_start recomputed from the watcher's own printed wet-day shares (any L, whatever the level)"""
    w = wetmap(o); e = None
    for n in (L - 1, L - 2, L):
        if n < 0 or n > 8: continue
        if w[n] is not None and w[n] + 1e-9 >= thr: e = n; break
    if e is None: return L
    while e - 1 >= 0 and w[e - 1] is not None and w[e - 1] + 1e-9 >= thr: e -= 1
    return e
def cells(o):
    """per days-ahead L: 5 in count, counted, storm start, tomorrow dry, timing, level"""
    out = {}; w = wetmap(o); dry1 = w[1] is not None and w[1] + 1e-9 < 0.5
    for row in o['days']:
        L = row['days_ahead']; c = row['gefs']['payoff_5in']
        sf = storm_start(o, L)
        out[L] = dict(L=L, X=row['first_day'], k=None if c is None else c[0], n=None if c is None else c[1], sf=sf, dry1=dry1,
                      timing=(sf == 2 and dry1), level=row['level'], wet=row['gefs']['wet_day_share'])
    return out
