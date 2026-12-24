#!/usr/bin/env python3
"""Questions 3 to 8 on one configuration of the European set.
  python3 s2_analysis.py [--tag main] [--scale 0.907] [--no-tfill] [--drop-control] [--cut234] [--fill12]
Writes results_<tag>.json. Everything is computed once per configuration; nothing is picked afterwards."""
import sys, os, csv, json, argparse, collections
import eulib as E
from eulib import C, ab, AR, WC, day, D

ap = argparse.ArgumentParser()
ap.add_argument('--tag', default='main'); ap.add_argument('--scale', type=float, default=None)
ap.add_argument('--no-tfill', action='store_true'); ap.add_argument('--drop-control', action='store_true')
ap.add_argument('--cut234', action='store_true'); ap.add_argument('--fill12', action='store_true'); ap.add_argument('--brief', action='store_true')
a = ap.parse_args()
run, pm0 = E.european('all', scale=a.scale, drop_control=a.drop_control, cut234=a.cut234, fill_t=a.fill12, tfill=not a.no_tfill)
E.install(run, pm0); E.american()
P = E.P
OUT = dict(config=dict(tag=a.tag, scale=a.scale or ab.SCALE['ecmwf'], tfill=not a.no_tfill, drop_control=a.drop_control, cut234=a.cut234, fill12=a.fill12))
ME, MA, MC = E.mornings('E'), E.mornings('A'), E.mornings('common')
HALF = lambda t: 'first' if t['wy'] <= 2021 else 'second'       # winters to 2021 / 2022 on (as the window-count study)

def half_split(tr):
    o = {}
    for h in ('first', 'second'):
        x = [t for t in tr if HALF(t) == h]; o[h] = f"{sum(t['out'] == 'prize' for t in x)}/{len(x)}"
    return o
def summary(tr, base=None):
    t = E.tally(tr); t['halves'] = half_split(tr); t['days_per_trip'] = round(t['days'] / t['trips'], 1) if t['trips'] else None
    if base is not None:
        t['new_vs_live_strong'] = sum(1 for x in tr if not E.overlaps(x, base))
        t['new_vs_live_strong_prizes'] = sum(1 for x in tr if not E.overlaps(x, base) and x['out'] == 'prize')
        t['live_strong_lost'] = sum(1 for b in base if not E.overlaps(b, tr))
    return t

# ------------------------------------------------------------------ Q3: the European rule alone
A0, _ = E.simulate(E.r_single('A', 0.9), MA, 'american')
Bm, _ = E.simulate(E.r_single('A', 0.6), MA, 'american')
OUT['american'] = dict(strong=dict(summary=summary(A0), trips=[E.tfacts(t) for t in A0]), possible=dict(summary=summary(Bm, A0), trips=[E.tfacts(t) for t in Bm]))
OUT['q3'] = {}
EU = {}
for nm, sh in (('9 in 10', 0.9), ('6 in 10', 0.6)):
    for per, inits in (('2016-2026 (all European mornings)', ME), ('Jan 2017 - Mar 2026 (mornings both forecasts exist)', MC)):
        tr, ung = E.simulate(E.r_single('E', sh), inits, 'european')
        EU[(nm, per[:4])] = tr
        OUT['q3'][f'{nm} | {per}'] = dict(summary=summary(tr, A0), ungraded=ung, trips=[E.tfacts(t) for t in tr])

# ------------------------------------------------------------------ Q4: the four cells, morning by morning
def cluster(ms):
    """mornings -> trips, as someone would fly them: in date order, a morning is flown only if he is not still on site
    from the trip before (its fly day comes after that stay's last day). No stay is lengthened."""
    out = []; busy = None
    for m in sorted(ms, key=lambda m: m['trip']['i']):
        t = m['trip']
        if busy is not None and WC.fly_day(t) <= busy: continue
        out.append(m); busy = WC.stay_days(t)[-1]
    return out
cells = collections.defaultdict(list); elig = []; grid = collections.defaultdict(list); not_judged = collections.Counter()
for i in MC:
    a_, e_ = E.best_ok('A', i), E.best_ok('E', i)
    ra, re_ = E.rows('A', i), E.rows('E', i)
    if not ra or not re_:
        not_judged['american not judged' if not ra else 'european not judged'] += 1
    if a_ is None and e_ is None: continue
    A9 = a_ is not None and a_['share'] + 1e-9 >= 0.9; E9 = e_ is not None and e_['share'] + 1e-9 >= 0.9
    # the target: the strong caller's (American first when both), else the higher workable count
    if A9: lead = a_
    elif E9: lead = e_
    else: lead = max([x for x in (a_, e_) if x is not None], key=lambda r: (r['share'], r['src'] != 'ecmwf'))
    L = lead['L']
    t = E.hypo(i, L, lead['share'])
    oa, oe = E.row('A', i, L), E.row('E', i, L)          # each forecast's count for the SAME target day
    na, ne = E.near('A', i, L), E.near('E', i, L)        # ... and within a day of it
    m = dict(morning=str(i), target_lead=L, target=str(i + L * day), led_by='A' if lead['src'] != 'ecmwf' else 'E',
             american_workable=E.brief(a_), european_workable=E.brief(e_), american_same_target=E.brief(oa), european_same_target=E.brief(oe),
             american_within_a_day=E.brief(na), european_within_a_day=E.brief(ne), european_judged=bool(re_), american_judged=bool(ra),
             outcome=None if t is None else t['out'], trip=t)
    cell = 'both' if A9 and E9 else 'american only' if A9 else 'european only' if E9 else 'neither'
    m['cell'] = cell
    elig.append(m)
    if t is None: m['ungraded'] = True; continue
    cells[cell].append(m)
def cell_sum(ms):
    st = cluster(ms); tr = [m['trip'] for m in st]
    return dict(mornings=len(ms), morning_prizes=sum(m['outcome'] == 'prize' for m in ms), storms=len(st), storm_prizes=sum(m['outcome'] == 'prize' for m in st),
                park_open=sum(WC.reachable(t) for t in tr), nothing=sum(m['outcome'] == 'nothing' for m in st), days=sum(t['nights'] for t in tr), halves=half_split(tr))
def lvl(b): return 'not judged' if b is None else ('9 in 10+' if b['share'] + 1e-9 >= 0.9 else '6 to 9 in 10' if b['share'] + 1e-9 >= 0.6 else '3 to 6 in 10' if b['share'] + 1e-9 >= 0.3 else 'under 3 in 10')
def strip(m): return {k: v for k, v in m.items() if k != 'trip'} | dict(facts=E.facts(m['trip']) if m.get('trip') else None)
q4 = dict(eligible_mornings=len(elig), ungraded=[m['morning'] for m in elig if m.get('ungraded')], not_judged_mornings=dict(not_judged), cells={})
for c in ('both', 'american only', 'european only', 'neither'):
    q4['cells'][c] = dict(cell_sum(cells[c]), list=[strip(m) for m in cells[c]] if c != 'neither' else None)
# the neither cell by the higher of the two workable counts
nb = collections.defaultdict(list)
for m in cells['neither']:
    hi = max(x['share'] for x in (m['american_workable'], m['european_workable']) if x is not None)
    nb['one at 6 to 9 in 10' if hi + 1e-9 >= 0.6 else 'best 3 to 6 in 10' if hi + 1e-9 >= 0.3 else 'both under 3 in 10'].append(m)
q4['neither_by_best_count'] = {k: cell_sum(v) for k, v in nb.items()}
q4['neither_possible_list'] = [strip(m) for m in nb['one at 6 to 9 in 10']]
# American strong / possible mornings by the European count on the same target (and the reverse)
def cross(ms, who, other_key):
    o = collections.defaultdict(list)
    for m in ms: o[lvl(m[other_key])].append(m)
    return {k: dict(mornings=len(v), prizes=sum(m['outcome'] == 'prize' for m in v), park_open=sum(WC.reachable(m['trip']) for m in v), list=[(m['morning'], (m[other_key] or {}).get('count'), m['outcome']) for m in v]) for k, v in o.items()}
am9 = [m for m in elig if not m.get('ungraded') and m['american_workable'] and m['american_workable']['share'] + 1e-9 >= 0.9]
am6 = [m for m in elig if not m.get('ungraded') and m['american_workable'] and 0.6 <= m['american_workable']['share'] + 1e-9 < 0.9 + 1e-9 and m['american_workable']['share'] + 1e-9 < 0.9]
eu9 = [m for m in elig if not m.get('ungraded') and m['european_workable'] and m['european_workable']['share'] + 1e-9 >= 0.9]
eu6 = [m for m in elig if not m.get('ungraded') and m['european_workable'] and m['european_workable']['share'] + 1e-9 >= 0.6 and m['european_workable']['share'] + 1e-9 < 0.9]
def retarget(ms, kind):
    """for these mornings, grade the trip on that forecast's own workable target and read the other forecast there"""
    out = []
    for m in ms:
        i = D.fromisoformat(m['morning']); w = m['american_workable' if kind == 'A' else 'european_workable']; L = w['L']
        t = E.hypo(i, L, w['share'])
        if t is None: continue
        ok = 'E' if kind == 'A' else 'A'
        out.append(dict(morning=m['morning'], target=str(i + L * day), own=w, other_same_target=E.brief(E.row(ok, i, L)), other_within_a_day=E.brief(E.near(ok, i, L)),
                        other_best_any=E.brief(E.best_any(ok, i)), outcome=t['out'], trip=t))
    return out
def cross2(rows_, key='other_same_target'):
    o = collections.defaultdict(list)
    for m in rows_: o[lvl(m[key])].append(m)
    return {k: dict(mornings=len(v), prizes=sum(m['outcome'] == 'prize' for m in v), park_open=sum(WC.reachable(m['trip']) for m in v),
                    list=[dict(morning=m['morning'], target=m['target'], own=m['own']['count'], other=(m[key] or {}).get('count'), other_level=(m[key] or {}).get('level'), outcome=m['outcome'],
                               park_open=WC.reachable(m['trip']), prize_days=[str(d) for d in WC.prize_days_of(m['trip'])]) for m in v]) for k, v in o.items()}
for nm, ms, kind in (('american strong by european count', am9, 'A'), ('american possible by european count', am6, 'A'), ('european strong by american count', eu9, 'E'), ('european possible by american count', eu6, 'E')):
    r = retarget(ms, kind)
    q4[nm] = dict(same_target=cross2(r), within_a_day=cross2(r, 'other_within_a_day'), best_any_lead=cross2(r, 'other_best_any'))
OUT['q4'] = q4

# ------------------------------------------------------------------ Q5: variants
VAR = [
 ('live: American at 9 in 10 (the tested strong call)', E.r_single('A', 0.9), MC),
 ('American at 6 in 10 (strong + possible)', E.r_single('A', 0.6), MC),
 ('European at 9 in 10 alone', E.r_single('E', 0.9), MC),
 ('European at 6 in 10 alone', E.r_single('E', 0.6), MC),
 ('(a) EITHER at 9 in 10', E.r_either(0.9, 0.9), MC),
 ('(a2) EITHER at 6 in 10', E.r_either(0.6, 0.6), MC),
 ('(b) BOTH at 9 in 10, each on its own timing, targets within a day', E.r_both(0.9), MC),
 ('(b2) American fires at 9 in 10 and the European count for that day is 9 in 10 too', E.r_both_count(0.9), MC),
 ('(b3) BOTH at 6 in 10, each on its own timing, targets within a day', E.r_both(0.6), MC),
 ('(c) pooled count of all versions at 9 in 10, pooled timing', E.r_pooled(0.9), MC),
 ('(c) pooled count of all versions at 8 in 10, pooled timing', E.r_pooled(0.8), MC),
 ('(c2) pooled count at 9 in 10, either forecast\'s timing', E.r_pooled(0.9, 'either'), MC),
 ('(c2) pooled count at 8 in 10, either forecast\'s timing', E.r_pooled(0.8, 'either'), MC),
 ('(c3) pooled count at 6 in 10, pooled timing', E.r_pooled(0.6), MC),
 ('(d) American strong, or American possible confirmed by European 9 in 10', E.r_confirmed(0.6, 0.9, 0.9), MC),
 ('(d2) American strong, or American possible confirmed by European 6 in 10', E.r_confirmed(0.6, 0.9, 0.6), MC),
 ('(d3) American strong, or American 5 to 9 in 10 confirmed by European 9 in 10', E.r_confirmed(0.5, 0.9, 0.9), MC),
 ('(e) American strong, or European strong backed by American at 6 in 10 (the live "close to tested" case)', None, MC),
]
def r_live_backed():
    fa = E.r_single('A', 0.9); fe = E.r_single('E', 0.9)
    def f(i, L):
        x = fa(i, L)
        if x is not None: return x
        e = fe(i, L); o = E.row('A', i, L)
        if e is None or o is None or not o['ok'] or o['share'] + 1e-9 < 0.6: return None
        return e[0], E.info(i, L, 'E backed by A')
    return f
OUT['q5'] = {}; ALLTRIPS = {}
for nm, fn, inits in VAR:
    if fn is None: fn = r_live_backed()
    tr, ung = E.simulate(fn, inits)
    ALLTRIPS[nm] = tr
    OUT['q5'][nm] = dict(summary=summary(tr, A0), ungraded=ung, trips=[E.tfacts(t) for t in tr])
# (d) the possible band, trip by trip, by the European count
band = [t for t in Bm if t['share'] + 1e-9 < 0.9]
OUT['q5_possible_band'] = []
for t in band:
    i = t['i']; L = t.get('L0') or t['L']; e = E.row('E', i, L)
    OUT['q5_possible_band'].append(dict(decided=str(i), american=E.brief(E.row('A', i, L)), european_same_target=E.brief(e), european_within_a_day=E.brief(E.near('E', i, L)),
                                        european_best_that_morning=E.brief(E.best_any('E', i)), out=t['out'], park_open=WC.reachable(t), merged=t['merged']))

# ------------------------------------------------------------------ Q6: who called it first
def first_call(kind, X, thr, need_sf=None, back=10):
    """the earliest morning (up to `back` days before the target clear day X, read 2 to 8 days ahead... the stored
    window reads 3-8; 2 is added so the last morning is seen) on which this forecast's count for a target within a day
    of X was at `thr`. need_sf: also ask its storm start to be that many days off or more. Returns days before X."""
    bestd = None
    for dback in range(back, 1, -1):
        i = X - dback * day
        for L in (dback - 1, dback, dback + 1):
            if not (2 <= L <= 8): continue
            r = E.row(kind, i, L)
            if r is None or r['share'] + 1e-9 < thr: continue
            if need_sf is not None and r['sf'] < need_sf: continue
            return dback
    return bestd
def headsup_days(kind, t):
    """arrive.gauntlet's heads-up, per forecast: days before the decision morning on which half the versions first
    called this clear day (within a day), read 2 to 9 days ahead (0 = none)"""
    first = 0
    for back in range(1, 8):
        j = t['i'] - back * day; run = E.runof(kind, j)
        if run is None: continue
        if any(abs((j + n * day - t['X']).days) <= 1 and AR.fires(run, j, n, AR.rule(0.5, (2, 9))) is not None for n in range(2, 10)): first = back
    return first
storms = {}
for kind in ('A', 'E'):
    for i in MC:
        for L in range(2, 9):
            r = E.row(kind, i, L)
            if r is not None and r['share'] + 1e-9 >= 0.9: storms.setdefault(i + L * day, set()).add(kind)
Xs = sorted(storms); groups = []
for X in Xs:
    if groups and (X - groups[-1][-1]).days <= 2: groups[-1].append(X)
    else: groups.append([X])
q6 = dict(storms=[])
for g in groups:
    who = set().union(*[storms[X] for X in g])
    rec = dict(clear_days=[str(X) for X in g], called_9_by=sorted(who))
    for kind in ('A', 'E'):
        f9 = [first_call(kind, X, 0.9) for X in g]; f9 = [X_ - d * day for X_, d in zip(g, f9) if d]
        f5 = [first_call(kind, X, 0.5) for X in g]; f5 = [X_ - d * day for X_, d in zip(g, f5) if d]
        f5u = [first_call(kind, X, 0.5, need_sf=3) for X in g]; f5u = [X_ - d * day for X_, d in zip(g, f5u) if d]
        rec[kind] = dict(first_9=str(min(f9)) if f9 else None, first_5=str(min(f5)) if f5 else None, first_5_snow_3_days_off=str(min(f5u)) if f5u else None)
    pz = [X + k * day for X in g for k in (0, 1) if P.get(X + k * day)]
    rec['strict_prize_days'] = sorted({str(d) for d in pz})
    q6['storms'].append(rec)
OUT['q6'] = q6
# per trip of the "either at 6 in 10" list: each forecast's heads-up days
OUT['q6_trips'] = []
for t in ALLTRIPS['(a2) EITHER at 6 in 10']:
    OUT['q6_trips'].append(dict(decided=str(t['i']), aimed=str(t['X']), out=t['out'], led_by=(t.get('info') or {}).get('lead'), american_headsup_days=headsup_days('A', t), european_headsup_days=headsup_days('E', t)))

# ------------------------------------------------------------------ Q7: reliability of the count
BINS = [(0, 0.0001, '0'), (0.0001, 0.1, 'under 1 in 10'), (0.1, 0.3, '1 to 3 in 10'), (0.3, 0.5, '3 to 5 in 10'), (0.5, 0.7, '5 to 7 in 10'), (0.7, 0.9, '7 to 9 in 10'), (0.9, 1.01, '9 in 10+')]
def binof(s):
    for lo, hi, nm in BINS:
        if lo <= s + 1e-9 < hi or (lo == 0 and s < 1e-9): return nm
    return BINS[-1][2]
rel = {}; brier = collections.defaultdict(lambda: [0.0, 0]); base = collections.defaultdict(lambda: [0, 0])
for i in MC:
    for L in range(1, 9):
        ra, re_ = E.row('A', i, L), E.row('E', i, L)
        if ra is None or re_ is None: continue
        o = ab.outcome(i + L * day, 2)
        if o is None: continue
        y = o == 'prize'
        lg = '1-2' if L <= 2 else '3-4' if L <= 4 else '5-6' if L <= 6 else '7-8'
        pk = (ra['k'] + re_['k']) / (ra['tot'] + re_['tot'])
        for kind, s in (('american', ra['share']), ('european', re_['share']), ('pooled', pk)):
            for grp in (lg, '3-8' if L >= 3 else None, 'all'):
                if grp is None: continue
                c = rel.setdefault(kind, {}).setdefault(grp, {}).setdefault(binof(s), [0, 0, 0.0]); c[0] += 1; c[1] += y; c[2] += s
                b = brier[(kind, grp)]; b[0] += (s - y) ** 2; b[1] += 1
        for grp in (lg, '3-8' if L >= 3 else None, 'all'):
            if grp: base[grp][0] += 1; base[grp][1] += y
OUT['q7'] = dict(table={k: {g: {b: dict(n=c[0], prize=c[1], rate=round(c[1] / c[0], 3), mean_share=round(c[2] / c[0], 3)) for b, c in v2.items()} for g, v2 in v.items()} for k, v in rel.items()},
                 brier={f'{k[0]} | {k[1]}': round(v[0] / v[1], 4) for k, v in brier.items()}, base={g: dict(n=v[0], prize=v[1], rate=round(v[1] / v[0], 4)) for g, v in base.items()})
# European alone over its whole record (2016 on)
relE = {}
for i in ME:
    for L in range(3, 9):
        r = E.row('E', i, L)
        if r is None: continue
        o = ab.outcome(i + L * day, 2)
        if o is None: continue
        c = relE.setdefault(binof(r['share']), [0, 0]); c[0] += 1; c[1] += o == 'prize'
OUT['q7']['european_all_mornings_3-8'] = {b: dict(n=c[0], prize=c[1], rate=round(c[1] / c[0], 3)) for b, c in relE.items()}

# ------------------------------------------------------------------ Q8: camera cross-check
CAM = {}
for r in csv.DictReader(open(os.path.join(E.SRC, 'studies', 'camera_truth', 'merged.csv'))):
    CAM[D.fromisoformat(r['date'])] = dict(prize=r['prize'], usable=r['usable'])
alltr = {}
def add(nm, tr):
    for t in tr: alltr.setdefault((str(t['i']), str(WC.stay_days(t)[0]), str(WC.stay_days(t)[-1])), dict(t=t, rules=[]))['rules'].append(nm)
for k, tr in EU.items(): add(f'European {k[0]} alone ({k[1]})', tr)
for nm, tr in ALLTRIPS.items(): add(nm, tr)
for c in ('both', 'american only', 'european only'):
    add('cell: ' + c, [m['trip'] for m in cells[c]])
add('cell: neither, one at 6 to 9 in 10', [m['trip'] for m in nb['one at 6 to 9 in 10']])
q8 = []; missing = {}
for key in sorted(alltr):
    t = alltr[key]['t']; dd = WC.stay_days(t); row_ = []
    for d in dd:
        c = CAM.get(d)
        v = 'not in file' if c is None else ('no picture' if c['usable'] == 'no' else c['prize'])
        row_.append(dict(day=str(d), camera=v, test_prize=bool(P.get(d))))
        if c is None: missing.setdefault(str(d), set()).update(alltr[key]['rules'])
    q8.append(dict(decided=str(t['i']), fly=str(WC.fly_day(t)), out=t['out'], rules=alltr[key]['rules'], days=row_,
                   camera_yes=sum(x['camera'] == 'yes' for x in row_), camera_near=sum(x['camera'] == 'near' for x in row_), days_not_in_file=sum(x['camera'] == 'not in file' for x in row_)))
OUT['q8'] = dict(trips=q8, missing_days=sorted(missing), missing_days_rules={k: sorted(v) for k, v in sorted(missing.items())}, missing_test_prize_days=[d for d in sorted(missing) if P.get(D.fromisoformat(d))])

E.jdump(OUT, f'results_{a.tag}.json')
# ------------------------------------------------------------------ short printout
def line(nm, s): return f"{nm:95} trips {s['trips']:3} prize {s['prize']:3} open {s['open']:3} wasted {s['wasted']:2} (nothing {s['nothing']}) days {s['days']:3} new {s.get('new_vs_live_strong', '-')} lost {s.get('live_strong_lost', '-')} halves {s['halves']['first']} | {s['halves']['second']}"
print('config', OUT['config'], '| mornings E', len(ME), 'A', len(MA), 'common', len(MC))
for k, v in OUT['q3'].items(): print(line('Q3 European ' + k, v['summary']))
print('Q4 eligible', q4['eligible_mornings'], 'ungraded', q4['ungraded'], q4['not_judged_mornings'])
for c, v in q4['cells'].items(): print(f"   {c:14}", {k: x for k, x in v.items() if k != 'list'})
for k, v in q4['neither_by_best_count'].items(): print(f"   neither / {k:22}", v)
for nm in ('american strong by european count', 'american possible by european count', 'european strong by american count', 'european possible by american count'):
    print('  ', nm, {k: f"{v['prizes']}/{v['mornings']}" for k, v in q4[nm]['same_target'].items()}, '| within a day', {k: f"{v['prizes']}/{v['mornings']}" for k, v in q4[nm]['within_a_day'].items()})
for k, v in OUT['q5'].items(): print(line('Q5 ' + k, v['summary']))
if not a.brief:
    for k in ('9 in 10 | 2016-2026 (all European mornings)', '6 in 10 | 2016-2026 (all European mornings)'):
        print('==', k)
        for t in OUT['q3'][k]['trips']:
            print(f"   {t['decided']} E {t['european']['count']} fly {t['fly']} stay {t['stay_from']}..{t['stay_to']} ({t['days_on_site']}d) {t['out']:12} open {t['park_open_prize']} | American same day: {(t['american'] or {}).get('count')} {(t['american'] or {}).get('level', 'no American run')} | American best: {(t['american_best_that_morning'] or {}).get('count')} L{(t['american_best_that_morning'] or {}).get('L')} {(t['american_best_that_morning'] or {}).get('level')}")
    print('Q8 missing camera days:', len(OUT['q8']['missing_days']))
