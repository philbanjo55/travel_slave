#!/usr/bin/env python3
"""Small extras for the report (no simulation of new rules):
 (1) base rates: how often a stay with NO forecast behind it holds a shot morning (every possible start day, Jan 2017 -
     Mar 2026 start days of the big sets; fly tomorrow, N full days from the day after), and the same on the 5-version
     period. A day that is not in the camera file counts as not a shot morning (see RESULTS.md, limits).
 (2) how often a day outside every storm window is a shot morning (what an 'unknown' day is worth)
 (3) the trips each key cell adds to the live strong rule and to the live lower bar, with the camera strip
 (4) winter-resampled ranges for the key rates"""
import sys, collections, random
import crlib as L
C, ab, AR, W, day = L.C, L.ab, L.AR, L.W, L.day
L.setup()
OUT = {}
# (1)
def base(inits, n):
    k = tot = 0
    for i in inits:
        ds = [i + j * day for j in range(2, 2 + n)]
        tot += 1; k += any(L.is_yes(d) for d in ds)
    return dict(stays=tot, with_a_shot=k, share=round(k / tot, 3))
big = sorted(set(AR.RUNS['gefs11'].inits) | set(AR.RUNS['gefs'].inits))
r5 = [i for i in AR.RUNS['reforecast'].inits if i >= L.D(2008, 11, 1)]
OUT['base'] = {f'big, {n} days': base(big, n) for n in (4, 5, 6, 8)}
OUT['base'].update({f'R5 Nov 2008 on, {n} days': base(r5, n) for n in (4, 5, 6, 8)})
for k, v in OUT['base'].items(): print('base rate,', k, v)
# shot mornings a winter the camera file knows of
yw = collections.Counter(C.wyear(d) for d in L.CAM if L.is_yes(d))
OUT['shot_mornings_by_winter'] = dict(sorted(yw.items()))
print('shot mornings by winter:', OUT['shot_mornings_by_winter'])
# (2)
lo, hi = L.D(2008, 11, 1), C.TRUTH_END
non = [d for d in L.CAM if lo <= d <= hi and d not in L.STORM_DAY and L.lab(d) not in (None, 'nopic')]
OUT['outside_storm_windows'] = dict(days=len(non), shot=sum(L.is_yes(d) for d in non), shot_days=[str(d) for d in non if L.is_yes(d)], near=sum(L.lab(d) == 'near' for d in non))
print('usable days in the file outside every storm window, Nov 2008 - end of the station record:', OUT['outside_storm_windows'])
roles = collections.defaultdict(lambda: [0, 0])
for s in L.STORMS:
    for d, r in s['roles'].items():
        if L.lab(d) not in (None, 'nopic'): roles[r][0] += 1; roles[r][1] += L.is_yes(d)
OUT['by_role'] = {k: dict(seen=v[0], shot=v[1]) for k, v in roles.items()}
print('by role:', OUT['by_role'])
# (3)
T = L.jload('results_grid_trips.json')
def key(t): return t['decided']
def same(a, b):
    """same storm: the stays overlap"""
    return not (a['stay_to'] < b['stay_from'] or b['stay_to'] < a['stay_from'])
strong = T['5 in | 0.9 | 3-8']['big']; lower = T['5 in | 0.6 | 3-8']['big']
ADD = {}
for cell in ('5 in | 0.6 | 3-8', '5 in | 0.7 | 3-8', '5 in | 0.5 | 3-8', '6 in | 0.5 | 3-8', '4 in | 0.9 | 3-8', '4 in | 0.8 | 3-8', '4 in | 0.7 | 3-8', '4 in | 0.6 | 3-8', '3 in | 0.9 | 3-8', '3 in | 0.8 | 3-8', '3 in | 0.7 | 3-8', '3 in | 0.6 | 3-8', '2 in | 0.9 | 3-8', '2 in | 0.8 | 3-8'):
    tr = T[cell]['big']
    a = [t for t in tr if not any(same(t, u) for u in strong)]; b = [t for t in tr if not any(same(t, u) for u in lower)]
    lost = [u for u in lower if not any(same(t, u) for t in tr)]
    def rows(v): return [dict(decided=t['decided'], share=t['share'], stay=f"{t['stay_from']}..{t['stay_to']}", station=t['station'], camera=t['camera'], shot=t['shot_mornings'], park_open=bool(t['shot_mornings_park_open']), missing=len(t['missing_days']), why=t['why_no_shot'], strip=t['strip']) for t in v]
    ADD[cell] = dict(trips=len(tr), new_vs_strong=rows(a), new_vs_lower=rows(b), lower_trips_not_flown=[u['decided'] for u in lost])
    c = collections.Counter(t['camera'] for t in b)
    print(f"{cell}: {len(tr)} trips | storms not flown by the strong rule {len(a)} ({dict(collections.Counter(t['camera'] for t in a))}) | storms not flown by the lower bar {len(b)} ({dict(c)}) | lower-bar storms not flown {len(lost)}")
    for t in b: print(f"      new vs the lower bar: decided {t['decided']} ({t['share']:.0%}) stay {t['stay_from']}..{t['stay_to']} station {t['station']} camera {t['camera']} shot {t['shot_mornings']} missing {len(t['missing_days'])}")
OUT['added'] = ADD
# (4) winter-resampled ranges: camera shot trips / trips
def boot(tr, n=4000, seed=7):
    by = collections.defaultdict(lambda: [0, 0])
    for t in tr: by[t['winter']][0] += 1; by[t['winter']][1] += t['camera'] == 'yes'
    ws = sorted(by); rng = random.Random(seed); v = []
    for _ in range(n):
        pick = [rng.choice(ws) for _ in ws]; a = sum(by[w][0] for w in pick); b = sum(by[w][1] for w in pick)
        if a: v.append(b / a)
    v.sort()
    return dict(lo=round(v[int(0.05 * len(v))], 2), hi=round(v[int(0.95 * len(v))], 2))
def wilson(k, n, z=1.645):
    if not n: return None
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return dict(lo=round(c - h, 2), hi=round(c + h, 2))
RNG = {}
for cell in ('5 in | 0.9 | 3-8', '5 in | 0.6 | 3-8', '3 in | 0.9 | 3-8', '3 in | 0.8 | 3-8', '3 in | 0.7 | 3-8', '4 in | 0.7 | 3-8', '5 in | 0.5 | 3-8', '3 in | 0.6 | 3-8', '2 in | 0.5 | 3-8'):
    for g in ('big', 'r5'):
        tr = T[cell][g]; k = sum(t['camera'] == 'yes' for t in tr)
        RNG[f'{cell} | {g}'] = dict(trips=len(tr), shot=k, winters_resampled_90=boot(tr) if tr else None, wilson_90=wilson(k, len(tr)))
        print(f"{cell} {g}: {k} of {len(tr)} | winters resampled 90% {RNG[f'{cell} | {g}']['winters_resampled_90']} | Wilson 90% {RNG[f'{cell} | {g}']['wilson_90']}")
# the possible band alone (6 to under 9 in 10 at 5 in) and the marginal trips of 3 in at 0.7 over the strong rule
band = [t for t in lower if t['share'] < 0.9 - 1e-9]
OUT['possible_band'] = dict(trips=len(band), shot=sum(t['camera'] == 'yes' for t in band), park_open=sum(bool(t['shot_mornings_park_open']) for t in band), station_prize=sum(t['station'] == 'prize' for t in band),
                            station_park_open=sum(t['park_open_prize'] for t in band), unanimous=sum(bool(t['shot_mornings_unanimous']) for t in band),
                            h1=[sum(t['camera'] == 'yes' for t in band if t['winter'] <= 2021), sum(1 for t in band if t['winter'] <= 2021)],
                            h2=[sum(t['camera'] == 'yes' for t in band if t['winter'] > 2021), sum(1 for t in band if t['winter'] > 2021)], wilson_90=wilson(sum(t['camera'] == 'yes' for t in band), len(band)),
                            rows=[dict(decided=t['decided'], share=t['share'], station=t['station'], camera=t['camera'], shot=t['shot_mornings'], shot_park_open=t['shot_mornings_park_open']) for t in band])
r5l = T['5 in | 0.6 | 3-8']['r5']; r5band = [t for t in r5l if t['share'] < 0.9 - 1e-9]
OUT['possible_band_r5'] = dict(trips=len(r5band), shot=sum(t['camera'] == 'yes' for t in r5band), no=sum(t['camera'] == 'no' for t in r5band), unknown=sum(t['camera'] == 'unknown' for t in r5band),
                               station_prize=sum(t['station'] == 'prize' for t in r5band), wilson_90=wilson(sum(t['camera'] == 'yes' for t in r5band), len(r5band)))
print('possible band:', {k: v for k, v in OUT['possible_band'].items() if k != 'rows'}); print('possible band R5:', OUT['possible_band_r5'])
OUT['ranges'] = RNG
L.jdump(OUT, 'results_extras.json')
