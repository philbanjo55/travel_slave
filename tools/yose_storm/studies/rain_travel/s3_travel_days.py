#!/usr/bin/env python3
"""Step 3: what fell on the travel day, counted over MORNINGS (not trips), so the sample is not thinned by the
one-trip-at-a-time rule.
 (a) every morning on which a variant's timing works for some target day at the bar, and the stored timing does not:
     the forecast class of the travel day and the floor snow that came (station reports).
 (b) ADDED AFTER LOOKING AT THE TRIPS (a lead, not a test): forecast 'dusting' days split by how warm the forecast is
     (middle version's water-weighted 850 hPa temperature for that day). The new trips' travel days were all classed
     'dusting' while 15 to 86 mm of rain was forecast at +3 to +6 C; the question is whether a warm 'dusting' behaves
     like the rain-only class (0 of 239 with an inch) or like the cold dusting.
Writes results_travel_days.json."""
import collections
import rtlib as RT
AR, C, day = RT.AR, RT.C, RT.day
RT.setup()
OUT = dict(a={}, b={})

def fc_day(run, i, n):
    """middle version's water (mm) and water-weighted 850 hPa temperature (C) for day n"""
    tw = [m[3].get(n + 1) for m in run.M[i] if m[3].get(n + 1) is not None]
    wat = sorted(x[1] for x in tw); tmp = sorted(x[0] / x[1] for x in tw if x[1] >= 1.0)
    return (wat[len(wat) // 2] if wat else None), (tmp[len(tmp) // 2] if tmp else None)

print('== (a) mornings on which the variant would fly and the stored timing would not (target day 3-8 ahead)')
for g, srcs in RT.GROUPS:
    for sh in (0.9, 0.6):
        for name in ('V1', 'V2', 'V3'):
            R = AR.rule(sh, (3, 8)); rows = []
            for s in srcs:
                run = AR.RUNS[s]
                for i in run.inits:
                    hit = None
                    for L in range(3, 9):
                        if AR.fires(run, i, L, R) is None: continue
                        a = RT.TIMING[name](run, i, L)
                        if a is None: continue
                        stored = RT.TIMING['P' if a == 1 else 'P3'](run, i, L) is not None
                        if hit is None or (hit[1] and not stored): hit = (a, stored, L)
                    if hit is None or hit[1]: continue          # the stored timing (or the earlier fly-today reading) already works
                    a = hit[0]; on = C.snow(i + (a + 1) * day); bf = C.snow(i + a * day)
                    w, t = fc_day(run, i, a)
                    rows.append(dict(morning=str(i), set=s, travel=str(i + a * day), fc_class=RT.kind(run, i, a), fc_water_mm=None if w is None else round(w, 1), fc_850_c=None if t is None else round(t, 1),
                                     snow_before_in=bf, snow_on_in=on, era_08_20_mm=RT.era_block(i + a * day, 8, 20), era_20_32_mm=RT.era_block(i + a * day, 20, 32)))
            known = [r for r in rows if r['snow_on_in'] is not None]
            byc = collections.Counter(r['fc_class'] for r in rows)
            bad = [r for r in known if r['snow_on_in'] >= RT.REAL_IN]
            d = dict(mornings=len(rows), graded=len(known), with_1in_on_travel_day=len(bad), any_snow=sum(r['snow_on_in'] >= 0.1 for r in known), most_in=max([r['snow_on_in'] for r in known], default=0),
                     with_1in_in_24h_before=sum((r['snow_before_in'] or 0) >= RT.REAL_IN for r in rows), by_class=dict(byc),
                     by_class_1in={k: sum(1 for r in bad if r['fc_class'] == k) for k in byc}, rows=rows)
            OUT['a'][f'{g}|{sh}|{name}'] = d
            print(f"  {g:3} {sh} {name}: {len(rows):3} mornings ({dict(byc)}), graded {len(known)}: 1 in+ on the travel day on {len(bad)} (by class {d['by_class_1in']}), any snow {d['any_snow']}, most {d['most_in']:.1f} in; 1 in+ in the 24 h before on {d['with_1in_in_24h_before']}")
            for r in bad: print(f"        {r['morning']} travel {r['travel']} forecast {r['fc_class']} {r['fc_water_mm']} mm at {r['fc_850_c']} C -> {r['snow_on_in']:.1f} in (reanalysis 8 AM-8 PM {r['era_08_20_mm']} mm, 8 PM-8 AM {r['era_20_32_mm']} mm)")

print('== (b) post hoc: what fell on a day the forecast (made the morning before) classed as dusting, by how warm the forecast was')
BINS = (('colder than 0 C', -99, 0.0), ('0 to +2 C', 0.0, 2.0), ('+2 to +4 C', 2.0, 4.0), ('+4 C or warmer', 4.0, 99), ('under 1 mm of water', None, None))
for s in ('gefs', 'gefs11', 'reforecast'):
    run = AR.RUNS[s]; T = collections.defaultdict(lambda: [0, 0, 0, 0.0])
    for i in run.inits:
        if RT.kind(run, i, 1) != 'dusting': continue
        sn = C.snow(i + 2 * day)
        if sn is None: continue
        w, t = fc_day(run, i, 1)
        b = 'under 1 mm of water' if t is None else next(nm for nm, lo, hi in BINS if lo is not None and lo <= t < hi)
        T[b][0] += 1; T[b][1] += sn >= RT.REAL_IN; T[b][2] += sn >= 0.1; T[b][3] = max(T[b][3], sn)
    OUT['b'][s] = {k: dict(days=v[0], with_1in=v[1], any_snow=v[2], most_in=v[3]) for k, v in T.items()}
    print(f'  {s:10} ' + ' | '.join(f'{nm}: {T[nm][0]} days, 1 in+ on {T[nm][1]}, most {T[nm][3]:.1f} in' for nm, _, _ in BINS if nm in T))
tot = collections.defaultdict(lambda: [0, 0, 0.0])
for s in OUT['b']:
    for k, v in OUT['b'][s].items(): tot[k][0] += v['days']; tot[k][1] += v['with_1in']; tot[k][2] = max(tot[k][2], v['most_in'])
OUT['b']['all'] = {k: dict(days=v[0], with_1in=v[1], most_in=v[2]) for k, v in tot.items()}
print('  all three  ' + ' | '.join(f'{nm}: {tot[nm][0]} days, 1 in+ on {tot[nm][1]} ({100 * tot[nm][1] / max(1, tot[nm][0]):.0f}%), most {tot[nm][2]:.1f} in' for nm, _, _ in BINS if nm in tot))
RT.jdump(OUT, 'results_travel_days.json')
