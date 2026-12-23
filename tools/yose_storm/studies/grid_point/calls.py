#!/usr/bin/env python3
"""The call mornings of rule B and of the strong rule (A0) on the stored gefs set (37.5N 119.5W, scale 0.725)."""
import sys, os, json
SRC = '/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
sys.path.insert(0, SRC)
import arrive as A
A.RUNS['gefs'], A.PM0['gefs'] = A.load('gefs')
out = {}
for name, r in (('B', A.B), ('A0', A.A0)):
    tr = A.trips(('gefs',), r[0], r[1], r[2], r[3], r[4])
    out[name] = [dict(i=str(t['i']), X=str(t['X']), L=t['L'], share=round(t['share'], 3), out=t['out'], nights=t['nights']) for t in tr]
    print(name, len(tr))
    for t in out[name]: print('  ', t)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'calls_stored.json'), 'w'), indent=1)
