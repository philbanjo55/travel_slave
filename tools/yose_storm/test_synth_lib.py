"""Synthetic-run harness (from the test-suite reviewer, 23 Dec 2026): runs watch.py (never --log, PROBE off) on stored or synthetic runs.
Synthetic runs are written in "hours after 00 UTC of the read day" and converted to each run's own hours."""
import sys, os, io, json, csv, gzip, glob, collections, contextlib, datetime as dt
RV = os.path.dirname(os.path.abspath(__file__)); SRC = os.environ.get('WATCH_DIR', RV)
sys.path.insert(0, SRC)
_a = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, watch
sys.argv = _a
day = dt.timedelta(days=1)
watch.setup(); watch.PROBE = False
_real_sql = watch.sql
def no_sql(q): raise AssertionError('sql called without a stub: ' + q[:60])
watch.sql = no_sql

def stored(folder):
    d = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(SRC, folder, '*.csv.gz'))):
        for r in csv.DictReader(gzip.open(f, 'rt')): d[r['init']].append((r['member'], r['kind'], int(r['hour']), float(r['value'])))
    return d

def run(date, gefs=None, ecmwf=None, extra=(), sql=None, alerts=None, nws=None, nominal=None):
    """gefs / ecmwf: fn(d, cyc=0) -> rows, or None = nothing on the host. Returns (json, verdict line, exit code)"""
    empty = lambda d, cyc=0: []
    watch.F.gefs_day = gefs or empty; watch.F.ecmwf_day = ecmwf or empty
    watch.alerts = (lambda: alerts) if alerts is not None else (lambda: [])
    watch.nws = (lambda: nws) if nws is not None else (lambda: {})
    watch.sql = sql or no_sql
    watch.NOMINAL.update(nominal or {'ecmwf': 50, 'gefs': 31}); watch.NEED_N.update({'ecmwf': 40, 'gefs': 25} if not nominal else {k: int(v * 0.8) for k, v in nominal.items()})
    watch.argv = ['watch.py'] + (['--date', date] if date else []) + list(extra)
    watch.NOTES.clear(); watch.RAWP.clear(); watch.RAWT.clear(); watch.CYC = 0
    buf = io.StringIO(); code = 0
    try:
        with contextlib.redirect_stdout(buf): watch.main()
    except SystemExit as e: code = e.code
    t = buf.getvalue()
    return json.loads(t[:t.rindex('VERDICT')]), t[t.rindex('VERDICT'):].strip(), code

# ---------------------------------------------------------------- synthetic runs
P_HOURS = {'gefs': list(range(6, 241, 6)), 'ecmwf': list(range(24, 241, 6)), 'ecmwf234': list(range(24, 235, 6)),
           'gefs_pm': list(range(6, 241, 6)), 'ecmwf_pm': list(range(12, 241, 6))}
T_HOURS = {'gefs': list(range(6, 241, 6)), 'ecmwf': list(range(24, 229, 12)), 'ecmwf234': list(range(24, 229, 12)),
           'gefs_pm': list(range(6, 241, 6)), 'ecmwf_pm': list(range(12, 229, 12))}

def member(layout, snow_days=(), mm=20.0, tk=270.0, shift=0, rain_pm=()):
    """one version. snow_days: days after the READ day (0 = today) on which it snows: `mm` of water spread over the
    18 hours from 10 AM that day (three 6-hour amounts), so the next morning's report has it and that next day's own
    afternoon is dry. shift = hours this run started before 00 UTC of the read day (24 = yesterday's run; -12 = today's 12 UTC run).
    rain_pm: days with 2 mm between 10 AM and 4 PM only."""
    P = {}; T = {}
    wet = {}
    for n in snow_days:
        for H in (n * 24 + 24, n * 24 + 30, n * 24 + 36): wet[H] = wet.get(H, 0) + mm / 3
    for n in rain_pm: wet[n * 24 + 24] = wet.get(n * 24 + 24, 0) + 2.0
    for h in P_HOURS[layout]:
        H = h - shift                      # hours after 00 UTC of the read day
        P[h] = round(wet.get(H, 0.0), 2)
    for h in T_HOURS[layout]: T[h] = tk
    return P, T

def rows(layout, groups, first=0):
    """groups: [(count, kwargs for member())] -> the rows a fetch returns; versions numbered from `first`"""
    out = []; k = first
    for count, kw in groups:
        for _ in range(count):
            P, T = member(layout, **kw)
            out += [(k, 'p', h, v) for h, v in P.items()] + [(k, 't', h, v) for h, v in T.items()]
            k += 1
    return out

def host(by_day):
    """{date string: rows} -> fetch function (a day not listed = nothing on the host)"""
    return lambda d, cyc=0: by_day.get(str(d), [])

RESULTS = []
def check(name, cond, info=''):
    RESULTS.append((name, bool(cond), str(info)))
    print(('PASS ' if cond else 'FAIL ') + name + ('  | ' + str(info) if info else ''))

def brief(o):
    b = o.get('best') or {}; w = b.get('why') or {}
    return dict(verdict=o['verdict'], status=o['status'], src=w.get('source'), call=f"{w.get('calling')}/{w.get('counted')}", other=w.get('other_forecast'),
                fly_on=w.get('fly_on'), storm_starts=w.get('storm_starts'), clear_day=w.get('clear_day'), stay=w.get('stay_through'), home=w.get('fly_home_from'), run_old=o['run_days_old'])
