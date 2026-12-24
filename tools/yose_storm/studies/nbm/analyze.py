#!/usr/bin/env python3
"""The five questions of PLAN_prereg.md on whatever is in cache/.
  python3 analyze.py [variant key=value ...] > out/analysis.txt      (variants: bar=1400 how=mean pm=0.3 sky=70)"""
import sys, os, json, glob, random, collections, datetime as dt, statistics as st
import truth as T, nbm_read as N, nbm_rule as NR
day = T.day; D_ = dt.date
kw = {}
for a in sys.argv[1:]:
    k, v = a.split('='); kw[k] = v if k == 'how' else float(v)
OUTJ = {}
runs = {}
for f in sorted(glob.glob(N.CACHE + '/*.json')):
    R = json.load(open(f)); runs[D_.fromisoformat(R['day'])] = R
RD = {d: NR.Reading(R, **kw) for d, R in runs.items()}
A = {D_.fromisoformat(x) for x in T.MORN['A']}; B = {D_.fromisoformat(x) for x in T.MORN['B']}; Cs = {D_.fromisoformat(x) for x in T.MORN['C']}
def setof(d): return ''.join(s for s, S in (('A', A), ('B', B), ('C', Cs)) if d in S) or 'rest'
full = sorted(d for d in RD if RD[d].full); scr = sorted(d for d in RD if not RD[d].full)
stored = sorted(D_.fromisoformat(x) for x in T.W)
print(f"variant: {kw or 'primary (1,250 m at the period end; dry afternoon 1.0 mm)'}")
print(f'runs read: {len(RD)} ({len(full)} in full, {len(scr)} screened out with under 2 in of floor snow in any three report days: these cannot call). '
      f'Stored winter mornings {len(stored)}; read {sum(1 for d in stored if d in RD)} of them; missing files in {sum(1 for R in runs.values() if R.get("missing"))} runs.')
WL = {'FLY TOMORROW': 'FLY', 'POSSIBLE': 'POSS', 'HEADS-UP': 'HEADS', 'UNDER THE BAR': 'UNDER', 'LATE': 'LATE', 'WATCHING': 'watch', 'none': '-'}
def wcall(d, X):
    """the watcher's best call on morning d for a clear day near X (as recent_storms.py)"""
    o = T.W.get(str(d))
    if not o: return None
    hit = None; LV = ['none', 'WATCHING', 'UNDER THE BAR', 'LATE', 'HEADS-UP', 'POSSIBLE', 'FLY TOMORROW']
    for c in o.get('calls', []):
        cd = D_.fromisoformat(c['clear_day'])
        if abs((cd - X).days) <= 1 or cd == X - 2 * day:
            if hit is None or LV.index(c['level']) > LV.index(hit['level']): hit = c
    return hit
def ncall(d, X, k):
    """NBM's call on morning d for a clear day near X: the best level among calls with the called day in X-2 .. X+1"""
    r = RD.get(d)
    if r is None or not r.full: return None
    best = None; order = ['FLY', 'AHEAD', 'LATE', 'OTHER']
    for c in r.calls(k):
        cd = D_.fromisoformat(c['clear_day'])
        if -2 <= (cd - X).days <= 1:
            if best is None or order.index(c['level']) < order.index(best['level']): best = c
    return best
def three(r, d, X, which='floor'):
    """NBM snow in the three reports ending the morning of X, from the run of morning d"""
    n = (X - d).days; s = r.s if which == 'floor' else r.cell
    v = [s.get(j) for j in (n - 2, n - 1, n) if j >= 1]
    return None if (not v or None in v) else sum(v)

# ===================================================================== (a) detector
print('\n' + '=' * 110 + '\n(a) DETECTOR: each clear-with-fresh-snow day, the 8 mornings before it\n' + '=' * 110)
print('per morning: NBM level at 5 in (F = fly tomorrow, A = ahead, L = late, - = no call; lower case = only at 3 in) / NBM floor snow in the three reports ending that morning / watcher level')
det = []
for X in T.PRIZE:
    rv = T.RV3.get(X, {}); two = rv.get('two'); cat = rv.get('cat', 'cameras (LATE)')
    line = []; first5 = first3 = None; fly5 = fly3 = None; wfly = wposs = None; ahead5 = None
    for back in range(8, 0, -1):
        d = X - back * day; r = RD.get(d)
        w = wcall(d, X); wl = WL[w['level']] if w else (WL.get(T.W.get(str(d), {}).get('verdict'), '?') if False else '-')
        if w and w['level'] == 'FLY TOMORROW' and wfly is None: wfly = back
        if w and w['level'] == 'POSSIBLE' and wposs is None: wposs = back
        if r is None: line.append(f'-{back}: not read'); continue
        c5, c3 = ncall(d, X, 5), ncall(d, X, 3)
        t3 = three(r, d, X) if back <= 9 else None
        code = (c5['level'][0] if c5 else (c3['level'][0].lower() if c3 else '-'))
        if c5 and first5 is None: first5 = back
        if c3 and first3 is None: first3 = back
        if c5 and c5['level'] == 'FLY' and fly5 is None: fly5 = (back, d, c5)
        if c3 and c3['level'] == 'FLY' and fly3 is None: fly3 = (back, d, c3)
        if c5 and c5['level'] in ('FLY', 'AHEAD') and ahead5 is None: ahead5 = back
        line.append(f"-{back}: {code} {('%.0f' % t3) if t3 is not None else '?':>2}in {wl}")
    g5 = T.grade_trip(fly5[1], fly5[2]['L']) if fly5 else None; g3 = T.grade_trip(fly3[1], fly3[2]['L']) if fly3 else None
    det.append(dict(X=X, cat=cat, two=two, first5=first5, first3=first3, fly5=fly5, fly3=fly3, g5=g5, g3=g3, wfly=wfly, wposs=wposs, ahead5=ahead5))
    def gs(g): return '' if g is None else f" -> {g['out']}{'' if g['in_first'] else ' (NOT in first)' if g['in_first'] is False else ' (in first: not graded)'}{' (park closed on the prize day)' if g['out'] == 'prize' and not g['reach'] else ''}"
    print(f"\n{X} ({X:%a}) fell {two if two is not None else 'cameras'} in | watcher: {cat}" + (f", FLY at -{wfly}" if wfly else '') + (f", POSSIBLE at -{wposs}" if wposs else ''))
    print('   ' + ' | '.join(line))
    print(f"   NBM first shows 5 in+ and a clear day: {('-%d' % first5) if first5 else 'never'}; 3 in+: {('-%d' % first3) if first3 else 'never'}; "
          f"NBM-FLY(5): {('-%d (fly %s)' % (fly5[0], fly5[1] + day)) if fly5 else 'none'}{gs(g5)}; NBM-FLY(3): {('-%d' % fly3[0]) if fly3 else 'none'}{gs(g3)}")
n = len(det)
print(f'\nSummary of (a), {n} prize days:')
print(f"  NBM showed 5 in+ then a clear day on some morning: {sum(1 for x in det if x['first5'])}; 3 or more mornings before: {sum(1 for x in det if (x['first5'] or 0) >= 3)}; 3 in+ on some morning: {sum(1 for x in det if x['first3'])}")
print(f"  an NBM-FLY(5) morning existed (a dry day left, snow the day after): {sum(1 for x in det if x['fly5'])}; that trip a prize: {sum(1 for x in det if x['g5'] and x['g5']['out'] == 'prize')}; prize and in first: {sum(1 for x in det if x['g5'] and x['g5']['out'] == 'prize' and x['g5']['in_first'])}; reachable (park open): {sum(1 for x in det if x['g5'] and x['g5']['out'] == 'prize' and x['g5']['reach'])}")
print(f"  an NBM-FLY(3) morning existed: {sum(1 for x in det if x['fly3'])}; that trip a prize: {sum(1 for x in det if x['g3'] and x['g3']['out'] == 'prize')}; prize and in first: {sum(1 for x in det if x['g3'] and x['g3']['out'] == 'prize' and x['g3']['in_first'])}")
print(f"  watcher FLY TOMORROW existed: {sum(1 for x in det if x['wfly'])}; POSSIBLE (no FLY): {sum(1 for x in det if x['wposs'] and not x['wfly'])}")
bycat = collections.defaultdict(list)
for x in det: bycat[x['cat'].split('-')[0] if x['cat'] != 'cameras (LATE)' else 'LATE'].append(x)
for c, v in sorted(bycat.items()):
    print(f"  watcher {c:8}: {len(v)} prize days | NBM saw 5 in+: {sum(1 for x in v if x['first5'])} | NBM-FLY(5) prize: {sum(1 for x in v if x['g5'] and x['g5']['out'] == 'prize')} | NBM saw 3 in+: {sum(1 for x in v if x['first3'])} | NBM-FLY(3) prize: {sum(1 for x in v if x['g3'] and x['g3']['out'] == 'prize')}")

# ===================================================================== (b) own trigger
print('\n' + '=' * 110 + '\n(b) NBM-FLY as a trigger of its own (tomorrow dry, snow starts the day after, by NBM\'s own timing)\n' + '=' * 110)
def trips(k):
    out = []; busy = None
    for d in full:
        r = RD[d]; c = [x for x in r.calls(k) if x['level'] == 'FLY']
        if not c: continue
        c = c[0]; L = c['L']; X = d + L * day
        if busy and d + day <= busy + day:
            p = out[-1]; L2 = (X - p['D']).days
            if L2 > p['L']:
                g = T.grade_trip(p['D'], L2); p.update(L=L2, g=g, merged=p['merged'] + 1); busy = D_.fromisoformat(g['last'])
            else: p['merged'] += 1
            continue
        g = T.grade_trip(d, L)
        out.append(dict(D=d, L=L, c=c, g=g, merged=0, wy=T.wyear(X))); busy = D_.fromisoformat(g['last'])
    return out
def show(tr, k):
    graded = [t for t in tr if t['g']['out'] is not None]
    pz = [t for t in graded if t['g']['out'] == 'prize']
    print(f"\nNBM-FLY({k} in): {len(tr)} trips; graded {len(graded)} (the rest are after the station record ends); prize {len(pz)}; with the park open on the prize day {sum(1 for t in pz if t['g']['reach'])}; "
          f"nothing {sum(1 for t in graded if t['g']['out'] == 'nothing')}; other misses {sum(1 for t in graded if t['g']['out'] not in ('prize', 'nothing'))}; in first {sum(1 for t in graded if t['g']['in_first'])} of {len(graded)}")
    for t in tr:
        g = t['g']; w = T.W.get(str(t['D']), {}).get('verdict', 'not stored')
        print(f"   {t['D']} [{setof(t['D'])}] fly {g['fly']} stay to {g['last']} ({g['nights']} d) | NBM clear day {t['c']['clear_likely']}, storm {t['c']['total']} in from {t['c']['starts']} | "
              f"{str(g['out']):12} {','.join(g['prize_days']):22} | in first {g['in_first']} | park closed on {g['closed_days']} of his days{'' if g['reach'] or g['out'] != 'prize' else ' PRIZE DAY CLOSED'} | watcher that morning: {w}" + (f" | +{t['merged']} later FLY mornings merged" if t['merged'] else ''))
    byw = collections.defaultdict(lambda: [0, 0])
    for t in graded: byw[t['wy']][0] += 1; byw[t['wy']][1] += t['g']['out'] == 'prize'
    print('   per winter (trips, prizes): ' + ', '.join(f'{w}: {a}, {b}' for w, (a, b) in sorted(byw.items())))
    ws = [2021, 2022, 2023, 2024, 2025, 2026]; rnd = random.Random(1); rates = []; rr = []
    for _ in range(4000):
        s = [rnd.choice(ws) for _ in ws]; a = sum(byw[w][0] for w in s); b = sum(byw[w][1] for w in s)
        if a: rates.append(b / a)
        rr.append((a, b))
    if rates:
        rates.sort(); print(f"   resampling whole winters: prize rate middle {rates[len(rates) // 2]:.0%}, 10th-90th percentile {rates[len(rates) // 10]:.0%} to {rates[9 * len(rates) // 10]:.0%}; trips a winter {len(graded) / 6:.1f}, prizes a winter {len(pz) / 6:.1f}")
    return graded, pz
TR = {}
for k in (5, 3):
    TR[k] = trips(k); g, p = show(TR[k], k)
    inC = [t for t in TR[k] if t['D'] in Cs]; print(f"   on the 150 control mornings: {sum(1 for d in Cs if d in RD)} read; NBM-FLY({k}) on {sum(1 for d in Cs if d in RD and any(x['level'] == 'FLY' for x in RD[d].calls(k)))} of them; any NBM call at {k} in on {sum(1 for d in Cs if d in RD and RD[d].calls(k))}")
    for d in sorted(Cs):
        if d in RD and any(x['level'] == 'FLY' for x in RD[d].calls(k)):
            c = [x for x in RD[d].calls(k) if x['level'] == 'FLY'][0]; g = T.grade_trip(d, c['L'])
            print(f"      control {d}: NBM-FLY({k}) clear day {c['clear_likely']} storm {c['total']} in -> {g['out']} {g['prize_days']}")
# the information-line mark: control mornings on which NBM shows 5 in+ then a clear day, and whether 3 in+ of snow followed
def followed(d, c):
    X = D_.fromisoformat(c['clear_day']); v = [T.fresh(X + j * day) for j in (-2, -1, 0, 1)]
    if any((x or 0) >= 2.99 for x in v): return True
    return None if any(x is None for x in v) else False
for k in (5, 3):
    cc = [(d, RD[d].calls(k)) for d in sorted(Cs) if d in RD and RD[d].calls(k)]
    res = [(d, c[0], followed(d, c[0])) for d, c in cc]
    lv = collections.Counter(RD[d].level(k)[0] for d, c in cc)
    print(f"\n   control mornings with any NBM call at {k} in: {len(cc)} of {sum(1 for d in Cs if d in RD)} ({dict(lv)}); 3 in+ of new snow then fell around the called day: {sum(1 for x in res if x[2])}; did not: {sum(1 for x in res if x[2] is False)}; unknown {sum(1 for x in res if x[2] is None)}")
    for d, c, f in res: print(f"      {d} {RD[d].level(k)[0]:5} clear day {c['clear_day']} storm {c['total']} in -> {'3 in+ fell' if f else 'no 3 in+' if f is False else 'unknown'} (prize days near: {[str(X) for X in T.PRIZE if -2 <= (X - D_.fromisoformat(c['clear_day'])).days <= 2]})")
wf = [D_.fromisoformat(d) for d, v in T.W.items() if v['verdict'] == 'FLY TOMORROW']
print(f"\n   the watcher's own FLY TOMORROW mornings in the same period: {[str(d) for d in sorted(wf)]}")

# ===================================================================== (c) confirm / veto
print('\n' + '=' * 110 + '\n(c) NBM beside the watcher\'s calls (same morning, same clear day within a day)\n' + '=' * 110)
rows = []
for ds, v in sorted(T.W.items()):
    if v['verdict'] not in ('FLY TOMORROW', 'POSSIBLE'): continue
    d = D_.fromisoformat(ds); c = [x for x in v['calls'] if x['level'] == v['verdict']][0]; cd = D_.fromisoformat(c['clear_day']); L = (cd - d).days
    g = T.grade_trip(d, L); r = RD.get(d)
    n5 = n3 = None; t3 = None
    if r is not None:
        n5 = ncall(d, cd + day, 5) or ncall(d, cd, 5); n3 = ncall(d, cd + day, 3) or ncall(d, cd, 3)
        tt = [three(r, d, cd + j * day) for j in (0, 1)]; tt = [x for x in tt if x is not None]; t3 = max(tt) if tt else None
    rows.append((d, v['verdict'], c, g, n5, n3, t3, r))
    print(f"  {d} watcher {v['verdict']:12} ({c['source']} {c['calling']}/{c['counted']}; storm {c['storm_snow_in']} in from {c['storm_starts']}; clear day {c['clear_day']}) -> {str(g['out']):12} {','.join(g['prize_days']):11}{'' if g['reach'] or g['out'] != 'prize' else ' (park closed)'}"
          f" | NBM: 5 in {n5['level'] if n5 else 'no'}{(' (storm %s in from %s)' % (n5['total'], n5['starts'])) if n5 else ''}; 3 in {n3['level'] if n3 else 'no'}; floor snow for that clear day {('%.1f' % t3) if t3 is not None else '?'} in; NBM best 3 days floor {'?' if r is None else round(r.best3() or 0, 1)} / cell {round(r.best3('cell') or 0, 1) if r else '?'}")
gr = [x for x in rows if x[3]['out'] is not None]
def tab(name, sel):
    s = [x for x in gr if sel(x)]; print(f"  {name}: {len(s)} calls, prize {sum(1 for x in s if x[3]['out'] == 'prize')}, park open {sum(1 for x in s if x[3]['out'] == 'prize' and x[3]['reach'])}, miss {sum(1 for x in s if x[3]['out'] != 'prize')}")
print(f'\n  graded watcher FLY / POSSIBLE mornings: {len(gr)}')
tab('watcher FLY TOMORROW, NBM also calls 5 in+ and a clear day', lambda x: x[1] == 'FLY TOMORROW' and x[4]); tab('watcher FLY TOMORROW, NBM no 5 in call', lambda x: x[1] == 'FLY TOMORROW' and not x[4])
tab('watcher POSSIBLE, NBM also calls 5 in+ and a clear day', lambda x: x[1] == 'POSSIBLE' and x[4]); tab('watcher POSSIBLE, NBM calls 3 in+ only', lambda x: x[1] == 'POSSIBLE' and not x[4] and x[5]); tab('watcher POSSIBLE, NBM makes no call for that day (no dry day in its own timing, or too little snow)', lambda x: x[1] == 'POSSIBLE' and not x[5])
print('  by NBM floor snow in the three reports ending the watcher\'s clear day (or the day after), whatever NBM\'s own timing:')
allr = rows
for name, sel in (('NBM floor 5 in+', lambda t: t is not None and t >= 5), ('NBM floor 3 to 5 in', lambda t: t is not None and 2.99 <= t < 5), ('NBM floor under 3 in', lambda t: t is not None and t < 2.99)):
    v = [x for x in allr if sel(x[6])]
    print(f"    {name}: {len(v)} watcher calls ({sum(1 for x in v if x[1] == 'FLY TOMORROW')} FLY, {sum(1 for x in v if x[1] == 'POSSIBLE')} POSSIBLE): prize {sum(1 for x in v if x[3]['out'] == 'prize')}, park open {sum(1 for x in v if x[3]['out'] == 'prize' and x[3]['reach'])}, no prize {sum(1 for x in v if x[3]['out'] not in ('prize', None))}, not graded {sum(1 for x in v if x[3]['out'] is None)}: " + ', '.join(f"{x[0]} {x[6]:.0f} in" for x in v))
print('\n  the other watcher levels, same morning: what NBM said at 5 in (any clear day)')
for lv in ('LATE', 'HEADS-UP', 'UNDER THE BAR'):
    ds = [D_.fromisoformat(d) for d, v in T.W.items() if v['verdict'] == lv]; cnt = collections.Counter()
    for d in ds:
        r = RD.get(d); cnt['not read' if r is None else ('no call (under 2 in)' if not r.full else r.level(5)[0])] += 1
    print(f'    watcher {lv:14} {len(ds):3} mornings: NBM ' + ', '.join(f'{k} {v}' for k, v in cnt.most_common()))

# ===================================================================== (d) the storms the watcher had only as LATE / POSSIBLE / under the bar
print('\n' + '=' * 110 + '\n(d) Prize days the watcher did not call FLY TOMORROW: would NBM have made a timely call?\n' + '=' * 110)
late = [x for x in det if not x['wfly']]
for name, sel in (('called LATE by the watcher (9 in 10 or 6 in 10 agreed, but too late)', lambda x: x['cat'].startswith('LATE') or x['cat'].startswith('cameras')), ('POSSIBLE only', lambda x: x['cat'] == 'POSSIBLE'), ('not called (under the bar / small / not seen)', lambda x: x['cat'] == 'none')):
    v = [x for x in late if sel(x)]
    print(f"  {name}: {len(v)} prize days")
    for x in v:
        def s(g, f): return 'none' if not f else f"-{f[0]} -> {g['out']}{'' if g['in_first'] else ' (in first: not graded)' if g['in_first'] is None else ' NOT in first'}{'' if g['reach'] or g['out'] != 'prize' else ' (park closed)'}"
        print(f"     {x['X']} fell {x['two']} in | NBM-FLY(5): {s(x['g5'], x['fly5'])} | NBM-FLY(3): {s(x['g3'], x['fly3'])} | NBM first saw 5 in at {('-%d' % x['first5']) if x['first5'] else 'never'}, 3 in at {('-%d' % x['first3']) if x['first3'] else 'never'}")
    print(f"     -> timely NBM-FLY(5) ending in a prize, in first: {sum(1 for x in v if x['g5'] and x['g5']['out'] == 'prize' and x['g5']['in_first'])} of {len(v)} (park open: {sum(1 for x in v if x['g5'] and x['g5']['out'] == 'prize' and x['g5']['in_first'] and x['g5']['reach'])}); with the 3 in reading: {sum(1 for x in v if x['g3'] and x['g3']['out'] == 'prize' and x['g3']['in_first'])} of {len(v)}")

# ===================================================================== (e) storm totals and the closure line
print('\n' + '=' * 110 + '\n(e) NBM storm totals against what fell (valley station; Hetch Hetchy where the valley is missing)\n' + '=' * 110)
ST = T.storms()
print('storm (first snow day - last), fell | from the morning 1, 2, 3 days before the first snow day: NBM floor / NBM cell / watcher (sum of its middle readings)')
rat = collections.defaultdict(list)
for s in ST:
    cells = []
    for back in (1, 2, 3):
        d = s['S'] - back * day; r = RD.get(d); w = T.W.get(str(d))
        a, b = (s['S'] + day - d).days, min(9, (s['E'] + day - d).days)
        nf = nc = wv = None
        if r is not None:
            v = [r.s.get(n) for n in range(a, b + 1)]; nf = None if None in v else sum(v)
            v = [r.cell.get(n) for n in range(a, b + 1)]; nc = None if None in v else sum(v)
        if w:
            x = []
            for row in w.get('days', []):
                if a <= row['L'] <= min(8, b):
                    m = [q for q in (row['gm'], row['em']) if q is not None]
                    if m: x.append(max(m))
            wv = sum(x) if x else None
        cells.append((nf, nc, wv))
        for key, val in (('floor', nf), ('cell', nc), ('watcher', wv)):
            if val is not None: rat[(back, key)].append((s['total'], val))
    print(f"  {s['S']} - {s['E']:%d %b}: fell {s['total']:5.1f} in | " + ' | '.join(f"-{i + 1}: {('%.0f' % c[0]) if c[0] is not None else '?':>3} / {('%.0f' % c[1]) if c[1] is not None else '?':>3} / {('%.0f' % c[2]) if c[2] is not None else '?':>3}" for i, c in enumerate(cells)))
for back in (1, 2, 3):
    for key in ('floor', 'cell', 'watcher'):
        v = rat[(back, key)]
        for lo, name in ((2.99, 'storms of 3 in+'), (6.0, 'storms of 6 in+')):
            x = [(f, p) for f, p in v if f >= lo]
            if not x: continue
            rs = sorted(p / f for f, p in x)
            print(f"  {back} morning(s) before, {key:7}, {name}: {len(x)} storms; forecast/fell middle {st.median(rs):.2f} (quarter points {rs[len(rs) // 4]:.2f}-{rs[3 * len(rs) // 4]:.2f}); within x1.5: {sum(1 for q in rs if 1 / 1.5 <= q <= 1.5)} of {len(rs)}; sum forecast / sum fell {sum(p for f, p in x) / sum(f for f, p in x):.2f}")
print('\nClosure line: mornings on which NBM\'s largest three-report-day snow (days 1-9 ahead) is at or over a bar; spells = mornings within 3 days of each other')
allr = sorted(RD)
for which in ('floor', 'cell'):
    for bar in (12, 16, 20, 24, 30):
        ds = [d for d in allr if (RD[d].best3(which) or 0) >= bar]; sp = []
        for d in ds:
            if sp and (d - sp[-1][-1]).days <= 3: sp[-1].append(d)
            else: sp.append([d])
        def near(s):
            for a, b, what in T.CL:
                if a.year >= 2021 and s[0] - 3 * day <= b and s[-1] + 10 * day >= a: return f'closure {a} to {b} (first flag {(a - s[0]).days} days before it began)'
            mx = max((T.C.snow(s[0] + k * day) or 0) for k in range(0, (s[-1] - s[0]).days + 11))
            return f'no closure (largest one-report snow that followed: {mx:.0f} in)'
        print(f"  {which} {bar} in: {len(ds)} mornings in {len(sp)} spells: " + '; '.join(f"{s[0]}..{s[-1]:%d %b} [{max((RD[d].best3(which) or 0) for d in s):.0f} in] {near(s)}" for s in sp))
print('  (closures on record since 2021: ' + '; '.join(f'{a}..{b}' for a, b, w in T.CL if a.year >= 2021) + '; Jan 2021 was a wind closure)')
