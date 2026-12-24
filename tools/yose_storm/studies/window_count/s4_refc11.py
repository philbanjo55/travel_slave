#!/usr/bin/env python3
"""Idea 4: eleven versions on the reforecast Wednesdays (refc11/out: p05-p10; reforecast/: c00, p01-p04, daily).
Same per-version test (ab.hit), same scale as the 5-version set (0.740: the same model), same travel rule.
 A. 5-version count against 11-version count for the same Wednesday and the same target days.
 B. the Wednesday decision mornings re-graded with 11 versions, beside the 5 versions on the same Wednesdays.
 C. what a 5-of-5 call means for a full ensemble: (i) exact: given the count k of N on the big sets, the chance a random
    5 of them all call it; (ii) the big sets cut down to 5 (and 11) versions and run through the same trip simulation."""
import sys, math, random, collections
import wclib as W
AR = W.AR; ab = W.ab; C = W.C; day = W.day
W.setup()
J = {}
# ---------------------------------------------------------------- load the 11-version Wednesdays
F5 = C.load_fc('reforecast'); F6 = C.load_fc('refc11/out')
both = sorted(i for i in F6 if i in F5)
sizes = collections.Counter((len(F5[i]), len(F6[i])) for i in both)
print('Wednesdays with p05-p10:', len(F6), '| also in the daily 5-version set:', len(both), '| (5-set versions, extra versions) per day:', dict(sizes))
print('weekday of the extra runs:', dict(collections.Counter(i.strftime('%a') for i in F6)))
F11 = {i: {**F5[i], **F6[i]} for i in both}
orig = C.load_fc
C.load_fc = lambda s: F11
try: r11 = ab.load('reforecast', ab.SCALE['reforecast'])
finally: C.load_fc = orig
r11.src = 'refc11w'; r11.nver = 11
AR.RUNS['refc11w'] = r11; AR.PM0['refc11w'] = {i: [P.get(24) for P, T in mem.values()] for i, mem in F11.items()}
r5 = AR.RUNS['reforecast']
weds = [i for i in r11.inits if len(F11[i]) == 11 and i in set(r5.inits)]
J['wednesdays'] = dict(files=len(F6), with_5set=len(both), usable_11=len(weds), first=str(weds[0]), last=str(weds[-1]), sizes={str(k): v for k, v in sizes.items()})
print('usable Wednesdays with all 11 versions (Nov-Mar, truth reaches):', len(weds), weds[0], weds[-1])

# ---------------------------------------------------------------- A. counts side by side
R = AR.rule(0.9, W.WIN, 5.0)
def counts(run, i, L, idx=None):
    k = tot = 0
    for n, m in enumerate(run.M[i]):
        if idx is not None and n not in idx: continue
        h = [ab.hit(m, j, R) for j in (L, L + 1)]
        if None in h: continue
        tot += 1; k += any(h)
    return k, tot
def workable(run, i, L):
    sf = AR.fstart(run, i, L, 0.5)
    if sf is None: sf = L
    return sf == 2 and AR.fdry(run, i, 1, 0.5)
first5 = set(range(5))
tab = collections.Counter(); tabw = collections.Counter()
for i in weds:
    for L in range(3, 9):
        k5, n5 = counts(r11, i, L, first5); k11, n11 = counts(r11, i, L)
        if n5 != 5 or n11 != 11: continue
        tab[(k5, k11)] += 1
        if workable(r11, i, L): tabw[(k5, k11)] += 1
def show(tab, title):
    print('\n' + title); print('  5-set count | 11-set count 0..11 (number of Wednesday x target-day pairs)')
    out = {}
    for k5 in range(5, -1, -1):
        row = [tab.get((k5, k), 0) for k in range(12)]
        if k5 == 0: row_s = f'(0 of 11: {row[0]})  ' + ' '.join(f'{x:3}' for x in row[1:])
        else: row_s = ' '.join(f'{x:3}' for x in row)
        n = sum(row); strong = sum(row[10:]); nine = sum(row[9:])
        print(f'  {k5} of 5  n={n:5} | {row_s} | 10+ of 11: {strong}  9+ of 11: {nine}')
        out[k5] = dict(n=n, by_k11=row, ten_plus=strong, nine_plus=nine)
    return out
J['A_all_pairs'] = show(tab, 'A. every Wednesday x target day 3-8 ahead (stored 2-day window, 5 in)')
J['A_workable_pairs'] = show(tabw, 'A. only the pairs whose travel timing works (tomorrow dry, first snow day the day after; read on the 11)')
# the 6 extra versions are independent of the 5: how often do they agree with a 5 of 5?
six = collections.Counter()
for (k5, k11), n in tab.items(): six[(k5, k11 - k5)] += n
print('\n  the 6 extra versions alone, when the stored 5 say 5 of 5:', {k6: n for (k5, k6), n in sorted(six.items()) if k5 == 5})
print('  the 6 extra versions alone, when the stored 5 say 4 of 5:', {k6: n for (k5, k6), n in sorted(six.items()) if k5 == 4})
J['A_six_given_5of5'] = {k6: n for (k5, k6), n in sorted(six.items()) if k5 == 5}; J['A_six_given_4of5'] = {k6: n for (k5, k6), n in sorted(six.items()) if k5 == 4}

# ---------------------------------------------------------------- B. the Wednesday decision mornings
print('\nB. Wednesday decision mornings (one morning in seven), stored window, policy last')
def run_on(src, share, inits, V0=None):
    V = dict(W.A0 if V0 is None else V0, share=share)
    tr, ung = W.run_variant(V, (src,), inits={src: inits})
    return tr, ung
J['B'] = {}
for name, src in (('11 versions', 'refc11w'), ('5 versions, same Wednesdays', 'reforecast')):
    for sh in (0.9, 0.8, 0.7, 0.6):
        tr, ung = run_on(src, sh, weds)
        nv = 11 if src == 'refc11w' else 5
        need = W.need_share(nv, sh); kmin = math.ceil(need * nv - 1e-9)
        t = W.tally(tr, (src,), [])
        print(f"  {name:28} {int(sh * 10)} in 10 (= {kmin} of {nv}+): {t['trips']} trips, {t['prize']} strict prizes, {t['nothing']} nothing, ungraded {len(ung)}")
        J['B'][f'{name}|{sh}'] = dict(t, need=f'{kmin} of {nv}', ungraded=ung, trip_list=[W.fmt_trip(x) for x in tr])
        if src == 'refc11w' or sh == 0.9:
            for x in sorted(tr, key=lambda x: x['i']):
                f = W.fmt_trip(x); k5 = counts(r11, x['i'], (x['X'] - x['i']).days if not x['merged'] else x['L'], first5) if not x['merged'] else ('?', 5)
                print(f"      decided {f['decided']} {f['count']} (stored five: {k5[0]} of 5) fly {f['fly']} aimed {f['aimed_clear_day']} stay to {f['stay_to']} | {f['out']} {f['prize_days']} (prize vs aimed day {f['prize_vs_aimed']})")
# every workable Wednesday morning by 11-count band, graded the same way (no busy rule: one row per morning, best target)
print('\n  every Wednesday morning whose timing works, by the 11-version count for the best target day (graded as one trip each)')
band = collections.defaultdict(lambda: [0, 0, 0]); band5 = collections.defaultdict(lambda: [0, 0, 0])
for i in weds:
    best = None
    for L in range(3, 9):
        if not workable(r11, i, L): continue
        k11, n11 = counts(r11, i, L); k5, n5 = counts(r11, i, L, first5)
        if n11 != 11: continue
        if best is None or k11 > best[0]: best = (k11, k5, L)
    if best is None: continue
    k11, k5, L = best
    t = AR.Trip('refc11w', i, L, i + L * day, 1, 2, None, None, None, None, None, None, None, L, C.wyear(i + L * day), k11 / 11, 0)
    o, n = AR.stay(t)
    if o is None: band[('ungraded', k11)][2] += 1; continue
    band[k11][0] += 1; band[k11][1] += o == 'prize'; band5[k5][0] += 1; band5[k5][1] += o == 'prize'
J['B_bands11'] = {k: v[:2] for k, v in band.items() if not isinstance(k, tuple)}; J['B_bands5'] = {k: v[:2] for k, v in band5.items()}
for k in range(11, -1, -1):
    if band[k][0]: print(f'      {k:2} of 11: {band[k][0]:3} mornings, {band[k][1]:2} with the strict prize in the stay')
print('    the same mornings by the stored five:', {k: tuple(v[:2]) for k, v in sorted(band5.items(), reverse=True)})

# ---------------------------------------------------------------- C. what 5 of 5 means for a full ensemble
print('\nC(i). big sets, every start day x target day 3-8 with the travel timing working: given k of N call it, a random 5 all call it with chance C(k,5)/C(N,5)')
def comb(n, k): return math.comb(n, k) if 0 <= k <= n else 0
acc = collections.defaultdict(float); accn = collections.Counter(); p55_given_strong = [0.0, 0]; p45 = collections.defaultdict(float)
for src in W.BIG:
    run = AR.RUNS[src]
    for i in run.inits:
        for L in range(3, 9):
            k, n = counts(run, i, L)
            if n < run.nver * 0.8 or k == 0: continue
            if not workable(run, i, L): continue
            sh = k / n
            b = '9 in 10+' if sh + 1e-9 >= 0.9 else '8-9' if sh + 1e-9 >= 0.8 else '7-8' if sh + 1e-9 >= 0.7 else '6-7' if sh + 1e-9 >= 0.6 else 'under 6'
            w5 = comb(k, 5) / comb(n, 5); w4 = comb(k, 4) * (n - k) / comb(n, 5)
            acc[b] += w5; p45[b] += w4; accn[b] += 1
            if b == '9 in 10+': p55_given_strong[0] += w5; p55_given_strong[1] += 1
tot5 = sum(acc.values()); tot4 = sum(p45.values())
print('   full-ensemble share on the mornings a random 5 would read 5 of 5:', {b: f'{100 * v / tot5:.0f}%' for b, v in acc.items()}, f'(expected number of such pairs {tot5:.1f})')
print('   full-ensemble share on the mornings a random 5 would read exactly 4 of 5:', {b: f'{100 * v / tot4:.0f}%' for b, v in p45.items()}, f'(expected {tot4:.1f})')
print(f'   when the full ensemble is at 9 in 10+ ({p55_given_strong[1]} pairs), a random 5 reads 5 of 5 {100 * p55_given_strong[0] / max(1, p55_given_strong[1]):.0f}% of the time')
J['C_exact'] = dict(full_share_given_5of5={b: round(v / tot5, 3) for b, v in acc.items()}, full_share_given_4of5={b: round(v / tot4, 3) for b, v in p45.items()},
                    p_5of5_given_strong=round(p55_given_strong[0] / max(1, p55_given_strong[1]), 3), pairs=dict(accn))
print('   binomial reading, if every version called it independently with chance p:  p   P(5 of 5)   P(28+ of 31)   P(10+ of 11)')
J['C_binom'] = []
for p in (0.95, 0.9, 0.85, 0.8, 0.7, 0.6):
    b31 = sum(comb(31, k) * p ** k * (1 - p) ** (31 - k) for k in range(28, 32)); b11 = sum(comb(11, k) * p ** k * (1 - p) ** (11 - k) for k in range(10, 12))
    print(f'      {p:.2f}   {p ** 5:.2f}        {b31:.2f}          {b11:.2f}'); J['C_binom'].append(dict(p=p, five_of_five=round(p ** 5, 3), ge28_of_31=round(b31, 3), ge10_of_11=round(b11, 3)))

print('\nC(ii). the big sets cut down to m versions (the first m in the file, then 30 random draws), same trip simulation, 9 in 10')
class Sub: pass
def subrun(src, idx):
    run = AR.RUNS[src]; v = ab.Run(); v.src = src + '_sub'; v.nver = len(idx)
    v.M = {i: [run.M[i][n] for n in idx if n < len(run.M[i])] for i in run.M}; v.inits = run.inits
    AR.RUNS[v.src] = v; AR.PM0[v.src] = {i: [AR.PM0[src][i][n] for n in idx if n < len(AR.PM0[src][i])] for i in run.M}
    return v.src
a0 = {W.key(t): t for t in W.run_variant(W.A0, W.BIG)[0]}
bset = {W.key(t): t for t in W.run_variant(W.B, W.BIG)[0]}
def full_share(src, i, L):
    k, n = counts(AR.RUNS[src], i, L); return k / n if n else None
J['C_sub'] = {}
for m in (5, 11):
    rng = random.Random(11); res = []
    draws = [None] + list(range(30))
    for d in draws:
        tr = []
        for src in W.BIG:
            n = AR.RUNS[src].nver
            idx = list(range(m)) if d is None else sorted(rng.sample(range(n), m))
            s = subrun(src, idx)
            t, _ = W.run_variant(W.A0, (s,))
            for x in t: x['src'] = src
            tr += t
        np_ = sum(x['out'] == 'prize' for x in tr)
        ina0 = sum(1 for x in tr if any(abs((x['i'] - a['i']).days) <= 1 and a['src'] == x['src'] for a in a0.values()))
        fs = [full_share(x['src'], x['i'], x['L']) for x in tr if not x['merged']]
        res.append(dict(trips=len(tr), prize=np_, a0=ina0, under9=sum(1 for f in fs if f is not None and f + 1e-9 < 0.9), under6=sum(1 for f in fs if f is not None and f + 1e-9 < 0.6)))
    first = res[0]; rest = res[1:]
    mean = lambda k: sum(r[k] for r in rest) / len(rest)
    kmin = math.ceil(W.need_share(m, 0.9) * m - 1e-9)
    print(f"   {m} versions, strong = {kmin} of {m}: first {m} in the file: {first['trips']} trips, {first['prize']} prizes, {first['a0']} of them A0's storms | 30 random draws: mean {mean('trips'):.1f} trips (range {min(r['trips'] for r in rest)}-{max(r['trips'] for r in rest)}), {mean('prize'):.1f} prizes = {100 * sum(r['prize'] for r in rest) / max(1, sum(r['trips'] for r in rest)):.0f}%, A0's storms among them {mean('a0'):.1f} of 8; trips whose full-ensemble count was under 9 in 10: {mean('under9'):.1f}, under 6 in 10: {mean('under6'):.1f}")
    J['C_sub'][m] = dict(first=first, draws=rest, mean_trips=round(mean('trips'), 2), mean_prize=round(mean('prize'), 2), mean_a0=round(mean('a0'), 2), mean_under9=round(mean('under9'), 2), mean_under6=round(mean('under6'), 2), need=f'{kmin} of {m}')
print('   for reference, the full ensembles: A0 8 trips / 8 prizes; B 15 / 12')

# ---------------------------------------------------------------- D. ADDED AFTER THE FIRST LOOK: the 5-version reforecast beside the 21-version
# operational forecast on the SAME mornings (the two overlap Jan 2017 - Dec 2019). On A0's three storms of those
# winters the reforecast read 4, 3 and 3 of 5, so a share on the reforecast is not the same thing as a share on the
# operational forecast.
print('\nD. same mornings, same target days, Jan 2017 - Dec 2019: 5-version reforecast count against the 21-version operational share (all pairs with either above 0)')
g11 = AR.RUNS['gefs11']; common = sorted(set(g11.inits) & set(r5.inits))
tabD = collections.Counter(); tabDw = collections.Counter()
def band(sh): return '9 in 10+' if sh + 1e-9 >= 0.9 else '6 to 9' if sh + 1e-9 >= 0.6 else '3 to 6' if sh + 1e-9 >= 0.3 else 'under 3'
for i in common:
    for L in range(3, 9):
        k5, n5 = counts(r5, i, L); kg, ng = counts(g11, i, L)
        if n5 != 5 or ng < 17: continue
        if k5 == 0 and kg == 0: continue
        tabD[(k5, band(kg / ng))] += 1
        if workable(g11, i, L): tabDw[(k5, band(kg / ng))] += 1
J['D_overlap'] = dict(common_mornings=len(common), all={}, workable={})
for title, tb, key in (('all pairs', tabD, 'all'), ('pairs whose timing works on the 21-version read', tabDw, 'workable')):
    print('  ' + title + ' (' + str(len(common)) + ' common mornings)')
    for b in ('9 in 10+', '6 to 9', '3 to 6', 'under 3'):
        row = [tb.get((k, b), 0) for k in range(6)]
        print(f'     operational {b:9}: reforecast 0..5 of 5 = {row}'); J['D_overlap'][key][b] = row
W.jdump(J, 'results_refc11.json')
