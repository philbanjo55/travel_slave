#!/usr/bin/env python3
"""The sample of run-days (chosen from the station record and the stored calls only; no forecast from another point is looked at).
  call   the 9 rule-B call mornings on gefs + the 4 strong (A0) ones (out/calls_stored.json; 10 distinct mornings)
  storm  run-days 2 and 4 days before the first 3 in+ station snow report of each storm, Nov 2020 - Mar 2026
         (3 in+ report days less than 3 days apart are one storm)
  dry    20 run-days whose next five station reports have no measurable water (under 0.5 mm) and no snow; candidates
         in date order, evenly spaced picks (no forecast consulted), at least 7 days from any other sampled run-day
Writes out/sample.json: [{init, kind, storm_id}] ; storm_id groups run-days within 6 days of each other (resampling unit)."""
import sys, os, json
SRC = '/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
sys.path.insert(0, SRC); sys.argv = ['x', 'x']
import chase as C
HERE = os.path.dirname(os.path.abspath(__file__)); D = C.D; day = C.day
def prcp(d):
    """station water (mm) in the report of day d: the valley, else Hetch Hetchy; None = unknown"""
    for S in (C.VAL, C.HET):
        x = S.get(d)
        if x and 'PRCP' in x: return x['PRCP'] / 10.0
    return None
if __name__ == '__main__':
    calls = json.load(open(os.path.join(HERE, 'out', 'calls_stored.json')))
    S = {}
    for k in ('B', 'A0'):
        for t in calls[k]: S.setdefault(D.fromisoformat(t['i']), set()).add('call' + k)
    winter = lambda d: d.month in (11, 12, 1, 2, 3)
    d = D(2020, 11, 1); big = []
    while d <= D(2026, 3, 31):
        if winter(d) and (C.snow(d) or 0) >= C.MIN_IN: big.append(d)
        d += day
    first = [x for k, x in enumerate(big) if k == 0 or (x - big[k - 1]).days >= 3]
    for x in first:
        for b in (2, 4):
            i = x - b * day
            if i >= D(2020, 11, 1): S.setdefault(i, set()).add('storm-%d' % b)
    # dry candidates
    cand = []; d = D(2020, 11, 1)
    while d <= D(2026, 3, 20):
        if winter(d) and winter(d + 5 * day):
            w = [prcp(d + n * day) for n in range(1, 6)]; s = [C.snow(d + n * day) for n in range(1, 6)]
            if None not in w and None not in s and max(w) < 0.5 and max(s) == 0 and all(abs((d - i).days) >= 7 for i in S): cand.append(d)
        d += day
    # thin to one per 7 days first (so one long dry spell does not fill the sample), then 20 evenly spaced
    thin = []
    for c in cand:
        if not thin or (c - thin[-1]).days >= 7: thin.append(c)
    step = len(thin) / 20.0
    for k in range(20): S.setdefault(thin[int(k * step + step / 2)], set()).add('dry')
    inits = sorted(S); sid = 0; rows = []
    for k, i in enumerate(inits):
        if k and (i - inits[k - 1]).days > 6: sid += 1
        rows.append(dict(init=i.strftime('%Y%m%d'), kind=sorted(S[i]), storm_id=sid))
    json.dump(dict(big_days=[str(x) for x in big], storm_first_days=[str(x) for x in first], dry_candidates=len(cand), dry_thinned=len(thin), rows=rows),
              open(os.path.join(HERE, 'out', 'sample.json'), 'w'), indent=1)
    kinds = [r['kind'] for r in rows]
    print(len(rows), 'run-days;', sum(any(k.startswith('call') for k in x) for x in kinds), 'call,', sum(any(k.startswith('storm') for k in x) for x in kinds), 'storm,',
          sum('dry' in x for x in kinds), 'dry;', sid + 1, 'groups;', len(first), 'storms; dry candidates', len(cand), 'thinned', len(thin))
    for r in rows: print(r['init'], ','.join(r['kind']), r['storm_id'])
