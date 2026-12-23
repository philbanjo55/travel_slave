#!/usr/bin/env python3
"""Q2: is the snow-ratio curve right? Refit snow-per-water against the forecast 850 hPa temperature on station precipitation days.
For each wet report day (station water >= 0.1 in, snow and water from the same station) the forecast one day ahead (report day 1,
hours 18-42 of the 00Z run) gives each version's 6-hour water and T850. A curve r(T) is applied exactly as the watcher does
(per 6 hours, weighted by that version's water); predicted snow = station water x mean over versions of that ratio.
So the amount error is taken out and only the ratio is judged. Fits are graded leave-one-winter-out."""
import sys, json, collections, numpy as np
import lib, truth
C = lib.C; day = lib.day
OUT = open(lib.HERE + '/q2.txt', 'w')
def pr(*a):
    s = ' '.join(str(x) for x in a); print(s); OUT.write(s + '\n')

def cases(src, n=1, wmin=2.5):
    F = lib.load(src); R = []
    for i in sorted(F):
        if not C.usable(i): continue
        d = i + n * day; t = truth.T(d)
        if t['slr'] is None or t['water'] < wmin: continue
        P, T = F[i]
        idx = [(n * 24 + k) // 6 for k in (0, 6, 12, 18)]
        p = P[:, idx]; tc = T[:, idx] - 273.15
        ok = ~(np.isnan(p).any(1) | np.isnan(tc).any(1))
        if ok.sum() < 0.8 * len(ok): continue
        p = p[ok]; tc = tc[ok]
        R.append(dict(d=d, wy=C.wyear(d), p=p, t=tc, water=t['water'], snow=t['snow'], src=t['src'], tmin=t['tmin'], tmax=t['tmax'], set=src,
                      era_tmax=C.ERA.get(d - day, (0, 0, np.nan, 0))[2], era_tmax_d=C.ERA.get(d, (0, 0, np.nan, 0))[2]))
    return R

def pack(R):
    M = max(len(r['p']) for r in R); N = len(R)
    P = np.zeros((N, M, 4)); T = np.zeros((N, M, 4)); V = np.zeros((N, M), bool)
    for k, r in enumerate(R):
        m = len(r['p']); P[k, :m] = r['p']; T[k, :m] = r['t']; V[k, :m] = True
    W = np.array([r['water'] for r in R]) / 25.4; S = np.array([r['snow'] for r in R]); wy = np.array([r['wy'] for r in R])
    return P, T, V, W, S, wy

def eff(curve, P, T, V):
    """mean over versions of the water-weighted ratio (versions with under 0.5 mm take the plain mean of the four times)"""
    r = curve(T); w = P.sum(2)
    with np.errstate(invalid='ignore', divide='ignore'):
        e = np.where(w >= 0.5, (P * r).sum(2) / w, r.mean(2))
    return (e * V).sum(1) / V.sum(1)

def cur(k=1.0, dT=0.0): return lambda t: k * lib.ratio_cur(t + dT)
def logi(a, t0, w): return lambda t: a / (1 + np.exp(np.clip((t - t0) / max(w, 0.05), -50, 50)))
KN = np.array([-8, -5, -3, -2, -1, 0, 1, 2, 3, 4, 6], float)
def pwl(v): return lambda t: np.interp(t, KN, v)

def nm(f, x0, step, it=400):
    """Nelder-Mead, small and plain"""
    n = len(x0); X = [np.array(x0, float)] + [np.array(x0, float) + np.eye(n)[k] * step[k] for k in range(n)]
    Fv = [f(x) for x in X]
    for _ in range(it):
        o = np.argsort(Fv); X = [X[k] for k in o]; Fv = [Fv[k] for k in o]
        c = np.mean(X[:-1], 0); xr = c + (c - X[-1]); fr = f(xr)
        if fr < Fv[0]:
            xe = c + 2 * (c - X[-1]); fe = f(xe)
            X[-1], Fv[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < Fv[-2]: X[-1], Fv[-1] = xr, fr
        else:
            xc = c + 0.5 * (X[-1] - c); fc = f(xc)
            if fc < Fv[-1]: X[-1], Fv[-1] = xc, fc
            else:
                X = [X[0]] + [X[0] + 0.5 * (x - X[0]) for x in X[1:]]; Fv = [Fv[0]] + [f(x) for x in X[1:]]
        if max(Fv) - min(Fv) < 1e-10: break
    k = int(np.argmin(Fv)); return X[k], Fv[k]

def loss(curve, D, m=None):
    P, T, V, W, S, wy = D
    e = W * eff(curve, P, T, V) - S
    return float(np.mean((e if m is None else e[m]) ** 2))

MODELS = {
    'current x k':        (lambda x: cur(x[0]), [1.0], [0.3]),
    'current shifted x k': (lambda x: cur(x[0], x[1]), [1.0, 0.0], [0.3, 1.0]),
    'logistic':           (lambda x: logi(x[0], x[1], x[2]), [10.0, 0.5, 1.0], [2.0, 1.0, 0.5]),
}
def fit(name, D, m=None):
    mk, x0, st = MODELS[name]
    best = None
    for s in (1.0, -1.0):
        x, f = nm(lambda x: loss(mk(x), D, m), x0, [a * s for a in st])
        if best is None or f < best[1]: best = (x, f)
    return best[0]
def fit_iso(D, m=None):
    """free curve: pool-adjacent-violators on bin means (ratio falls as T850 rises), bins of the water-weighted mean T850"""
    P, T, V, W, S, wy = D
    w = P.sum(2); 
    with np.errstate(invalid='ignore', divide='ignore'):
        tw = np.where(w >= 0.5, (P * T).sum(2) / w, T.mean(2))
    tm = (tw * V).sum(1) / V.sum(1)
    sel = np.ones(len(S), bool) if m is None else m
    edges = np.array([-99, -6, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 99.0])
    mid = []; val = []; wt = []
    for lo, hi in zip(edges, edges[1:]):
        b = sel & (tm >= lo) & (tm < hi)
        if b.sum() == 0: continue
        mid.append(float(np.average(tm[b], weights=W[b]))); val.append(S[b].sum() / W[b].sum()); wt.append(W[b].sum())
    # pool adjacent violators (non-increasing)
    blocks = [[v, w_, [k]] for k, (v, w_) in enumerate(zip(val, wt))]
    k = 0
    while k < len(blocks) - 1:
        if blocks[k][0] < blocks[k + 1][0] - 1e-12:
            a, b = blocks[k], blocks[k + 1]
            blocks[k] = [(a[0] * a[1] + b[0] * b[1]) / (a[1] + b[1]), a[1] + b[1], a[2] + b[2]]; del blocks[k + 1]; k = max(0, k - 1)
        else: k += 1
    v2 = np.zeros(len(val))
    for v, w_, ks in blocks: v2[ks] = v
    mid = np.array(mid)
    return (mid, v2)
def iso_curve(par): return lambda t: np.interp(t, par[0], par[1])

def auc(score, y):
    y = np.asarray(y, bool); s = np.asarray(score, float)
    if y.sum() == 0 or (~y).sum() == 0: return None
    o = np.argsort(s); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    # ties: average ranks
    for v in np.unique(s):
        m = s == v
        if m.sum() > 1: r[m] = r[m].mean()
    return float((r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum()))

def grade(pred, D, tag=''):
    P, T, V, W, S, wy = D
    e = pred - S; big = W >= 0.25
    o3 = S >= 2.99; p3 = pred >= 2.99
    csi = (o3 & p3).sum() / max(1, (o3 | p3).sum())
    rain = big & (S < 0.1); snowy = big & (S >= 1)
    return dict(rmse=float(np.sqrt(np.mean(e ** 2))), mae=float(np.mean(np.abs(e))), bias=float(e.mean()),
                csi3=float(csi), hit3=int((o3 & p3).sum()), fa3=int((p3 & ~o3).sum()), miss3=int((o3 & ~p3).sum()),
                auc=auc(pred[rain | snowy] / W[rain | snowy], snowy[rain | snowy]),
                rain_as_snow=int((rain & (pred >= 2.99)).sum()), snow_as_rain=int((o3 & (pred < 1)).sum()), n=len(S), n_rain=int(rain.sum()), n_snowy=int(snowy.sum()))
def show(name, g):
    return (f"{name:34} rmse {g['rmse']:.2f} mae {g['mae']:.2f} bias {g['bias']:+.2f} | 3 in+: hit {g['hit3']} false {g['fa3']} miss {g['miss3']} (CSI {g['csi3']:.2f}) | "
            f"rain days read 3 in+: {g['rain_as_snow']}/{g['n_rain']}  3 in+ days read <1 in: {g['snow_as_rain']} | rank skill (AUC) {g['auc'] if g['auc'] is None else round(g['auc'], 3)}")

J = {}
ALLC = {s: cases(s) for s in lib.SETS}
# ---------------------------------------------------------------- how the sets' T850 compare on the same hours
pr('== T850 at the grid point, the same start day and hour, one day ahead (hours 24-42), mean of the versions: differences (C)')
def tmean(src):
    F = lib.load(src); out = {}
    for i, (P, T) in F.items():
        idx = [4, 5, 6, 7]
        t = np.nanmean(T[:, idx], 0) - 273.15; p = np.nanmean(P[:, idx], 0)
        out[i] = (t, p)
    return out
TM = {s: tmean(s) for s in lib.SETS}
for a, b in (('ecmwf', 'gefs'), ('gefs11', 'reforecast'), ('gefs', 'reforecast')):
    com = sorted(set(TM[a]) & set(TM[b])); com = [i for i in com if i.month in (11, 12, 1, 2, 3)]
    if not com: pr(f'  {a} - {b}: no common days'); continue
    d = np.array([TM[a][i][0] - TM[b][i][0] for i in com]); wet = np.array([(TM[a][i][1] + TM[b][i][1]) / 2 >= 1.0 for i in com])
    ta = np.array([TM[a][i][0] for i in com])
    cold = wet & (ta < 3)
    pr(f'  {a} - {b}: {len(com)} days; all hours {np.nanmean(d):+.2f} (sd {np.nanstd(d):.2f}); wet 6-hour periods (>= 1 mm) {np.nanmean(d[wet]):+.2f} (sd {np.nanstd(d[wet]):.2f}, n {wet.sum()}); wet and T850 under 3 C {np.nanmean(d[cold]):+.2f} (n {cold.sum()})')
    J[f'tdiff {a}-{b}'] = dict(all=float(np.nanmean(d)), wet=float(np.nanmean(d[wet])), wet_cold=float(np.nanmean(d[cold])), n_wet=int(wet.sum()))

# ---------------------------------------------------------------- the data
pr('\n== station ratio against forecast T850 one day ahead (water-weighted mean over the day and the versions), wet days >= 0.1 in')
pr('   T850 C | per set: days, station ratio (pooled in snow per in water), share of days >= 0.25 in water that had 1 in+ of snow; the current curve at the bin middle')
edges = [-99, -4, -3, -2, -1, 0, 1, 2, 3, 4, 99]
tab = {}
for s in lib.SETS:
    D = pack(ALLC[s]); P, T, V, W, S, wy = D
    w = P.sum(2)
    with np.errstate(invalid='ignore', divide='ignore'): tw = np.where(w >= 0.5, (P * T).sum(2) / w, T.mean(2))
    tab[s] = ((tw * V).sum(1) / V.sum(1), W, S)
for lo, hi in zip(edges, edges[1:]):
    parts = []
    for s in lib.SETS:
        tm, W, S = tab[s]; b = (tm >= lo) & (tm < hi)
        if b.sum() == 0: parts.append(f'{s}: -'); continue
        big = b & (W >= 0.25)
        parts.append(f'{s}: {b.sum():3d} d, {S[b].sum() / W[b].sum():5.2f}, {100 * (S[big] >= 1).mean() if big.sum() else float("nan"):3.0f}% of {big.sum()}')
    mid = max(-5, min(5, (lo + hi) / 2))
    pr(f'   {lo:>3}..{hi:<3} | ' + ' | '.join(parts) + f' | current {lib.ratio_cur(np.array([mid]))[0]:.1f}')

# ---------------------------------------------------------------- fits, leave one winter out
def lowo(name, D, groups=None):
    """out-of-sample prediction for every case: fit on the other winters"""
    P, T, V, W, S, wy = D; pred = np.zeros(len(S))
    for w in np.unique(wy):
        tr = wy != w; te = ~tr
        if name == 'free (step means)': c = iso_curve(fit_iso(D, tr))
        else: c = MODELS[name][0](fit(name, D, tr))
        pred[te] = (W * eff(c, P, T, V))[te]
    return pred
pr('\n== per set: fit on the other winters, graded on the winter left out (one day ahead; station water given)')
for s in lib.SETS:
    D = pack(ALLC[s]); P, T, V, W, S, wy = D
    pr(f'-- {s}: {len(S)} wet days in {len(np.unique(wy))} winters; station snow total {S.sum():.0f} in on {W.sum():.0f} in water; days 3 in+: {(S >= 2.99).sum()}')
    kset = lib.SCALE[s] / json.load(open(lib.HERE + '/q1.json'))[s]['water_scale']
    g = grade(W * eff(cur(kset), P, T, V), D); pr('   ' + show(f'as the watcher reads it (k {kset:.2f})', g)); J.setdefault(s, {})['watcher'] = g
    for name in ('current x k', 'current shifted x k', 'logistic', 'free (step means)'):
        g = grade(lowo(name, D), D); J[s][name] = g
        if name == 'free (step means)': par = fit_iso(D); ps = 'T ' + ' '.join(f'{a:+.1f}:{b:.1f}' for a, b in zip(*par))
        else: par = fit(name, D); ps = 'fit on all: ' + ' '.join(f'{x:.2f}' for x in par)
        J[s][name + ' params'] = [list(map(float, p)) for p in par] if name.startswith('free') else list(map(float, par))
        pr('   ' + show(name, g) + ' | ' + ps)

# ---------------------------------------------------------------- pooled: one curve for all, with and without a per-set temperature offset
pr('\n== all sets pooled (one curve): is a per-set temperature offset enough?')
Ds = {s: pack(ALLC[s]) for s in lib.SETS}
def pooled_loss(x, offs, mask):
    tot = 0.0; n = 0
    for s in lib.SETS:
        P, T, V, W, S, wy = Ds[s]; m = mask[s]
        if m.sum() == 0: continue
        e = (W * eff(logi(x[0], x[1], x[2]), P, T + offs.get(s, 0.0), V) - S)[m]
        tot += (e ** 2).sum(); n += m.sum()
    return tot / n
def fit_pooled(mask, with_off):
    if not with_off:
        x, f = nm(lambda x: pooled_loss(x, {}, mask), [10.0, 0.5, 1.0], [2.0, 1.0, 0.5]); return x, {}
    # offsets relative to the reforecast (0): gefs11, gefs, ecmwf
    def f(x): return pooled_loss(x[:3], {'gefs11': x[3], 'gefs': x[4], 'ecmwf': x[5]}, mask)
    x, _ = nm(f, [10.0, 0.5, 1.0, 0.0, 0.0, 0.0], [2.0, 1.0, 0.5, 1.0, 1.0, 1.0], it=900)
    return x[:3], {'gefs11': x[3], 'gefs': x[4], 'ecmwf': x[5]}
allw = sorted({int(w) for s in lib.SETS for w in np.unique(Ds[s][5])})
for with_off in (False, True):
    preds = {s: np.zeros(len(Ds[s][3])) for s in lib.SETS}
    for w in allw:
        mask = {s: Ds[s][5] != w for s in lib.SETS}
        x, offs = fit_pooled(mask, with_off)
        for s in lib.SETS:
            P, T, V, W, S, wy = Ds[s]; te = wy == w
            if te.sum(): preds[s][te] = (W * eff(logi(*x), P, T + offs.get(s, 0.0), V))[te]
    x, offs = fit_pooled({s: np.ones(len(Ds[s][3]), bool) for s in lib.SETS}, with_off)
    nm_ = 'pooled logistic + per-set offset' if with_off else 'pooled logistic, no offset'
    pr(f'-- {nm_}: fit on all: top {x[0]:.2f} in per in, half at T850 {x[1]:+.2f} C, width {x[2]:.2f} C' + (f' | T850 offsets added (reforecast 0): ' + ', '.join(f'{k} {v:+.2f}' for k, v in offs.items()) if with_off else ''))
    J[nm_] = dict(params=list(map(float, x)), offsets={k: float(v) for k, v in offs.items()})
    for s in lib.SETS:
        g = grade(preds[s], Ds[s]); J[nm_][s] = g; pr('   ' + show(s, g))

# ---------------------------------------------------------------- does it hold further ahead? (curves fitted one day ahead, applied 3 and 5 days ahead, water still the station's)
pr('\n== the curves fitted one day ahead, applied 3 and 5 days ahead (station water given; fit on all winters of the set, so in-sample for the curve)')
for s in lib.SETS:
    D1 = pack(ALLC[s]); kset = lib.SCALE[s] / json.load(open(lib.HERE + '/q1.json'))[s]['water_scale']
    lg = fit('logistic', D1); sh = fit('current shifted x k', D1)
    for n in (3, 5):
        D = pack(cases(s, n)); P, T, V, W, S, wy = D
        pr(f'-- {s}, {n} days ahead ({len(S)} wet days)')
        pr('   ' + show('as the watcher reads it', grade(W * eff(cur(kset), P, T, V), D)))
        pr('   ' + show('current shifted x k', grade(W * eff(cur(sh[0], sh[1]), P, T, V), D)))
        pr('   ' + show('logistic', grade(W * eff(logi(*lg), P, T, V), D)))

# ---------------------------------------------------------------- what a surface temperature would do: the reanalysis and the station's own
pr('\n== other temperatures on the same wet days (gefs + gefs11 + reforecast days, each day once): rank skill for snow (1 in+) against rain (< 0.1 in), days >= 0.25 in water')
seen = {}
for s in ('gefs', 'gefs11', 'reforecast', 'ecmwf'):
    for r in ALLC[s]: seen.setdefault(r['d'], r)
R = list(seen.values())
big = [r for r in R if r['water'] >= 6.35 and (r['snow'] >= 1 or r['snow'] < 0.1)]
y = np.array([r['snow'] >= 1 for r in big])
def tw_of(r):
    w = r['p'].sum(1); return float(np.mean(np.where(w >= 0.5, (r['p'] * r['t']).sum(1) / np.maximum(w, 1e-9), r['t'].mean(1))))
for nm_, f in (('forecast T850 one day ahead (water-weighted)', tw_of), ('ERA5 2 m daily max, day before the report', lambda r: r['era_tmax']), ('ERA5 2 m daily max, report day', lambda r: r['era_tmax_d']),
               ('station TMIN (report morning)', lambda r: r['tmin'] if r['tmin'] is not None else np.nan), ('station TMAX (report)', lambda r: r['tmax'] if r['tmax'] is not None else np.nan)):
    v = np.array([f(r) for r in big], float); ok = ~np.isnan(v)
    pr(f'   {nm_:45} AUC {auc(-v[ok], y[ok]):.3f}  (n {ok.sum()}, snow {y[ok].sum()}, rain {(~y[ok]).sum()})')
    J['auc ' + nm_] = auc(-v[ok], y[ok])
json.dump(J, open(lib.HERE + '/q2.json', 'w'), indent=1, default=str)
