#!/usr/bin/env python3
"""Step 2: reproduce what the project already has for the European set (Nov 2023 on) before any new winter is added.
  a. exam.py's stored tables results/exam_ecmwf_all.json and exam_ecmwf_all_lowscale.json, row for row, with exam's own
     functions on the stored files (and what scale the fit gives: where 0.907 and 0.857 come from)
  b. the arrive-rule numbers quoted in the docs for the European set (B = 2 trips / 2 prizes; trips_ec.py's readout)
  c. this study's loader with part='stored' gives the same Run as arrive.load('ecmwf'), value for value
  d. the American baseline through this folder's path: A0 (3-8) 8 / 8, B 15 / 12
"""
import os, sys, json
import eulib as E
from eulib import C, ab, AR, WC, day
sys.path.insert(0, E.SRC)
_a = sys.argv[:]; sys.argv = ['x', 'x']
import exam as X, tune as T
sys.argv = _a
OUT = {}
ok_all = True
def check(name, cond, detail=''):
    global ok_all
    ok_all = ok_all and bool(cond)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else '')); OUT[name] = dict(ok=bool(cond), detail=str(detail))

# ---- a. exam tables
def exam_rows(scale_env=None):
    if scale_env is None: os.environ.pop('SCALE_ecmwf', None)
    else: os.environ['SCALE_ecmwf'] = str(scale_env)
    B, s = X.scaled('ecmwf', lambda i: True)
    allin = sorted(i for i in B if C.usable(i))
    import collections
    nver = collections.Counter(len(B[i]) for i in allin).most_common(1)[0][0]
    eps = T.episodes(allin); rows = []
    for need in (C.MIN_IN, 5.0):
        for twice in (False, True):
            for L in range(1, 8):
                for sh in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
                    rows.append(dict(lead=L, share=sh, need=need, twice=twice, **T.grade(B, allin, L, 1.0, nver, sh, need, twice, eps)))
    os.environ.pop('SCALE_ecmwf', None)
    return s, len(allin), nver, len(eps), rows
import csv, gzip
def old_station(sid):
    """the valley station as chase.py read it BEFORE the truth fix of 23 Dec 2026 (commit bb6961c1): with the 2-14 Jan
    2024 rows that are another site's reports. In memory only, for this check."""
    out = {}
    for r in csv.reader(gzip.open(os.path.join(E.SRC, 'stations', sid + '.csv.gz'), 'rt')):
        if r[0] == 'ID' or r[4] == 'P' or r[5] or r[1] < '19991001': continue
        out.setdefault(C.pd(r[1]), {})[r[2]] = int(r[3])
    return out
VAL_NOW = C.VAL
for truth in ('today', 'before the Jan 2024 truth fix'):
    C.VAL = VAL_NOW if truth == 'today' else old_station('USC00049855')
    for name, env in (('exam_ecmwf_all', None), ('exam_ecmwf_all_lowscale', 0.857)):
        st = json.load(open(os.path.join(E.SRC, 'results', name + '.json')))
        s, n, nver, ne, rows = exam_rows(env)
        same = sum(a == b for a, b in zip(rows, st['rows']))
        msg = f'{same} of {len(st["rows"])} rows; scale {s} (stored note: {st["note"]}); start days {n}; versions {nver}; episodes {ne} (stored {st["episodes"]})'
        if truth == 'today':
            print(f'INFO {name} with the truth as chase.py reads it today: {msg}'); OUT[name + ' | truth today'] = msg
        else:
            check(f'{name}: rows identical, truth as it was when the file was written', same == len(st['rows']) == len(rows), msg)
C.VAL = VAL_NOW
# where the scales come from
Bm = C.build(C.load_fc('ecmwf'))
allm = sorted(i for i in Bm if i.month in (11, 12, 1, 2, 3))
f_all = C.fit_scale(Bm, allm); f_us = C.fit_scale(Bm, [i for i in allm if C.usable(i)])
print('fit_scale on every Nov-Mar stored start day (exam.py):', f_all, '| on start days the truth reaches (chase.usable):', f_us)
OUT['scale_fits'] = dict(all_winter_days=f_all, usable_days=f_us)
# without the 0.4-degree correction
orig = C.load_fc
import glob, gzip, csv
def raw_fc(src):
    F = {}
    for f in sorted(glob.glob(os.path.join(E.SRC, src, '*.csv.gz'))):
        for r in csv.DictReader(gzip.open(f, 'rt')):
            m = F.setdefault(C.pd(r['init']), {}).setdefault(r['member'], ({}, {}))
            m[0 if r['kind'] == 'p' else 1][int(r['hour'])] = float(r['value'])
    return F
Braw = C.build(raw_fc('ecmwf'))
f_raw = C.fit_scale(Braw, [i for i in sorted(Braw) if i.month in (11, 12, 1, 2, 3)])
f_raw_us = C.fit_scale(Braw, [i for i in sorted(Braw) if i.month in (11, 12, 1, 2, 3) and C.usable(i)])
print('same fit WITHOUT the /0.89 grid correction on runs before 29 Feb 2024: all winter days', f_raw, '| usable', f_raw_us)
OUT['scale_fits'].update(no_grid_correction_all=f_raw, no_grid_correction_usable=f_raw_us)

# ---- b. arrive on the stored European set
AR.RUNS['ecmwf'], AR.PM0['ecmwf'] = AR.load('ecmwf')
ref = {}
for nm, r in (('B', AR.B), ('strong', (0.9, (3, 8), 'last', 5.0, 0.5)), ('A0 2-7', AR.A0)):
    tr = AR.trips(('ecmwf',), *r)
    ref[nm] = [(str(t['i']), round(t['share'], 3), str(t['X']), t['out']) for t in sorted(tr, key=lambda t: t['i'])]
    print(f'arrive, stored European set, {nm}: {len(tr)} trips, {sum(t["out"] == "prize" for t in tr)} prizes', ref[nm])
check('arrive B on the stored European set = 2 trips / 2 prizes (docs/tests/yose_storm_arrive_2026-12-23.md)', len(ref['B']) == 2 and all(x[3] == 'prize' for x in ref['B']), ref['B'])
OUT['arrive_stored'] = ref
old = ab.sim(AR.RUNS['ecmwf'], dict(ab.BASE, win=(2, 7)))
print('old GO rule (9 in 10, 2-7 days, arrive the last day) on the stored European set:', len(old), 'trips,', sum(o == 'prize' for _, _, o, _ in old), 'prizes', [(str(i), str(Xd), o) for Xd, L, o, i in old])
OUT['old_go_stored'] = [(str(i), str(Xd), o) for Xd, L, o, i in old]

# ---- c. this study's loader, stored part only, against arrive.load
run, pm0 = E.european('stored')
a = AR.RUNS['ecmwf']
same_inits = run.inits == a.inits
same_M = all(run.M[i] == a.M[i] for i in a.M) and set(run.M) == set(a.M)
same_pm = all(pm0[i] == AR.PM0['ecmwf'][i] for i in a.M)
check('this loader (stored part) == arrive.load("ecmwf"): start days, every version, every value', same_inits and same_M and same_pm, f'{len(a.inits)} usable start days, {len(a.M)} runs')
E.install(run, pm0)
for nm, sh in (('B', 0.6), ('strong', 0.9)):
    tr, ung = E.run_trigger('ecmwf', None, sh)
    got = [(str(t['i']), round(t['share'], 3), str(t['X']), t['out']) for t in tr]
    check(f'harness trips ({nm}) == arrive.trips on the stored European set', got == ref[nm], got)

# ---- d. the American baseline
E.american()
for nm, sh, want in (('A0 3-8', 0.9, (8, 8)), ('B', 0.6, (15, 12))):
    tr = []
    for s in E.BIG: tr += E.run_trigger(s, None, sh)[0]
    t = E.tally(tr)
    check(f'American big sets {nm} = {want[0]} trips / {want[1]} prizes', (t['trips'], t['prize']) == want, t)
    OUT['american_' + nm] = [E.facts(x) for x in sorted(tr, key=lambda x: x['i'])]
print('ALL REPRODUCED' if ok_all else 'NOT REPRODUCED: STOP')
E.jdump(OUT, 'results_s0_reproduce.json')
