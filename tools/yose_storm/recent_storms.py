#!/usr/bin/env python3
"""Would the watcher have caught the last storms? (Phil, 23 Dec 2026.) The live watcher's own code, fed BOTH stored
forecasts as it is live, on every morning of the last winters; then each clear day with fresh snow in the record
(the strict prize; from 8 Dec 2026 the valley cameras) against what it said on the mornings before.
  python3 recent_storms.py [from-date]"""
import sys, os, io, json, csv, gzip, glob, collections, contextlib
a = sys.argv[1:]; sys.argv = ['x', 'x']
import chase as C, ab, watch
day = C.day; here = os.path.dirname(os.path.abspath(__file__))
FROM = C.D.fromisoformat(a[0]) if a else C.D(2024, 11, 1)
def rows(folder):
    d = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(here, folder, '*.csv.gz'))):
        if os.path.basename(f)[:7] < str(FROM)[:7]: continue
        for r in csv.DictReader(gzip.open(f, 'rt')): d[r['init']].append((r['member'], r['kind'], int(r['hour']), float(r['value'])))
    return d
G, E = rows('gefs'), rows('ecmwf')
watch.setup(); watch.PROBE = False; watch.nws = lambda: {}; watch.alerts = lambda: []
watch.F.gefs_day = lambda d, cyc=0: G.get(d.strftime('%Y%m%d'), []); watch.F.ecmwf_day = lambda d, cyc=0: E.get(d.strftime('%Y%m%d'), [])
OUT = {}
days = sorted({C.D(int(k[:4]), int(k[4:6]), int(k[6:])) for k in set(G) | set(E)})
for d in days:
    if d < FROM: continue
    watch.argv = ['watch.py', '--date', str(d)]; watch.NOTES.clear(); watch.RAWP.clear(); watch.RAWT.clear()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): watch.main()
    except SystemExit: pass
    t = buf.getvalue(); OUT[d] = json.loads(t[:t.rindex('VERDICT')])
P = ab.TR['strict']
prize = sorted(d for d in P if P[d] and d >= FROM)
# camera prize-like days after the station record ends (from the scoreboard, 23 Dec 2026)
cam = [C.D(2026, 12, 22)]
def wet(d):
    s = C.snow(d + day); e = C.ERA.get(d)
    return (s or 0) >= 0.1 or (e is not None and e[3] > C.DRY_TRUTH)
def storm_start(X):
    k = 1
    while k < 14 and wet(X - k * day): k += 1
    return X - (k - 1) * day
res = []
for X in prize + cam:
    S = storm_start(X) if X in P else None
    seq = []; fly = None; poss = None; head = None
    for back in range(8, 0, -1):
        m = X - back * day; o = OUT.get(m)
        if not o: seq.append(f'{m.strftime("%d %b")} -'); continue
        hit = None
        for c in o['calls']:
            cd = C.D.fromisoformat(c['clear_day_window'][0])
            if abs((cd - X).days) <= 1 or cd == X - 2 * day:
                if hit is None or watch.LEVELS.index(c['level']) > watch.LEVELS.index(hit['level']): hit = c
        if hit:
            seq.append(f"{m.strftime('%d %b')} {hit['level']} ({hit['source'][0].upper()} {hit['calling']}/{hit['counted']}; other {hit['other_forecast']['calling']}/{hit['other_forecast']['counted']})")
            if hit['level'] == 'FLY TOMORROW' and fly is None: fly = (m, hit)
            if hit['level'] == 'POSSIBLE' and poss is None: poss = (m, hit)
            if hit['level'] == 'HEADS-UP' and head is None: head = (m, hit)
        else: seq.append(f"{m.strftime('%d %b')} {o['verdict'] if o['verdict'] in ('none', 'WATCHING') else 'other storm'}")
    snow = C.fresh(X) if X in P else None
    if fly: grade = f"CAUGHT: FLY TOMORROW on {fly[0]} (fly {fly[1]['fly_on']})"
    elif poss: grade = f"POSSIBLE only on {poss[0]} (fly {poss[1]['fly_on']}; your call)"
    else:
        late = [s for s in seq if ' LATE ' in s]; ub = [s for s in seq if 'UNDER THE BAR' in s]
        why = 'called only once the snow was a day away or already falling (no dry day left to get in)' if late else 'sat under the bar on the workable morning' if ub else 'heads-up only, never firmed up' if head else 'never reached half the versions'
        grade = 'NOT CATCHABLE under the be-in-first rule: ' + why
    res.append((X, S, snow, grade, seq))
for X, S, snow, grade, seq in res:
    print(f"\n{X.strftime('%a %d %b %Y')}: clear with fresh snow" + (f" ({snow:.1f} in in the last reports; wet spell began {S.strftime('%d %b')})" if snow is not None else ' (cameras)'))
    print('  ' + grade)
    print('  mornings before: ' + ' | '.join(seq[-6:]))
print('\nFLY TOMORROW / POSSIBLE mornings in the period and what followed:')
for d in sorted(OUT):
    o = OUT[d]
    if o['verdict'] in ('FLY TOMORROW', 'POSSIBLE'):
        w = o['best']['why']; cd = C.D.fromisoformat(w['clear_day_window'][0])
        got = [x for x in prize + cam if -1 <= (x - cd).days <= 2]
        print(f"  {d} {o['verdict']} ({w['source']} {w['calling']}/{w['counted']}, other {w['other_forecast']['calling']}/{w['other_forecast']['counted']}) clear day {w['clear_day_window'][0]}: " + ('prize ' + ', '.join(str(x) for x in got) if got else ('not graded yet' if cd > C.TRUTH_END or (ab.TR['strict'].get(cd) is None and ab.TR['strict'].get(cd + day) is None) else 'NO prize')))

print('\nEvery snow of 3 in+ on the valley floor in the period (station record), whether or not a clear day followed:')
snowy = sorted(d for d in ab.TR['fresh'] if d >= FROM and (ab.TR['fresh'][d] or 0) >= C.MIN_IN)
groups = []
for d in snowy:
    if groups and (d - groups[-1][-1]).days <= 2: groups[-1].append(d)
    else: groups.append([d])
for g in groups:
    top = max(ab.TR['fresh'][d] for d in g); pz = [x for x in prize if g[0] - day <= x <= g[-1] + 2 * day]
    calls = []
    for back in range(9, -1, -1):
        m = g[0] - back * day; o = OUT.get(m)
        if o and o['verdict'] in ('FLY TOMORROW', 'POSSIBLE', 'HEADS-UP', 'LATE', 'UNDER THE BAR'): calls.append(f"{m.strftime('%d %b')} {o['verdict']}")
    print(f"  {g[0].strftime('%d %b %Y')} to {g[-1].strftime('%d %b')}: up to {top:.0f} in | " + ('clear day with fresh snow: ' + ', '.join(x.strftime('%d %b') for x in pz) if pz else 'no clear day with fresh snow') + ' | watcher: ' + (', '.join(calls) if calls else 'nothing at heads-up or above'))
