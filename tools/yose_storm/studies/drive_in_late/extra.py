#!/usr/bin/env python3
"""Extras: (1) the road reading laid over the trips (ROAD below, from the per-trip table), reachable prizes and ranges;
(2) S split by the forecast storm start (tomorrow = still in before the snow; today = snow or rain already);
(3) the European 50-version set, 3 winters; (4) which base trip changes on the 5-version set."""
import sys, os, json, collections, random
import late as L
AR, C, ab = L.AR, L.C, L.ab
day = C.day; D = C.D
AR.runs()
# road reading per call morning: (S drive-in, N drive-in): 'A' drivable AWD chains carried, 'B' chain control from Mariposa / chains may have to go on,
# 'X' park or road shut that morning, 'U' unknown; third item: can he get in by the prize day at all (True / False / None unknown)
ROAD = {'2017-01-08': ('X', 'A', True), '2018-03-15': ('A', 'A', True), '2019-02-01': ('A', 'X', True), '2019-02-08': ('B', 'B', True),
        '2019-02-15': ('B', 'B', True), '2019-11-25': ('A', 'B', True), '2020-03-14': ('A', 'A', True), '2021-01-26': ('X', 'X', False),
        '2021-12-25': ('A', 'B', True), '2022-11-06': ('A', 'A', True), '2022-12-07': ('A', 'A', True), '2023-01-14': ('X', 'X', None),
        '2023-02-24': ('X', 'X', False), '2023-03-03': ('X', 'X', False), '2023-03-27': ('U', 'U', None)}
srcs = AR.BIG; W = L.winters(srcs)
def boot(tr, key, n=5000, seed=3):
    ws = L.allws(srcs); rng = random.Random(seed); by = collections.defaultdict(float)
    for t in tr: by[t['wy']] += key(t)
    v = sorted(sum(by[w] for w in [rng.choice(ws) for _ in ws]) / W for _ in range(n))
    return round(v[int(.05 * n)], 2), round(v[int(.95 * n)], 2)
print('== 1. road reading over the trips (big forecasts)')
for name, fly, col in (('S fly the day of the call', 0, 0), ('N fly the day after', 1, 1)):
    ld = [t for t in L.run_set(srcs, fly=fly) if t['kind'] == 'LD']
    cls = collections.Counter(); reach_lo = reach_hi = 0
    for t in ld:
        r = ROAD[str(t['i'])]; t['road'] = r[col]; cls[r[col]] += 1
        ok = bool(t['reach']) and r[2] is not False
        t['r_hi'] = 1.0 if ok else 0.0                        # unknown roads counted as reachable
        t['r_lo'] = 1.0 if (ok and r[2] is True) else 0.0     # unknown roads counted as not reachable
        reach_lo += t['r_lo']; reach_hi += t['r_hi']
    n = len(ld); p = sum(t['out'] == 'prize' for t in ld)
    print(f"  {name}: {n} trips, strict prize {p} ({p / n:.0%}); drive-in morning: drivable AWD + chains carried {cls['A']}, chain control from Mariposa likely {cls['B']}, shut {cls['X']}, unknown {cls['U']}")
    print(f"      reachable prize: {reach_lo:.0f} to {reach_hi:.0f} of {n} ({reach_lo / n:.0%}-{reach_hi / n:.0%}); a winter {reach_lo / W:.2f}-{reach_hi / W:.2f}; winters resampled (5-95%): low reading {boot(ld, lambda t: t['r_lo'])}, high reading {boot(ld, lambda t: t['r_hi'])}")
    print(f"      shut on the drive-in morning: {cls['X']} of {n} ({cls['X'] / n:.0%})")
print('\n== 2. S split by the forecast storm start on the call morning (post-hoc, not in the plan)')
ld = [t for t in L.run_set(srcs, fly=0) if t['kind'] == 'LD']
for sf, name in ((1, 'storm forecast to start TOMORROW (fly today = still in first)'), (0, 'storm forecast to start TODAY')):
    g = [t for t in ld if (t['sf'] >= 1) == (sf == 1)]
    infirst = [t for t in g if t['snow_fly'] < 1 and t['snow_before'] < 1]
    print(f"  {name}: {len(g)} trips, prize {sum(t['out'] == 'prize' for t in g)}, no floor snow before or on the fly day {len(infirst)}, under 1 in on the drive-in day too {sum(t['snow_in'] < 1 for t in infirst)}, park open on a prize day {sum(bool(t['reach']) for t in g)}")
    for t in g: print(f"      call {t['i']} sf {t['sf']} | {t['out']} | snow fly day {t['snow_fly']:.1f}, drive-in day {t['snow_in']:.1f}, 3 d before {t['snow_before']:.1f} | road {ROAD[str(t['i'])][0]}")
r5 = [t for t in L.run_set(('reforecast',), fly=0) if t['kind'] == 'LD']
for sf, name in ((1, 'R5: storm starts TOMORROW'), (0, 'R5: storm starts TODAY')):
    g = [t for t in r5 if (t['sf'] >= 1) == (sf == 1)]
    infirst = [t for t in g if t['snow_fly'] < 1 and t['snow_before'] < 1]
    print(f"  {name}: {len(g)} trips, prize {sum(t['out'] == 'prize' for t in g)}, nothing {sum(t['out'] == 'nothing' for t in g)}, no floor snow before or on the fly day {len(infirst)}, and under 1 in on the drive-in day {sum(t['snow_in'] < 1 for t in infirst)}")
print('\n== 3. European 50 versions (Nov 2023 - Mar 2026, truth to Oct 2026)')
AR.RUNS['ecmwf'], AR.PM0['ecmwf'] = AR.load('ecmwf')
We = len(AR.RUNS['ecmwf'].inits) / 151.0
for name, kw in (('base alone', dict(lwin=(9, 8))), ('S', dict(fly=0)), ('N', dict(fly=1))):
    tr = L.sim(AR.RUNS['ecmwf'], **kw)
    print(f'  {name}: {We:.1f} winters'); 
    for t in tr: print(L.line(t))
print('\n== 4. 5-version set: base trips alone and beside LD')
b0 = [t for t in L.run_set(('reforecast',), lwin=(9, 8))]
b1 = [t for t in L.run_set(('reforecast',), fly=0)]
for t in b0: print('  alone ' + L.line(t)[:200])
for t in b1:
    if t['kind'] == 'base' or any(abs((t['i'] - x['i']).days) <= 8 for x in b0): print('  +LD   ' + L.line(t)[:230])
