#!/usr/bin/env python3
"""The numbers the 23 Dec 2026 audit asked for, in one table: GO and LIKELY trips on every forecast set, with the
prize as defined and the strict prize (first clear day after the snow), plus the check two days before read as
information.   python3 audit_table.py [--json out.json]     (STRICT is switched inside; do not set it)"""
import sys, os, json, collections
argv = sys.argv[:]; sys.argv = ['x', 'x']
import chase as C, tune as T, exam as E, policy as P
day = C.day
out = {}
SETS = [('reforecast', 5, 1.0, 0.8), ('gefs', 31, 0.9, 0.6), ('gefs11', 21, 0.9, 0.6), ('ecmwf', 51, 0.9, 0.6)]
def count(trips): return dict(collections.Counter(o for _, _, o in trips))
for src, nver, go, likely in SETS:
    B, s = E.scaled(src, lambda i: True)
    inits = sorted(i for i in B if C.usable(i))
    o = out[src] = dict(scale=s, versions=nver, winters=len({C.wyear(i) for i in inits}))
    for tag, share in (('go', go), ('likely', likely)):
        for name, strict, cons in (('', False, False), ('_strict', True, False), ('_cons', True, True)):
            C.STRICT = strict; C.CONS = cons
            trips, _ = P.run(B, inits, nver, share, 5.0, 6, 3, None)
            o[tag + name] = dict(trips=len(trips), **count(trips))
        C.STRICT = False; C.CONS = False
    trips, _ = P.run(B, inits, nver, go, 5.0, 6, 3, None)
    conf = [0, 0]; unconf = [0, 0]; sconf = [0, 0]; sunconf = [0, 0]
    for X, L, oc in trips:
        i2 = X - 2 * day
        r2 = T.frac(B[i2], 2, 1.0, C.MIN_IN) if i2 in B else None
        ok = L <= 2 or r2 is None or r2[0] + 1e-9 >= 0.5
        C.STRICT = True; so = P.outcome(X); C.STRICT = False
        a, b = (conf, sconf) if ok else (unconf, sunconf)
        a[0] += 1; a[1] += oc == 'prize'; b[0] += 1; b[1] += so == 'prize'
    o['check'] = dict(confirmed=conf, not_confirmed=unconf, confirmed_strict=sconf, not_confirmed_strict=sunconf)
    tr, ca = P.run(B, inits, nver, go, 5.0, 6, 3, 0.5)
    o['go_auto_cancel'] = dict(trips=len(tr), **count(tr), cancelled=len(ca), cancelled_prizes=sum(1 for _, _, x in ca if x == 'prize'))
    first = {}
    for X, L, oc in trips: first.setdefault(C.wyear(X), oc)
    o['first_go_of_winter'] = [len(first), sum(1 for v in first.values() if v == 'prize')]
    print(src, json.dumps(o))
if '--json' in argv: json.dump(out, open(argv[argv.index('--json') + 1], 'w'), indent=1)
