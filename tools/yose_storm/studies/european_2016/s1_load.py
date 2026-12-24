#!/usr/bin/env python3
"""Question 1: what the European set holds, morning by morning, and what share of mornings can be judged.
  python3 s1_load.py      -> results_s1_load.json, prints the tables"""
import os, json, glob, collections, datetime as dt
import eulib as E
from eulib import C, ab, AR, day, D

OUT = {}
# ---- what the fetch reports say
rep = {}
for f in sorted(glob.glob(os.path.join(E.WB2DIR, '*.report.json'))):
    s = json.load(open(f))['summary']
    rep[s['month']] = {k: s[k] for k in ('days_in_month', 'runs_in_store', 'runs_with_data', 'runs_complete', 'runs_absent', 'runs_failed', 'p_leads_rebuilt', 'p_leads_missing', 't_leads_missing', 'leads_with_fewer_than_50_members', 'status', 'rows')}
OUT['fetch_reports'] = rep
csvs = sorted(os.path.basename(f)[:7] for f in glob.glob(os.path.join(E.WB2DIR, '*.csv.gz')))
want = [f'{y}-{m:02d}' for y in range(2016, 2024) for m in (1, 2, 3, 11, 12) if (y, m) <= (2023, 3)]
OUT['months_wanted'] = len(want); OUT['months_landed'] = csvs; OUT['months_missing'] = [m for m in want if m not in csvs]
print('WB2 months wanted', len(want), 'landed', len(csvs), 'missing', OUT['months_missing'])
tf = os.path.join(E.TFILL, 'report.json')
OUT['tfill'] = json.load(open(tf)) if os.path.exists(tf) else None

# ---- coverage by winter, three ways of treating a missing temperature lead
def judged(run, i):
    """leads 3..8 that can be judged that morning (arrive.fires would return a count)"""
    return [L for L in range(3, 9) if E.count(run, i, L) is not None]
def cover(run):
    w = collections.defaultdict(lambda: collections.Counter())
    for i in sorted(run.M):
        if i.month not in (11, 12, 1, 2, 3): continue
        wy = C.wyear(i); j = judged(run, i)
        w[wy]['runs'] += 1; w[wy]['usable_by_truth'] += C.usable(i)
        w[wy]['all_leads_3_8'] += len(j) == 6; w[wy]['some_lead'] += 0 < len(j) < 6; w[wy]['no_lead'] += len(j) == 0
        w[wy]['leads_judged'] += len(j)
        w[wy]['members_%d' % len(run.M[i])] += 1
    return w
def winter_days(wy):
    d = D(wy - 1, 11, 1); n = 0
    while d <= D(wy, 3, 31): n += 1; d += day
    return n
modes = (('as fetched (project reader only)', dict(tfill=False)), ('with the 6-hour neighbours fetched here (tfill)', dict(tfill=True)), ('6-hour neighbours, then what is still missing from 12 h away (sensitivity)', dict(tfill=True, fill_t=True)))
cov = {}
for nm, kw in modes:
    run, pm0 = E.european('all', **kw)
    w = cover(run); cov[nm] = {wy: dict(v, winter_days=winter_days(wy)) for wy, v in sorted(w.items())}
    tot = collections.Counter()
    for v in w.values(): tot.update({k: x for k, x in v.items() if not k.startswith('members')})
    cov[nm]['total'] = dict(tot)
    print(f'\n== {nm}: winter | calendar days | runs in the files | all six target days judged | some | none | usable (truth reaches)')
    for wy, v in sorted(w.items()):
        mem = {k[8:]: x for k, x in v.items() if k.startswith('members')}
        print(f"   {wy}  {winter_days(wy):3}  {v['runs']:3}  {v['all_leads_3_8']:3}  {v['some_lead']:3}  {v['no_lead']:3}  {v['usable_by_truth']:3}   versions per run {mem}")
    print(f"   all  runs {tot['runs']}  fully judged {tot['all_leads_3_8']} ({100 * tot['all_leads_3_8'] / tot['runs']:.1f}%)  partly {tot['some_lead']}  not at all {tot['no_lead']}  target days judged {tot['leads_judged']} of {6 * tot['runs']} ({100 * tot['leads_judged'] / (6 * tot['runs']):.1f}%)")
OUT['coverage'] = cov

# ---- sanity: the storms that must light up (main configuration)
run, pm0 = E.european('all'); E.install(run, pm0); E.american()
def med_total(run, i):
    v = []
    for snow, am, pm, tw in run.M[i]:
        x = [snow.get(n) for n in range(1, 9)]
        if None not in x: v.append(sum(x))
    v.sort()
    return round(v[len(v) // 2], 1) if v else None
san = []
print('\n== sanity: morning | European best count (any target 1-8 days ahead; payoff = 5 in+ then dry) | middle version: snow on the floor in the next 8 reports (in) | truth: new snow reported that morning')
for a_, b_ in ((D(2019, 1, 28), D(2019, 2, 12)), (D(2021, 1, 18), D(2021, 1, 31))):
    d = a_
    while d <= b_:
        if d in run.M:
            best = None
            for L in range(1, 9):
                R = AR.rule(0.9, E.WIN); r = ab.share(run, d, L, dict(R, trip=2 if L + 1 <= 9 else 1))
                if r and (best is None or r[0] > best[0]): best = (r[0], r[1], L)
            row = dict(morning=str(d), best=None if best is None else f'{round(best[0] * best[1])} of {best[1]} for {d + best[2] * day}', median_8day_snow_in=med_total(run, d), station_new_snow_in=C.snow(d))
        else: row = dict(morning=str(d), best='no run')
        san.append(row); print('  ', row)
        d += day
OUT['sanity'] = san
# the scale: what the project's own fit gives on the longer record (a diagnostic, NOT used)
orig = C.load_fc
F = {}; F.update(E.read_wb2())
if glob.glob(os.path.join(E.TFILL, '*.csv.gz')):
    for i, mem in C.load_fc(E.TFILL).items():
        for k, (Pp, T) in mem.items():
            if i in F and k in F[i]: F[i][k][1].update(T)
Bw = C.build(F); Bs = C.build(C.load_fc('ecmwf')); Ball = dict(Bw); Ball.update(Bs)
def fit(B, sel=lambda i: True):
    ii = sorted(i for i in B if i.month in (11, 12, 1, 2, 3) and sel(i))
    return C.fit_scale(B, ii)
fits = {'WB2 months only (2016 - Mar 2023)': fit(Bw), 'stored open data only (Nov 2023 on)': fit(Bs), 'all': fit(Ball),
        'WB2 complete store only (2018-2022)': fit(Bw, lambda i: D(2018, 1, 1) <= i <= D(2022, 12, 31))}
for wy in sorted({C.wyear(i) for i in Ball}): fits[f'all but winter {wy}'] = fit(Ball, lambda i, wy=wy: C.wyear(i) != wy)
print('\n== chase.fit_scale (scale, storm days observed, days) on the European set, for information; the study uses 0.907:')
for k, v in fits.items(): print('  ', k, v)
OUT['scale_fits'] = fits
E.jdump(OUT, 'results_s1_load.json')
