#!/usr/bin/env python3
"""Step 2 (diagnostic): the seven rain-led storms named in the brief, morning by morning. For each morning in the 9
days before the storm's first strict prize day: the best count among the target days that aim at a prize day of the
storm (the count covers the target day or the day after), the forecast class of today .. +3 (watch.day_kind), the
wet-day start and the real-snow start for that target, and which timing would have worked. Shows on which mornings,
if any, each variant could have flown, and why not on the others. Writes results_storms.json."""
import rtlib as RT
AR, C, day = RT.AR, RT.C, RT.day
RT.setup()
D = C.D
STORMS = [('11-13 Jan 2017', D(2017, 1, 10), D(2017, 1, 14)), ('1-2 Dec 2018', D(2018, 11, 30), D(2018, 12, 3)), ('15-18 Feb 2019', D(2019, 2, 15), D(2019, 2, 19)),
          ('25-30 Dec 2021', D(2021, 12, 24), D(2021, 12, 31)), ('Nov 2022', D(2022, 11, 7), D(2022, 11, 11)), ('15-19 Jan 2023', D(2023, 1, 14), D(2023, 1, 20)),
          ('Feb 2024', D(2024, 2, 1), D(2024, 2, 29))]
P = RT.P_STRICT
OUT = {}
for name, a, b in STORMS:
    pz = [a + k * day for k in range((b - a).days + 1) if P.get(a + k * day)]
    print(f'===== {name}: strict prize days {[str(d) for d in pz]}')
    if not pz: OUT[name] = dict(prize_days=[], mornings=[]); continue
    # Feb 2024 holds two separate storms; each prize day is shown with its own mornings
    groups = []
    for d in pz:
        if groups and (d - groups[-1][-1]).days <= 2: groups[-1].append(d)
        else: groups.append([d])
    OUT[name] = dict(prize_days=[str(d) for d in pz], episodes=[])
    for g in groups:
        rows = []
        print(f'  -- prize {[str(d) for d in g]}: floor snow by report day ' + ', '.join(f"{(g[0] + k * day).strftime('%d %b')} {C.snow(g[0] + k * day)}" for k in range(-6, 1)))
        for back in range(9, 0, -1):
            i = g[0] - back * day
            src = next((s for s in RT.BIG if i in AR.RUNS[s].M and i in AR.RUNS[s].inits), None)
            if src is None: continue
            run = AR.RUNS[src]; R = AR.rule(0.6, (2, 8)); best = None
            for L in range(2, 9):
                X = i + L * day
                if not any(X == d or X + day == d for d in g): continue
                k, tot = RT.count(run, i, L, R)
                if k is None or tot < run.nver * 0.8: continue
                if best is None or k / tot > best[0] / best[1] + 1e-9: best = (k, tot, L)
            kinds = [RT.kind(run, i, n) for n in range(0, 5)]
            if best is None:
                rows.append(dict(morning=str(i), count=None, kinds=kinds)); print(f'    {i} no target day covered | {kinds}'); continue
            k, tot, L = best
            ok = [nm for nm in ('P', 'V1', 'V2', 'V3', 'P3', 'V1r', 'V2r', 'V3r') if RT.TIMING[nm](run, i, L) is not None]
            bar = 'strong' if k / tot + 1e-9 >= 0.9 else 'B' if k / tot + 1e-9 >= 0.6 else '-'
            ms = sorted(m[0].get(2) for m in run.M[i] if m[0].get(2) is not None)
            tw = [m[3].get(2) for m in run.M[i] if m[3].get(2) is not None]; wat = sorted(x[1] for x in tw); tmp = sorted(x[0] / x[1] for x in tw if x[1] >= 1)
            row = dict(morning=str(i), set=src, count=f'{k} of {tot}', share=round(k / tot, 2), bar=bar, target=str(i + L * day), lead=L, kinds=kinds, wet_start=RT.pstart(run, i, L), real_snow_start=RT.rstart(run, i, L),
                       timing_ok=ok, tomorrow_any_snow=round(RT.snow_share(run, i, 1, 0.1), 2), tomorrow_1in=round(RT.snow_share(run, i, 1, 1.0), 2), tomorrow_median_snow_in=round(ms[len(ms) // 2], 1) if ms else None,
                       tomorrow_median_water_mm=round(wat[len(wat) // 2], 1) if wat else None, tomorrow_median_850_c=round(tmp[len(tmp) // 2], 1) if tmp else None,
                       truth_snow_tomorrow_in=C.snow(i + 2 * day), truth_snow_today_in=C.snow(i + day))
            rows.append(row)
            print(f"    {i} {row['count']:9} {bar:6} target {row['target']} (+{L}) | today..+4 {kinds} | wet start +{row['wet_start']} real-snow start {'+' + str(row['real_snow_start']) if row['real_snow_start'] is not None else 'none'} | "
                  f"tomorrow: any snow {row['tomorrow_any_snow']:.0%}, 1 in+ {row['tomorrow_1in']:.0%}, middle {row['tomorrow_median_snow_in']} in on {row['tomorrow_median_water_mm']} mm at {row['tomorrow_median_850_c']} C | "
                  f"fell: today {row['truth_snow_today_in']} tomorrow {row['truth_snow_tomorrow_in']} | timing ok: {', '.join(ok) or 'none'}")
        OUT[name]['episodes'].append(dict(prize_days=[str(d) for d in g], mornings=rows))
RT.jdump(OUT, 'results_storms.json')
