#!/usr/bin/env python3
"""Sanity look at a decoded TIGGE file next to an existing open-data file (different dates: shape and size only).
  python3 compare.py out/test_2019-02-01.csv.gz /path/to/yose_storm/ecmwf/2024-02.csv.gz"""
import sys, gzip, csv


def read(p):
    rows = list(csv.reader(gzip.open(p, 'rt')))
    assert rows[0] == ['init', 'member', 'kind', 'hour', 'value'], rows[0]
    return rows[1:]


def summary(name, rows):
    init = sorted({r[0] for r in rows})[0]
    d = [r for r in rows if r[0] == init]
    print('%s: %d rows, %d start days; first day %s has %d rows' % (name, len(rows), len({r[0] for r in rows}), init, len(d)))
    for k in 'pt':
        x = [r for r in d if r[2] == k]; hs = sorted({int(r[3]) for r in x}); ms = sorted({int(r[1]) for r in x}); v = [float(r[4]) for r in x]
        print('   %s: hours %d..%d (%d), members %d..%d (%d), min %.2f max %.2f mean %.2f' % (k, hs[0], hs[-1], len(hs), ms[0], ms[-1], len(ms), min(v), max(v), sum(v) / len(v)))
    return init, d


a, b = read(sys.argv[1]), read(sys.argv[2])
ia, da = summary('new ', a); ib, db = summary('old ', b)
print('same-shaped rows (member, kind, hour):   new %s          old %s' % (ia, ib))
for mem, kind, hour in ((0, 't', 24), (7, 't', 120), (7, 'p', 24), (7, 'p', 54), (50, 'p', 228)):
    f = lambda d: next((r[4] for r in d if (int(r[1]), r[2], int(r[3])) == (mem, kind, hour)), 'none')
    print('   %2d %s %3d                              %8s          %8s' % (mem, kind, hour, f(da), f(db)))
