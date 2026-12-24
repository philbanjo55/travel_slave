#!/usr/bin/env python3
"""Diagnostics (no rule is changed, nothing is picked):
  1. why the European count is lower than the American one on the American call mornings: are the silent European
     versions short of snow, or do they have the snow and fail the dry test?
  2. how often each forecast is at 9 in 10 on ANY morning (timing ignored) and what the travel timing says then
  3. the mornings of Nov-Dec 2026 (not gradable yet: the station record ends 31 Oct 2026)
  python3 s3_diag.py -> results_s3_diag.json"""
import collections, json
import eulib as E
from eulib import C, ab, AR, WC, day, D
run, pm0 = E.european('all'); E.install(run, pm0); E.american()
OUT = {}
R = AR.rule(0.9, E.WIN)
def why(kind, i, L):
    """per version, for the 2-day window (L, L+1): 'calls' | 'snow but not dry' (5 in+ on one of the two days by the
    amount test, dry test failed) | 'short of snow' | 'not covered'"""
    r = E.runof(kind, i); c = collections.Counter()
    for m in r.M[i]:
        snow, am, pm, tw = m; res = []
        for j in (L, L + 1):
            h = ab.hit(m, j, R)
            if h is None: res.append('not covered'); continue
            if h: res.append('calls'); continue
            a = snow.get(j); b = snow.get(j - 1) or 0.0; cc = snow.get(j - 2) or 0.0
            amount = (a + b) >= 0.1 and (a + b + cc) >= R['need']
            res.append('snow but not dry' if amount else 'short of snow')
        c['calls' if 'calls' in res else 'not covered' if 'not covered' in res else 'snow but not dry' if 'snow but not dry' in res else 'short of snow'] += 1
    return dict(c)
A0, _ = E.simulate(E.r_single('A', 0.9), E.mornings('A')); B, _ = E.simulate(E.r_single('A', 0.6), E.mornings('A'))
rows = []; tot = collections.Counter(); tota = collections.Counter()
print('== American call mornings (6 in 10+): the versions of each forecast, for the American target day or the day after')
for t in B:
    i = t['i']; L = t.get('L0') or t['L']
    if E.runof('E', i) is None: continue
    e = why('E', i, L); a = why('A', i, L); tot.update(e); tota.update(a)
    med = lambda kind: sorted(sum((m[0].get(j) or 0) for j in (L - 1, L, L + 1)) for m in E.runof(kind, i).M[i])[len(E.runof(kind, i).M[i]) // 2]
    rows.append(dict(decided=str(i), american=a, european=e, out=t['out'], american_grade='strong' if t['share'] + 1e-9 >= 0.9 else 'possible', median_3day_snow_in=dict(american=round(med('A'), 1), european=round(med('E'), 1))))
    print('  ', rows[-1])
print('   all: American', dict(tota), '| European', dict(tot))
OUT['why_on_american_calls'] = dict(rows=rows, american_total=dict(tota), european_total=dict(tot))

# 2. every morning either forecast is at 9 in 10 for a target 3-8 days ahead, whatever the timing
ev = []
for i in E.mornings('common'):
    a, e = E.best_any('A', i), E.best_any('E', i)
    a9 = a is not None and a['share'] + 1e-9 >= 0.9; e9 = e is not None and e['share'] + 1e-9 >= 0.9
    if not (a9 or e9): continue
    lead = e if e9 else a
    X = i + lead['L'] * day; o = ab.outcome(X, 2)
    ev.append(dict(morning=str(i), american=E.brief(a), european=E.brief(e), european_same_day_as_american=E.brief(E.row('E', i, a['L'])) if a else None,
                   american_same_day_as_european=E.brief(E.row('A', i, e['L'])) if e else None, who='both' if a9 and e9 else 'A' if a9 else 'E', target=str(X), prize_on_target_or_next=o))
def lv(b): return b['level'] if b else 'not read'
c = collections.Counter((x['who'], lv(x['american']) if x['who'] != 'E' else lv(x['european'])) for x in ev)
print('\n== mornings with a forecast at 9 in 10 for some target 3-8 days ahead (timing ignored):', len(ev), dict(collections.Counter(x['who'] for x in ev)))
print('   by who and the level that forecast would print:', {f'{k[0]} / {k[1]}': v for k, v in sorted(c.items())})
eo = [x for x in ev if x['who'] == 'E']
print('   European at 9 in 10 with the American under 9 in 10 on its best day (any timing):', len(eo))
for x in eo: print('     ', x['morning'], 'E', x['european']['count'], x['european']['level'], 'storm start in', x['european']['storm_start'], 'days | American same day:', (x['american_same_day_as_european'] or {}).get('count'), (x['american_same_day_as_european'] or {}).get('level'), '| American best', (x['american'] or {}).get('count'), '| prize on target or next:', x['prize_on_target_or_next'])
OUT['nine_in_ten_any_timing'] = ev
st = collections.defaultdict(lambda: collections.Counter())
for x in eo:
    st[x['target']]['mornings'] += 1; st[x['target']][str(x['prize_on_target_or_next'])] += 1
OUT['european_only_9_any_timing_by_target'] = {k: dict(v) for k, v in sorted(st.items())}

# 3. Nov-Dec 2026 (ungradable)
print('\n== Nov-Dec 2026 mornings with either forecast at 6 in 10+ (3-8 days ahead); the truth does not reach them yet')
late = []
for i in sorted(run.M):
    if i < D(2026, 11, 1): continue
    a, e = E.best_any('A', i), E.best_any('E', i)
    if not any(x is not None and x['share'] + 1e-9 >= 0.6 for x in (a, e)): continue
    late.append(dict(morning=str(i), american=E.brief(a), european=E.brief(e), american_same_day=E.brief(E.row('A', i, e['L'])) if e else None))
    print('  ', str(i), 'E', (E.brief(e) or {}).get('count'), 'L', e['L'] if e else None, lv(E.brief(e)), 'sf', e['sf'] if e else None, '| A best', (E.brief(a) or {}).get('count'), lv(E.brief(a)), '| A same day', (late[-1]['american_same_day'] or {}).get('count'))
OUT['nov_dec_2026'] = late

# 4. the two counts for the SAME target day, every morning-target both can judge (3-8 days ahead), timing ignored
def b4(x): return '9 in 10+' if x + 1e-9 >= 0.9 else '6 to 9 in 10' if x + 1e-9 >= 0.6 else '3 to 6 in 10' if x + 1e-9 >= 0.3 else 'under 3 in 10'
joint = collections.defaultdict(lambda: [0, 0, set(), set()])
for i in E.mornings('common'):
    for L in range(3, 9):
        a, e = E.row('A', i, L), E.row('E', i, L)
        if a is None or e is None: continue
        o = ab.outcome(i + L * day, 2)
        if o is None: continue
        c = joint[(b4(a['share']), b4(e['share']))]; c[0] += 1; c[1] += o == 'prize'; c[2].add(str(i)); c[3].add(str(i + L * day))
def storms_of(days):
    days = sorted(D.fromisoformat(x) for x in days); n = 0; prev = None
    for x in days:
        if prev is None or (x - prev).days > 2: n += 1
        prev = x
    return n
ORD = ['9 in 10+', '6 to 9 in 10', '3 to 6 in 10', 'under 3 in 10']
print('\n== the two counts for the same target day (3-8 days ahead, timing ignored): morning-targets, prize on the target day or the next, separate storms (target days more than 2 days apart)')
J = {}
for ka in ORD:
    for ke in ORD:
        c = joint.get((ka, ke))
        if not c: continue
        J[f'American {ka} | European {ke}'] = dict(american=ka, european=ke, morning_targets=c[0], prize=c[1], rate=round(c[1] / c[0], 3), mornings=len(c[2]), storms=storms_of(c[3]))
        print(f'   American {ka:14} European {ka if False else ke:14} {c[0]:5} morning-targets, prize {c[1]:4} ({100 * c[1] / c[0]:.0f}%), {storms_of(c[3])} separate storms')
OUT['joint_same_target'] = J
# the widest disagreements
wide = []
for i in E.mornings('common'):
    for L in range(3, 9):
        a, e = E.row('A', i, L), E.row('E', i, L)
        if a is None or e is None: continue
        if e['share'] + 1e-9 >= 0.9 or a['share'] + 1e-9 >= 0.9:
            wide.append(dict(morning=str(i), target=str(i + L * day), american=round(a['share'], 2), european=round(e['share'], 2), out=ab.outcome(i + L * day, 2)))
e9 = [x for x in wide if x['european'] + 1e-9 >= 0.9]; a9 = [x for x in wide if x['american'] + 1e-9 >= 0.9]
def q(v): v = sorted(v); return dict(n=len(v), lowest=v[0], tenth=v[len(v) // 10], middle=v[len(v) // 2]) if v else None
OUT['when_european_at_9_american_same_day'] = q([x['american'] for x in e9]); OUT['when_american_at_9_european_same_day'] = q([x['european'] for x in a9])
print('\n== when the European count is at 9 in 10 for a target day, the American share for that same day:', OUT['when_european_at_9_american_same_day'])
print('== when the American count is at 9 in 10 for a target day, the European share for that same day:', OUT['when_american_at_9_european_same_day'])
low = sorted([x for x in e9 if x['american'] < 0.6], key=lambda x: x['american'])
print('   European at 9 in 10 with the American under 6 in 10 for the same day:', [(x['morning'], x['target'], x['american'], x['european'], x['out']) for x in low])
OUT['european_9_american_under_6_same_day'] = low
low2 = sorted([x for x in a9 if x['european'] < 0.6], key=lambda x: x['european'])
print('   American at 9 in 10 with the European under 6 in 10 for the same day:', len(low2), 'morning-targets, prize', sum(x['out'] == 'prize' for x in low2), '|', [(x['morning'], x['target'], x['american'], x['european'], x['out']) for x in low2])
OUT['american_9_european_under_6_same_day'] = low2
E.jdump(OUT, 'results_s3_diag.json')
