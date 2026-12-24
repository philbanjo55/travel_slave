#!/usr/bin/env python3
"""check: the two-forecast simulator (rules as functions) gives the stored trips when fed one forecast"""
import eulib as E
from eulib import AR, WC
run, pm0 = E.european('stored'); E.install(run, pm0); E.american()
ok = True
for nm, kind, sh, inits, want in (('A0', 'A', 0.9, E.mornings('A'), (8, 8)), ('B', 'A', 0.6, E.mornings('A'), (15, 12)), ('E stored B', 'E', 0.6, E.mornings('E'), (2, 2)), ('E stored strong', 'E', 0.9, E.mornings('E'), (0, 0))):
    tr, ung = E.simulate(E.r_single(kind, sh), inits)
    ref = []
    for s in (E.BIG if kind == 'A' else ('ecmwf',)): ref += E.run_trigger(s, None, sh)[0]
    a = sorted((str(t['i']), str(t['X']), t['out'], t['nights'], t['merged']) for t in tr); b = sorted((str(t['i']), str(t['X']), t['out'], t['nights'], t['merged']) for t in ref)
    t = E.tally(tr); good = a == b and (t['trips'], t['prize']) == want; ok = ok and good
    print('PASS' if good else 'FAIL', nm, t, 'ungraded', ung)
print('OK' if ok else 'MISMATCH')

# the whole European set (WB2 + stored): arrive.simulate with arrive.fires itself against the rule-function path
run, pm0 = E.european('all'); E.install(run, pm0); E.reset()
for nm, sh in (('European, all winters, 9 in 10', 0.9), ('European, all winters, 6 in 10', 0.6)):
    ref, ung1 = E.run_trigger('ecmwf', None, sh)
    tr, ung2 = E.simulate(E.r_single('E', sh), E.mornings('E'))
    a = sorted((str(t['i']), str(t['X']), t['out'], t['nights'], t['merged']) for t in tr); b = sorted((str(t['i']), str(t['X']), t['out'], t['nights'], t['merged']) for t in ref)
    print('PASS' if a == b else 'FAIL', nm, E.tally(ref), 'ungraded', ung1)
    for x in b: print('     ', x)
