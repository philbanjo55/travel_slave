#!/usr/bin/env python3
"""Step 0: reproduce the stored trip lists before anything else (stops with exit code 1 if they differ), and write the
ensemble side of the study, which needs no NWS data:
  out_s0_trips.json     the 8 strong-call trips (A0 = 9 in 10) and the 15 lower-bar trips (B = 6 in 10), big forecasts
  out_s0_mornings.json  for every stored morning: the best count the rule saw (any target day 3-8 ahead) and the best
                        count with workable timing (tomorrow dry, snow the day after)
  out_s0_storms.json    for every storm of winters 2017-2026: the first morning the count reached 5, 6, 9 in 10 for a
                        clear day of THAT storm (any timing), and the mornings the timing worked
Checks: 8 / 8 and 15 / 12, trip for trip with arrive.py; the first 6-in-10 morning per storm equals
camera_truth/checks/misses_classified.json."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'window_count'))
sys.path.insert(0, HERE)
import wclib as W
import nwlib as N
AR = W.AR; ab = W.ab; day = W.day
W.setup()
ok = True
def same(a, b):
    ka = [(t['src'], t['i'], t['X'], t['A'], t['out'], t['nights']) for t in a]; kb = [(t['src'], t['i'], t['X'], t['A'], t['out'], t['nights']) for t in b]
    return ka == kb
J = {}
for name, sh, V, want in (('A0', 0.9, W.A0, (8, 8)), ('B', 0.6, W.B, (15, 12))):
    ref = AR.trips(W.BIG, sh, (3, 8), 'last')
    mine, ung = W.run_variant(V, W.BIG)
    n, p = len(ref), sum(t['out'] == 'prize' for t in ref)
    t = W.tally(mine, W.BIG)
    print(f'{name}: arrive.py {n} trips / {p} prizes | harness {t["trips"]} / {t["prize"]} | same trips {same(ref, mine)} | park open {t["open"]}')
    if (n, p) != want or not same(ref, mine): ok = False
    J[name] = [W.fmt_trip(x) for x in sorted(mine, key=lambda x: x['i'])]
    for f in J[name]:
        days = [N.D(f['stay_from']) + k * day for k in range(f['days_on_site'])]
        yes, seen = N.cam_days(days)
        f['camera_yes'] = [str(d) for d in yes]; f['camera_seen'] = len(seen)
        print(f"   decided {f['decided']} ({f['count']}) fly {f['fly']} aimed {f['aimed_clear_day']} stay to {f['stay_to']} {f['out']} open {f['prize_with_park_open']} camera yes {len(yes)} of {len(seen)} seen")
    print(f'   with a camera shot morning: {sum(bool(f["camera_yes"]) for f in J[name])} of {len(J[name])}')
if sum(bool(f['camera_yes']) for f in J['A0']) != 7 or sum(bool(f['camera_yes']) for f in J['B']) != 13:
    ok = False; print('camera counts differ from the stored 7 of 8 and 13 of 15')
N.jdump(J, 'out_s0_trips.json')

# ---- every stored morning
R9 = AR.rule(0.9, (3, 8))
def run_for(i):
    for s in ('gefs11', 'gefs'):
        if i in AR.RUNS[s].M: return AR.RUNS[s]
    return None
def cell(run, i, L):
    """what the rule saw on morning i for a first clear day L days ahead (as the camera check's lib.cell)"""
    r = ab.share(run, i, L, dict(R9, trip=2 if L + 1 <= 9 else 1))
    if r is None: return None
    tot = r[1]; k = round(r[0] * tot)
    s = {x: AR.fires(run, i, L, AR.rule(x, (3, 8))) is not None for x in (0.9, 0.6, 0.5)}
    sf = AR.fstart(run, i, L); sf = L if sf is None else sf
    dry = AR.fdry(run, i, 1)
    lev = 'FLY TOMORROW' if s[0.9] and sf == 2 and dry else 'POSSIBLE' if s[0.6] and sf == 2 and dry else 'LATE' if s[0.6] and (sf < 2 or (sf == 2 and not dry)) else 'HEADS-UP' if s[0.5] else 'low'
    return dict(k=k, tot=tot, share=r[0], sf=sf, dry=dry, level=lev, s6=s[0.6], s9=s[0.9], s5=s[0.5])
M = {}
for src in W.BIG:
    run = AR.RUNS[src]
    for i in run.inits:
        best = bw = None
        for L in range(3, 9):
            c = cell(run, i, L)
            if c is None or c['tot'] < run.nver * 0.8: continue
            c = dict(c, L=L, X=str(i + L * day))
            if best is None or c['share'] > best['share'] + 1e-9: best = c
            if c['sf'] == 2 and c['dry'] and (bw is None or c['share'] > bw['share'] + 1e-9): bw = c
        M[str(i)] = dict(src=src, best=best, workable=bw)
N.jdump(M, 'out_s0_mornings.json')
print('stored mornings:', len(M), '| mornings at 5 in 10+ with workable timing:', sum(1 for v in M.values() if v['workable'] and v['workable']['s5']),
      '| 6 in 10+:', sum(1 for v in M.values() if v['workable'] and v['workable']['s6']), '| 9 in 10+:', sum(1 for v in M.values() if v['workable'] and v['workable']['s9']))

# ---- every storm of winters 2017-2026
S = []; bad = 0
for s in N.storms():
    if not 2017 <= s['winter'] <= 2026: continue
    F, Lr = s['F'], s['Lr']
    win = [F + k * day for k in range((Lr - F).days + 3)]
    r = dict(sid=s['sid'], first5=None, first6=None, first9=None, work=[], fly6=[], fly9=[], fly5=[], per_morning={})
    for k in range(9, 0, -1):
        i = F - k * day; run = run_for(i)
        if run is None or i not in run.inits: continue
        bestc = None
        for X in win:
            L = (X - i).days
            if not 3 <= L <= 8: continue
            c = cell(run, i, L)
            if c is None or c['tot'] < run.nver * 0.8: continue
            if bestc is None or c['share'] > bestc['share'] + 1e-9: bestc = dict(c, L=L, X=str(X))
            if c['sf'] == 2 and c['dry']:
                if str(i) not in r['work']: r['work'].append(str(i))
                for key, flag in (('fly5', 's5'), ('fly6', 's6'), ('fly9', 's9')):
                    if c[flag] and str(i) not in r[key]: r[key].append(str(i))
            for key, flag in (('first5', 's5'), ('first6', 's6'), ('first9', 's9')):
                if c[flag] and r[key] is None: r[key] = str(i)
        if bestc: r['per_morning'][str(i)] = dict(k=bestc['k'], tot=bestc['tot'], level=bestc['level'], sf=bestc['sf'], dry=bestc['dry'], X=bestc['X'])
    m = s['mis']
    if m is not None:
        f6 = m['first6']['i'] if m.get('first6') else None
        if f6 != r['first6']: bad += 1; print('   first 6-in-10 morning differs from the camera check:', s['sid'], f6, r['first6'])
    S.append(r)
N.jdump(S, 'out_s0_storms.json')
print('storms 2017-2026:', len(S), '| first 6-in-10 morning differs from misses_classified.json on', bad)
if bad: ok = False
print('REPRODUCED' if ok else 'NOT REPRODUCED'); sys.exit(0 if ok else 1)
