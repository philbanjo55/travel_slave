"""Pick the run-days for the new-field test. Verification days = wet station days (>= 0.3 in water, snow and water from the
same station) in the GEFS record whose station TMIN was <= 2.5 C (above that it never snowed: 0 of 195 wet days in the record),
chosen without looking at any forecast. Each run-day gives report day 1 and, when it is also such a day, report day 2."""
import json, random, lib, truth
C = lib.C; day = lib.day
FG = lib.load('gefs'); FE = lib.load('ecmwf')
W = []
d = lib.D(2020, 11, 2)
while d <= lib.D(2026, 3, 31):
    t = truth.T(d)
    if d.month in (11, 12, 1, 2, 3, 4) and t['slr'] is not None and t['water'] >= 7.6 and t['tmin'] is not None and t['tmin'] <= 2.5: W.append(d)
    d += day
Ws = set(W)
print('candidate days', len(W), 'snow>=1in', sum(truth.T(d)['snow'] >= 1 for d in W), 'rain (<0.1 in)', sum(truth.T(d)['snow'] < 0.1 for d in W), 'in ECMWF record', sum(d - day in FE for d in W))
rng = random.Random(20261223)
# runs: every start day i with i+1 a candidate day; a run also covers i+2. Greedy: shuffle, take runs until 40, skipping runs whose days are all covered already
runs = [d - day for d in W if d - day in FG]
rng.shuffle(runs)
picked = []; covered = set()
for i in runs:
    new = {x for x in (i + day, i + 2 * day) if x in Ws} - covered
    if not new or (i + day) in covered: continue
    picked.append(i); covered |= {x for x in (i + day, i + 2 * day) if x in Ws}
    if len(picked) == 40: break
picked.sort()
print('GEFS run-days', len(picked), 'verification days covered', len(covered), 'snow>=1', sum(truth.T(d)['snow'] >= 1 for d in covered), 'rain', sum(truth.T(d)['snow'] < 0.1 for d in covered))
ec = sorted({d - day for d in W if d - day in FE and d - day >= lib.D(2023, 11, 1)})
# ECMWF: every candidate day in its record at one day ahead, runs that are also GEFS picks first; cap 40
ecp = [i for i in ec if i in picked] + [i for i in ec if i not in picked]
ecp = sorted(ecp[:40])
cov_e = {x for i in ecp for x in (i + day, i + 2 * day) if x in Ws}
print('ECMWF run-days', len(ecp), 'verification days covered', len(cov_e), 'snow>=1', sum(truth.T(d)['snow'] >= 1 for d in cov_e), 'rain', sum(truth.T(d)['snow'] < 0.1 for d in cov_e))
json.dump(dict(gefs=[i.strftime('%Y%m%d') for i in picked], ecmwf=[i.strftime('%Y%m%d') for i in ecp], days=[str(d) for d in W]), open(lib.HERE + '/sample.json', 'w'), indent=1)
