#!/usr/bin/env python3
"""Q5 support: would a "rain risk" line have told the good calls from the bad ones? All from the stored files.
For a 5 in+ call (6 in 10 versions, three reports) the line candidates are
  T = the storm's 850 hPa temperature: each version's water-weighted T850 over the three reports, median of the versions
  W = share of versions whose T is above +1.5 C ("warm versions")
Also: does the season or the hour the water falls explain what the temperature misses?"""
import json, datetime as dt, numpy as np
import lib, truth
C = lib.C; day = lib.day
out = open(lib.HERE + '/q5.txt', 'w')
def pr(*a):
    s = ' '.join(str(x) for x in a); print(s); out.write(s + '\n')
def storm_T(P, T, n):
    """per version: water (mm) and water-weighted T850 (C) over the reports n-2..n; and snow by today's curve (in, unscaled)"""
    w = np.zeros(P.shape[0]); tw = np.zeros(P.shape[0]); s = np.zeros(P.shape[0])
    for k in (n - 2, n - 1, n):
        a, b, c, d = lib.report(P, T, k); w = w + a; s = s + b; tw = tw + np.nan_to_num(c) * np.nan_to_num(a)
    with np.errstate(invalid='ignore', divide='ignore'): t = np.where(w > 0, tw / w, np.nan)
    return w, t, s
def auc(score, y):
    y = np.asarray(y, bool); s = np.asarray(score, float); o = np.argsort(s, kind='mergesort'); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    for v in np.unique(s):
        m = s == v
        if m.sum() > 1: r[m] = r[m].mean()
    return float((r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum()))
pr('== calls (6 in 10 versions say 5 in+ in three reports ending 3-8 days ahead), one row per storm (calls whose end days are within 2 days are one storm, read at its first call)')
pr('   set | storm T850 class: storms, station gave 3 in+ / under 1 in | does T rank the busts? (AUC of T for "station under 3 in"; 0.5 = no)')
SUM = {}
for s in lib.SETS:
    F = lib.load(s); sc = lib.SCALE[s]; rows = []
    for i in sorted(F):
        if not C.usable(i): continue
        P, T = F[i]
        for n in range(3, 9):
            o = truth.sum3(i + n * day, 'snow')
            if o is None: continue
            w, t, sn = storm_T(P, T, n)
            if np.isnan(sn).mean() > 0.2: continue
            sh = np.nanmean(sn * sc >= 4.99)
            if sh < 0.6: continue
            call = sn * sc >= 4.99
            rows.append(dict(i=i, d=i + n * day, n=n, sh=sh, T=float(np.nanmedian(t)), Tcall=float(np.nanmedian(t[call])), warm=float(np.nanmean(t > 1.5)), o=o, ow=truth.sum3(i + n * day, 'water')))
    rows.sort(key=lambda r: (r['d'], r['i']))
    storms = []
    for r in sorted(rows, key=lambda r: r['d']):
        if storms and (r['d'] - storms[-1][-1]['d']).days <= 2: storms[-1].append(r)
        else: storms.append([r])
    first = [min(g, key=lambda r: r['i']) for g in storms]          # the first morning the storm was called
    parts = []
    for lo, hi, nm in ((-99, 0, 'under 0 C'), (0, 1.5, '0 to 1.5'), (1.5, 99, 'over 1.5')):
        b = [r for r in first if lo <= r['T'] < hi]
        parts.append(f"{nm}: {len(b)} storms, {sum(r['o'] >= 2.99 for r in b)} / {sum(r['o'] < 1 for r in b)}")
    y = np.array([r['o'] < 2.99 for r in first]); a = auc([r['T'] for r in first], y) if 0 < y.sum() < len(y) else float('nan')
    a2 = auc([r['warm'] for r in first], y) if 0 < y.sum() < len(y) else float('nan')
    pr(f'   {s:10} | ' + ' | '.join(parts) + f' | AUC of T {a:.2f}, of the warm-version share {a2:.2f} ({y.sum()} busts in {len(first)} storms)')
    # every call morning (not only the first)
    parts = []
    for lo, hi, nm in ((-99, 0, 'under 0 C'), (0, 1.5, '0 to 1.5'), (1.5, 99, 'over 1.5')):
        b = [r for r in rows if lo <= r['T'] < hi]
        parts.append(f"{nm}: {len(b)}, {100 * np.mean([r['o'] >= 2.99 for r in b]) if b else float('nan'):.0f}% / {100 * np.mean([r['o'] < 1 for r in b]) if b else float('nan'):.0f}%")
    pr(f'   {"":10} | every call morning: ' + ' | '.join(parts))
    SUM[s] = first
# ---------------------------------------------------------------- the trips
pr('\n== the fly-tomorrow trips (rule B, as today): the rain-risk numbers on the decision morning')
J = json.load(open(lib.HERE + '/q4_curold.json'))
for g in ('big', 'R5'):
    pr(f'-- {g}: decided | share | outcome | storm T850 (median of versions; of the versions calling 5 in+) | share of versions over +1.5 C | versions wet enough for 5 in+ at a cold ratio but under 5 in as read | station snow / water in the three reports to the clear day + 1')
    res = []
    for t in J['sets'][g]['B (6 in 10)']['trips']:
        i = dt.date.fromisoformat(t['decided']); X = dt.date.fromisoformat(t['clear']); L = (X - i).days; s = t['src']
        P, T = lib.load(s)[i]; sc = lib.SCALE[s]
        best = None
        for n in ([n for n in (L, L + 1) if n <= 9] or [9]):      # a lengthened stay aims past the run's end: read its last three reports
            w, tt, sn = storm_T(P, T, n)
            if best is None or np.nanmean(sn * sc >= 4.99) > best[0]: best = (np.nanmean(sn * sc >= 4.99), w, tt, sn, n)
        _, w, tt, sn, n = best
        call = sn * sc >= 4.99
        wetcold = (w / 25.4 * 5.3 * sc >= 4.99) & ~call
        o = max((truth.sum3(i + k * day, 'snow') or 0) for k in (n, n + 1)); ow = truth.sum3(i + n * day, 'water')
        r = dict(t=t, T=float(np.nanmedian(tt)), Tc=float(np.nanmedian(tt[call])) if call.any() else np.nan, warm=float(np.nanmean(tt > 1.5)), wetcold=float(np.nanmean(wetcold)), o=o, ow=ow)
        res.append(r)
        if g == 'big': pr(f"   {t['decided']} | {int(round(100 * t['share'])):3d}% | {t['out']:12} | {r['T']:+5.1f} ({r['Tc']:+5.1f}) | {100 * r['warm']:3.0f}% | {100 * r['wetcold']:3.0f}% | {o:.1f} / {'' if ow is None else round(ow / 25.4, 2)}")
    pz = [r for r in res if r['t']['out'] == 'prize']; ms = [r for r in res if r['t']['out'] != 'prize']
    pr(f"   prizes ({len(pz)}): storm T850 median {np.median([r['T'] for r in pz]):+.1f} (range {min(r['T'] for r in pz):+.1f} to {max(r['T'] for r in pz):+.1f}), warm-version share mean {100 * np.mean([r['warm'] for r in pz]):.0f}%")
    pr(f"   misses ({len(ms)}): storm T850 median {np.median([r['T'] for r in ms]):+.1f} (range {min(r['T'] for r in ms):+.1f} to {max(r['T'] for r in ms):+.1f}), warm-version share mean {100 * np.mean([r['warm'] for r in ms]):.0f}%: " + ', '.join(f"{r['t']['decided']} {r['t']['out']} {r['T']:+.1f}" for r in ms))
    for thr in (0.0, 0.5, 1.0, 1.5):
        f = [r for r in res if r['T'] > thr]
        pr(f"   a warning at storm T850 over {thr:+.1f} C would mark {len(f)} trips: {sum(r['t']['out'] == 'prize' for r in f)} prizes, {sum(r['t']['out'] != 'prize' for r in f)} misses  (unmarked: {sum(r['t']['out'] == 'prize' for r in res if r['T'] <= thr)} prizes, {sum(r['t']['out'] != 'prize' for r in res if r['T'] <= thr)} misses)")
# ---------------------------------------------------------------- season and hour
pr('\n== what the temperature misses: station snow against the refitted reading (pooled curve, station water given), one day ahead, by month and by the share of the water falling 10 AM-4 PM')
def logi(a, t0, w): return lambda t: a / (1 + np.exp(np.clip((t - t0) / w, -50, 50)))
cur = logi(12.22, -1.23, 1.30); seen = {}
for s in ('gefs', 'gefs11', 'ecmwf', 'reforecast'):
    F = lib.load(s)
    for i in sorted(F):
        if not C.usable(i): continue
        d = i + day
        if d in seen: continue
        t = truth.T(d)
        if t['slr'] is None or t['water'] < 6.35: continue
        P, T = F[i]; idx = [4, 5, 6, 7]; p = P[:, idx]; tc = T[:, idx] - 273.15
        ok = ~(np.isnan(p).any(1) | np.isnan(tc).any(1))
        if ok.sum() < 3: continue
        p = p[ok]; tc = tc[ok]; w = p.sum(1)
        e = np.where(w >= 0.5, (p * cur(tc)).sum(1) / np.maximum(w, 1e-9), cur(tc).mean(1)).mean()
        tw = np.where(w >= 0.5, (p * tc).sum(1) / np.maximum(w, 1e-9), tc.mean(1)).mean()
        dayshare = float(p[:, 0].sum() / max(p.sum(), 1e-9))
        seen[d] = dict(d=d, pred=t['water'] / 25.4 * e, snow=t['snow'], water=t['water'] / 25.4, tw=tw, dayshare=dayshare)
R = list(seen.values())
marg = [r for r in R if -2.5 <= r['tw'] <= 3.0]
pr(f'   {len(R)} wet days (>= 0.25 in), {len(marg)} with forecast T850 between -2.5 and +3 C (where rain or snow is open)')
for nm, f in (('Nov', lambda r: r['d'].month == 11), ('Dec', lambda r: r['d'].month == 12), ('Jan', lambda r: r['d'].month == 1), ('Feb', lambda r: r['d'].month == 2), ('1-15 Mar', lambda r: r['d'].month == 3 and r['d'].day <= 15), ('16 Mar-Apr', lambda r: (r['d'].month == 3 and r['d'].day > 15) or r['d'].month == 4)):
    b = [r for r in marg if f(r)]
    if b: pr(f"   {nm:10} {len(b):3d} days: station snow total / reading total = {sum(r['snow'] for r in b) / max(1e-9, sum(r['pred'] for r in b)):.2f}; days read 3 in+ that gave under 1 in: {sum(r['pred'] >= 2.99 and r['snow'] < 1 for r in b)} of {sum(r['pred'] >= 2.99 for r in b)}")
for lo, hi in ((0, 0.15), (0.15, 0.35), (0.35, 0.6), (0.6, 1.01)):
    b = [r for r in marg if lo <= r['dayshare'] < hi]
    if b: pr(f"   water 10 AM-4 PM {int(lo * 100):2d}-{min(100, int(hi * 100)):3d}% {len(b):3d} days: station / reading = {sum(r['snow'] for r in b) / max(1e-9, sum(r['pred'] for r in b)):.2f}; read 3 in+ but under 1 in: {sum(r['pred'] >= 2.99 and r['snow'] < 1 for r in b)} of {sum(r['pred'] >= 2.99 for r in b)}")
