#!/usr/bin/env python3
"""Step 4: which forecast quantity predicts a camera shot morning, storm by storm.

Storms: camera_truth/storms.csv, those the valley camera saw (at least one usable morning). y = the storm has a shot
morning (a day labelled prize = yes). First snow day F = first snow report - 1 day (the report of a morning covers
about 10 AM the day before to 10 AM that morning).
Forecasts: the run of the morning F-k for k = 2, 3, 4 (k = 2 is the fly-tomorrow morning of the stored timing).
  big  gefs11 / gefs, storms of Jan 2017 - Mar 2026     R5  the 5-version reforecast, storms of Dec 2008 - 2019
Per version, from its 6-hour precipitation and 850 hPa temperature (read by chase.load_fc; snow = water x chase.ratio
(T850) x the project's wet-bias scale ab.SCALE, exactly as ab.load builds a day's snow):
  storm start   the first 6-hour step with 0.05 in+ of snow, searched from 10 AM F-1 to 10 AM F+2 (a day either side)
  dry day       the first day at or after the start that passes the rule's own dry test (4-10 AM <= 2 mm, 10 AM-4 PM
                <= 0.3 mm: ab.BASE dry_am / dry_pm); its 10 AM is the "end" of the storm
  total         snow from the start to that 10 AM (in on the floor)
  last12/24     snow in the 12 / 24 hours before that 10 AM
  t_end         850 hPa temperature at 4 AM of the dry day (C);  t_after = mean over the 24 h after its 10 AM
  dry_days      consecutive dry days from the dry day on (capped by the run's end)
  gap           hours from the end of the last 6-hour step with snow to sunrise (7 AM) of the dry day
                (0 = snow in the 4-10 AM step, 3 = ended by 4 AM, 9 = by 10 PM, 15 = by 4 PM the day before)
Per storm: medians over the versions that have the quantity, and shares over ALL versions.
Nothing is tuned: every feature, every lead and both sets are written out. Leave-one-winter-out throughout."""
import sys, math, collections, json
import numpy as np
import crlib as L
C, ab, AR, day = L.C, L.ab, L.AR, L.day
DRY_AM, DRY_PM = ab.BASE['dry_am'], ab.BASE['dry_pm']
RAW = {}
def raw(src):
    if src not in RAW: RAW[src] = C.load_fc(src)
    return RAW[src]

def member(P, T, k, scale):
    """features of one version for a storm whose first snow day is k days after the run's start day"""
    sn = {}
    for h in range(6, 241, 6):
        p = P.get(h); t = C.t_at(T, h)
        if p is None or t is None: continue
        sn[h] = p / 25.4 * C.ratio(t - 273.15) * scale
    lo, hi = 24 * k, 24 * k + 66
    start = next((h for h in range(lo, hi + 1, 6) if sn.get(h, 0) >= 0.05), None)
    if start is None:
        covered = all(h in sn for h in range(lo, min(hi, 240) + 1, 6))
        return dict(storm=False, total=0.0) if covered else None
    n0 = max(1, math.ceil((start - 18) / 24)); nd = None
    for n in range(n0, 10):
        a, b = P.get(24 * n + 18), P.get(24 * n + 24)
        if a is None or b is None: break
        if a <= DRY_AM and b <= DRY_PM: nd = n; break
    if nd is None:
        tot = sum(sn.get(h, 0) for h in range(start, 241, 6))
        return dict(storm=True, total=tot, ended=False)
    e = 24 * nd + 18
    seg = [h for h in range(start, e + 1, 6)]
    tot = sum(sn.get(h, 0) for h in seg)
    def s(hs): return sum(sn.get(h, 0) for h in hs if h >= start)
    last = max((h for h in seg if sn.get(h, 0) >= 0.05), default=start)
    gap = max(0, (24 * nd + 15) - last)
    te = C.t_at(T, e - 6); ta = [C.t_at(T, h) for h in range(e + 6, e + 25, 6)]; ta = [x for x in ta if x is not None]
    pw = [(P[h], C.t_at(T, h)) for h in range(e - 18, e + 1, 6) if h >= start and P.get(h) and C.t_at(T, h) is not None]
    dd = 0
    for n in range(nd, 10):
        a, b = P.get(24 * n + 18), P.get(24 * n + 24)
        if a is None or b is None or not (a <= DRY_AM and b <= DRY_PM): break
        dd += 1
    return dict(storm=True, ended=True, total=tot, last12=s((e, e - 6)), last24=s((e, e - 6, e - 12, e - 18)),
                t_end=None if te is None else te - 273.15, t_after=(sum(ta) / len(ta) - 273.15) if ta else None,
                t_wet24=(sum(p * t for p, t in pw) / sum(p for p, t in pw) - 273.15) if pw else None,
                dry_days=dd, gap=gap, lead_days=nd - k, hours=e - start)

def med(v):
    v = sorted(x for x in v if x is not None)
    return None if not v else (v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2)
def ensemble(src, i, k):
    F = raw(src)
    if i not in F: return None
    ms = [member(P, T, k, ab.SCALE[src]) for P, T in F[i].values()]
    ms = [m for m in ms if m is not None]
    if len(ms) < ab.NVER[src] * 0.8: return None
    n = len(ms); en = [m for m in ms if m.get('ended')]
    def sh(f): return sum(1 for m in ms if f(m)) / n
    return dict(n=n,
                med_total=med([m['total'] for m in ms]),
                sh_total2=sh(lambda m: m['total'] >= 2), sh_total3=sh(lambda m: m['total'] >= 3), sh_total5=sh(lambda m: m['total'] >= 5),
                sh_ended=len(en) / n,
                sh_end3=sh(lambda m: m.get('ended') and m['total'] >= 3),          # 3 in+ and a dry day after it, any day
                med_last12=med([m['last12'] for m in en]), med_last24=med([m['last24'] for m in en]),
                sh_last12_1=sh(lambda m: m.get('ended') and m['last12'] >= 1.0), sh_last24_2=sh(lambda m: m.get('ended') and m['last24'] >= 2.0),
                med_t_end=med([m['t_end'] for m in en]), med_t_after=med([m['t_after'] for m in en]), med_t_wet24=med([m['t_wet24'] for m in en]),
                sh_cold_end=sh(lambda m: m.get('ended') and m['t_end'] is not None and m['t_end'] <= -2.0),
                sh_snow_cold=sh(lambda m: m.get('ended') and m['total'] >= 2 and m['t_end'] is not None and m['t_end'] <= -2.0),
                med_dry_days=med([m['dry_days'] for m in en]), med_gap=med([m['gap'] for m in en]),
                sh_overnight=sh(lambda m: m.get('ended') and m['total'] >= 0.5 and m['gap'] <= 9),
                sh_snow_overnight=sh(lambda m: m.get('ended') and m['last12'] >= 1.0 and m['gap'] <= 3),
                med_hours=med([m['hours'] for m in en]), med_lead_days=med([m['lead_days'] for m in en]))
FEATS = ['med_total', 'sh_total2', 'sh_total3', 'sh_total5', 'sh_ended', 'sh_end3', 'med_last12', 'med_last24', 'sh_last12_1', 'sh_last24_2',
         'med_t_end', 'med_t_after', 'med_t_wet24', 'sh_cold_end', 'sh_snow_cold', 'med_dry_days', 'med_gap', 'sh_overnight', 'sh_snow_overnight', 'med_hours']

# ------------------------------------------------------------------ small statistics (numpy only)
def auc(x, y):
    """P(a shot storm has the larger value) with ties as half: 0.5 = no information"""
    a = [u for u, v in zip(x, y) if v]; b = [u for u, v in zip(x, y) if not v]
    if not a or not b: return None
    w = sum((u > v) + 0.5 * (u == v) for u in a for v in b)
    return w / (len(a) * len(b))
def logit_fit(X, y, lam=1.0, it=50):
    """ridge logistic regression by Newton steps; X already standardised, intercept not penalised"""
    X = np.column_stack([np.ones(len(X)), X]); w = np.zeros(X.shape[1]); R = lam * np.eye(X.shape[1]); R[0, 0] = 0
    for _ in range(it):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30))); g = X.T @ (p - y) + R @ w; H = (X.T * (p * (1 - p))) @ X + R + 1e-9 * np.eye(X.shape[1])
        d = np.linalg.solve(H, g); w = w - d
        if np.max(np.abs(d)) < 1e-8: break
    return w
def lowo(rows, feats, lam=1.0):
    """leave one winter out: (brier of the model, brier of the other winters' base rate, auc of the held-out scores, scores)"""
    out = {}
    ws = sorted({r['winter'] for r in rows})
    for w in ws:
        tr = [r for r in rows if r['winter'] != w]; te = [r for r in rows if r['winter'] == w]
        if not tr or not te: continue
        Xtr = np.array([[r['f'][f] for f in feats] for r in tr], float); ytr = np.array([r['y'] for r in tr], float)
        mu = Xtr.mean(0); sd = Xtr.std(0); sd[sd == 0] = 1
        wv = logit_fit((Xtr - mu) / sd, ytr, lam)
        Xte = (np.array([[r['f'][f] for f in feats] for r in te], float) - mu) / sd
        p = 1 / (1 + np.exp(-(np.column_stack([np.ones(len(te)), Xte]) @ wv)))
        base = ytr.mean()
        for r, pp in zip(te, p): out[r['sid']] = (float(pp), float(base), r['y'])
    if not out: return None
    pm = [v[0] for v in out.values()]; pb = [v[1] for v in out.values()]; yy = [v[2] for v in out.values()]
    return dict(n=len(yy), brier=round(float(np.mean([(a - b) ** 2 for a, b in zip(pm, yy)])), 4), brier_base=round(float(np.mean([(a - b) ** 2 for a, b in zip(pb, yy)])), 4),
                auc=None if auc(pm, yy) is None else round(auc(pm, yy), 3), scores=out)
def fit_all(rows, feats, lam=1.0):
    X = np.array([[r['f'][f] for f in feats] for r in rows], float); y = np.array([r['y'] for r in rows], float)
    mu = X.mean(0); sd = X.std(0); sd[sd == 0] = 1
    return logit_fit((X - mu) / sd, y, lam), mu, sd
def score(model, f, feats):
    w, mu, sd = model
    x = (np.array([f[k] for k in feats], float) - mu) / sd
    return float(1 / (1 + math.exp(-(w[0] + x @ w[1:]))))

MODELS = collections.OrderedDict([
    ('amount', ['med_total']),
    ('amount + cold end', ['med_total', 'med_t_end']),
    ('amount + cold end + overnight end', ['med_total', 'med_t_end', 'med_gap']),
    ('amount + last 12 h + cold end + overnight end + dry days', ['med_total', 'med_last12', 'med_t_end', 'med_gap', 'med_dry_days']),
    ('share 3 in+ with a dry day after', ['sh_end3']),
    ('share 3 in+ with a dry day after + cold end', ['sh_end3', 'med_t_end']),
])

def dataset(group, k):
    rows = []
    for s in L.STORMS:
        if not s['seen']: continue
        F = s['first'] - day; i = F - k * day
        if group == 'big':
            src = 'gefs11' if i in raw('gefs11') else 'gefs' if i in raw('gefs') else None
        else:
            src = 'reforecast' if i in raw('reforecast') else None
        if src is None: continue
        e = ensemble(src, i, k)
        if e is None: continue
        rows.append(dict(sid=s['sid'], winter=s['winter'], first=str(s['first']), last=str(s['last']), tot=s['tot'], valley=s['valley'], y=int(bool(s['yes'])),
                         n_yes=len(s['yes']), src=src, init=str(i), e=e))
    return rows
def usable(rows, feats):
    out = []
    for r in rows:
        if all(r['e'].get(f) is not None for f in feats): out.append(dict(r, f={f: r['e'][f] for f in feats}))
    return out
def halves(group): return (2021 if group == 'big' else 2013)

if __name__ == '__main__':
    OUT = dict(feats=FEATS, models={k: v for k, v in MODELS.items()}, sets={})
    for group in ('big', 'R5'):
        for k in (2, 3, 4):
            rows = dataset(group, k); cut = halves(group)
            y = [r['y'] for r in rows]
            res = dict(storms=len(rows), shot=sum(y), winters=sorted({r['winter'] for r in rows}), uni={}, models={}, rows=rows)
            print(f'===== {group}, run of the morning {k} days before the first snow day: {len(rows)} storms seen by the camera, {sum(y)} with a shot morning', flush=True)
            # one feature at a time: AUC (all, each half), and the shot rate in thirds
            for f in FEATS:
                v = [(r['e'][f], r['y'], r['winter']) for r in rows if r['e'].get(f) is not None]
                if len(v) < 8: continue
                a = auc([x[0] for x in v], [x[1] for x in v])
                a1 = auc([x[0] for x in v if x[2] <= cut], [x[1] for x in v if x[2] <= cut]); a2 = auc([x[0] for x in v if x[2] > cut], [x[1] for x in v if x[2] > cut])
                # thirds by VALUE (ties stay together, so the groups can be uneven): up to the 1/3 point, up to the 2/3 point, above
                xs = sorted(x[0] for x in v); c1, c2 = xs[(len(xs) - 1) // 3], xs[(2 * (len(xs) - 1)) // 3]
                th = [[x for x in v if x[0] <= c1], [x for x in v if c1 < x[0] <= c2], [x for x in v if x[0] > c2]]
                thirds = [dict(lo=round(min(x[0] for x in g), 2), hi=round(max(x[0] for x in g), 2), shot=sum(x[1] for x in g), n=len(g)) for g in th if g]
                res['uni'][f] = dict(n=len(v), auc=None if a is None else round(a, 3), auc_h1=None if a1 is None else round(a1, 3), auc_h2=None if a2 is None else round(a2, 3), thirds=thirds)
                print(f"  {f:18} n {len(v):3} AUC {a if a is None else round(a, 2)} (halves {a1 if a1 is None else round(a1, 2)} / {a2 if a2 is None else round(a2, 2)}) | thirds " + ' | '.join(f"{g['lo']}..{g['hi']}: {g['shot']}/{g['n']}" for g in thirds))
            for name, feats in MODELS.items():
                u = usable(rows, feats)
                if len(u) < 15: continue
                r = lowo(u, feats)
                w, mu, sd = fit_all(u, feats)
                res['models'][name] = dict(n=r['n'], brier=r['brier'], brier_base=r['brier_base'], auc=r['auc'], coef_standardised={f: round(float(c), 2) for f, c in zip(feats, w[1:])},
                                           scores={sid: [round(v[0], 3), v[2]] for sid, v in r['scores'].items()})
                print(f"  model [{name}]: n {r['n']} leave-one-winter-out Brier {r['brier']} (base rate {r['brier_base']}) AUC {r['auc']} | coefficients (per sd) {res['models'][name]['coef_standardised']}")
            OUT['sets'][f'{group}|{k}'] = res
    # ---------------------------------------------------------------- truth side: do cold endings keep the snow on the trees?
    # (a) the camera's own columns: of mornings with white trees at 08-10 h, how many still have them at noon, by the valley
    #     station's maximum that day (its report of the next morning) -- the photographers' "an hour or two unless it stays below freezing"
    def vt(d, k):
        x = C.VAL.get(d)
        return None if x is None or k not in x else x[k] / 10.0
    T = collections.OrderedDict(); rows = []
    for d, r in sorted(L.CAM.items()):
        if r['usable'] != 'yes' or r['trees_am'] not in ('dusted', 'plastered') or r['trees_noon'] not in ('dusted', 'plastered', 'bare'): continue
        tx = vt(d + day, 'TMAX'); tn = vt(d, 'TMIN')
        rows.append(dict(date=str(d), am=r['trees_am'], noon=r['trees_noon'], tmax=tx, tmin=tn, prize=r['prize'], sky_am=r['sky_am'], sky_noon=r['sky_noon']))
    def band(name, f):
        g = [x for x in rows if f(x)]
        T[name] = dict(n=len(g), still_white_at_noon=sum(x['noon'] != 'bare' for x in g), shot=sum(x['prize'] == 'yes' for x in g))
    band('all mornings with white trees at 08-10 h', lambda x: True)
    band('day maximum 0 C or lower', lambda x: x['tmax'] is not None and x['tmax'] <= 0)
    band('day maximum 0 to 3 C', lambda x: x['tmax'] is not None and 0 < x['tmax'] <= 3)
    band('day maximum 3 to 6 C', lambda x: x['tmax'] is not None and 3 < x['tmax'] <= 6)
    band('day maximum over 6 C', lambda x: x['tmax'] is not None and x['tmax'] > 6)
    band('day maximum not reported', lambda x: x['tmax'] is None)
    band('sky open at 08-10 h (clear / partly)', lambda x: x['sky_am'] in ('clear', 'partly'))
    band('sky closed at 08-10 h (overcast / socked)', lambda x: x['sky_am'] in ('overcast', 'socked'))
    band('sky open at 08-10 h and day maximum over 3 C', lambda x: x['sky_am'] in ('clear', 'partly') and x['tmax'] is not None and x['tmax'] > 3)
    band('sky open at 08-10 h and day maximum 3 C or lower', lambda x: x['sky_am'] in ('clear', 'partly') and x['tmax'] is not None and x['tmax'] <= 3)
    OUT['trees_by_noon'] = T
    print('===== truth side (a): trees white at 08-10 h -> still white at noon')
    for k, v in T.items(): print(f"  {k:52} {v['still_white_at_noon']:3} of {v['n']:3} still white at noon | shot morning {v['shot']}")
    # (b) per storm: the morning after the last snow report ("after1"), and the last snow report morning itself:
    #     shot morning or not, by the station minimum that morning and maximum that day
    S = collections.OrderedDict()
    def sband(name, f, which):
        g = []
        for st in L.STORMS:
            d = st['last'] + (day if which == 'after1' else 0 * day)
            r = L.CAM.get(d)
            if r is None or r['usable'] != 'yes': continue
            x = dict(tmin=vt(d, 'TMIN'), tmax=vt(d + day, 'TMAX'), yes=r['prize'] == 'yes', near=r['prize'] == 'near', trees=r['trees_am'], tot=st['tot'])
            if f(x): g.append(x)
        S[f'{which}: {name}'] = dict(n=len(g), shot=sum(x['yes'] for x in g), near=sum(x['near'] for x in g), trees_white=sum(x['trees'] in ('dusted', 'plastered') for x in g))
    for which in ('last snow report morning', 'after1'):
        sband('all', lambda x: True, which)
        sband('morning minimum -5 C or lower', lambda x: x['tmin'] is not None and x['tmin'] <= -5, which)
        sband('morning minimum -5 to -2 C', lambda x: x['tmin'] is not None and -5 < x['tmin'] <= -2, which)
        sband('morning minimum over -2 C', lambda x: x['tmin'] is not None and x['tmin'] > -2, which)
        sband('day maximum 3 C or lower', lambda x: x['tmax'] is not None and x['tmax'] <= 3, which)
        sband('day maximum over 3 C', lambda x: x['tmax'] is not None and x['tmax'] > 3, which)
    OUT['storm_mornings_by_station_temperature'] = S
    print('===== truth side (b): storm mornings by the valley station temperature')
    for k, v in S.items(): print(f"  {k:60} shot {v['shot']:3} near {v['near']:3} of {v['n']:3} | trees white at 08-10 h {v['trees_white']}")
    # (c) when did the precipitation end (hourly reanalysis, a cache outside the repo; skipped if absent)
    try:
        sys.path.insert(0, L.os.path.join(L.STUDIES, 'rain_travel'))
        import rtlib as RT
        E = RT.erah()
    except Exception as e:
        E = {}
    if E:
        G = collections.OrderedDict(); rr = []
        for st in L.STORMS:
            if not st['seen']: continue
            # hours from 10 AM of the day before the first report to 10 AM of the last report morning
            hrs = []; d = st['first'] - day
            while d <= st['last']:
                for h in range(24):
                    if (d == st['first'] - day and h < 10) or (d == st['last'] and h >= 10): continue
                    key = f'{d.isoformat()}T{h:02d}:00'
                    if key in E: hrs.append((d, h, E[key]))
                d += day
            wet = [(d, h) for d, h, p in hrs if p >= 0.1]
            if not wet: continue
            d, h = wet[-1]                       # last wet hour before 10 AM of the last report morning
            sunrise = L.dt.datetime.combine(d + (day if h >= 7 else 0 * day), L.dt.time(7))
            gap = (sunrise - L.dt.datetime.combine(d, L.dt.time(h))).total_seconds() / 3600 - 1
            rr.append(dict(sid=st['sid'], gap=gap, end_hour=h, y=int(bool(st['yes'])), last_morning_yes=L.is_yes(st['last']), tot=st['tot'], winter=st['winter']))
        def g(name, f):
            v = [x for x in rr if f(x)]
            G[name] = dict(n=len(v), shot=sum(x['y'] for x in v), shot_last_morning=sum(bool(x['last_morning_yes']) for x in v))
        g('all storms with hourly data', lambda x: True)
        g('last precipitation within 3 h before sunrise of the last report morning', lambda x: x['gap'] <= 3)
        g('3 to 9 h before sunrise (ended overnight)', lambda x: 3 < x['gap'] <= 9)
        g('9 to 15 h before sunrise (ended the evening before)', lambda x: 9 < x['gap'] <= 15)
        g('over 15 h before sunrise (ended the day before or earlier)', lambda x: x['gap'] > 15)
        g('3 in+ storms: ended within 9 h of sunrise', lambda x: x['tot'] >= 3 and x['gap'] <= 9)
        g('3 in+ storms: ended over 9 h before sunrise', lambda x: x['tot'] >= 3 and x['gap'] > 9)
        OUT['end_time_reanalysis'] = dict(table=G, auc_gap=auc([-x['gap'] for x in rr], [x['y'] for x in rr]))
        print('===== truth side (c): when the precipitation ended (hourly reanalysis), last wet hour before 10 AM of the last snow report morning')
        for k, v in G.items(): print(f"  {k:72} storm had a shot morning {v['shot']:3} of {v['n']:3} | shot on the last report morning itself {v['shot_last_morning']}")
        print('  AUC of "ended closer to sunrise" for a shot storm:', OUT['end_time_reanalysis']['auc_gap'])

    # ---------------------------------------------------------------- do the terms sort the lower-bar CALLS (trips)?
    TR = L.jload('results_grid_trips.json'); CALLS = collections.OrderedDict()
    def calls(cell, group, lo=0.0, hi=1.01):
        out = []
        for t in TR[cell][group]:
            if not (lo - 1e-9 <= t['share'] < hi): continue
            i = L.D.fromisoformat(t['decided']); e = ensemble(t['src'], i, 2)
            if e is None: continue
            out.append(dict(decided=t['decided'], share=t['share'], camera=t['camera'], station=t['station'], winter=t['winter'], e=e,
                            n_shot=len(t['shot_mornings'])))
        return out
    SETS = [('5 in | 0.6 | 3-8', 'big', 0.6, 0.9, 'the POSSIBLE band (6 to under 9 in 10 at 5 in), big'), ('5 in | 0.6 | 3-8', 'r5', 0.6, 0.9, 'the same band on the 5-version set (3 or 4 of 5)'),
            ('5 in | 0.5 | 3-8', 'big', 0.0, 1.01, 'every call at 5 in, 5 in 10 or more, big'), ('3 in | 0.6 | 3-8', 'big', 0.0, 1.01, 'every call at 3 in, 6 in 10 or more, big'),
            ('3 in | 0.5 | 3-8', 'big', 0.0, 1.01, 'every call at 3 in, 5 in 10 or more, big'), ('2 in | 0.5 | 3-8', 'big', 0.0, 1.01, 'every call at 2 in, 5 in 10 or more, big (the widest cell)'),
            ('2 in | 0.5 | 3-8', 'r5', 0.0, 1.01, 'the widest cell on the 5-version set'), ('3 in | 0.6 | 3-8', 'r5', 0.0, 1.01, 'every call at 3 in, 3 of 5 or more, 5-version set')]
    print('===== do the terms sort the calls? (run of the decision morning; first snow day = the day after tomorrow)')
    for cell, group, lo, hi, text in SETS:
        cs = calls(cell, group, lo, hi)
        res = dict(text=text, calls=len(cs), yes=sum(c['camera'] == 'yes' for c in cs), no=sum(c['camera'] == 'no' for c in cs), unknown=sum(c['camera'] == 'unknown' for c in cs), auc={})
        for f in ('share', 'med_total', 'sh_total3', 'sh_end3', 'med_last12', 'med_last24', 'med_t_end', 'med_t_after', 'med_gap', 'sh_overnight', 'med_dry_days', 'med_hours'):
            for mode in ('unknown_as_no', 'unknown_out'):
                v = [((c['share'] if f == 'share' else c['e'].get(f)), c['camera'] == 'yes') for c in cs if (mode == 'unknown_as_no' or c['camera'] != 'unknown')]
                v = [x for x in v if x[0] is not None]
                a = auc([x[0] for x in v], [x[1] for x in v])
                res['auc'].setdefault(f, {})[mode] = None if a is None else round(a, 2)
        res['rows'] = [dict(decided=c['decided'], share=c['share'], camera=c['camera'], station=c['station'], med_total=None if c['e']['med_total'] is None else round(c['e']['med_total'], 1),
                            med_t_end=None if c['e']['med_t_end'] is None else round(c['e']['med_t_end'], 1), med_gap=c['e']['med_gap'], sh_end3=round(c['e']['sh_end3'], 2),
                            med_last12=None if c['e']['med_last12'] is None else round(c['e']['med_last12'], 2), med_dry_days=c['e']['med_dry_days']) for c in cs]
        CALLS[f'{cell} | {group} | {lo}-{hi}'] = res
        print(f"  {text}: {res['calls']} calls, camera yes {res['yes']} / no {res['no']} / unknown {res['unknown']}")
        print('     AUC for a shot trip (unknown as no | unknown left out): ' + '; '.join(f"{f} {a['unknown_as_no']} | {a['unknown_out']}" for f, a in res['auc'].items()))
        if res['calls'] <= 16:
            for r in res['rows']: print('       ', r)
    OUT['calls'] = CALLS
    L.jdump(OUT, 'results_predictors.json')
