"""Day-old fallback on real stored days, with no oracle: the watcher reading yesterday's run on day D must give, date for
date, the same numbers as the watcher reading that same run as today's on day D-1. (No existing test checks any number on a
day-old read: replay_fly skips those days, the fault test checks only that a note is printed.)"""
import os, json, datetime as dt, collections
import hx
from hx import run, stored, day
G = stored('gefs'); E = stored('ecmwf')
fn = lambda R: (lambda d, cyc=0: R.get(d.strftime('%Y%m%d'), []))
def hide(R, today): return lambda d, cyc=0: [] if d == today else R.get(d.strftime('%Y%m%d'), [])
days = sorted(set(E) & set(G)); n = 0; bad = collections.Counter(); ex = []; fields = 0; lv = collections.Counter(); calls_old = []
STEP = int(os.environ.get('DAYOLD_STEP', '1'))
for ds in days[::STEP]:
    today = dt.date(int(ds[:4]), int(ds[4:6]), int(ds[6:])); y = today - day
    if y.strftime('%Y%m%d') not in E or y.strftime('%Y%m%d') not in G: continue
    A, va, ca = run(str(y), fn(G), fn(E)); B, vb, cb = run(str(today), hide(G, today), hide(E, today))
    if B['run_days_old'] != {'ecmwf': 1, 'gefs': 1} or A['run_days_old'] != {'ecmwf': 0, 'gefs': 0}: bad['fallback not taken'] += 1; continue
    n += 1; lv[B['verdict']] += 1
    ra = {r['first_day']: r for r in A['days']}
    for r in B['days']:
        a = ra.get(r['first_day'])
        if a is None: continue
        for s in ('ecmwf', 'gefs'):
            for k in ('payoff', 'payoff_5in', 'storm', 'median_new_snow_in', 'wet_day_share'):
                if r['days_ahead'] == 8 and k in ('payoff', 'payoff_5in'): 
                    if r[s][k] is not None: bad['8 days ahead judged on a day-old run'] += 1
                    continue
                if a[s][k] is None and k in ('payoff', 'payoff_5in'): continue      # stored European files stop at hour 234
                fields += 1
                if r[s][k] != a[s][k]:
                    bad[f'{k} differs'] += 1
                    if len(ex) < 8: ex.append((ds, r['first_day'], s, k, 'as today', a[s][k], 'day-old', r[s][k]))
    for s in ('ecmwf', 'gefs'):
        for d_, v in B['wet_day_share_by_date'][s].items():
            if d_ in A['wet_day_share_by_date'][s] and v is not None:
                fields += 1
                if A['wet_day_share_by_date'][s][d_] != v: bad['wet-day table differs'] += 1
    if 'partial' != B['status'] or not any('not complete' in x for x in B['notes']): bad['fallback not announced'] += 1
    if B['verdict'] in ('FLY TOMORROW', 'POSSIBLE'):
        w = B['best']['why']; calls_old.append((ds, B['verdict'], w['source'], f"{w['calling']}/{w['counted']}", 'fly_on', w['fly_on'], 'storm_starts', w['storm_starts'], 'clear', w['clear_day']))
        if w['fly_on'] != str(today + day) or w['storm_starts'] != str(today + 2 * day): bad['call dates not from today'] += 1
print(f'day pairs {n}, numbers compared {fields}, mismatches {dict(bad)}'); [print('  ', x) for x in ex]
print('verdicts on day-old reads:', dict(lv)); [print('  ', x) for x in calls_old]
json.dump(dict(pairs=n, fields=fields, bad=dict(bad), verdicts=dict(lv), calls=calls_old), open(os.environ.get('DAYOLD_OUT', hx.RV + '/dayold_results.json'), 'w'), indent=1)
