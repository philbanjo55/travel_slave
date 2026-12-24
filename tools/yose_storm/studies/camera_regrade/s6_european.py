#!/usr/bin/env python3
"""Step 7: the key cells for the European ensemble alone and for "either forecast", winters 2017-2026, by camera.
The European set and everything that reads it come from studies/european_2016/eulib.py (WB2 months Jan 2016 - Mar 2023 +
the stored open-data files from Nov 2023), unchanged, with ONE difference asked for by the brief:
  temperature gaps are interpolated IN TIME. The project's chase.t_at fills a missing 850 hPa temperature from the value
  6 h before or after, and when only one of the two exists it takes that one as it is (a one-sided fill: 896 lead-hours
  in 291 WB2 runs, a reviewer's finding). Here a missing temperature that has a known value on BOTH sides is the straight
  line between its nearest known neighbours (bracket up to MAXGAP hours wide; wider gaps stay unjudged, as in the
  project); only at the very end or start of a run, where no value exists on one side at all, the project's own rule
  is kept. With a neighbour 6 h either side this is exactly the project's mean, so the stored open-data runs
  (temperature every 12 h, no gaps) are read as the project reads them.
Cells: 5 in at 0.9, 5 in at 0.6, 3 in at 0.9 (and, for the record, 3 in at 0.6), target day 3-8, the stored timing, each
forecast on its OWN timing.  A = American alone (must reproduce step 1), E = European alone, A|E = either.
Mornings: 1 Jan 2017 - Mar 2026 on which a run is stored (the American set starts in Jan 2017)."""
import sys, os, collections
import crlib as L
C, ab, AR, W, day = L.C, L.ab, L.AR, L.W, L.day
sys.path.insert(0, os.path.join(L.STUDIES, 'european_2016'))
import eulib as E
MAXGAP = int(os.environ.get('EU_MAXGAP', '36'))
FILLS = collections.Counter()
def t_interp(T, h):
    if h in T: return T[h]
    lo = hi = None
    for k in T:
        if k < h and (lo is None or k > lo): lo = k
        if k > h and (hi is None or k < hi): hi = k
    if lo is not None and hi is not None:
        if hi - lo <= MAXGAP:
            FILLS['bracket %d h' % (hi - lo)] += 1
            return T[lo] + (T[hi] - T[lo]) * (h - lo) / (hi - lo)
        FILLS['left unjudged (bracket over %d h)' % MAXGAP] += 1
        return None
    a, b = T.get(h - 6), T.get(h + 6)          # the edge of the run: the project's own rule
    if a is not None or b is not None: FILLS['edge of the run, one neighbour 6 h away (project rule)'] += 1
    return a if a is not None else b

def load(mode):
    """mode 'interp' = temperatures interpolated in time; 'project' = chase.t_at as it is (one-sided fills)"""
    orig = C.t_at
    if mode == 'interp': C.t_at = t_interp
    try: run, pm0 = E.european('all')
    finally: C.t_at = orig
    E.install(run, pm0); E.american(); E.reset()
    return run

def rule(kinds, share, need):
    def f(i, Ld):
        best = None
        for k in kinds:
            r = E.row(k, i, Ld, need)
            if r is None or not r['ok'] or r['share'] + 1e-9 < share: continue
            if best is None or r['share'] > best[0] + 1e-9: best = (r['share'], dict(lead=k, A=E.row('A', i, Ld, need), E=E.row('E', i, Ld, need)))
        return best
    return f

CELLS = [(5.0, 0.9), (5.0, 0.6), (3.0, 0.9), (3.0, 0.6)]
def run_all(mode):
    load(mode)
    a = set(); [a.update(AR.RUNS[s].inits) for s in E.BIG]
    e = set(i for i in AR.RUNS['ecmwf'].inits if i >= L.D(2017, 1, 1))
    sets = dict(A=sorted(a), E=sorted(e), **{'A|E': sorted(a | e)})
    out = dict(mode=mode, mornings={k: len(v) for k, v in sets.items()}, cells={})
    for need, sh in CELLS:
        for name, kinds in (('A', ('A',)), ('E', ('E',)), ('A|E', ('A', 'E'))):
            tr, ung = E.simulate(rule(kinds, sh, need), sets[name], name=name)
            wn = len(sets[name]) / 151.0
            t = L.tally(tr, wn, 2017, 2026)
            led = collections.Counter((x.get('info') or {}).get('lead') for x in tr)
            rows = []
            for x in tr:
                r = L.trip_row(x); inf = x.get('info') or {}
                r['led_by'] = inf.get('lead')
                r['american'] = None if not inf.get('A') else f"{inf['A']['k']} of {inf['A']['tot']}"
                r['european'] = None if not inf.get('E') else f"{inf['E']['k']} of {inf['E']['tot']}"
                rows.append(r)
            out['cells'][f'{need:g} in | {sh:g} | {name}'] = dict(t, led_by=dict(led), ungraded=ung, trips_list=rows)
            print(f"[{mode}] {need:g} in at {sh:g} {name:3}: {t['trips']:2} trips ({t['per_winter']:.1f}/w) prize {t['prize']:2} open {t['open']:2} | camera yes {t['cam_yes']:2} (park open {t['cam_yes_open']:2}) no {t['cam_no']} unknown {t['cam_unknown']} | shot storms {t['shot_storms_covered']:2}/40, 5 in+ {t['shot_storms_5in_covered']:2}/26 | days {t['days']:3} shot mornings {t['shot_mornings']:2} | days not in the file {t['days_missing']:2} | 2017-21 {t['h1']['cam_yes']}/{t['h1']['trips']} 2022-26 {t['h2']['cam_yes']}/{t['h2']['trips']} | led by {dict(led)} | ungraded {len(ung)}", flush=True)
    return out

if __name__ == '__main__':
    L.setup()
    OUT = {}
    OUT['interp'] = run_all('interp'); OUT['interp']['temperature_fills'] = dict(FILLS)
    print('temperature fills (member-hours):', dict(FILLS))
    OUT['project'] = run_all('project')
    # the sanity check: American alone through this machinery = step 1
    for mode in ('interp', 'project'):
        a9 = OUT[mode]['cells']['5 in | 0.9 | A']; a6 = OUT[mode]['cells']['5 in | 0.6 | A']
        ok = (a9['trips'], a9['prize'], a9['cam_yes']) == (8, 8, 7) and (a6['trips'], a6['prize'], a6['cam_yes']) == (15, 12, 13)
        print(f"[{mode}] American alone through the two-forecast machinery: strong {a9['trips']}/{a9['prize']} camera {a9['cam_yes']}; lower {a6['trips']}/{a6['prize']} camera {a6['cam_yes']} -> {'reproduces step 1' if ok else 'DOES NOT REPRODUCE'}")
        OUT[mode]['american_reproduces'] = ok
    # which trips differ between the two temperature readings
    d = {}
    for k in OUT['interp']['cells']:
        a = {(t['decided'], t['aimed_clear_day']) for t in OUT['interp']['cells'][k]['trips_list']}; b = {(t['decided'], t['aimed_clear_day']) for t in OUT['project']['cells'][k]['trips_list']}
        d[k] = dict(only_interpolated=sorted(a - b), only_project=sorted(b - a))
        if a != b: print('  differs between the two temperature readings:', k, d[k])
    OUT['difference_between_readings'] = d
    L.jdump(OUT, 'results_european.json')
