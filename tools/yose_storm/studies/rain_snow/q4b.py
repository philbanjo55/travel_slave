#!/usr/bin/env python3
"""Q4, second view: the "5 in+ in three reports" reading itself under each snow curve (scales from q4_<variant>.json),
every start day, three reports ending 3..8 days ahead. Skill = Brier skill score of the share of versions."""
import json, numpy as np
import lib, truth
C = lib.C; day = lib.day
out = open(lib.HERE + '/q4b.txt', 'w')
def pr(*a):
    s = ' '.join(str(x) for x in a); print(s); out.write(s + '\n')
def logi(a, t0, w): return lambda t: a / (1 + np.exp(np.clip((t - t0) / w, -50, 50)))
CUR = {'curold': lib.ratio_cur, 'cur': lib.ratio_cur, 'pooled': logi(12.22, -1.23, 1.30), 'refo': logi(9.98, -0.08, 0.92), 'shift': lambda t: 1.5 * lib.ratio_cur(t + 1.28)}
SC = {v: json.load(open(f'{lib.HERE}/q4_{v}.json'))['scale'] for v in CUR}
def bss(p, o):
    p = np.array(p, float); o = np.array(o, float)
    return 1 - np.mean((p - o) ** 2) / (o.mean() * (1 - o.mean()))
pr('set | reading | three reports >= 5 in: skill days 3-5, days 6-8 | >= 3 in: skill 3-5, 6-8 | calls (6 in 10 say 5 in+): case-days, of which station had 3 in+ / 5 in+ / under 1 in | station 5 in+ case-days caught (of all)')
for s in lib.SETS:
    F = lib.load(s)
    for v in CUR:
        P5 = []; P3 = []; O5 = []; O3 = []; O1 = []; L = []
        for i in sorted(F):
            if not C.usable(i): continue
            Pm, Tm = F[i]
            rep = {n: lib.report(Pm, Tm, n, CUR[v])[1] for n in range(1, 9)}
            for n in range(3, 9):
                o = truth.sum3(i + n * day, 'snow')
                if o is None: continue
                s3 = (rep[n] + rep[n - 1] + rep[n - 2]) * SC[v][s]
                if np.isnan(s3).mean() > 0.2: continue
                P5.append(np.nanmean(s3 >= 4.99)); P3.append(np.nanmean(s3 >= 2.99)); O5.append(o >= 4.99); O3.append(o >= 2.99); O1.append(o < 1); L.append(n)
        P5, P3, O5, O3, O1, L = map(np.array, (P5, P3, O5, O3, O1, L))
        a = L <= 5; b = L >= 6; call = P5 >= 0.6
        pr(f'{s:10} | {v:7} (scale {SC[v][s]:.3f}) | {bss(P5[a], O5[a]):.2f} {bss(P5[b], O5[b]):.2f} | {bss(P3[a], O3[a]):.2f} {bss(P3[b], O3[b]):.2f} | {call.sum():4d}: {100 * O3[call].mean():3.0f}% / {100 * O5[call].mean():3.0f}% / {100 * O1[call].mean():3.0f}% | {(call & O5).sum()} of {O5.sum()}')
