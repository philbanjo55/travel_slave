#!/usr/bin/env python3
"""Q1: how good is today's snow reading? Per forecast set, days 1-3 and 4-6 ahead.
Forecast snow on the floor = stored 6-hour water x chase.ratio(T850) x the set's scale (exactly the watcher's reading).
Truth = chase.snow (valley station, Hetch Hetchy when the valley has no report), water = the same station's PRCP."""
import sys, json, collections, numpy as np
import lib, truth
C = lib.C; day = lib.day
OUT = open(lib.HERE + '/q1.txt', 'w')
def pr(*a):
    s = ' '.join(str(x) for x in a); print(s); OUT.write(s + '\n')
J = {}
WB = [(-99, -2), (-2, 0), (0, 1.5), (1.5, 3), (3, 99)]          # forecast T850 (C), water-weighted, median of the versions
WBN = ['<-2', '-2..0', '0..1.5', '1.5..3', '>3']
def med(x):
    x = x[~np.isnan(x)]; return float(np.median(x)) if len(x) else np.nan

def rows(src):
    """per start day and report day n: versions' daily + three-report water/snow/T850 and the truth"""
    F = lib.load(src); sc = lib.SCALE[src]; R = []
    for i in sorted(F):
        if not C.usable(i): continue
        P, T = F[i]
        rep = {n: lib.report(P, T, n) for n in range(1, 10)}
        for n in range(1, 10):
            d = i + n * day; t = truth.T(d)
            w, s, tw, tm = rep[n]
            if np.isnan(w).mean() > 0.2: continue
            r = dict(i=i, n=n, d=d, w=w, s=s * sc, tw=tw, tm=tm, t=t)
            if n >= 3:
                w3 = rep[n][0] + rep[n - 1][0] + rep[n - 2][0]; s3 = (rep[n][1] + rep[n - 1][1] + rep[n - 2][1]) * sc
                with np.errstate(invalid='ignore', divide='ignore'):
                    tw3 = sum(np.nan_to_num(rep[k][2]) * rep[k][0] for k in (n, n - 1, n - 2)) / w3
                r.update(w3=w3, s3=s3, tw3=np.where(w3 > 0, tw3, np.nan), o3=truth.sum3(d, 'snow'), ow3=truth.sum3(d, 'water'))
            R.append(r)
    return R

def bss(p, o):
    p = np.array(p, float); o = np.array(o, float)
    if len(o) == 0 or o.mean() in (0, 1): return None
    return 1 - np.mean((p - o) ** 2) / (o.mean() * (1 - o.mean()))
def reliab(p, o, bins=((0, .05), (.05, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01))):
    p = np.array(p); o = np.array(o); out = []
    for lo, hi in bins:
        m = (p >= lo) & (p < hi)
        out.append(f'{int(lo * 100)}-{min(100, int(hi * 100))}%: ' + (f'{100 * o[m].mean():.0f}% ({m.sum()})' if m.sum() else '-'))
    return ' | '.join(out)

ALL = {}
for src in lib.SETS:
    R = rows(src); ALL[src] = R
    pr(f'\n================ {src}: scale {lib.SCALE[src]}, {len({r["i"] for r in R})} start days, versions {max(len(r["w"]) for r in R)}')
    # ---- water bias (days 1-2): forecast median water vs the station
    a = [(med(r['w']), r['t']['water']) for r in R if r['n'] in (1, 2) and r['t']['water'] is not None]
    fw = np.array([x for x, y in a]); ow = np.array([y for x, y in a])
    cw = ow.sum() / fw.sum(); J.setdefault(src, {})['water_scale'] = cw
    wetm = (fw >= 6.35) | (ow >= 6.35)
    pr(f'water, days 1-2 ahead ({len(a)} report days): station total / forecast-median total = {cw:.2f}; on wet days ({wetm.sum()}) corr {np.corrcoef(fw[wetm], ow[wetm])[0, 1]:.2f}')
    pr(f'  => the snow scale {lib.SCALE[src]} = water {cw:.2f} x ratio part {lib.SCALE[src] / cw:.2f} (under 1 = the curve gives too much snow per inch of water)')
    for name, ns in (('days 1-3', (1, 2, 3)), ('days 4-6', (4, 5, 6))):
        S = [r for r in R if r['n'] in ns and r['t']['snow'] is not None]
        fm = np.array([med(r['s']) for r in S]); ob = np.array([r['t']['snow'] for r in S])
        storm = (fm >= 1) | (ob >= 1)
        pr(f'-- {name}: {len(S)} report days, {storm.sum()} storm days (forecast median or station >= 1 in); station >= 1 in: {(ob >= 1).sum()}, >= 3: {(ob >= 2.99).sum()}, >= 5: {(ob >= 4.99).sum()}')
        if storm.sum() > 2:
            pr(f'   daily snow on storm days: forecast median mean {fm[storm].mean():.2f} in, station mean {ob[storm].mean():.2f} in, mean abs error {np.abs(fm - ob)[storm].mean():.2f} in, corr {np.corrcoef(fm[storm], ob[storm])[0, 1]:.2f}')
        for thr in (1, 3, 5):
            p = np.array([np.nanmean(r['s'] >= thr - 0.01) for r in S]); o = ob >= thr - 0.01
            b = bss(p, o)
            pr(f'   daily >= {thr} in: base {100 * o.mean():.1f}% ({o.sum()} days) skill {b if b is None else round(b, 2)} | {reliab(p, o)}')
        # split by forecast warmth, on forecast-wet days (median water >= 0.25 in)
        pr('   by forecast T850 (water-weighted, median of versions) on days the forecast median has >= 0.25 in of water:')
        pr('     T850 C | days | station: all rain / snow>=1in / >=3in | forecast median snow (mean) vs station (mean) | forecast ratio vs station ratio (pooled, in per in) | station water / forecast water')
        for (lo, hi), nm in zip(WB, WBN):
            b = [r for r in S if med(r['w']) >= 6.35 and lo <= med(r['tw']) < hi]
            if not b: continue
            fs = np.array([med(r['s']) for r in b]); os_ = np.array([r['t']['snow'] for r in b]); fwb = np.array([med(r['w']) for r in b])
            kw = [r for r in b if r['t']['water'] is not None]
            orat = sum(r['t']['snow'] for r in kw) * 25.4 / max(1e-9, sum(r['t']['water'] for r in kw))
            frat = fs.sum() * 25.4 / fwb.sum()
            pr(f'     {nm:>7} | {len(b):4d} | {(os_ == 0).sum():3d} / {(os_ >= 1).sum():3d} / {(os_ >= 2.99).sum():3d} | {fs.mean():5.2f} vs {os_.mean():5.2f} | {frat:4.2f} vs {orat:4.2f} | {sum(r["t"]["water"] for r in kw) / max(1e-9, sum(med(r["w"]) for r in kw)):.2f} ({len(kw)})')
        # split by the station's own temperature
        pr('   by station TMIN of the report morning (same days): TMIN C | days | snow>=1in | forecast median (mean) vs station (mean)')
        for lo, hi in ((-30, -2), (-2, 0), (0, 1), (1, 2), (2, 30)):
            b = [r for r in S if med(r['w']) >= 6.35 and r['t']['tmin'] is not None and lo <= r['t']['tmin'] < hi]
            if not b: continue
            fs = np.array([med(r['s']) for r in b]); os_ = np.array([r['t']['snow'] for r in b])
            pr(f'     {lo:>3}..{hi:<3} | {len(b):4d} | {(os_ >= 1).sum():3d} | {fs.mean():5.2f} vs {os_.mean():5.2f}')
        J[src][name] = dict(days=len(S), storm_days=int(storm.sum()))
    # ---- three-report totals: the amount the watcher's "5 in+" reads
    for name, ns in (('days 1-3 (three reports ending day 3)', (3,)), ('days 4-6 (three reports ending day 6)', (6,)), ('three reports ending day 3..8, pooled', (3, 4, 5, 6, 7, 8))):
        S = [r for r in R if r['n'] in ns and r.get('o3') is not None]
        ob = np.array([r['o3'] for r in S])
        pr(f'-- three-report total, {name}: {len(S)} cases; station >= 1 in {(ob >= 1).sum()}, >= 3 {(ob >= 2.99).sum()}, >= 5 {(ob >= 4.99).sum()}')
        for thr in (1, 3, 5):
            p = np.array([np.nanmean(r['s3'] >= thr - 0.01) for r in S]); o = ob >= thr - 0.01
            b = bss(p, o)
            pr(f'   >= {thr} in: base {100 * o.mean():.1f}% skill {b if b is None else round(b, 2)} | {reliab(p, o)}')
        # 5 in+ by warmth
        pr('   share of versions with 5 in+ against what came, by forecast T850 (cases where 3 in 10 or more of the versions give 5 in+):')
        pr('     T850 C | cases | mean share | station >= 5 in | >= 3 in | under 1 in | station water >= 1 in (25 mm)')
        for (lo, hi), nm in zip(WB, WBN):
            b = [r for r in S if np.nanmean(r['s3'] >= 4.99) >= 0.3 and lo <= med(r['tw3']) < hi]
            if not b: continue
            o = np.array([r['o3'] for r in b]); sh = np.mean([np.nanmean(r['s3'] >= 4.99) for r in b])
            kw = [r for r in b if r['ow3'] is not None]
            pr(f'     {nm:>7} | {len(b):4d} | {100 * sh:3.0f}% | {100 * (o >= 4.99).mean():3.0f}% | {100 * (o >= 2.99).mean():3.0f}% | {100 * (o < 1).mean():3.0f}% | {sum(r["ow3"] >= 25.4 for r in kw)}/{len(kw)}')

# ================= error split: rain/snow against amount, for the 5 in+ reading (three reports ending day 3..8)
pr('\n================ what makes the 5 in+ reading wrong: the rain/snow split or the amount of water?')
pr('Method: for each case with the station water and snow known, the version shares are recomputed with one part swapped for the truth:')
pr('  A truth ratio  = each version keeps its own water (x the set water scale) and gets the station snow-to-water ratio of those three reports')
pr('  B truth water  = each version keeps its own ratio (snow / water, x scale / water scale) and gets the station water')
pr('Skill = Brier skill score of the share of versions with 5 in+ for "station had 5 in+ in three reports". A call = 6 in 10 versions; bust = station under 3 in; miss = station 5 in+ with under 3 in 10.')
SPLIT = {}
for src in lib.SETS:
    R = ALL[src]; cw = J[src]['water_scale']; sc = lib.SCALE[src]
    S = [r for r in R if r['n'] in (3, 4, 5, 6, 7, 8) and r.get('o3') is not None and r.get('ow3') is not None]
    P0 = []; PA = []; PB = []; O = []; cases = []
    for r in S:
        ow = r['ow3']; os_ = r['o3']; orat = os_ * 25.4 / ow if ow > 0 else 0.0
        w3 = r['w3']; s3 = r['s3']
        with np.errstate(invalid='ignore', divide='ignore'):
            frat = np.where(w3 > 0, s3 * 25.4 / w3, np.nan) / sc * (sc / cw)      # snow per water after the water scale is taken out
        a = w3 * cw / 25.4 * orat                       # truth ratio
        bfull = ow / 25.4 * frat                        # truth water; versions with no water at all: take the set-median ratio of the wet ones
        if np.isnan(bfull).all(): bfull = np.zeros_like(w3)
        else: bfull = np.where(np.isnan(bfull), np.nanmedian(bfull), bfull)
        p0 = np.nanmean(s3 >= 4.99); pa = np.nanmean(a >= 4.99); pb = np.nanmean(bfull >= 4.99)
        P0.append(p0); PA.append(pa); PB.append(pb); O.append(os_ >= 4.99); cases.append((r, p0, pa, pb, os_, ow))
    P0, PA, PB, O = map(np.array, (P0, PA, PB, O))
    lead = np.array([r['n'] for r in S])
    pr(f'\n{src}: {len(S)} cases (days 3-8), station 5 in+ in {O.sum()}')
    for nm, m in (('all leads', lead > 0), ('ending day 3-5', lead <= 5), ('ending day 6-8', lead >= 6)):
        if O[m].sum() < 3: continue
        pr(f'  {nm:15}: skill as is {bss(P0[m], O[m]):.2f} | with the truth ratio {bss(PA[m], O[m]):.2f} | with the truth water {bss(PB[m], O[m]):.2f}   (Brier {np.mean((P0[m] - O[m]) ** 2):.4f} / {np.mean((PA[m] - O[m]) ** 2):.4f} / {np.mean((PB[m] - O[m]) ** 2):.4f}; {O[m].sum()} events in {m.sum()})')
    # calls: one per storm (cases merged when their end days are within 2 days), read at the lead with the highest share
    busts = collections.OrderedDict(); misses = collections.OrderedDict(); calls = set()
    for r, p0, pa, pb, os_, ow in cases:
        if p0 >= 0.6:
            calls.add(r['d'])
            if os_ < 2.99:
                kind = 'rain/snow' if (pa < 0.6 and pb >= 0.6) else 'amount' if (pb < 0.6 and pa >= 0.6) else 'either' if (pa < 0.6 and pb < 0.6) else 'both needed'
                busts.setdefault(r['d'], []).append((r['n'], kind, p0, pa, pb, os_, ow, med(r['tw3']), med(r['w3']) * cw))
        if os_ >= 4.99 and p0 < 0.3:
            kind = 'rain/snow' if (pa >= 0.6 and pb < 0.6) else 'amount' if (pb >= 0.6 and pa < 0.6) else 'either' if (pa >= 0.6 and pb >= 0.6) else 'both needed'
            misses.setdefault(r['d'], []).append((r['n'], kind, p0, pa, pb, os_, ow, med(r['tw3']), med(r['w3']) * cw))
    def storms(dd):
        g = []
        for d in sorted(dd):
            if g and (d - g[-1][-1]).days <= 2: g[-1].append(d)
            else: g.append([d])
        return g
    cb = collections.Counter(k[1] for v in busts.values() for k in v); cm = collections.Counter(k[1] for v in misses.values() for k in v)
    pr(f'  calls (6 in 10 say 5 in+): {sum(1 for c in cases if c[1] >= 0.6)} case-days in {len(storms(calls))} storms; busts (station < 3 in): {sum(len(v) for v in busts.values())} case-days in {len(storms(busts))} storms: {dict(cb)}')
    pr(f'  misses (station 5 in+, under 3 in 10 versions): {sum(len(v) for v in misses.values())} case-days in {len(storms(misses))} storms: {dict(cm)}')
    SPLIT[src] = dict(busts=dict(cb), misses=dict(cm), bust_storms=len(storms(busts)), miss_storms=len(storms(misses)), call_storms=len(storms(calls)))
    for title, dd in (('bust storms', busts), ('miss storms', misses)):
        for g in storms(dd)[:60]:
            best = max((x for d in g for x in dd[d]), key=lambda x: (x[2] if title[0] == 'b' else -x[2]))
            kinds = collections.Counter(x[1] for d in g for x in dd[d])
            pr(f'    {title[:-1]} ending {g[0]}..{g[-1]}: {dict(kinds)} | e.g. {best[0]} days ahead: share {best[2]:.0%} (truth ratio {best[3]:.0%}, truth water {best[4]:.0%}); station {best[5]:.1f} in snow on {best[6] / 25.4:.2f} in water; forecast water {best[8] / 25.4:.2f} in at T850 {best[7]:+.1f} C')
J['split'] = SPLIT
json.dump(J, open(lib.HERE + '/q1.json', 'w'), indent=1, default=str)
