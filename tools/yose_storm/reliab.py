#!/usr/bin/env python3
"""How honest is the share of versions, and what do more versions buy?
  [TRIP=2] python3 reliab.py [--json out.json]
1. Reliability: for each forecast set and days ahead, start days are grouped by the share of versions calling a payoff
   day on the 2-day trip; for each group, how often a payoff day really came. Plus the Brier skill score against
   always saying the long-run chance (0 = no better than that, 1 = perfect).
2. Size test on the 31-version GEFS: the same days scored with only 5 of the versions (as the 20-winter reforecast has)
   and with all 31.
3. ECMWF 51 against GEFS 31 on the same days (winters both cover)."""
import sys, json, collections, random
argv = sys.argv[:]
import chase as C, tune as T, exam as E
day = C.day
BINS = [(0, 0.05), (0.05, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)]

def table(B, inits, need=C.MIN_IN, sub=None):
    nver = collections.Counter(len(B[i]) for i in inits).most_common(1)[0][0]
    out = {}
    for L in range(1, 8):
        rows = []
        for i in inits:
            M = B[i] if sub is None else {k: B[i][k] for k in sub if k in B[i]}
            r = T.frac(M, L, 1.0, need)
            t = C.any_in(C.payoff, i + L * day, C.TRIP)
            if r is None or t is None or r[1] < len(M) * 0.8: continue
            rows.append((i, r[0], 1.0 if t else 0.0))
        if not rows: continue
        base = sum(t for _, _, t in rows) / len(rows)
        bs = sum((p - t) ** 2 for _, p, t in rows) / len(rows)
        ref = sum((base - t) ** 2 for _, _, t in rows) / len(rows)
        bins = []
        for lo, hi in BINS:
            x = [t for _, p, t in rows if lo <= p < hi]
            bins.append(dict(lo=lo, hi=min(hi, 1.0), n=len(x), came=sum(x)))
        out[L] = dict(n=len(rows), base=base, brier=bs, bss=1 - bs / ref if ref else None, bins=bins, rows=rows)
    return out

def show(name, tb):
    print(f'\n{name}: days ahead | long-run chance | skill score | share of versions -> how often it came (days)')
    for L, r in tb.items():
        parts = [f"{int(b['lo'] * 100)}-{int(b['hi'] * 100)}%: {100 * b['came'] / b['n']:.0f}% ({b['n']})" if b['n'] else f"{int(b['lo'] * 100)}-{int(b['hi'] * 100)}%: -" for b in r['bins']]
        print(f"  {L}d | {100 * r['base']:.0f}% | {r['bss']:.2f} | " + ' | '.join(parts))

def strip(tb): return {L: {k: v for k, v in r.items() if k != 'rows'} for L, r in tb.items()}

def main():
    arg = dict(zip(argv[1::2], argv[2::2])); out = {}
    allw = lambda i: True
    known = lambda B: sorted(i for i in B if i.month in (11, 12, 1, 2, 3) and C.snow(i + 3 * day) is not None and C.snow(i + 8 * day) is not None)
    Br, sr = E.scaled('reforecast', allw); Bg, sg = E.scaled('gefs', allw); Be, se = E.scaled('ecmwf', allw)
    print(f'scales: reforecast {sr}, gefs {sg}, ecmwf {se}')
    for name, B in (('reforecast (5 versions, 21 winters)', Br), ('gefs (31 versions)', Bg), ('ecmwf (51 versions)', Be)):
        tb = table(B, known(B)); show(name, tb); out[name.split()[0]] = strip(tb)
    # size test
    ig = known(Bg); mem = sorted(Bg[ig[0]])
    random.seed(7)
    full = table(Bg, ig)
    subs = [random.sample(mem, 5) for _ in range(20)]
    print('\nsize test on GEFS (same days): skill score with all 31 versions vs 5 versions (mean of 20 random picks of 5)')
    out['size'] = {}
    for L in full:
        s5 = [table(Bg, ig, sub=s)[L]['bss'] for s in subs]
        out['size'][L] = dict(all31=full[L]['bss'], five=sum(s5) / len(s5), five_min=min(s5), five_max=max(s5))
        print(f"  {L}d: 31 versions {full[L]['bss']:.2f} | 5 versions {sum(s5) / len(s5):.2f} (range {min(s5):.2f} to {max(s5):.2f})")
    # ECMWF vs GEFS, same days
    both = [i for i in known(Be) if i in Bg]
    te, tg = table(Be, both), table(Bg, both)
    Bb = {i: {**{'e' + k: v for k, v in Be[i].items()}, **{'g' + k: v for k, v in Bg[i].items()}} for i in both}
    tb = table(Bb, both)
    print(f'\nECMWF 51 vs GEFS 31 vs both pooled, same {len(both)} days: skill score')
    out['pair'] = {}
    for L in te:
        if L not in tg: continue
        out['pair'][L] = dict(ecmwf=te[L]['bss'], gefs=tg[L]['bss'], both=tb[L]['bss'], n=te[L]['n'])
        print(f"  {L}d: ecmwf {te[L]['bss']:.2f} | gefs {tg[L]['bss']:.2f} | pooled {tb[L]['bss']:.2f}")
    if '--json' in arg: json.dump(out, open(arg['--json'], 'w'))

if __name__ == '__main__':
    main()
