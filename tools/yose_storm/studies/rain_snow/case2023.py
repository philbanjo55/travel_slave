"""The 26 Mar 2023 call (the rain/snow miss): what the other fields said. Fetches GEFS runs 26 and 28 Mar 2023 for the
report of 29 Mar (hours 72-90 of the 26th, 24-42 of the 28th), versions 0-10, into new_case/ (kept apart from the sample)."""
import os, sys, csv, numpy as np
import fetch_new as FN, lib
FN.OUT = os.path.join(lib.HERE, 'new_case')
for init, hours in (('20230326', [72, 78, 84, 90]), ('20230328', [24, 30, 36, 42])):
    f = os.path.join(FN.OUT, f'gefs_{init}.csv')
    if not os.path.exists(f):
        rows = FN.gefs(init, hours, list(range(11)))
        with open(f, 'w') as o:
            o.write('init,member,field,hour,value\n')
            for mem, k, h, v in sorted(rows): o.write(f'{init},{mem},{k},{h},{v:.3f}\n')
    R = {}
    for r in csv.DictReader(open(f)): R.setdefault(r['field'], {}).setdefault(int(r['hour']), []).append(float(r['value']))
    print('run', init, '(report of 29 Mar 2023: station 1.5 in snow on 1.34 in water, TMIN -1.1 C)')
    for h in hours:
        t7 = np.mean(R['t700'][h]) - 273.15; z7 = np.mean(R['z700'][h])
        print(f"  hour {h}: T700 {t7:+.1f} C, freezing level from T700 {z7 + t7 / 6 * 1000:.0f} m, model 0C isotherm {np.mean(R['z0c'][h]):.0f} m (versions {min(R['z0c'][h]):.0f}-{max(R['z0c'][h]):.0f}), T2m {np.mean(R['t2m'][h]) - 273.15:+.1f} C, cat. snow {np.mean(R['csnow'][h]):.2f}")
