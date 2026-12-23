#!/usr/bin/env python3
"""Step 1: the watcher on every stored 00 UTC GEFS day -> mornings.json (verdict, cells) and the fetch list."""
import json, datetime as dt
import pmlib as P
day = P.day
P.AR.runs()
run = P.AR.RUNS['gefs']
OUT = {}
for i in run.inits:
    o = P.am(i)
    if o['run_days_old']['gefs'] != 0: continue
    b = o['best']
    OUT[str(i)] = dict(verdict=o['verdict'], versions=o['versions']['gefs'], cells=P.cells(o), wet=P.wetmap(o),
                       best=None if not b else dict(L=b['days_ahead'], X=b['first_day'], why=b.get('why')))
json.dump(OUT, open(P.HERE + '/mornings.json', 'w'), indent=0, default=str)
import collections
print(len(OUT), 'mornings', collections.Counter(v['verdict'] for v in OUT.values()))
calls = [d for d, v in OUT.items() if v['verdict'] in ('FLY TOMORROW', 'POSSIBLE')]
for d in calls:
    v = OUT[d]; w = v['best']['why']
    print(d, v['verdict'], f"{w['calling']}/{w['counted']}", 'clear', w['clear_day'], 'starts', w['storm_starts'])
# the test's trips (arrive.py B rule, last workable morning) on gefs
tr = P.AR.trips(('gefs',), 0.6, (3, 8), 'last')
print('B trips on gefs:')
for t in tr: print('  ', t['i'], 'X', t['X'], 'L', t['L'], 'share %.3f' % t['share'], t['out'], 'out2', t['out2'], 'nights', t['nights'])
json.dump([dict(i=str(t['i']), X=str(t['X']), L=t['L'], share=t['share'], out=t['out'], out2=t['out2'], nights=t['nights'], inf=t['inf'], inb=t['inb']) for t in tr], open(P.HERE + '/trips_gefs.json', 'w'), indent=1)
