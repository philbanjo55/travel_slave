#!/usr/bin/env python3
"""Step 3: morning (stored 00 UTC) against afternoon (fetched 12 UTC) reads, both through watch.py's own main().
Writes study.json and prints the tables."""
import os, glob, json, collections, datetime as dt
import pmlib as P
AR, ab, C = P.AR, P.ab, P.C
day = P.day
AR.runs()
D = dt.date.fromisoformat
days = sorted(dt.date(int(os.path.basename(f)[:4]), int(os.path.basename(f)[4:6]), int(os.path.basename(f)[6:8])) for f in glob.glob(P.HERE + '/gefs12/*.csv.gz'))
NOM = 31
def ok(k, n, share):
    """watch.ok: `share` of the versions counted and no fewer than (share - 0.1) of the full set"""
    return k is not None and n and k / n + 1e-9 >= share and k + 1e-9 >= (share - 0.1) * NOM
class T: pass
def trip(i, L, A=1):
    """the test's grading of a trip decided on morning i for a clear day L days ahead, flying on day i+A"""
    t = T(); t.i, t.L, t.A = i, L, A
    o, n = AR.stay(t)
    out, out2, inb, nostorm, adry, prevwet, st = AR.grade(i, L, A)
    return dict(out=o, nights=n, in_first_floor=AR.in_first_floor(t), in_first_strict=inb, truth_start=None if st is None else str(i + st * day), travel_day_dry=adry)
def best_timed(cells, lo=3, hi=8):
    """the strongest clear day in the window for which the timing holds (tomorrow dry, snow starts the day after)"""
    b = None
    for L, c in cells.items():
        L = int(L)
        if lo <= L <= hi and c['timing'] and c['k'] is not None and c['n'] >= NOM * 0.8:
            if b is None or c['k'] / c['n'] > b['k'] / b['n'] + 1e-9: b = c
    return b
def best_any(cells, lo=3, hi=8):
    b = None
    for L, c in cells.items():
        L = int(L)
        if lo <= L <= hi and c['k'] is not None and c['n'] >= NOM * 0.8:
            if b is None or c['k'] / c['n'] > b['k'] / b['n'] + 1e-9: b = c
    return b
R = {}
for d in days:
    a = P.am(d); p = P.pm(d)
    if a['run_days_old']['gefs'] != 0: print('no stored morning run for', d); continue
    R[str(d)] = dict(am=dict(verdict=a['verdict'], n=a['versions']['gefs'], cells=P.cells(a), wet=P.wetmap(a), best=a['best']),
                     pm=dict(verdict=p['verdict'], n=p['versions']['gefs'], cells=P.cells(p), wet=P.wetmap(p), best=p['best'], status=p['status'], notes=p['notes']))
json.dump(R, open(P.HERE + '/study_reads.json', 'w'), indent=0, default=str)
short = [(d, r['pm']['n']) for d, r in R.items() if r['pm']['n'] < 31]
print('afternoon runs read:', len(R), '| with fewer than 31 complete versions:', short)

def fmt(c): return '-' if c is None or c['k'] is None else f"{c['k']}/{c['n']}"
def lvl_for(c):
    """the fly-rule level of one clear-day cell on one run"""
    if c is None or c['k'] is None: return 'n/a'
    k, n, sf, dry1 = c['k'], c['n'], c['sf'], c['dry1']; inwin = 3 <= c['L'] <= 8; timing = sf == 2 and dry1
    if inwin and timing and ok(k, n, 0.9): return 'FLY'
    if inwin and timing and ok(k, n, 0.6): return 'POSSIBLE'
    if ok(k, n, 0.6) and (sf < 2 or (sf == 2 and not dry1)): return 'LATE'
    if inwin and ok(k, n, 0.5): return 'HEADS-UP' if sf >= 3 else 'UNDER'
    return 'low'
SH = {'FLY TOMORROW': 'FLY', 'POSSIBLE': 'POSSIBLE', 'HEADS-UP': 'HEADS-UP', 'UNDER THE BAR': 'UNDER', 'LATE': 'LATE', 'WATCHING': 'watch', 'none': 'none'}

CLOSED = {'2021-01-22': 'closed (could not enter)', '2023-02-19': 'closed mid-stay', '2023-03-02': 'closed (could not enter)', '2024-02-27': 'closed 1-3 Mar, prize day open',
          '2026-02-13': 'closed on prize day (guests stayed)', '2025-03-09': 'open', '2025-03-10': 'open', '2021-12-10': 'open', '2022-12-06': 'open', '2023-03-26': 'open'}
calls = [d for d, r in R.items() if r['am']['verdict'] in ('FLY TOMORROW', 'POSSIBLE')]
print('\n== TABLE: the call mornings (clear day = the one the morning call names; counts = versions calling 5 in+ then dry on that day or the next)')
print('morning    | AM level  AM cnt | PM cnt same day | PM: tmrw dry / start | PM same-day level | PM verdict (its best day, cnt)   | prev-day PM cnt / verdict | pooled AM+PM | trip outcome (paper) | park')
OUT = []
for d in calls:
    r = R[d]; w = r['am']['best']['why']; L = r['am']['best']['days_ahead']; X = w['clear_day']
    ca = r['am']['cells'][L]; cp = r['pm']['cells'][L]
    bp = r['pm']['best']; pv = r['pm']['verdict']
    pbest = '' if not bp or 'why' not in bp else f"{bp['why']['clear_day'][5:]} {bp['why']['calling']}/{bp['why']['counted']}"
    prev = R.get(str(D(d) - day)); pc = None; pvv = '-'
    if prev: pc = prev['pm']['cells'].get(L + 1); pvv = SH[prev['pm']['verdict']]
    tr = trip(D(d), L)
    pooled = (ca['k'] + cp['k'], ca['n'] + cp['n']) if cp['k'] is not None else None
    row = dict(morning=d, am_level=r['am']['verdict'], L=L, clear_day=X, am_k=ca['k'], am_n=ca['n'], am_start=w['storm_starts'],
               pm_k=cp['k'], pm_n=cp['n'], pm_dry1=cp['dry1'], pm_sf=cp['sf'], pm_timing=cp['timing'], pm_level_same_day=lvl_for(cp), pm_verdict=pv, pm_best=pbest,
               pm_best_timed=best_timed(r['pm']['cells']), prev_pm=None if pc is None else (pc['k'], pc['n']), prev_pm_verdict=pvv, pooled=pooled, **tr, park=CLOSED.get(d, '?'))
    OUT.append(row)
    print(f"{d} | {SH[r['am']['verdict']]:8} {fmt(ca):>6} | {fmt(cp):>6}          | {'dry' if cp['dry1'] else 'WET'} / {str(D(d) + cp['sf'] * day)[5:]} ({'same' if cp['sf'] == ca['sf'] else '%+d d' % (cp['sf'] - ca['sf'])}) | {lvl_for(cp):9}         | {SH[pv]:8} {pbest:13}           | {fmt(pc):>6} {pvv:9}         | {pooled[0]}/{pooled[1]} = {pooled[0] / pooled[1]:.2f} | {tr['out']:12} in first {'yes' if tr['in_first_floor'] else 'NO'}; truth start {tr['truth_start'][5:] if tr['truth_start'] else '-'} | {CLOSED.get(d, '?')}")
json.dump(OUT, open(P.HERE + '/study_calls.json', 'w'), indent=1, default=str)

# ------------------------------------------------------------- (a) confirm rules
print('\n== (a) "go only if the afternoon run still says at least X in 10"')
def pm_share_timed(r, share):
    """some clear day in the 3-8 window clears `share` on the afternoon run with the timing intact"""
    return any(3 <= int(L) <= 8 and c['timing'] and ok(c['k'], c['n'], share) for L, c in r['pm']['cells'].items())
def pm_share_sameday(r, L, share, pm1=True):
    """the morning's clear day (or the day either side) clears `share` on the afternoon run, timing or not"""
    return any(ok(r['pm']['cells'][l]['k'], r['pm']['cells'][l]['n'], share) for l in ((L - 1, L, L + 1) if pm1 else (L,)) if l in r['pm']['cells'])
for name, sel in (('FLY TOMORROW mornings only (4)', [o for o in OUT if o['am_level'] == 'FLY TOMORROW']),
                  ('all call mornings, one per storm = the 9 test trips', [o for o in OUT if o['morning'] != '2025-03-10'])):
    print(' ', name, '| baseline:', len(sel), 'trips,', sum(o['out'] == 'prize' for o in sel), 'prizes')
    for X in (0.9, 0.8, 0.7, 0.6):
        for vn, f in (('count + timing', lambda o: pm_share_timed(R[o['morning']], X)), ('count only (clear day +-1)', lambda o: pm_share_sameday(R[o['morning']], o['L'], X))):
            kept = [o for o in sel if f(o)]; drop = [o for o in sel if not f(o)]
            print(f"    X={int(X * 10)} {vn:26}: kept {len(kept)} ({sum(o['out'] == 'prize' for o in kept)} prizes, {sum(o['out'] != 'prize' for o in kept)} misses) | dropped prizes {[o['morning'] for o in drop if o['out'] == 'prize']} | dropped misses {[o['morning'] for o in drop if o['out'] != 'prize']}")

# ------------------------------------------------------------- (b) POSSIBLE raised to 9 in 10
print('\n== (b) POSSIBLE mornings the afternoon run raises to 9 in 10 (timing intact)')
for o in OUT:
    if o['am_level'] != 'POSSIBLE': continue
    r = R[o['morning']]; up = pm_share_timed(r, 0.9); bt = best_timed(r['pm']['cells'])
    print(f"  {o['morning']}: AM {o['am_k']}/{o['am_n']} -> PM best timed {fmt(bt)}{'' if not bt else ' (clear ' + bt['X'][5:] + ')'} raised={up} | pooled {o['pooled'][0]}/{o['pooled'][1]} | outcome {o['out']} | {o['park']}")

# ------------------------------------------------------------- (c) mornings with no call: does the afternoon run call one?
print('\n== (c) mornings with no morning call: what the afternoon run alone says')
print('morning    | AM verdict | AM best timed (clear, cnt) | AM strongest any | PM verdict | PM best timed (clear, cnt) | pooled on PM day | if flown next day: outcome, in first, truth start | next morning AM')
M = json.load(open(P.HERE + '/mornings.json'))
RES = []
for d, r in R.items():
    if d in calls: continue
    at = best_timed(r['am']['cells']); pt = best_timed(r['pm']['cells']); aa = best_any(r['am']['cells'])
    pv = r['pm']['verdict']; hyp = None; pooled = ''
    if pt:
        ca = r['am']['cells'].get(pt['L']) or r['am']['cells'].get(str(pt['L']))
        if ca and ca['k'] is not None: pooled = f"{ca['k'] + pt['k']}/{ca['n'] + pt['n']}"
    if pv in ('FLY TOMORROW', 'POSSIBLE'):
        L = r['pm']['best']['days_ahead']; hyp = trip(D(d), L)
    nxt = M.get(str(D(d) + day), {}).get('verdict')
    RES.append(dict(morning=d, am=r['am']['verdict'], am_timed=at, pm=pv, pm_timed=pt, hyp=hyp, next_am=nxt))
    print(f"{d} | {SH[r['am']['verdict']]:9} | {('-' if not at else at['X'][5:] + ' ' + fmt(at)):12} | {('-' if not aa else aa['X'][5:] + ' ' + fmt(aa) + ' sf%d' % aa['sf']):16} | {SH[pv]:8} | {('-' if not pt else pt['X'][5:] + ' ' + fmt(pt)):12} | {pooled:6} | {'' if not hyp else str(hyp['out']) + ', in first ' + ('yes' if hyp['in_first_floor'] else 'NO') + ', start ' + str(hyp['truth_start'])[5:]} | {SH.get(nxt, nxt)}")
json.dump(RES, open(P.HERE + '/study_nocall.json', 'w'), indent=1, default=str)

# ------------------------------------------------------------- (d) does the afternoon run move the storm start?
print('\n== (d) storm start, morning run against afternoon run (same read day, same clear day; every cell with 5 in 10+ in the morning, window 3-8)')
sh = collections.Counter(); sh_t = collections.Counter(); per = []
for d, r in R.items():
    seen = False
    for L, ca in r['am']['cells'].items():
        cp = r['pm']['cells'][L]
        if not (3 <= int(L) <= 8) or ca['k'] is None or cp['k'] is None or ca['k'] / ca['n'] < 0.5: continue
        sh[cp['sf'] - ca['sf']] += 1
        if ca['timing']: sh_t[(cp['sf'] - ca['sf'], cp['dry1'])] += 1; per.append((d, ca['X'], ca['sf'], cp['sf'], cp['dry1']))
print('  all such cells: afternoon start minus morning start (days):', dict(sorted(sh.items())))
print('  cells where the morning timing held (start = day after tomorrow, tomorrow dry): (shift, tomorrow still dry):', dict(sh_t))
# one line per morning where the morning timing held for its best cell
print('  per morning (best timed cell): morning start -> afternoon start, afternoon tomorrow-dry, and what happened (first real snow day)')
late = tot = 0
for d, r in R.items():
    at = best_timed(r['am']['cells'])
    if not at or at['k'] / at['n'] < 0.4: continue
    cp = r['pm']['cells'][at['L']] if at['L'] in r['pm']['cells'] else r['pm']['cells'][str(at['L'])]
    g = AR.grade(D(d), at['L'], 1); st = g[6]
    tot += 1; bad = (cp['sf'] < 2 or not cp['dry1']); late += bad
    w1a = r['am']['wet'][1]; w1p = r['pm']['wet'][1]; w2a = r['am']['wet'][2]; w2p = r['pm']['wet'][2]
    print(f"    {d} clear {at['X'][5:]} {fmt(at):>5} | AM start +{at['sf']} PM start +{cp['sf']} | share with snow tomorrow AM {w1a:.2f} PM {w1p:.2f}; day after AM {w2a:.2f} PM {w2p:.2f} | PM says too late: {bad} | truth: first snow day +{st}, travel day dry {g[4]}")
print(f'  mornings where the morning timing held (4 in 10+): {tot}; afternoon run pulled the start to tomorrow or made tomorrow wet: {late}')

# ------------------------------------------------------------- storm-level accounting for the confirm rules
print('\n== (a) again, by storm (a morning the afternoon run does not confirm is skipped; the next call morning of the same storm can still go)')
STORMS = collections.OrderedDict()
for o in OUT:
    key = '2025-03' if o['morning'] in ('2025-03-09', '2025-03-10') else o['morning']
    STORMS.setdefault(key, []).append(o)
def run_policy(levels, conf):
    res = []
    for key, ms in STORMS.items():
        got = None
        for o in ms:
            if o['am_level'] in levels and conf(o): got = o; break
        res.append((key, got))
    return res
def show(name, res):
    flown = [(k, o) for k, o in res if o]
    print(f"    {name:58}: trips {len(flown)}, prizes {sum(o['out'] == 'prize' for k, o in flown)}, misses {sum(o['out'] != 'prize' for k, o in flown)} | not flown: {[k + ('*' if STORMS[k][0]['out'] == 'prize' else ' (miss)') for k, o in res if not o]}")
for pname, levels in (('fly on FLY TOMORROW only', ('FLY TOMORROW',)), ('fly on FLY TOMORROW or POSSIBLE', ('FLY TOMORROW', 'POSSIBLE'))):
    print(' ', pname, ' (* = a storm that paid on paper)')
    show('no afternoon check', run_policy(levels, lambda o: True))
    for X in (0.9, 0.8, 0.7, 0.6):
        show(f'afternoon run at least {int(X * 10)} in 10, timing intact', run_policy(levels, lambda o: pm_share_timed(R[o['morning']], X)))
        show(f'afternoon run at least {int(X * 10)} in 10, count only', run_policy(levels, lambda o: pm_share_sameday(R[o['morning']], o['L'], X)))
    for X in (0.9, 0.8, 0.7, 0.6):
        show(f'pooled morning+afternoon at least {int(X * 10)} in 10 (same day)', run_policy(levels, lambda o: o['pooled'] and o['pooled'][0] / o['pooled'][1] + 1e-9 >= X))
print('  (b) as a policy: FLY TOMORROW, or POSSIBLE raised to 9 in 10 by the afternoon run')
show('FLY or (POSSIBLE and afternoon 9 in 10 timed)', run_policy(('FLY TOMORROW', 'POSSIBLE'), lambda o: o['am_level'] == 'FLY TOMORROW' or pm_share_timed(R[o['morning']], 0.9)))

# ------------------------------------------------------------- how much the count moves in 12 hours
print('\n== how far the count moves between the morning and the afternoon run (same read day, same clear day, window 3-8, morning count 12+ of 31)')
dif = []
for d, r in R.items():
    for L, ca in r['am']['cells'].items():
        cp = r['pm']['cells'][L]
        if 3 <= int(L) <= 8 and ca['k'] is not None and cp['k'] is not None and ca['k'] >= 12 and ca['n'] == 31 and cp['n'] == 31: dif.append(cp['k'] - ca['k'])
if dif:
    n = len(dif); m = sum(dif) / n; sd = (sum((x - m) ** 2 for x in dif) / n) ** 0.5; ab_ = sorted(abs(x) for x in dif)
    print(f'  cells {n}: mean change {m:+.1f} versions, sd {sd:.1f}, median |change| {ab_[n // 2]}, 1 in 4 moved by {ab_[int(n * 0.75)]}+ , largest {ab_[-1]}; moved by 3 or more versions: {sum(x >= 3 for x in ab_)} of {n}')
dif2 = [(o['morning'], o['pm_k'] - o['am_k']) for o in OUT if o['pm_k'] is not None]
print('  on the call mornings (afternoon minus morning, the call\'s clear day):', dif2)

# ------------------------------------------------------------- three runs in a row on the call mornings
print('\n== three runs in a row for the call\'s clear day: afternoon before -> morning -> afternoon')
for o in OUT:
    print(f"  {o['morning']} {SH[o['am_level']]:8}: {('-' if not o['prev_pm'] or o['prev_pm'][0] is None else '%d/%d' % tuple(o['prev_pm'])):>6} -> {o['am_k']}/{o['am_n']} -> {o['pm_k']}/{o['pm_n']}   {o['out']}")

# ------------------------------------------------------------- the near-miss storms, day by day
print('\n== near-miss storms day by day (strongest clear day in the 3-8 window on each run: clear day, count, forecast start in days, tomorrow dry)')
def line(c): return '-' if not c else f"{c['X'][5:]} {fmt(c):>5} start+{c['sf']} {'dry' if c['dry1'] else 'WET'}"
for name, ds in (('Dec 2021 (clear day about 27 Dec)', ['2021-12-19', '2021-12-20']), ('Nov 2022 (clear day 9 Nov)', ['2022-11-02', '2022-11-03', '2022-11-04']),
                 ('Dec 2025 (clear day about 27 Dec)', ['2025-12-19', '2025-12-20', '2025-12-21', '2025-12-22', '2025-12-23']),
                 ('others with the timing but 3 in 10', ['2021-03-07', '2023-01-11', '2024-02-15', '2025-03-03'])):
    print(' ', name)
    for d in ds:
        if d not in R: continue
        r = R[d]
        print(f"    {d}: AM {SH[r['am']['verdict']]:9} {line(best_any(r['am']['cells'])):28} timed: {line(best_timed(r['am']['cells'])):28} | PM {SH[r['pm']['verdict']]:9} {line(best_any(r['pm']['cells'])):28} timed: {line(best_timed(r['pm']['cells']))}")
# what a trip flown the day after each near-miss morning would have got
print('  a trip flown the day after the workable morning (graded as the test grades):')
for d, L in (('2021-12-20', 7), ('2022-11-04', 5), ('2025-12-19', 8), ('2025-12-21', 6), ('2025-12-22', 5)):
    t = trip(D(d), L); print(f"    decide {d}, clear day +{L}: {t['out']}, in first (floor) {t['in_first_floor']}, truth start {t['truth_start']}, nights {t['nights']}")
t = trip(D('2025-03-10'), 4); print('  trip decided 2025-03-10 (FLY), clear day 03-14:', t)
