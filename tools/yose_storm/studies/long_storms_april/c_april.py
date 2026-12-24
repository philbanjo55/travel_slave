#!/usr/bin/env python3
"""C. April (plan: PLAN.md). The live watcher's own code on every morning 15 Mar - 20 Apr, 2021-2026, American 31-version
forecast only (March from the stored files, April from ./april/, fetched with a copy of ens_fetch.py); with --v11 the
same for 2017-2020 with the 21-version forecast (./april11/, scale and sizes as replay_fly.py sets them).
  python3 c_april.py [--v11]"""
import sys, os, io, json, csv, gzip, glob, collections, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'audit_src2', 'tools', 'yose_storm')
os.environ.setdefault('ARRIVE_CACHE', os.path.join(HERE, 'cache'))
sys.dont_write_bytecode = True
sys.path.insert(0, SRC)
a = sys.argv[1:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR, watch
day = C.day; D = C.D
V11 = '--v11' in a
P = ab.TR['strict']
YEARS = (2017, 2018, 2019, 2020) if V11 else (2021, 2022, 2023, 2024, 2025, 2026)
def rows():
    d = collections.defaultdict(list)
    files = []
    for y in YEARS:
        files.append(os.path.join(SRC, 'gefs11' if V11 else 'gefs', f'{y}-03.csv.gz'))
        files += sorted(glob.glob(os.path.join(HERE, 'april11' if V11 else 'april', f'{y}04*.csv.gz')))
    for f in files:
        if not os.path.exists(f): continue
        for r in csv.DictReader(gzip.open(f, 'rt')): d[r['init']].append((r['member'], r['kind'], int(r['hour']), float(r['value'])))
    return d
G = rows()
watch.setup(); watch.PROBE = False; watch.nws = lambda: {}; watch.alerts = lambda: []
watch.F.gefs_day = lambda d, cyc=0: G.get(d.strftime('%Y%m%d'), []); watch.F.ecmwf_day = lambda d, cyc=0: []
if V11:
    watch.NOMINAL['gefs'] = 21; watch.NEED_N['gefs'] = 16; watch.RULE['scale']['gefs'] = ab.SCALE['gefs11']
OUT = {}; missing = []; stale = []
for y in YEARS:
    d = D(y, 3, 15)
    while d <= D(y, 4, 20):
        if d.strftime('%Y%m%d') not in G: missing.append(d)
        watch.argv = ['watch.py', '--date', str(d)]; watch.NOTES.clear(); watch.RAWP.clear(); watch.RAWT.clear()
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf): watch.main()
        except SystemExit: pass
        t = buf.getvalue(); o = json.loads(t[:t.rindex('VERDICT')])
        if o.get('verdict') != 'ERROR':
            OUT[d] = o
            if o['run_days_old']['gefs']: stale.append(d)
        d += day
print(f"{'21-version, 2017-2020' if V11 else '31-version, 2021-2026'}: mornings read {len(OUT)}; run-days missing in the files {len(missing)} {[str(x) for x in missing][:12]}; read on a day-old run {len(stale)}")
def per(m, lo, hi): return [d for d in sorted(OUT) if (d.month, d.day) >= lo and (d.month, d.day) <= hi]
for name, lo, hi in (('15-31 Mar', (3, 15), (3, 31)), ('1-20 Apr', (4, 1), (4, 20))):
    ds = per(None, lo, hi); print(f'  {name}: {len(ds)} mornings, verdicts {dict(collections.Counter(OUT[d]["verdict"] for d in ds))}')
def wet(d): return AR.wet_t(d)
def fs(d): return AR.fsnow(d)
def src_snow(d):
    v = C.snow1(C.VAL, d); h = C.snow1(C.HET, d)
    return f"valley {'-' if v is None else f'{v:.1f}'} / Hetch Hetchy {'-' if h is None else f'{h:.1f}'}"
# ---- every clear day with fresh snow (strict prize) and every 3 in+ snow in the window
print('\n== strict prize days 16 Mar - 25 Apr and what the watcher said on the mornings before')
lo_hi = [(D(y, 3, 16), D(y, 4, 25)) for y in YEARS]
prize = sorted(d for d in P if P[d] and any(a_ <= d <= b_ for a_, b_ in lo_hi))
for X in prize:
    seq = []; best = None
    for back in range(9, 0, -1):
        m = X - back * day; o = OUT.get(m)
        if not o: seq.append(f"{m.strftime('%d %b')} -"); continue
        hit = None
        for c in o['calls']:
            cd = D.fromisoformat(c['clear_day'])
            if -2 <= (cd - X).days <= 1:
                if hit is None or watch.LEVELS.index(c['level']) > watch.LEVELS.index(hit['level']): hit = c
        # the plain count for the prize day itself (5 in+, the day or the next)
        row = next((r for r in o['days'] if r['first_day'] in (str(X), str(X - day))), None)
        cnt = max((r['gefs']['payoff_5in'] or [0, 0] for r in o['days'] if r['first_day'] in (str(X), str(X - day))), default=[0, 0], key=lambda x: x[0])
        cnt3 = max((r['gefs']['payoff'] or [0, 0] for r in o['days'] if r['first_day'] in (str(X), str(X - day))), default=[0, 0], key=lambda x: x[0])
        seq.append(f"{m.strftime('%d %b')} {hit['level'] if hit else '.'} 5in {cnt[0]}/{cnt[1]} 3in {cnt3[0]}/{cnt3[1]}" + (f" start d+{hit['storm_starts_in_days']}" if hit else ''))
        if hit and (best is None or watch.LEVELS.index(hit['level']) > watch.LEVELS.index(best[1]['level'])): best = (m, hit)
    k = 1
    while k < 14 and wet(X - k * day): k += 1
    print(f"\n  {X.strftime('%a %d %b %Y')}: {C.fresh(X):.1f} in in the last reports ({src_snow(X)}; day before {src_snow(X - day)}); wet spell began {(X - (k - 1) * day).strftime('%d %b')}")
    print('    best level: ' + (f"{best[1]['level']} on {best[0]} ({best[1]['calling']}/{best[1]['counted']})" if best else 'nothing at heads-up or above'))
    for s in seq: print('      ' + s)
print('\n== every FLY TOMORROW / POSSIBLE / LATE / HEADS-UP / UNDER THE BAR morning, 15 Mar - 20 Apr, and what followed')
for d in sorted(OUT):
    o = OUT[d]
    if o['verdict'] not in ('FLY TOMORROW', 'POSSIBLE', 'LATE', 'HEADS-UP', 'UNDER THE BAR'): continue
    w = o['best']['why']; cd = D.fromisoformat(w['clear_day'])
    got = [x for x in sorted(P) if P[x] and -1 <= (x - cd).days <= 3]
    sn = sum(fs(d + k * day) for k in range(0, (cd - d).days + 1))
    print(f"  {d} {o['verdict']:13} {w['calling']}/{w['counted']} clear day {w['clear_day']} storm start d+{w['storm_starts_in_days']} | floor snow to the clear day {sn:.1f} in | " + ('prize ' + ', '.join(str(x) for x in got) if got else 'no prize') + (f" | rain risk {w['rain_risk']['level']} ({w['rain_risk']['storm_temp_c']} C)" if w.get('rain_risk') else ''))
print('\n== every snow of 3 in+ in two reports, 16 Mar - 25 Apr (either station), whether or not it cleared')
for y in YEARS:
    d = D(y, 3, 16)
    while d <= D(y, 4, 25):
        s = C.s48(d)
        if s is not None and s >= C.MIN_IN and not ((C.s48(d - day) or 0) >= C.MIN_IN):
            calls = []
            for back in range(9, -1, -1):
                o = OUT.get(d - back * day)
                if o and o['verdict'] in ('FLY TOMORROW', 'POSSIBLE', 'HEADS-UP', 'LATE', 'UNDER THE BAR'): calls.append(f"{(d - back * day).strftime('%d %b')} {o['verdict']}")
            pz = [x for x in (d + k * day for k in range(-1, 4)) if P.get(x)]
            print(f"  {d}: {s:.1f} in ({src_snow(d)}) | " + ('clear day with fresh snow: ' + ', '.join(str(x) for x in pz) if pz else 'no clear day with fresh snow') + ' | watcher: ' + (', '.join(calls) if calls else 'nothing at heads-up or above'))
        d += day
json.dump({str(d): dict(verdict=o['verdict'], calls=o['calls'], days=[dict(first_day=r['first_day'], gefs=r['gefs'], level=r['level']) for r in o['days']]) for d, o in OUT.items()},
          open(os.path.join(HERE, 'c_april_levels%s.json' % ('_v11' if V11 else '')), 'w'), indent=0)
