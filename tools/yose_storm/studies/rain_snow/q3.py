#!/usr/bin/env python3
"""Q3: do other fields in the public files separate rain from snow on the valley floor better than the 850 hPa ratio?
Sample (sample.py): wet station days (>= 0.3 in water) with station TMIN <= 2.5 C, picked without looking at a forecast;
40 GEFS run-days and 40 ECMWF run-days, versions 0-10, report days 1 and 2 (hours 24-66). New fields in new/*.csv
(fetch_new.py); the versions' own 6-hour water and T850 come from the stored files (same run, same versions).
Every predictor is the water-weighted mean over the report day's four 6-hour periods and then the mean of the 11 versions."""
import os, csv, gzip, json, glob, collections, numpy as np
import lib, truth
C = lib.C; day = lib.day; SRC = lib.SRC
out = open(lib.HERE + '/q3.txt', 'w')
def pr(*a):
    s = ' '.join(str(x) for x in a); print(s); out.write(s + '\n')
FLOOR = 1220.0
S = json.load(open(lib.HERE + '/sample.json')); WDAYS = {lib.D.fromisoformat(x) for x in S['days']}

def stored(src, inits):
    """{init: {member: ({hour: p}, {hour: t850})}} read straight from the stored month files"""
    need = collections.defaultdict(set)
    for i in inits: need[i[:4] + '-' + i[4:6]].add(i)
    R = {}
    for ym, ii in need.items():
        for r in csv.DictReader(gzip.open(os.path.join(SRC, src, ym + '.csv.gz'), 'rt')):
            if r['init'] not in ii: continue
            m = R.setdefault(r['init'], {}).setdefault(int(r['member']), ({}, {}))
            m[0 if r['kind'] == 'p' else 1][int(r['hour'])] = float(r['value'])
    return R
def new(src, init):
    R = {}
    f = os.path.join(lib.HERE, 'new', f'{src}_{init}.csv')
    for r in csv.DictReader(open(f)):
        R.setdefault(int(r['member']), {}).setdefault(r['field'], {})[int(r['hour'])] = float(r['value'])
    return R

def cases(src):
    files = sorted(glob.glob(os.path.join(lib.HERE, 'new', src + '_*.csv')))
    inits = [os.path.basename(f).split('_')[1][:8] for f in files]
    ST = stored(src, inits); rows = []
    for init in inits:
        i = C.pd(init); N = new(src, init)
        for n in (1, 2):
            d = i + n * day
            if d not in WDAYS: continue
            t = truth.T(d); hrs = [n * 24 + k for k in (0, 6, 12, 18)]
            per = collections.defaultdict(list)
            for mem, fields in N.items():
                if mem not in ST.get(init, {}): continue
                P, T = ST[init][mem]
                if src == 'ecmwf' and i < lib.D(2024, 2, 29): P = {h: v / 0.89 for h, v in P.items()}
                p = np.array([P.get(h, np.nan) for h in hrs]); t850 = np.array([C.t_at(T, h) or np.nan for h in hrs]) - 273.15
                if np.isnan(p).any() or np.isnan(t850).any(): continue
                if any(h not in fields.get('t700', {}) for h in hrs): continue
                w = p if p.sum() >= 0.5 else np.ones(4)
                def wm(x): return float((w * x).sum() / w.sum())
                t700 = np.array([fields['t700'][h] for h in hrs]) - 273.15; z700 = np.array([fields['z700'][h] for h in hrs]); t2 = np.array([fields['t2m'][h] for h in hrs]) - 273.15
                zf = z700 + t700 / 6.0 * 1000.0                      # freezing level from the 700 hPa temperature, 6.0 C per km below it
                per['t850'].append(wm(t850)); per['ratio850'].append(wm(lib.ratio_cur(t850)))
                per['t700'].append(wm(t700)); per['zf700'].append(wm(zf)); per['t2m'].append(wm(t2))
                per['above'].append(wm(((zf - 300.0) > FLOOR).astype(float)))            # share of the water falling with the snow level (freezing level - 300 m) above the floor
                if 'r700' in fields: per['r700'].append(wm(np.array([fields['r700'][h] for h in hrs])))
                if 'z0c' in fields and all(h in fields['z0c'] for h in hrs): per['z0c'].append(wm(np.array([fields['z0c'][h] for h in hrs])))
                if 'csnow' in fields and all(h in fields['csnow'] for h in hrs): per['csnow'].append(wm(np.array([fields['csnow'][h] for h in hrs])))
                per['fwater'].append(float(p.sum()))
            if len(per['t850']) < 8: continue
            r = dict(src=src, i=i, n=n, d=d, snow=t['snow'], water=t['water'], slr=t['slr'], tmin=t['tmin'], nmem=len(per['t850']))
            for k, v in per.items(): r[k] = float(np.mean(v))
            # version-level: share of the versions whose own snow level is above the floor for most of their water
            r['share_above'] = float(np.mean(np.array(per['above']) >= 0.5)); r['share_rain850'] = float(np.mean(np.array(per['ratio850']) < 2.0))
            rows.append(r)
    # one case per verification day: the shortest lead
    best = {}
    for r in rows:
        if r['d'] not in best or r['n'] < best[r['d']]['n']: best[r['d']] = r
    return sorted(best.values(), key=lambda r: r['d'])

def auc(score, y):
    y = np.asarray(y, bool); s = np.asarray(score, float)
    o = np.argsort(s, kind='mergesort'); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    for v in np.unique(s):
        m = s == v
        if m.sum() > 1: r[m] = r[m].mean()
    return float((r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum()))
def spearman(a, b):
    def rk(x):
        o = np.argsort(x); r = np.empty(len(x)); r[o] = np.arange(len(x)); 
        for v in np.unique(x):
            m = x == v
            if m.sum() > 1: r[m] = r[m].mean()
        return r
    return float(np.corrcoef(rk(np.asarray(a, float)), rk(np.asarray(b, float)))[0, 1])
def logit_fit(X, y, l2=1e-2, it=60):
    X1 = np.c_[np.ones(len(X)), X]; b = np.zeros(X1.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-np.clip(X1 @ b, -30, 30))); Wd = p * (1 - p) + 1e-9
        H = X1.T @ (X1 * Wd[:, None]) + l2 * np.eye(len(b)); g = X1.T @ (y - p) - l2 * b
        b = b + np.linalg.solve(H, g)
    return b
def loo_prob(X, y):
    X = np.asarray(X, float); X = X.reshape(len(y), -1); mu = X.mean(0); sd = X.std(0) + 1e-9; Z = (X - mu) / sd; p = np.zeros(len(y))
    for k in range(len(y)):
        m = np.arange(len(y)) != k; b = logit_fit(Z[m], y[m]); p[k] = 1 / (1 + np.exp(-np.clip(np.r_[1, Z[k]] @ b, -30, 30)))
    return p

SIGN = {'t850': -1, 'ratio850': 1, 't700': -1, 'zf700': -1, 't2m': -1, 'above': -1, 'z0c': -1, 'csnow': 1, 'r700': 1, 'share_above': -1, 'share_rain850': -1}
LABEL = {'ratio850': "850 hPa ratio (the watcher's curve)", 't850': '850 hPa temperature', 't700': '700 hPa temperature', 'zf700': 'freezing level from T700 (6 C/km)', 't2m': '2 m temperature (model ground)',
         'above': 'share of water with snow level above floor', 'z0c': 'model 0 C isotherm height (GEFS pgrb2b)', 'csnow': 'categorical snow (GEFS)', 'r700': '700 hPa humidity',
         'share_above': 'share of versions: snow level above floor', 'share_rain850': 'share of versions: 850 ratio under 2'}
J = {}
ALL = {s: cases(s) for s in ('gefs', 'ecmwf')}
for src in ('gefs', 'ecmwf'):
    R = ALL[src]
    pr(f'\n================ {src}: {len({r["i"] for r in R})} run-days used, {len(R)} verification cases ({sum(r["n"] == 1 for r in R)} one day ahead, {sum(r["n"] == 2 for r in R)} two), versions per case {min(r["nmem"] for r in R)}-{max(r["nmem"] for r in R)}')
    for name, sel in (('days 1+2', lambda r: True), ('day 1 only', lambda r: r['n'] == 1)):
        B = [r for r in R if sel(r)]
        cl = [r for r in B if r['snow'] >= 1 or r['snow'] < 0.1]; y = np.array([r['snow'] >= 1 for r in cl])
        pr(f'-- {name}: {len(B)} cases; snow (1 in+) {y.sum()}, rain (< 0.1 in) {(~y).sum()}, in between {len(B) - len(cl)}')
        pr('   predictor | AUC snow vs rain | rank corr with the station snow-to-water ratio | leave-one-out: Brier of P(snow), misclassified at 50%')
        rng = np.random.default_rng(7); base = None
        for k in ('ratio850', 't850', 't700', 'zf700', 't2m', 'above', 'z0c', 'csnow', 'r700', 'share_above', 'share_rain850'):
            if any(k not in r for r in B): continue
            x = np.array([r[k] for r in cl]) * SIGN[k]; a = auc(x, y)
            sp = spearman([r[k] * SIGN[k] for r in B], [r['slr'] for r in B])
            p = loo_prob(x, y.astype(float)); br = float(np.mean((p - y) ** 2)); mis = int(((p >= 0.5) != y).sum())
            if k == 'ratio850': base = x
            # paired bootstrap of the AUC difference against the 850 hPa ratio
            diffs = []
            for _ in range(2000):
                ix = rng.integers(0, len(y), len(y))
                if y[ix].sum() in (0, len(ix)): continue
                diffs.append(auc(x[ix], y[ix]) - auc(base[ix], y[ix]))
            diffs = np.array(diffs)
            pr(f'   {LABEL[k]:45} | {a:.3f} (vs 850 ratio {np.mean(diffs):+.3f}, 90% {np.quantile(diffs, .05):+.3f} to {np.quantile(diffs, .95):+.3f}, better in {100 * np.mean(diffs > 0):.0f}%) | {sp:+.2f} | {br:.3f}, {mis} of {len(y)}')
            J[f'{src}|{name}|{k}'] = dict(auc=a, diff=float(np.mean(diffs)), lo=float(np.quantile(diffs, .05)), hi=float(np.quantile(diffs, .95)), spearman=sp, brier=br, mis=mis, n=len(y))
        # does the free-air temperature add to the 850 hPa one?
        for combo in (('t850', 't700'), ('t850', 't2m'), ('t850', 'zf700', 't2m')):
            X = np.array([[r[k] for k in combo] for r in cl]); p = loo_prob(X, y.astype(float))
            pr(f'   two together, {" + ".join(combo):28} leave-one-out Brier {np.mean((p - y) ** 2):.3f}, misclassified {int(((p >= 0.5) != y).sum())} of {len(y)}, AUC {auc(p, y):.3f}')
    # the cases the 850 hPa reading gets most wrong
    pr('   cases: date, days ahead | station snow in / station water in, TMIN | T850, 850 ratio | T700, freezing level m, snow level above floor (share of water) | T2m' + (' | 0C isotherm m, cat. snow' if src == 'gefs' else ''))
    for r in sorted(R, key=lambda r: r['d']):
        flag = ''
        if r['snow'] < 0.1 and r['ratio850'] >= 3: flag = '  <- rain, read as snow by the 850 ratio'
        if r['snow'] >= 1 and r['ratio850'] < 1.5: flag = '  <- snow, read as rain by the 850 ratio'
        extra = f" | {r['z0c']:5.0f} {r['csnow']:.2f}" if src == 'gefs' and 'z0c' in r else ''
        pr(f"   {r['d']} +{r['n']} | {r['snow']:4.1f} / {r['water'] / 25.4:4.2f}  {r['tmin']:+5.1f} | {r['t850']:+5.1f} {r['ratio850']:4.1f} | {r['t700']:+6.1f} {r['zf700']:5.0f} {r['above']:.2f} | {r['t2m']:+5.1f}{extra}{flag}")
# the same days in both sets
pr('\n================ the same verification days in both sets (one or two days ahead): do the two models agree, and which reading is closer between them?')
G = {(r['d'], r['n']): r for r in ALL['gefs']}; E = {(r['d'], r['n']): r for r in ALL['ecmwf']}
com = sorted(set(G) & set(E))
if com:
    for k in ('t850', 't700', 'zf700', 't2m'):
        d = np.array([E[c][k] - G[c][k] for c in com]); pr(f'   {LABEL[k]:40} ECMWF - GEFS: mean {d.mean():+.2f}, sd {d.std():.2f}, largest {np.abs(d).max():.2f}  ({len(com)} cases)')
    J['common'] = len(com)
json.dump(J, open(lib.HERE + '/q3.json', 'w'), indent=1)
