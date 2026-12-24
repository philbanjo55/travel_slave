#!/usr/bin/env python3
"""Ideas 1, 2, 3 and the table of idea 5. Every variant listed here was fixed BEFORE any result was looked at
(see PLAN.md); every one is run and written out, whatever it did.  python3 s1_variants.py"""
import sys, collections
import wclib as W
AR = W.AR; day = W.day
W.setup()
SHARES = (0.9, 0.8, 0.7, 0.6)
WINDOWS = collections.OrderedDict([
    ('exact',  dict(a=0, b=0)),            # the target day only (what the brief took the stored rule to be)
    ('stored', dict(a=0, b=1)),            # target day or the day after = the rule as stored and as live (brief's 1a)
    ('pm1',    dict(a=-1, b=1)),           # day before, target, day after (brief's 1b)
    ('plus2',  dict(a=0, b=2)),            # target day and the two days after
    ('wide4',  dict(a=-1, b=2)),           # day before to two days after
    ('any38',  dict(mode='any', any=(3, 8), a=0, b=1)),   # any day in leads 3-8 (brief's 1c, literal)
    ('any39',  dict(mode='any', any=(3, 9), a=0, b=1)),   # any day in leads 3-9 (the stored rule already reaches day 9)
])
V = collections.OrderedDict()
def add(name, **kw): V[name] = kw
# idea 1: the window, 5 in
for w, d in WINDOWS.items():
    for sh in SHARES: add(f'win:{w}|{int(sh * 10)}', idea=1, share=sh, need=5.0, **d)
# idea 2: the snow bar with every window (not only the "best": no picking on the test), 9 and 8 in 10; 5 in is idea 1
for w, d in WINDOWS.items():
    for need in (4.0, 3.0):
        for sh in (0.9, 0.8): add(f'bar:{w}|{int(need)}in|{int(sh * 10)}', idea=2, share=sh, need=need, **d)
# idea 3: two runs in a row / lagged pool, on the stored window, the +-1 day window and the any-day window
for w in ('stored', 'pm1', 'any39'):
    d = WINDOWS[w]
    for sh in SHARES:
        add(f'twice:{w}|{int(sh * 10)}', idea=3, share=sh, need=5.0, conf='twice', **d)
        add(f'pool:{w}|{int(sh * 10)}', idea=3, share=sh, need=5.0, conf='pool', **d)
        if sh < 0.9:
            add(f'twice_or9:{w}|{int(sh * 10)}', idea=3, share=sh, need=5.0, conf='twice_or', **d)
            add(f'pool_or9:{w}|{int(sh * 10)}', idea=3, share=sh, need=5.0, conf='pool_or', **d)
    # today at the bar, yesterday at 6 in 10 ("it was already a possible yesterday")
    for sh in (0.9, 0.8, 0.7): add(f'twice_y6:{w}|{int(sh * 10)}', idea=3, share=sh, need=5.0, conf='twice', confbar=0.6, **d)

# ADDED AFTER THE FIRST LOOK: the literal any-day window let the travel timing attach to a different, earlier weak
# system than the storm the versions agree on (24 Feb 2024, 23 Mar 2023, 16 Jan 2018). `m` = the target must be the
# day most versions clear on. Reported beside the literal one, not instead of it.
for w in ('any38', 'any39'):
    for sh in SHARES: add(f'win:{w}m|{int(sh * 10)}', idea='1 (added after)', share=sh, need=5.0, modal=True, **WINDOWS[w])
    for need in (4.0, 3.0):
        for sh in (0.9, 0.8): add(f'bar:{w}m|{int(need)}in|{int(sh * 10)}', idea='2 (added after)', share=sh, need=need, modal=True, **WINDOWS[w])
def half(t): return 'h1' if t['wy'] <= 2021 else 'h2'
PD = {'big': W.truth_prize_days(W.BIG), 'R5': W.truth_prize_days(('reforecast',))}
PDH = {'h1': [d for d in PD['big'] if W.C.wyear(d) <= 2021], 'h2': [d for d in PD['big'] if W.C.wyear(d) > 2021]}
RES = {}; TRIPS = {}
for name, v in V.items():
    row = dict(spec={k: x for k, x in v.items()})
    for g, srcs in W.GROUPS:
        tr, ung = W.run_variant(v, srcs)
        TRIPS[(name, g)] = tr
        row[g] = dict(W.tally(tr, srcs, PD[g]), ungraded=ung)
        if g == 'big':
            for h in ('h1', 'h2'): row[h] = W.tally([t for t in tr if half(t) == h], srcs, PDH[h])
    RES[name] = row
    b = row['big']; r = row['R5']
    print(f"{name:26} big {b['trips']:2} trips {b['prize']:2} prize {b['open']:2} open {b['wasted']} wasted caught {b['caught']}/{b['of']} days {b['days']:3} | h1 {row['h1']['prize']}/{row['h1']['trips']} h2 {row['h2']['prize']}/{row['h2']['trips']} | R5 {r['trips']:2} trips {r['prize']:2} prize {r['nothing']} nothing | ungraded big {len(b['ungraded'])} R5 {len(r['ungraded'])}", flush=True)

# ---- new / lost trips against A0 and B (same sources), with what the stored rule read that morning
a0 = {g: TRIPS[('win:stored|9', g)] for g, _ in W.GROUPS}; bb = {g: TRIPS[('win:stored|6', g)] for g, _ in W.GROUPS}
def overlap(t, others):
    s = set(W.stay_days(t)) | {W.fly_day(t)}
    return [o for o in others if s & (set(W.stay_days(o)) | {W.fly_day(o)})]
def describe(t, g):
    f = W.fmt_trip(t)
    best, bw = W.stored_read(t['src'], t['i'])
    f['stored_best_any_day'] = None if best is None else f"{best[0]} of {best[1]} for the day {best[2]} ahead (travel timing {'works' if best[3] else 'does not work'}: forecast storm start day {best[4]})"
    f['stored_best_workable'] = None if bw is None else f"{bw[0]} of {bw[1]} for the day {bw[2]} ahead"
    ka = {W.key(x) for x in a0[g]}; kb = {W.key(x) for x in bb[g]}
    f['a0_same_morning'] = W.key(t) in ka; f['b_same_morning'] = W.key(t) in kb
    f['a0_same_storm'] = [str(o['i']) for o in overlap(t, a0[g])]; f['b_same_storm'] = [str(o['i']) for o in overlap(t, bb[g])]
    f['a0_level_that_morning'] = ('FLY TOMORROW (A0)' if f['a0_same_morning'] else 'POSSIBLE (B)' if f['b_same_morning'] else
                                  ('no call: stored count under 6 in 10 on every workable day' if bw is None or bw[0] / bw[1] + 1e-9 < 0.6 else 'no call (busy / merged)'))
    return f
DET = {}
for name in V:
    DET[name] = {}
    for g, _ in W.GROUPS:
        tr = sorted(TRIPS[(name, g)], key=lambda t: t['i'])
        ka = {W.key(x) for x in a0[g]}; kb = {W.key(x) for x in bb[g]}; kt = {W.key(x) for x in tr}
        DET[name][g] = dict(trips=[describe(t, g) for t in tr],
                            new_vs_a0=[W.key(t)[1] for t in tr if W.key(t) not in ka and not overlap(t, a0[g])],
                            same_storm_other_morning_vs_a0=[W.key(t)[1] for t in tr if W.key(t) not in ka and overlap(t, a0[g])],
                            new_vs_b=[W.key(t)[1] for t in tr if W.key(t) not in kb and not overlap(t, bb[g])],
                            a0_lost=[W.key(x)[1] for x in a0[g] if W.key(x) not in kt and not overlap(x, tr)],
                            a0_changed=[W.key(x)[1] for x in a0[g] if W.key(x) not in kt and overlap(x, tr)],
                            b_lost=[W.key(x)[1] for x in bb[g] if W.key(x) not in kt and not overlap(x, tr)])
        RES[name][g]['new_vs_a0'] = len(DET[name][g]['new_vs_a0']); RES[name][g]['new_vs_b'] = len(DET[name][g]['new_vs_b'])
        RES[name][g]['a0_lost'] = len(DET[name][g]['a0_lost']); RES[name][g]['a0_prize_trips_kept'] = sum(1 for x in a0[g] if x['out'] == 'prize' and (W.key(x) in kt or overlap(x, tr)))
        # where the prize fell against the aimed clear day
        offs = collections.Counter(f['prize_vs_aimed'] for f in DET[name][g]['trips'] if f['prize_vs_aimed'] is not None)
        RES[name][g]['prize_vs_aimed'] = dict(sorted(offs.items())); RES[name][g]['prize_only_in_extra_days'] = sum(1 for f in DET[name][g]['trips'] if f['in_planned_stay'] is False)
W.jdump(dict(prize_days=dict(big=len(PD['big']), h1=len(PDH['h1']), h2=len(PDH['h2']), R5=len(PD['R5'])), variants=RES), 'results_variants.json')
W.jdump(DET, 'results_trips.json', indent=None)
print('written')
