#!/usr/bin/env python3
"""Parts 3 and 4: the four GEFS corners and blends against the station, and the levels on the call mornings.
  python3 analyze.py            -> out/compare.txt, out/compare.json, out/levels.txt, out/levels.json
Reads data/<init>.csv.gz (grid_fetch.py), out/sample.json, out/neighbours.json, out/calls_stored.json and, read-only,
the station files and rule code under audit_src2/tools/yose_storm (chase.py, ab.py, arrive.py)."""
import sys, os, json, gzip, csv, math, random, collections
import numpy as np
SRC = '/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
sys.path.insert(0, SRC)
import arrive as A                     # brings chase (C) and ab with it; nothing is written there (ARRIVE_CACHE is ours)
C, ab = A.C, A.ab
from sample import prcp
HERE = os.path.dirname(os.path.abspath(__file__)); D = C.D; day = C.day
PTS = {'A': (37.5, -119.5), 'B': (38.0, -119.5), 'C': (37.5, -120.0), 'D': (38.0, -120.0)}
NAME = {'A': '37.5N 119.5W (stored)', 'B': '38.0N 119.5W', 'C': '37.5N 120.0W', 'D': '38.0N 120.0W', 'M4': 'mean of the 4 corners', 'BL': 'bilinear to the valley', 'AB': 'mean of the 2 east corners', 'BD': 'mean of the 2 north corners'}
# bilinear weights at the valley (37.7456N 119.5936W) inside the cell
fy = (37.7456 - 37.5) / 0.5; fx = (120.0 - 119.5936) / 0.5
BLEND = {'M4': dict(A=.25, B=.25, C=.25, D=.25), 'BL': dict(A=(1 - fy) * fx, B=fy * fx, C=(1 - fy) * (1 - fx), D=fy * (1 - fx)), 'AB': dict(A=.5, B=.5), 'BD': dict(B=.5, D=.5)}
ALTS = ['A', 'B', 'C', 'D', 'M4', 'BL', 'AB', 'BD']
OLD = 0.725                            # rule.json scale for gefs, fitted to point A on the whole record

def pd(s): return D(int(s[:4]), int(s[4:6]), int(s[6:8]))
def load_day(init):
    """{alt: [(P, T) per version]} ; a blend needs all its corners for that version and hour"""
    raw = {}
    for r in csv.DictReader(gzip.open(os.path.join(HERE, 'data', init + '.csv.gz'), 'rt')):
        m = raw.setdefault(r['pt'], {}).setdefault(r['member'], ({}, {}))
        m[0 if r['kind'] == 'p' else 1][int(r['hour'])] = float(r['value'])
    out = {k: [raw[k][m] for m in sorted(raw[k], key=int)] for k in PTS if k in raw}
    mems = sorted(raw.get('A', {}), key=int)
    for b, w in BLEND.items():
        L = []
        for m in mems:
            if any(m not in raw.get(k, {}) for k in w): continue
            P = {}; T = {}
            for j, tgt in ((0, P), (1, T)):
                for h in raw['A'][m][j]:
                    if all(h in raw[k][m][j] for k in w): tgt[h] = sum(w[k] * raw[k][m][j][h] for k in w)
            L.append((P, T))
        out[b] = L
    return out

def member_days(P, T):
    """per report day n (1..9): snow in before the scale, water mm, the two dry-test amounts"""
    snow = {}; wat = {}; am = {}; pm = {}; tw = {}
    for n in range(1, 10):
        s = 0.0; w = 0.0; ok = True; ts = 0.0
        for h in (n * 24, n * 24 + 6, n * 24 + 12, n * 24 + 18):
            p = P.get(h); t = C.t_at(T, h)
            if p is None or t is None: ok = False; break
            s += p / 25.4 * C.ratio(t - 273.15); w += p; ts += p * (t - 273.15)
        if ok: snow[n] = s; wat[n] = w; tw[n] = (ts, w)
        a, b = P.get(n * 24 + 18), P.get(n * 24 + 24)
        if a is not None and b is not None: am[n] = a; pm[n] = b
    return snow, wat, am, pm, tw

# ---------------------------------------------------------------- load
samp = json.load(open(os.path.join(HERE, 'out', 'sample.json')))['rows']
neigh = json.load(open(os.path.join(HERE, 'out', 'neighbours.json')))
FD = {}                                 # init(date) -> alt -> [member_days]
missing = []
for init in [r['init'] for r in samp] + neigh:
    f = os.path.join(HERE, 'data', init + '.csv.gz')
    if not os.path.exists(f): missing.append(init); continue
    FD[pd(init)] = {a: [member_days(P, T) for P, T in L] for a, L in load_day(init).items()}
samp = [r for r in samp if pd(r['init']) in FD]
INITS = [pd(r['init']) for r in samp]; GROUP = {pd(r['init']): r['storm_id'] for r in samp}; KIND = {pd(r['init']): r['kind'] for r in samp}
groups = sorted(set(GROUP.values()))

# ---------------------------------------------------------------- truth
def snow2(d):
    a, b = C.snow(d), C.snow(d - day)
    return None if a is None or b is None else a + b

# ---------------------------------------------------------------- rows: one per (run-day, forecast day)
def med(v): v = sorted(v); return v[len(v) // 2]       # as chase.fit_scale takes it
daily = []       # (group, n, obs snow in, obs water mm, {alt: (median snow, median water, mean water)})
two = []         # (group, n, obs two-report snow, {alt: sorted member two-report snow before the scale}) n = 2..5
fit2 = []        # lead-2 rows for the chase-style scale fit: (group, storm truth, {alt: median two-report snow})
for i in INITS:
    for n in range(1, 6):
        osn, ow = C.snow(i + n * day), prcp(i + n * day)
        if osn is not None and ow is not None:
            daily.append((GROUP[i], n, osn, ow, {a: (med([m[0][n] for m in FD[i][a] if n in m[0]]), med([m[1][n] for m in FD[i][a] if n in m[1]]),
                                                       float(np.mean([m[1][n] for m in FD[i][a] if n in m[1]]))) for a in ALTS}))
        if n >= 2:
            o2 = snow2(i + n * day)
            if o2 is not None:
                two.append((GROUP[i], n, o2, {a: np.sort(np.array([m[0][n] + m[0][n - 1] for m in FD[i][a] if n in m[0] and n - 1 in m[0]])) for a in ALTS}))
    t = C.storm(i + 2 * day)
    if t is not None: fit2.append((GROUP[i], bool(t), {a: med([m[0].get(2, 0) + m[0].get(1, 0) for m in FD[i][a]]) for a in ALTS}))

def fit_scale(rows, a):
    """chase.fit_scale in closed form: the largest scale at which the lead-2 median calls 3 in+ no more often than the station had it"""
    obs = sum(t for _, t, _ in rows); v = sorted((x[a] for _, _, x in rows), reverse=True)
    if obs >= len(v) or v[obs] <= 0: return float('nan')
    return C.MIN_IN / v[obs]
def fit_pooled(rows2, a, thr=C.MIN_IN):
    """the same idea on every forecast day 2-5 (4 times the rows)"""
    obs = sum(o >= thr for _, _, o, _ in rows2); v = sorted((float(np.median(x[a])) for _, _, _, x in rows2), reverse=True)
    if obs >= len(v) or v[obs] <= 0: return float('nan')
    return thr / v[obs]

def ratio_match(rows2, a, thr=C.MIN_IN):
    """truth-free refit: the factor on 0.725 at which this point's version-median calls 3 in+ in two reports (days 2-5) as often
    as point A does at 0.725 on the same rows. The station is not used, so the storm-heavy choice of run-days does not bend it."""
    va = sorted((float(np.median(x['A'])) for _, _, _, x in rows2), reverse=True)
    n = sum(v * OLD >= thr for v in va)
    v = sorted((float(np.median(x[a])) for _, _, _, x in rows2), reverse=True)
    if n >= len(v) or v[n] <= 0 or va[n] <= 0: return float('nan')
    return va[n] / v[n]

def rank(x):
    x = np.asarray(x, float); o = np.argsort(x, kind='mergesort'); r = np.empty(len(x)); r[o] = np.arange(len(x))
    # average ties
    xs = x[o]; k = 0
    while k < len(xs):
        j = k
        while j + 1 < len(xs) and xs[j + 1] == xs[k]: j += 1
        if j > k: r[o[k:j + 1]] = (k + j) / 2.0
        k = j + 1
    return r
def corr(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if len(x) < 3 or x.std() == 0 or y.std() == 0: return float('nan')
    return float(np.corrcoef(x, y)[0, 1])
def auc(score, truth):
    s = np.asarray(score, float); t = np.asarray(truth, bool); n1 = t.sum(); n0 = len(t) - n1
    if n1 == 0 or n0 == 0: return float('nan')
    r = rank(s) + 1
    return float((r[t].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))

def metrics(dr, tr, fr, a, scale=None):
    """every number for one point or blend on one set of rows"""
    o = {}
    sc = fit_scale(fr, a) if scale is None else scale
    o['scale'] = sc; o['scale_pooled'] = fit_pooled(tr, a)
    osn = np.array([r[2] for r in dr]); ow = np.array([r[3] for r in dr])
    fs = np.array([r[4][a][0] for r in dr]); fw = np.array([r[4][a][1] for r in dr]); fwm = np.array([r[4][a][2] for r in dr])
    o['r_water'] = corr(fw, ow); o['rs_water'] = corr(rank(fw), rank(ow)); o['bias_water'] = float(fw.sum() / ow.sum()) if ow.sum() else float('nan')
    o['bias_water_mean'] = float(fwm.sum() / ow.sum()) if ow.sum() else float('nan')
    o['r_snow'] = corr(fs, osn); o['rs_snow'] = corr(rank(fs), rank(osn)); o['bias_snow_raw'] = float(fs.sum() / osn.sum()) if osn.sum() else float('nan')
    o['bias_snow_scaled'] = o['bias_snow_raw'] * sc
    o['mae_snow_scaled'] = float(np.abs(fs * sc - osn).mean())
    for n in (1, 2, 3, 4, 5):
        k = np.array([r[1] == n for r in dr])
        o[f'r_water_d{n}'] = corr(fw[k], ow[k]); o[f'r_snow_d{n}'] = corr(fs[k], osn[k])
    o2 = np.array([r[2] for r in tr]); m2 = np.array([float(np.median(r[3][a])) if len(r[3][a]) else np.nan for r in tr])
    o['r_snow2'] = corr(m2, o2)
    o['ratio_match'] = ratio_match(tr, a); scR = OLD * o['ratio_match']; o['scale_match'] = scR
    for thr, key, sc in ((C.MIN_IN, '3', sc), (4.99, '5', sc), (C.MIN_IN, '3R', scR), (4.99, '5R', scR)):
        t = o2 >= thr; f = m2 * sc >= thr
        h = int((t & f).sum()); ms = int((t & ~f).sum()); fa = int((~t & f).sum()); cn = int((~t & ~f).sum())
        o['hit' + key] = h / (h + ms) if h + ms else float('nan'); o['far' + key] = fa / (h + fa) if h + fa else float('nan')
        o['pofd' + key] = fa / (fa + cn) if fa + cn else float('nan'); o['csi' + key] = h / (h + ms + fa) if h + ms + fa else float('nan')
        o['n' + key] = (h, ms, fa, cn); o['auc' + key] = auc(m2, t)
        share = np.array([float((r[3][a] * sc >= thr).mean()) if len(r[3][a]) else np.nan for r in tr])
        o['brier' + key] = float(np.mean((share - t) ** 2)); o['auc_share' + key] = auc(share, t)
    return o

def boot(n=int(os.environ.get("NBOOT", "2000")), seed=11):
    rng = random.Random(seed)
    byg_d = collections.defaultdict(list); byg_t = collections.defaultdict(list); byg_f = collections.defaultdict(list)
    for r in daily: byg_d[r[0]].append(r)
    for r in two: byg_t[r[0]].append(r)
    for r in fit2: byg_f[r[0]].append(r)
    keys = None; res = {a: collections.defaultdict(list) for a in ALTS}
    for _ in range(n):
        pick = [rng.choice(groups) for _ in groups]
        dr = [r for g in pick for r in byg_d[g]]; tr = [r for g in pick for r in byg_t[g]]; fr = [r for g in pick for r in byg_f[g]]
        for a in ALTS:
            m = metrics(dr, tr, fr, a)
            for k, v in m.items():
                if not isinstance(v, tuple): res[a][k].append(v)
    return res
def rng90(v):
    v = np.array([x for x in v if x == x]); 
    return (float(np.percentile(v, 5)), float(np.percentile(v, 95))) if len(v) else (float('nan'), float('nan'))

# ---------------------------------------------------------------- part 4: levels
class R_: pass
def make_run(alt, scale):
    r = R_(); r.src = alt; r.nver = 31; r.M = {}
    A.PM0[alt] = {}
    for i, d in FD.items():
        L = []; p0 = []
        for snow, wat, am, pm, tw in d[alt]:
            L.append(({n: s * scale for n, s in snow.items()}, am, pm, tw))
        r.M[i] = L
    r.inits = sorted(r.M)
    return r
P24 = {}        # the 10 AM - 4 PM amount of the decision day itself (hour 24), per version, as arrive.PM0
def set_pm0(alt):
    A.PM0[alt] = {}
    for i in FD:
        A.PM0[alt][i] = P24[(i, alt)]
def level(run, i, win=(3, 8), strong=0.9, possible=0.6, heads=0.5):
    """watch.py's fly reading for one forecast on one morning: (level, share, L, storm start, tomorrow dry)"""
    order = ['none', 'UNDER THE BAR', 'LATE', 'HEADS-UP', 'POSSIBLE', 'FLY TOMORROW']
    best = ('none', 0.0, None, None, None)
    dry1 = A.fdry(run, i, 1, 0.5)
    for L in range(win[0], win[1] + 1):
        trip = 2 if L + 1 <= 9 else 1
        r = ab.share(run, i, L, dict(ab.BASE, need=5.0, trip=trip))
        if r is None or r[1] < run.nver * 0.8: continue
        s = r[0]; sf = A.fstart(run, i, L, 0.5)
        if sf is None: sf = L
        timing = sf == 2 and dry1
        if timing and s + 1e-9 >= strong: lv = 'FLY TOMORROW'
        elif timing and s + 1e-9 >= possible: lv = 'POSSIBLE'
        elif s + 1e-9 >= possible and (sf < 2 or (sf == 2 and not dry1)): lv = 'LATE'
        elif s + 1e-9 >= heads: lv = 'HEADS-UP' if sf >= 3 else 'UNDER THE BAR'
        else: lv = 'none'
        if best[2] is None or (order.index(lv), s) > (order.index(best[0]), best[1]): best = (lv, s, L, sf, dry1)
    return best

def main():
    out = {}; T = []
    def P(s=''): T.append(s); print(s)
    P(f'sample: {len(INITS)} run-days in {len(groups)} storm groups ({sum(any(k.startswith("call") for k in KIND[i]) for i in INITS)} call mornings, '
      f'{sum(any(k.startswith("storm") for k in KIND[i]) for i in INITS)} storm, {sum("dry" in KIND[i] for i in INITS)} dry); missing files: {missing or "none"}')
    P(f'rows: {len(daily)} run-day x forecast-day pairs (days 1-5) with station snow and water; {len(two)} two-report pairs (days 2-5); '
      f'{sum(r[2] >= C.MIN_IN for r in two)} with 3 in+ and {sum(r[2] >= 4.99 for r in two)} with 5 in+ at the station; lead-2 fit rows {len(fit2)}, {sum(t for _, t, _ in fit2)} storms')
    P(f'station totals over the daily rows: water {sum(r[3] for r in daily):.0f} mm, new snow {sum(r[2] for r in daily):.0f} in')
    full = {a: metrics(daily, two, fit2, a) for a in ALTS}
    bt = boot()
    out['full'] = {a: {k: (list(v) if isinstance(v, tuple) else v) for k, v in full[a].items()} for a in ALTS}
    out['range90'] = {a: {k: rng90(v) for k, v in bt[a].items()} for a in ALTS}
    def diff(a, k, sign=1):
        d = np.array(bt[a][k]) - np.array(bt['A'][k]); d = d[d == d]
        return float(np.mean(d)), float(np.percentile(d, 5)), float(np.percentile(d, 95)), float((sign * d > 0).mean())
    out['diff_vs_A'] = {}
    P('\n== scale (the wet-bias factor on snow), refitted on this sample; 90% range by resampling storm groups')
    P('   the stored 0.725 was fitted to point A on the whole record (about 1,450 run-days); the sample is storm-heavy, so its own fit for A differs: compare the points with each other')
    for a in ALTS:
        lo, hi = rng90(bt[a]['scale']); lo2, hi2 = rng90(bt[a]['scale_pooled'])
        rel = np.array(bt[a]['scale']) / np.array(bt['A']['scale']); rel = rel[rel == rel]
        relp = np.array(bt[a]['scale_pooled']) / np.array(bt['A']['scale_pooled']); relp = relp[relp == relp]
        P(f'  {a:2} {NAME[a]:28} lead-2 fit {full[a]["scale"]:.3f} ({lo:.2f}-{hi:.2f}) | days 2-5 fit {full[a]["scale_pooled"]:.3f} ({lo2:.2f}-{hi2:.2f}) | '
          f'ratio to A: {full[a]["scale"] / full["A"]["scale"]:.2f} ({np.percentile(rel, 5):.2f}-{np.percentile(rel, 95):.2f}), days 2-5 {full[a]["scale_pooled"] / full["A"]["scale_pooled"]:.2f} ({np.percentile(relp, 5):.2f}-{np.percentile(relp, 95):.2f})')
    P('   truth-free refit (the scale at which the point calls 3 in+ as often as A does at 0.725, days 2-5):')
    for a in ALTS:
        lo, hi = rng90(bt[a]['ratio_match'])
        P(f'  {a:2} {NAME[a]:28} factor on A {full[a]["ratio_match"]:.2f} ({lo:.2f}-{hi:.2f}) -> scale {OLD * full[a]["ratio_match"]:.3f}')
    def table(title, cols, better):
        P('\n== ' + title)
        for a in ALTS:
            parts = []
            for k, lab, fmt in cols:
                lo, hi = rng90(bt[a][k]); parts.append(f'{lab} {full[a][k]:{fmt}} ({lo:{fmt}}-{hi:{fmt}})')
            P(f'  {a:2} {NAME[a]:28} ' + ' | '.join(parts))
        P('  difference from A (mean, 90% range, share of resamples in which the other is better):')
        for a in ALTS[1:]:
            parts = []
            for k, lab, fmt in cols:
                if k not in better: continue
                m, lo, hi, p = diff(a, k, better[k]); out['diff_vs_A'].setdefault(a, {})[k] = dict(mean=m, lo=lo, hi=hi, p_better=p)
                parts.append(f'{lab} {m:+.3f} ({lo:+.3f} to {hi:+.3f}) better {p:.0%}')
            P(f'  {a:2} ' + ' | '.join(parts))
    table('water, forecast days 1-5: version-median 24 h amount against the station report (r = correlation, rank r, total forecast / total station)',
          [('r_water', 'r', '.2f'), ('rs_water', 'rank r', '.2f'), ('bias_water', 'median total x', '.2f'), ('bias_water_mean', 'mean-of-versions total x', '.2f')], dict(r_water=1, rs_water=1))
    table('new snow, forecast days 1-5: version-median snow (same snow ratio) against the station',
          [('r_snow', 'r', '.2f'), ('rs_snow', 'rank r', '.2f'), ('r_snow2', 'r two-report', '.2f'), ('bias_snow_raw', 'total x before scale', '.2f'), ('bias_snow_scaled', 'after own scale', '.2f'), ('mae_snow_scaled', 'mean abs error in', '.2f')],
          dict(r_snow=1, rs_snow=1, r_snow2=1, mae_snow_scaled=-1))
    for key, lab in (('3', '3 in+'), ('5', '5 in+')):
        table(f'{lab} in two reports, forecast days 2-5, own refitted scale (lead-2 fit): hit rate, false alarms among the calls, false-alarm rate on no-event days, ranking skill (AUC, no scale needed), Brier of the version share',
              [('hit' + key, 'hit', '.2f'), ('far' + key, 'false among calls', '.2f'), ('pofd' + key, 'false-alarm rate', '.2f'), ('csi' + key, 'CSI', '.2f'), ('auc' + key, 'AUC', '.3f'), ('brier' + key, 'Brier', '.3f')],
              {'hit' + key: 1, 'far' + key: -1, 'pofd' + key: -1, 'csi' + key: 1, 'auc' + key: 1, 'brier' + key: -1})
        P('  counts (hit, miss, false alarm, right no): ' + ' | '.join(f'{a} {full[a]["n" + key]}' for a in ALTS))
    for key, lab in (('3R', '3 in+'), ('5R', '5 in+')):
        table(f'{lab} in two reports, forecast days 2-5, at the working scale (0.725 for A, 0.725 x the truth-free factor for the others)',
              [('hit' + key, 'hit', '.2f'), ('far' + key, 'false among calls', '.2f'), ('pofd' + key, 'false-alarm rate', '.2f'), ('csi' + key, 'CSI', '.2f'), ('brier' + key, 'Brier', '.3f')],
              {'hit' + key: 1, 'far' + key: -1, 'pofd' + key: -1, 'csi' + key: 1, 'brier' + key: -1})
        P('  counts (hit, miss, false alarm, right no): ' + ' | '.join(f'{a} {full[a]["n" + key]}' for a in ALTS))
    P('\n== by forecast day: correlation with the station (water / snow)')
    for a in ALTS:
        P(f'  {a:2} ' + ' | '.join(f'd{n} {full[a][f"r_water_d{n}"]:.2f} / {full[a][f"r_snow_d{n}"]:.2f}' for n in range(1, 6)))
    # mean forecast water per run-day by point (climatology inside the model)
    tot = {a: float(np.mean([sum(np.mean([m[1][n] for m in FD[i][a] if n in m[1]]) for n in range(1, 6)) for i in INITS])) for a in ALTS}
    P('\n== mean forecast water, days 1-5 a run-day (mean of versions), mm: ' + ' | '.join(f'{a} {tot[a]:.1f} ({tot[a] / tot["A"]:.2f}x A)' for a in ALTS))
    out['mean_water_5d'] = tot
    T850 = {a: float(np.mean([np.mean([m[4][n][0] / m[4][n][1] for m in FD[i][a] if n in m[4] and m[4][n][1] > 0.5]) for i in INITS for n in range(1, 6) if any(n in m[4] and m[4][n][1] > 0.5 for m in FD[i][a])])) for a in ALTS}
    P('== water-weighted 850 hPa temperature on wet forecast days, C: ' + ' | '.join(f'{a} {T850[a]:+.1f}' for a in ALTS))
    json.dump(out, open(os.path.join(HERE, 'out', 'compare.json'), 'w'), indent=1)
    open(os.path.join(HERE, 'out', 'compare.txt'), 'w').write('\n'.join(T) + '\n')

    # ------------------------------------------------------------ part 4
    T2 = []
    def Q(s=''): T2.append(s); print(s)
    calls = json.load(open(os.path.join(HERE, 'out', 'calls_stored.json')))
    # the afternoon of the decision day (hour 24) per version, kept by member_days? it is pm of day 0: read from the files again
    for init in [i.strftime('%Y%m%d') for i in FD]:
        for a, L in load_day(init).items(): P24[(pd(init), a)] = [Pm.get(24) for Pm, Tm in L]
    relsets = {
        'own scale = 0.725 x truth-free factor (calls 3 in+ as often as A at 0.725)': {a: OLD * full[a]['ratio_match'] for a in ALTS},
        'own scale = 0.725 x (lead-2 fit / A lead-2 fit)': {a: OLD * full[a]['scale'] / full['A']['scale'] for a in ALTS},
        'own scale = 0.725 x (days 2-5 fit / A days 2-5 fit)': {a: OLD * full[a]['scale_pooled'] / full['A']['scale_pooled'] for a in ALTS},
        'no refit: 0.725 for every point': {a: OLD for a in ALTS},
    }
    LV = {}
    for sname, sc in relsets.items():
        Q(f'\n===== {sname}: ' + ', '.join(f'{a} {sc[a]:.3f}' for a in ALTS))
        runs = {}
        for a in ALTS:
            runs[a] = make_run(a, sc[a]); set_pm0(a)
        res = {}
        for a in ALTS:
            for i in sorted(FD): res[(a, i)] = level(runs[a], i)
        LV[sname] = {f'{a}|{i}': list(res[(a, i)]) for a in ALTS for i in sorted(FD)}
        short = {'FLY TOMORROW': 'FLY', 'POSSIBLE': 'POSS', 'LATE': 'LATE', 'HEADS-UP': 'HEADS', 'UNDER THE BAR': 'UNDER', 'none': '-'}
        def cell(a, i):
            lv, s, L, sf, dry = res[(a, i)]
            return f'{short[lv]:5} {round(s * 31):2}/31' + ('' if L is None else f' L{L} s{sf}')
        Q('  the 13 call mornings (9 rule B + 4 strong; stored share in brackets). Each cell: level, versions calling 5 in+ then dry, clear day L days ahead, forecast snow start s')
        seen = []
        for k in ('B', 'A0'):
            for t in calls[k]:
                i = D.fromisoformat(t['i'])
                if i not in FD: Q(f'  {k:2} {i}: not fetched'); continue
                Q(f'  {k:2} {i} ({t["share"]:.0%}, L{t["L"]}) ' + ' | '.join(f'{a}: {cell(a, i)}' for a in ALTS))
        Q('  changes of level against A on those mornings:')
        ch = collections.Counter(); tot = 0
        for k in ('B', 'A0'):
            for t in calls[k]:
                i = D.fromisoformat(t['i'])
                if i not in FD: continue
                tot += 1
                for a in ALTS[1:]:
                    if res[(a, i)][0] != res[('A', i)][0]:
                        ch[a] += 1
                        # does the day before or after carry the call instead?
                        nb = []
                        for o in (-1, 1):
                            j = i + o * day
                            if j in FD: nb.append(f'{"day before" if o < 0 else "day after"}: {res[(a, j)][0]} {round(res[(a, j)][1] * 31)}/31 (A: {res[("A", j)][0]} {round(res[("A", j)][1] * 31)}/31)')
                        Q(f'    {k:2} {i} {a}: {res[("A", i)][0]} -> {res[(a, i)][0]} ({round(res[("A", i)][1] * 31)} -> {round(res[(a, i)][1] * 31)} of 31; start s{res[("A", i)][3]} -> s{res[(a, i)][3]}, tomorrow dry {res[("A", i)][4]} -> {res[(a, i)][4]}); ' + '; '.join(nb))
        Q('  mornings changed of %d: ' % tot + ', '.join(f'{a} {ch[a]}' for a in ALTS[1:]))
        # every fetched run-day
        Q(f'  all {len(FD)} fetched run-days: level per point (rows = A, columns = the other)')
        for a in ALTS[1:]:
            c = collections.Counter((res[('A', i)][0], res[(a, i)][0]) for i in FD)
            same = sum(v for (x, y), v in c.items() if x == y)
            Q(f'    {a:2} same level {same} of {len(FD)}; ' + ', '.join(f'{short[x]}->{short[y]} {v}' for (x, y), v in sorted(c.items()) if x != y))
        cnt = {a: collections.Counter(res[(a, i)][0] for i in FD) for a in ALTS}
        Q('    FLY TOMORROW / POSSIBLE mornings among them: ' + ' | '.join(f'{a} {cnt[a]["FLY TOMORROW"]} / {cnt[a]["POSSIBLE"]}' for a in ALTS))
        # mean share shift on the call mornings (at the stored L)
    json.dump(LV, open(os.path.join(HERE, 'out', 'levels.json'), 'w'), indent=1, default=str)
    open(os.path.join(HERE, 'out', 'levels.txt'), 'w').write('\n'.join(T2) + '\n')

if __name__ == '__main__':
    main()
