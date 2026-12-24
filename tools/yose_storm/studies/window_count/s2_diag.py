#!/usr/bin/env python3
"""Why the window does (not) lift the count: for every morning on which B (6 in 10, stored window) flew, and every
other morning any variant flew on (big sets), the count under each window, each snow bar, and yesterday's run.
Also: on the mornings that preceded a truth prize day by 3-9 days and on which the travel timing worked for that day,
how the versions that did NOT call it split: clear on another day, snowy enough but never dry, under 5 in."""
import json, collections
import wclib as W
AR = W.AR; ab = W.ab; day = W.day
W.setup()
D = json.load(open(W.HERE + '/results_trips.json'))
morn = {}
for name in D:
    for f in D[name]['big']['trips']:
        morn.setdefault((f['src'], f['decided']), f)
WINS = dict(exact=(0, 0), stored=(0, 1), pm1=(-1, 1), plus2=(0, 2), wide4=(-1, 2))
rows = []
print('decided    src    L | exact stored pm1 plus2 wide4 any39 | stored at 4 in, 3 in | any39 at 3 in | yesterday stored (same days) | outcome (stored-window trip or first variant that flew)')
for (src, dec), f in sorted(morn.items(), key=lambda x: x[0][1]):
    run = AR.RUNS[src]; i = W.C.D.fromisoformat(dec)
    best, bw = W.stored_read(src, i)
    if bw is None: bw = best
    L = bw[2]; R5 = AR.rule(0.6, W.WIN, 5.0)
    c = {}
    for w, (a, b) in WINS.items():
        r = W.wshare(run, i, [j for j in range(L + a, L + b + 1) if 1 <= j <= 9], R5); c[w] = f'{r[0]}/{r[1]}' if r else '-'
    r = W.wshare(run, i, list(range(3, 10)), R5); c['any39'] = f'{r[0]}/{r[1]}' if r else '-'
    n4 = W.wshare(run, i, [L, L + 1], AR.rule(0.6, W.WIN, 4.0)); n3 = W.wshare(run, i, [L, L + 1], AR.rule(0.6, W.WIN, 3.0))
    a3 = W.wshare(run, i, list(range(3, 10)), AR.rule(0.6, W.WIN, 3.0))
    y = W.wshare(run, i - day, [j + 1 for j in (L, L + 1) if j + 1 <= 9], R5) if (i - day) in run.M else None
    row = dict(decided=dec, src=src, L=L, counts=c, stored_4in=f'{n4[0]}/{n4[1]}', stored_3in=f'{n3[0]}/{n3[1]}', any39_3in=f'{a3[0]}/{a3[1]}',
               yesterday=(f'{y[0]}/{y[1]}' if y else None), out=f['out'], prize_days=f['prize_days'], level=f['a0_level_that_morning'], park_open=f['prize_with_park_open'])
    rows.append(row)
    print(f"{dec} {src:6} {L} | {c['exact']:>5} {c['stored']:>5} {c['pm1']:>5} {c['plus2']:>5} {c['wide4']:>5} {c['any39']:>5} | {row['stored_4in']:>5} {row['stored_3in']:>5} | {row['any39_3in']:>5} | {str(row['yesterday']):>5} | {f['out']} {f['prize_days']} | {row['level']}")

# ---- the prize mornings: the best workable morning before each, and how its versions split
print('\ntruth prize mornings (big period): the workable mornings 3-9 days before (forecast: tomorrow dry, first snow day the day after, for that clear day)')
PD = W.truth_prize_days(W.BIG); miss = []
for d in PD:
    cand = []
    for src in W.BIG:
        run = AR.RUNS[src]
        for L in range(3, 9):
            for off in (0, 1):                       # the prize day is the target day or the day after it
                i = d - (L + off) * day
                if i not in run.M or i not in set(run.inits): continue
                sf = AR.fstart(run, i, L, 0.5)
                if sf is None: sf = L
                if not (sf == 2 and AR.fdry(run, i, 1, 0.5)): continue
                R = AR.rule(0.6, W.WIN, 5.0)
                r = W.wshare(run, i, [L, L + 1], R)
                if r is None: continue
                # split of the versions for this target
                hit = other = wet = small = 0
                for m in run.M[i]:
                    h = [ab.hit(m, j, R) for j in (L, L + 1)]
                    if None in h: continue
                    if any(h): hit += 1; continue
                    if any(ab.hit(m, j, R) for j in range(3, 10) if j not in (L, L + 1)): other += 1; continue
                    snow = m[0]; tot3 = max((snow.get(j, 0) + snow.get(j - 1, 0) + snow.get(j - 2, 0)) for j in (L, L + 1))
                    if tot3 >= 5.0: wet += 1
                    else: small += 1
                cand.append(dict(i=str(i), src=src, L=L, k=r[0], n=r[1], hit=hit, other_day=other, snowy_not_dry=wet, under_5in=small))
    best = max(cand, key=lambda c: c['k'] / c['n']) if cand else None
    miss.append(dict(prize_day=str(d), workable_mornings=len(cand), best=best))
    if best: print(f"  {d}: best workable morning {best['i']} {best['src']} L={best['L']}: {best['k']}/{best['n']} call it | of the rest: clear on another day {best['other_day']}, 5 in+ but not dry {best['snowy_not_dry']}, under 5 in {best['under_5in']}")
    else: print(f'  {d}: no workable morning (no morning had tomorrow dry and the snow starting the day after for this clear day)')
agg = collections.Counter()
for m in miss:
    b = m['best']
    if b and b['k'] / b['n'] < 0.9:
        for k in ('other_day', 'snowy_not_dry', 'under_5in'): agg[k] += b[k]
        agg['versions'] += b['n'] - b['k']; agg['mornings'] += 1
print('\non the best workable mornings that stayed under 9 in 10:', dict(agg))
W.jdump(dict(mornings=rows, prize_mornings=miss, under_bar_split=dict(agg)), 'results_diag.json')
