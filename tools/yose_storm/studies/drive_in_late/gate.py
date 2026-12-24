#!/usr/bin/env python3
"""Post-hoc (not in the plan): the same LD rule with a gate the watcher can apply on the call morning:
no LD call while the park is closed that morning (truth/closures.csv). Printed beside the ungated numbers."""
import late as L
AR = L.AR; AR.runs(); srcs = AR.BIG; W = L.winters(srcs)
orig = L.sim
def gated(run, **kw):
    keep = [i for i in run.inits if not L.closed(i)]
    class V: pass
    v = V(); v.src = run.src; v.nver = run.nver; v.M = run.M; v.inits = run.inits
    # base rule sees every morning; LD only the mornings the park is open: run twice and merge by hand
    full = orig(run, **kw)
    out = [t for t in full if t['kind'] == 'base' or not L.closed(t['i'])]
    # a storm whose first LD morning fell in a closure may be called on a later open morning: re-run from open mornings only for LD
    v.inits = keep; alt = orig(v, **kw)
    have = {(t['i']) for t in out}
    for t in alt:
        if t['kind'] == 'LD' and t['i'] not in have and not any(abs((t['X'] - o['X']).days) <= 2 or (o['first'] <= t['first'] <= o['last']) for o in out):
            out.append(t)
    return sorted(out, key=lambda t: t['i'])
for name, fly in (('S fly the day of the call', 0), ('N fly the day after', 1)):
    tr = []
    for s in srcs: tr += gated(AR.RUNS[s], fly=fly)
    ld = [t for t in tr if t['kind'] == 'LD']
    print(f'== {name}, no call while the park is closed that morning')
    print('  ' + L.fmt(L.tally(ld, W)))
    for t in ld: print(L.line(t))
