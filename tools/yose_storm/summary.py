#!/usr/bin/env python3
"""One summary of the storm-chase test for the report: results/summary.json (read by docs and the report page)."""
import json, os
here = os.path.dirname(os.path.abspath(__file__)); R = lambda f: json.load(open(os.path.join(here, 'results', f + '.json')))
def get(P, share, need, e, l, bail):
    for r in P['rows']:
        if abs(r['share'] - share) < 1e-9 and abs(r['need'] - need) < 0.02 and r['earliest'] == e and r['latest'] == l and r['bail'] == bail: return r
RULES = dict(GO=(5.0, 1.0, 0.9), LIKELY=(5.0, 0.8, 0.6), LIKELY3=(2.99, 1.0, 0.8), WATCH=(2.99, 0.6, 0.5))
SETS = [('R5 test', 'policy_reforecast_test', 0), ('R5 train', 'policy_reforecast_train', 0), ('R5 all', 'policy_reforecast_all', 0), ('G31', 'policy_gefs_all', 1),
        ('G31 test', 'policy_gefs_test', 1), ('E51', 'policy_ecmwf_all', 1), ('E51 low scale', 'policy_ecmwf_all_lowscale', 1), ('E+G', 'policy_both_all', 1),
        ('R5 trip3', 'policy_reforecast_all_trip3', 0), ('G31 trip3', 'policy_gefs_all_trip3', 1)]
out = dict(policy={}, exam={}, reliab=R('reliab'))
for tag, (need, s5, s) in RULES.items():
    for bail in (None, 0.5):
        for win in ((6, 3), (4, 3), (3, 2), (7, 5), (6, 4)):
            for name, f, big in SETS:
                r = get(R(f), s if big else s5, need, win[0], win[1], bail)
                if r: out['policy'][f'{tag}|{bail}|{win[1]}-{win[0]}|{name}'] = r
for name, f in (('R5 test', 'exam_reforecast_test'), ('R5 train', 'exam_reforecast_train'), ('R5 all', 'exam_reforecast_all'), ('G31', 'exam_gefs_all'), ('E51', 'exam_ecmwf_all'), ('E+G', 'exam_both_all')):
    E = R(f); out['exam'][name] = dict(winters=E['winters'], episodes=E['episodes'], versions=E['versions'], note=E['note'], rows=[r for r in E['rows'] if not r['twice']])
json.dump(out, open(os.path.join(here, 'results', 'summary.json'), 'w'))
P = out['policy']
for tag in RULES:
    for bail in (None, 0.5):
        parts = []
        for name in ('R5 test', 'R5 train', 'R5 all', 'G31', 'E51', 'E51 low scale', 'E+G'):
            r = P.get(f'{tag}|{bail}|3-6|{name}')
            if not r or not r['trips']: parts.append(f'{name}: -'); continue
            n = r['trips']; parts.append(f"{name}: {n} ({n / r['winters']:.1f}/w, {r['mean_lead']:.1f}d) {100 * r['prize'] / n:.0f}/{100 * (r['prize'] + r['part']) / n:.0f}/{100 * r['nothing'] / n:.0f} got {100 * r['got'] / r['episodes']:.0f}%")
        print(f'{tag} bail {bail} | ' + ' | '.join(parts))
for name in ('R5 trip3', 'G31 trip3'):
    for tag in ('GO', 'LIKELY'):
        r = P[f'{tag}|None|3-6|{name}']; n = r['trips']; print(name, tag, n, f"{100 * r['prize'] / n:.0f}/{100 * (r['prize'] + r['part']) / n:.0f}/{100 * r['nothing'] / n:.0f}")
print('windows, GO, no bail:')
for win in ('2-3', '3-4', '3-6', '4-6', '5-7'):
    parts = []
    for name in ('R5 all', 'G31', 'E51'):
        r = P.get(f'GO|None|{win}|{name}'); n = r['trips'] if r else 0
        parts.append(f"{name}: {n} {100 * r['prize'] / n:.0f}% got {100 * r['got'] / r['episodes']:.0f}%" if n else f'{name}: -')
    print(' ', win, ' | '.join(parts))
# flagged by lead for the GO rule (exam rows)
for name, sh in (('R5 all', 1.0), ('G31', 0.9), ('E51', 0.9)):
    rows = [r for r in out['exam'][name]['rows'] if abs(r['need'] - 5) < 0.02 and abs(r['share'] - sh) < 1e-9]
    print(name, 'GO alert days by lead:', ' '.join(f"{r['lead']}d {r['alerts']}/{r['right']} fl {r['caught']}/{r['of']}" for r in rows))
for name, sh in (('R5 all', 0.8), ('G31', 0.6), ('E51', 0.6)):
    rows = [r for r in out['exam'][name]['rows'] if abs(r['need'] - 5) < 0.02 and abs(r['share'] - sh) < 1e-9]
    print(name, 'LIKELY alert days by lead:', ' '.join(f"{r['lead']}d {r['alerts']}/{r['right']} fl {r['caught']}/{r['of']}" for r in rows))
