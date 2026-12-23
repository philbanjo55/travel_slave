#!/usr/bin/env python3
"""Q4: rerun the fly-tomorrow trips (tools/yose_storm/arrive.py: rule B 6 in 10 and the strong calls 9 in 10, window 3-8,
last workable morning, need 5 in) with another snow reading. The source files are imported, never edited: chase.ratio and
ab.SCALE are replaced in this process only; each variant has its own cache folder here.
  python3 q4.py <variant> [keepbad]
variants: cur (today's curve, scales refitted), curold (today's curve and today's scales), pooled (one logistic for every set), refo (logistic fitted on the 5-version reforecast only:
out of sample for the 31-version trips), shift (today's curve read 1.3 C warmer x 1.5), perset (each set its own logistic)"""
import sys, os, json, math
variant = sys.argv[1]; keepbad = len(sys.argv) > 2 and sys.argv[2] == 'keepbad'
HERE = os.path.dirname(os.path.abspath(__file__))
if keepbad: os.environ['IMP_KEEP_BAD'] = '1'
tag = variant + ('_keepbad' if keepbad else '')
os.environ['ARRIVE_CACHE'] = os.path.join(HERE, 'cache', 'arr_' + tag); os.makedirs(os.environ['ARRIVE_CACHE'], exist_ok=True)
import lib                      # imports chase (and drops the bad January 2024 valley rows unless keepbad) BEFORE ab builds its truth
C = lib.C
_argv = sys.argv[:]; sys.argv = ['x', 'x']
import ab, arrive as A
sys.argv = _argv
day = C.day
def logi(a, t0, w): return lambda t: a / (1 + math.exp(max(-50, min(50, (t - t0) / w))))
old = C.ratio
CURVES = {'cur': None, 'curold': None, 'pooled': {s: logi(12.22, -1.23, 1.30) for s in lib.SETS}, 'refo': {s: logi(9.98, -0.08, 0.92) for s in lib.SETS},
          'shift': {s: (lambda t: 1.5 * old(t + 1.28)) for s in lib.SETS},
          'perset': {'reforecast': logi(9.98, -0.08, 0.92), 'gefs11': logi(11.01, -0.33, 0.24), 'gefs': logi(9.90, -0.75, 0.95), 'ecmwf': logi(12.22, -1.23, 1.30)}}
J = dict(variant=variant, keepbad=keepbad, scale={}, sets={})
SRCS = ('reforecast', 'gefs', 'gefs11')
# ---- scales: the watcher's own procedure (chase.fit_scale on all usable start days) with the variant's curve
for s in SRCS + ('ecmwf',):
    if CURVES[variant] is not None: C.ratio = CURVES[variant][s]
    F = C.load_fc(s); B = C.build(F)
    inits = sorted(i for i in B if C.usable(i))
    sc, obs, n = C.fit_scale(B, inits)
    if variant == 'curold': sc = ab.SCALE[s]      # today's scales kept, truth fixed
    J['scale'][s] = sc; print(f'{tag}: scale {s} = {sc} ({obs} storm days of {n})', flush=True)
    if s in SRCS:
        # build the arrive run for this set with this curve and scale (as arrive.load, without touching the source cache)
        orig = C.load_fc; C.load_fc = lambda src, F=F: F
        try: r = ab.load(s, sc if not (variant == 'cur' and keepbad) else None)
        finally: C.load_fc = orig
        A.RUNS[s] = r; A.PM0[s] = {i: [P.get(24) for P, T in mem.values()] for i, mem in F.items()}
    del F, B
C.ratio = old
if variant == 'cur' and keepbad: J['scale_used'] = dict(ab.SCALE)
RULES = {'B (6 in 10)': A.B, 'strong (9 in 10)': (0.9, (3, 8), 'last', 5.0, 0.5), 'need 4 at 6 in 10': (0.6, (3, 8), 'last', 4.0, 0.5), 'need 6 at 6 in 10': (0.6, (3, 8), 'last', 6.0, 0.5),
         '5 in 10': (0.5, (3, 8), 'last', 5.0, 0.5), '7 in 10': (0.7, (3, 8), 'last', 5.0, 0.5), '8 in 10': (0.8, (3, 8), 'last', 5.0, 0.5)}
for g, srcs in A.GROUPS:
    W = A.winters(srcs); J['sets'][g] = {}
    for name, r in RULES.items():
        tr = sorted(A.get(g, srcs, r), key=lambda t: t['i'])
        d = A.tally(tr, W)
        J['sets'][g][name] = dict(tally=d, trips=[dict(decided=str(t['i']), fly=str(t['i'] + t['A'] * day), clear=str(t['X']), share=round(t['share'], 2), out=t['out'], nights=t['nights'], inf=t['inf'], inb=t['inb'], src=t['src']) for t in tr])
        print(f'{tag} {g:3} {name:18} {A.fmt(d)}', flush=True)
json.dump(J, open(os.path.join(HERE, f'q4_{tag}.json'), 'w'), indent=1)
