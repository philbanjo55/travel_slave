#!/usr/bin/env python3
"""Tables for RESULTS.md from the results JSON (no numbers typed by hand).
  python3 s9_report.py      reads results_main.json (+ results_<tag>.json of the sensitivity runs), writes frag/*.md and,
                            if RESULTS.tmpl.md exists, RESULTS.md with every {{name}} replaced by frag/name.md"""
import os, re, json, glob, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'results_main.json')))
os.makedirs(os.path.join(HERE, 'frag'), exist_ok=True)
def w(name, text): open(os.path.join(HERE, 'frag', name + '.md'), 'w').write(text.rstrip() + '\n')
def d(s):
    x = dt.date.fromisoformat(s); return f"{x.day} {x.strftime('%b %Y')}"
def ds(s):
    x = dt.date.fromisoformat(s); return f"{x.day} {x.strftime('%b')}"
def tab(head, rows): return '| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head) + '\n' + '\n'.join('| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows)
def cnt(b): return '-' if not b else b['count']
def lvl(b, none='no American run'): return none if not b else b['level']
def small(n): return ' (under 10 trips)' if n < 10 else ''
OUTW = {'prize': 'prize', 'part': 'part (1 in+ and clear, under 3 in)', 'day off': 'prize a day outside the stay', 'snow no view': 'snow, no view', 'nothing': 'nothing'}

# ---- Q3
def trip_rows(trips):
    rows = []
    for t in trips:
        a, e = t.get('american'), t.get('european'); ab_ = t.get('american_best_that_morning')
        rows.append([d(t['decided']), f"{cnt(e)} for {ds(t['aimed_clear_day'])}" + (' (+later call)' if t['merged'] else ''), ds(t['fly']), f"{ds(t['stay_from'])} to {ds(t['stay_to'])}", t['days_on_site'],
                     OUTW[t['out']], ', '.join(ds(x) for x in t['prize_days']) or '-', ('yes' if t['park_open_prize'] else 'NO') if t['out'] == 'prize' else '-',
                     cnt(a), lvl(a), (f"{cnt(ab_)} for {ab_['L']} days ahead, {ab_['level']}" if ab_ else 'no American run')])
    return rows
H3 = ['Decided', 'European count (aimed clear day)', 'Fly', 'On site', 'Days', 'Outcome', 'Strict prize days', 'Park open on a prize day', 'American count, same day', 'American level, same day', 'American best count that morning']
for k, v in R['q3'].items():
    nm = 'q3_' + ('9' if k.startswith('9') else '6') + ('_all' if '2016-2026' in k else '_common')
    s = v['summary']
    w(nm, f"**{s['trips']} trips, {s['prize']} strict prizes on paper, {s['open']} with the park open, {s['wasted']} wasted ({s['nothing']} nothing), {s['in_first']} in before the snow, {s['days']} days on site{small(s['trips'])}; winters to 2021: {s['halves']['first']}, 2022 on: {s['halves']['second']}.**"
       + (f" Mornings the rule fired but the truth cannot grade: {', '.join(x[0] for x in v['ungraded'])}." if v['ungraded'] else '') + '\n\n' + tab(H3, trip_rows(v['trips'])))
for k in ('strong', 'possible'):
    v = R['american'][k]; s = v['summary']
    rows = []
    for t in v['trips']:
        a, e = t.get('american'), t.get('european'); eb = t.get('european_best_that_morning')
        rows.append([d(t['decided']), f"{cnt(a)} for {ds(t['aimed_clear_day'])}" + (' (+later call)' if t['merged'] else ''), ds(t['fly']), f"{ds(t['stay_from'])} to {ds(t['stay_to'])}", OUTW[t['out']],
                     ('yes' if t['park_open_prize'] else 'NO') if t['out'] == 'prize' else '-', cnt(e) if e else 'not judged', lvl(e, 'not judged'), (f"{cnt(eb)} for {eb['L']} days ahead, {eb['level']}" if eb else 'not judged')])
    w('american_' + k, f"**{s['trips']} trips, {s['prize']} prizes on paper, {s['open']} with the park open.**\n\n" + tab(['Decided', 'American count (aimed clear day)', 'Fly', 'On site', 'Outcome', 'Park open on a prize day', 'European count, same day', 'European level, same day', 'European best count that morning'], rows))

# ---- Q4
q4 = R['q4']
rows = []
def crow(nm, v): return [nm, v['mornings'], v['morning_prizes'], v['storms'], v['storm_prizes'], v['park_open'], v['storms'] - v['storm_prizes'], v['nothing'], v['halves']['first'], v['halves']['second']]
for c in ('both', 'american only', 'european only', 'neither'):
    rows.append(crow({'both': 'Both at 9 in 10', 'american only': 'American only at 9 in 10', 'european only': 'European only at 9 in 10', 'neither': 'Neither at 9 in 10'}[c], q4['cells'][c]))
for k in ('one at 6 to 9 in 10', 'best 3 to 6 in 10', 'both under 3 in 10'):
    v = q4['neither_by_best_count'].get(k)
    if v: rows.append(crow('... of which: ' + {'one at 6 to 9 in 10': 'one or both at 6 to 9 in 10 (the POSSIBLE grade)', 'best 3 to 6 in 10': 'the better one at 3 to 6 in 10', 'both under 3 in 10': 'both under 3 in 10 (a forecast wet spell, no call)'}[k], v))
w('q4_cells', tab(['Cell (fly-eligible mornings)', 'Mornings', 'Mornings followed by a prize in the stay', 'Trips (flown whenever not already on site)', 'Strict prize on paper', 'Park open on a prize day', 'Wasted', 'of them nothing at all', 'Winters to 2021: prize/trips', '2022 on: prize/trips'], rows))
def cell_list(ms):
    rows = []
    for m in ms:
        f = m['facts']; a, e = m['american_workable'], m['european_workable']; ao, eo = m['american_same_target'], m['european_same_target']
        rows.append([d(m['morning']), ds(m['target']), 'American' if m['led_by'] == 'A' else 'European', cnt(ao), lvl(ao, 'not judged'), cnt(eo), lvl(eo, 'not judged'),
                     f"{ds(f['stay_from'])} to {ds(f['stay_to'])}", OUTW[m['outcome']], ', '.join(ds(x) for x in f['prize_days']) or '-', ('yes' if f['park_open_prize'] else 'NO') if m['outcome'] == 'prize' else '-'])
    return tab(['Morning', 'Aimed clear day', 'Target taken from', 'American count, that day', 'American level', 'European count, that day', 'European level', 'On site', 'Outcome', 'Strict prize days', 'Park open'], rows)
for c in ('both', 'american only', 'european only'):
    w('q4_list_' + c.replace(' ', '_'), cell_list(q4['cells'][c]['list']) if q4['cells'][c]['list'] else '(none)')
w('q4_list_possible', cell_list(q4['neither_possible_list']) if q4['neither_possible_list'] else '(none)')
ORDER = ['9 in 10+', '6 to 9 in 10', '3 to 6 in 10', 'under 3 in 10', 'not judged']
def cross(key, me, other):
    out = []
    for view, nm in (('same_target', 'the same target day'), ('within_a_day', 'a target within a day of it'), ('best_any_lead', 'its best count for any target 3-8 days ahead')):
        v = q4[key][view]; rows = []
        for k in ORDER:
            if k in v: rows.append([k, v[k]['mornings'], v[k]['prizes'], v[k]['park_open'], '; '.join(f"{ds(x['morning'])} {x['morning'][:4]} ({x['own']} / {x['other'] or '-'}: {OUTW[x['outcome']].split(' (')[0]})" for x in v[k]['list'])])
        out.append(f"{other} count read on {nm}:\n\n" + tab([f'{other} count', 'Mornings', 'Strict prize on paper', 'Park open', f'Mornings ({me} count / {other} count: outcome)'], rows))
    return '\n\n'.join(out)
w('q4_am9_by_eu', cross('american strong by european count', 'American', 'European'))
w('q4_am6_by_eu', cross('american possible by european count', 'American', 'European'))
w('q4_eu9_by_am', cross('european strong by american count', 'European', 'American'))
w('q4_eu6_by_am', cross('european possible by american count', 'European', 'American'))
eo_ = q4['cells']['european only']['list'] or []
def grp(ms):
    return f"{len(ms)} mornings, {sum(m['outcome'] == 'prize' for m in ms)} strict prizes on paper, {sum(bool(m['facts']['park_open_prize']) for m in ms)} with the park open" + (f" ({'; '.join(ds(m['morning']) + ' ' + m['morning'][:4] + ': ' + OUTW[m['outcome']].split(' (')[0] for m in ms)})" if ms else '')
backed = [m for m in eo_ if (m['american_same_target'] or {}).get('level') in ('POSSIBLE', 'FLY TOMORROW')]
alone = [m for m in eo_ if m not in backed]
w('q4_eu_only_split', f"- European at 9 in 10 with the American forecast at POSSIBLE for the same day (6 to 9 in 10, its own timing working; the live message treats this as close to the tested case and does NOT downgrade it): {grp(backed)}.\n"
                      f"- European at 9 in 10 with the American forecast under 6 in 10 for that day, or its timing not working (the case the live message downgrades to \"possible storm, not a fly call\"): {grp(alone)}.")
w('q4_meta', f"{q4['eligible_mornings']} fly-eligible mornings; not gradable by the truth: {', '.join(q4['ungraded']) or 'none'}; mornings on which one forecast could not be judged at all: {q4['not_judged_mornings'] or 'none'}.")

# ---- Q5
rows = []
for k, v in R['q5'].items():
    s = v['summary']
    rows.append([k, s['trips'], s['prize'], s['open'], f"{s['wasted']} ({s['nothing']})", s['in_first'], s['days'], s['days_per_trip'] or '-', f"{s['new_vs_live_strong']} ({s['new_vs_live_strong_prizes']} prizes)", s['live_strong_lost'], s['halves']['first'], s['halves']['second'],
                 ('under 10 trips' if s['trips'] < 10 else '') + (f"; ungraded: {', '.join(x[0] for x in v['ungraded'])}" if v['ungraded'] else '')])
w('q5_variants', tab(['Variant', 'Trips', 'Prize on paper', 'Park open', 'Wasted (nothing)', 'In first', 'Days on site', 'Days a trip', 'New trips vs the live American strong rule', 'Live strong trips lost', 'Winters to 2021: prize/trips', '2022 on: prize/trips', 'Note'], rows))
def vlist(k):
    rows = []
    for t in R['q5'][k]['trips']:
        a, e = t.get('american'), t.get('european')
        rows.append([d(t['decided']), t.get('led_by') or '-', cnt(a) if a else 'not judged', lvl(a, 'not judged'), cnt(e) if e else 'not judged', lvl(e, 'not judged'), ds(t['fly']), f"{ds(t['stay_from'])} to {ds(t['stay_to'])}", t['days_on_site'],
                     OUTW[t['out']], ('yes' if t['park_open_prize'] else 'NO') if t['out'] == 'prize' else '-'])
    return tab(['Decided', 'Called by', 'American count', 'American level', 'European count', 'European level', 'Fly', 'On site', 'Days', 'Outcome', 'Park open'], rows)
for i, k in enumerate(R['q5']):
    w(f'q5_list_{i}', f'**{k}**\n\n' + vlist(k))
rows = []
for b in R['q5_possible_band']:
    a, e, en, eb = b['american'], b['european_same_target'], b['european_within_a_day'], b['european_best_that_morning']
    rows.append([d(b['decided']), cnt(a), cnt(e) if e else 'not judged', lvl(e, 'not judged'), cnt(en) if en else 'not judged', (f"{cnt(eb)} for {eb['L']} days ahead" if eb else 'not judged'), OUTW[b['out']], ('yes' if b['park_open'] else 'NO') if b['out'] == 'prize' else '-'])
w('q5_band', tab(['Decided', 'American count', 'European count, same day', 'European level, same day', 'European best within a day', 'European best that morning', 'Outcome', 'Park open'], rows))

# ---- Q6
rows = []; both = []
for s in R['q6']['storms']:
    A, E_ = s['A'], s['E']
    def diff(a, b):
        if a is None or b is None: return None
        return (dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days       # positive = European earlier
    d9, d5, d5u = diff(A['first_9'], E_['first_9']), diff(A['first_5'], E_['first_5']), diff(A['first_5_snow_3_days_off'], E_['first_5_snow_3_days_off'])
    f = lambda x: '-' if x is None else ds(x)
    g = lambda x: '-' if x is None else ('same morning' if x == 0 else f'European {x} earlier' if x > 0 else f'American {-x} earlier')
    rows.append([ds(s['clear_days'][0]) + ' ' + s['clear_days'][0][:4], ' + '.join({'A': 'American', 'E': 'European'}[x] for x in s['called_9_by']), ', '.join(ds(x) for x in s['strict_prize_days']) or 'none',
                 f(A['first_9']), f(E_['first_9']), g(d9), f(A['first_5']), f(E_['first_5']), g(d5), f(A['first_5_snow_3_days_off']), f(E_['first_5_snow_3_days_off']), g(d5u)])
    if len(s['called_9_by']) == 2: both.append((d9, d5, d5u))
w('q6_storms', tab(['Storm (first clear day called)', 'Reached 9 in 10 in', 'Strict prize days', 'American first at 9 in 10', 'European first at 9 in 10', 'First to 9 in 10', 'American first at 5 in 10', 'European first at 5 in 10', 'First to 5 in 10',
                    'American heads-up (5 in 10, snow 3+ days off)', 'European heads-up', 'Earlier usable heads-up'], rows))
def tally3(v):
    v = [x for x in v if x is not None]
    return f"European earlier {sum(x > 0 for x in v)}, same morning {sum(x == 0 for x in v)}, American earlier {sum(x < 0 for x in v)} (of {len(v)}; mean {sum(v) / len(v):+.1f} mornings, positive = European earlier)" if v else 'none'
n_all = len(R['q6']['storms']); only = {k: sum(1 for s in R['q6']['storms'] if s['called_9_by'] == [k]) for k in ('A', 'E')}
hu = lambda k: sum(1 for s in R['q6']['storms'] if len(s['called_9_by']) == 2 and s[k]['first_5_snow_3_days_off'] is None)
w('q6_sum', f"- Storms (clear days) on which a forecast reached 9 in 10 at any lead 2-8 days: {n_all}; both forecasts: {len(both)}; American only: {only['A']}; European only: {only['E']}.\n"
            f"- Of the {len(both)} both reached: first to 9 in 10: {tally3([b[0] for b in both])}.\n- First to 5 in 10: {tally3([b[1] for b in both])}.\n"
            f"- First usable heads-up (5 in 10 with the forecast snow start 3 or more days off): {tally3([b[2] for b in both])}; storms with no such morning at all: American {hu('A')}, European {hu('E')}.")
rows = [[d(t['decided']), ds(t['aimed']), t['led_by'], OUTW[t['out']], t['american_headsup_days'], t['european_headsup_days']] for t in R['q6_trips']]
n = len(R['q6_trips'])
w('q6_trips', f"Trips of the either-at-6-in-10 list ({n}): days before the decision morning on which half the versions first called the clear day (0 = no heads-up). American none: {sum(t['american_headsup_days'] == 0 for t in R['q6_trips'])}, European none: {sum(t['european_headsup_days'] == 0 for t in R['q6_trips'])}; "
              f"European earlier on {sum(t['european_headsup_days'] > t['american_headsup_days'] for t in R['q6_trips'])}, American earlier on {sum(t['european_headsup_days'] < t['american_headsup_days'] for t in R['q6_trips'])}, same on {sum(t['european_headsup_days'] == t['american_headsup_days'] for t in R['q6_trips'])}.\n\n"
              + tab(['Decided', 'Aimed clear day', 'Called by', 'Outcome', 'American heads-up, days before', 'European heads-up, days before'], rows))

# ---- Q7
BN = ['0', 'under 1 in 10', '1 to 3 in 10', '3 to 5 in 10', '5 to 7 in 10', '7 to 9 in 10', '9 in 10+']
out = []
for grp, nm in (('3-8', 'target day 3 to 8 days ahead (the fly window)'), ('3-4', '3 to 4 days ahead'), ('5-6', '5 to 6 days ahead'), ('7-8', '7 to 8 days ahead'), ('1-2', '1 to 2 days ahead')):
    rows = []
    for b in BN:
        r = [b]
        for k in ('american', 'european', 'pooled'):
            c = R['q7']['table'].get(k, {}).get(grp, {}).get(b)
            r += [c['n'], f"{c['prize']} ({100 * c['rate']:.0f}%)"] if c else [0, '-']
        rows.append(r)
    bs = R['q7']['base'].get(grp)
    if not bs: continue
    br = {k: R['q7']['brier'].get(f'{k} | {grp}') for k in ('american', 'european', 'pooled')}
    ref = bs['rate'] * (1 - bs['rate'])
    out.append(f"**{nm}**: {bs['n']} morning-targets both forecasts could judge, strict prize on the target day or the day after on {bs['prize']} ({100 * bs['rate']:.1f}%). Brier score (lower is better; always saying the base rate = {ref:.4f}): American {br['american']}, European {br['european']}, pooled {br['pooled']}.\n\n"
               + tab(['Share of versions calling it', 'American: morning-targets', 'American: prize came', 'European: morning-targets', 'European: prize came', 'Pooled: morning-targets', 'Pooled: prize came'], rows))
w('q7_rel', '\n\n'.join(out))
v = R['q7']['european_all_mornings_3-8']
w('q7_eu_all', tab(['Share of European versions', 'Morning-targets (all European mornings, 2016 on, 3-8 days ahead)', 'Prize came'], [[b, v[b]['n'], f"{v[b]['prize']} ({100 * v[b]['rate']:.0f}%)"] for b in BN if b in v]))

# ---- Q8
q8 = R['q8']; rows = []
SHORT = {'yes': 'YES', 'near': 'near', 'no': 'no', 'not in file': '?', 'no picture': 'no picture', 'split': 'split', 'na': 'na'}
byd = {}
for t in q8['trips']:
    if t['decided'] not in byd or len(t['days']) > len(byd[t['decided']]['days']): byd[t['decided']] = t
for k in sorted(byd):
    t = byd[k]
    days = ' '.join(f"{ds(x['day'])}:{SHORT.get(x['camera'], x['camera'])}{'*' if x['test_prize'] else ''}" for x in t['days'])
    rows.append([d(t['decided']), OUTW[t['out']].split(' (')[0], t['camera_yes'], t['camera_near'], t['days_not_in_file'], days])
w('q8_trips', tab(['Decided', 'Test outcome', 'Camera yes days', 'Camera near days', 'Days not in the file', 'Each day of the longest stay any list gives this morning (camera verdict; * = the test\'s strict prize day; ? = not in the file)'], rows))
ny = sum(1 for t in byd.values() if t['camera_yes']); nt = len(byd)
w('q8_sum', f"{nt} separate decision mornings across every list of questions 3 to 5. A camera-yes morning during the stay on {ny}; none on {nt - ny} ({', '.join(d(k) + ' (' + OUTW[byd[k]['out']].split(' (')[0] + ', ' + str(byd[k]['days_not_in_file']) + ' days not in the file)' for k in sorted(byd) if not byd[k]['camera_yes'])}).")
md = q8['missing_days']
def spans(days):
    out = []; cur = []
    for x in days:
        y = dt.date.fromisoformat(x)
        if cur and (y - cur[-1]).days == 1: cur.append(y)
        else:
            if cur: out.append(cur)
            cur = [y]
    if cur: out.append(cur)
    return ', '.join((f"{c[0].isoformat()}" if len(c) == 1 else f"{c[0].isoformat()} to {c[-1].isoformat()}") for c in out)
w('q8_missing', f"**{len(md)} trip days are not in the camera file**" + (f" ({len(q8['missing_test_prize_days'])} of them the test's strict prize days: {', '.join(q8['missing_test_prize_days'])})" if q8['missing_test_prize_days'] else '') + f":\n\n{spans(md)}\n\nOne per line with the lists that need it: `results_main.json` -> `q8.missing_days_rules`; plain list: `camera_days_missing.txt`.")
open(os.path.join(HERE, 'camera_days_missing.txt'), 'w').write('\n'.join(md) + '\n')

# ---- sensitivity runs
rows = []
for f in sorted(glob.glob(os.path.join(HERE, 'results_sens_*.json'))) + [os.path.join(HERE, 'results_main.json')]:
    S = json.load(open(f)); c = S['config']
    def tp(s): return f"{s['prize']}/{s['trips']}"
    q3 = S['q3']; q5 = S['q5']; ce = S['q4']['cells']
    e9 = q3['9 in 10 | 2016-2026 (all European mornings)']['summary']; e6 = q3['6 in 10 | 2016-2026 (all European mornings)']['summary']
    cell = lambda k: f"{ce[k]['storm_prizes']}/{ce[k]['storms']}"
    name = c['tag'].replace('sens_', '').replace('_', ' ')
    rows.append([name, c['scale'], tp(e9), tp(e6), cell('both'), cell('american only'), cell('european only'), tp(q5['(a) EITHER at 9 in 10']['summary']), tp(q5['(b) BOTH at 9 in 10, each on its own timing, targets within a day']['summary']),
                 tp(q5['(c) pooled count of all versions at 9 in 10, pooled timing']['summary']), tp(q5['(c) pooled count of all versions at 8 in 10, pooled timing']['summary']), tp(q5['(d) American strong, or American possible confirmed by European 9 in 10']['summary'])])
w('sens', tab(['Configuration', 'European snow scale', 'European 9 in 10 alone (2016 on): prize/trips', 'European 6 in 10 alone: prize/trips', 'Cell both', 'Cell American only', 'Cell European only', '(a) either', '(b) both', '(c) pooled 9', '(c) pooled 8', '(d) confirmed possible'], rows))

# ---- diagnostics (s3_diag.py)
dp = os.path.join(HERE, 'results_s3_diag.json')
if os.path.exists(dp):
    G = json.load(open(dp))
    wv = G['why_on_american_calls']; rows = []
    for r in wv['rows']:
        a, e = r['american'], r['european']; na = sum(a.values()); ne = sum(e.values())
        rows.append([d(r['decided']), r['american_grade'], OUTW[r['out']].split(' (')[0], f"{a.get('calls', 0)} of {na}", a.get('short of snow', 0), a.get('snow but not dry', 0),
                     (f"{e.get('calls', 0)} of {ne}" if not e.get('not covered') else 'not judged'), e.get('short of snow', 0), e.get('snow but not dry', 0), r['median_3day_snow_in']['american'], r['median_3day_snow_in']['european']])
    at, et = wv['american_total'], wv['european_total']
    w('diag_why', tab(['American call morning', 'Grade', 'Outcome', 'American versions calling', 'American silent: short of snow', 'American silent: 5 in+ but not dry', 'European versions calling', 'European silent: short of snow', 'European silent: 5 in+ but not dry', 'Middle version, 3-day snow: American (in)', 'European (in)'], rows)
      + f"\n\nAll 15 mornings: American silent versions {at.get('short of snow', 0)} short of snow, {at.get('snow but not dry', 0)} with the snow but not dry. European silent versions {et.get('short of snow', 0)} short of snow, {et.get('snow but not dry', 0)} with the snow but not dry.")
    J = G['joint_same_target']; ORD4 = ['9 in 10+', '6 to 9 in 10', '3 to 6 in 10', 'under 3 in 10']
    rows = []
    for ka in ORD4:
        r = [ka]
        for ke in ORD4:
            c = J.get(f'American {ka} | European {ke}')
            r.append(f"{c['prize']} of {c['morning_targets']} ({100 * c['rate']:.0f}%)" if c else '-')
        rows.append(r)
    w('diag_joint', tab(['American count for the day (rows) / European count for the same day (columns)'] + ['European ' + k for k in ORD4], rows))
    ev = G['nine_in_ten_any_timing']
    import collections as _c
    who = _c.Counter(x['who'] for x in ev)
    def lvx(x, k): return (x[k] or {}).get('level', 'not read')
    la = _c.Counter(lvx(x, 'american') for x in ev if x['who'] in ('A', 'both')); le = _c.Counter(lvx(x, 'european') for x in ev if x['who'] in ('E', 'both'))
    fm = lambda c: ', '.join(f'{k} {v}' for k, v in sorted(c.items(), key=lambda kv: -kv[1]))
    eo = [x for x in ev if x['who'] == 'E']
    rows = [[d(x['morning']), x['european']['count'], x['european']['level'], x['european']['storm_start'], (x['american_same_day_as_european'] or {}).get('count', '-'), (x['american'] or {}).get('count', '-'), ds(x['target']), OUTW.get(x['prize_on_target_or_next'], 'not graded').split(' (')[0]] for x in eo]
    w('diag_e9', f"Mornings on which a forecast's best count for a target 3-8 days ahead was at 9 in 10, whatever the timing: {len(ev)} (American only {who['A']}, both {who['both']}, European only {who['E']}).\n"
                 f"The level the American forecast would print on its {who['A'] + who['both']} such mornings: {fm(la)}. The European on its {who['E'] + who['both']}: {fm(le)}.\n\n"
                 f"The {len(eo)} mornings the European best count was at 9 in 10 and the American best count was not:\n\n"
                 + tab(['Morning', 'European count', 'European level', 'Its storm start, days from that morning', 'American count, same day', 'American best count', 'Aimed clear day', 'Strict prize on that day or the next'], rows))
    q1, q2 = G['when_european_at_9_american_same_day'], G['when_american_at_9_european_same_day']
    lo = G['european_9_american_under_6_same_day']; lo2 = G['american_9_european_under_6_same_day']
    w('diag_wide', f"- European count at 9 in 10 for a day ({q1['n']} morning-targets): the American share for the same day was {100 * q1['middle']:.0f}% in the middle case, {100 * q1['tenth']:.0f}% at the low tenth, {100 * q1['lowest']:.0f}% at the lowest.\n"
                   f"- American count at 9 in 10 for a day ({q2['n']} morning-targets): the European share for the same day was {100 * q2['middle']:.0f}% in the middle case, {100 * q2['tenth']:.0f}% at the low tenth, {100 * q2['lowest']:.0f}% at the lowest.\n"
                   f"- European at 9 in 10 with the American under 6 in 10 for the same day: {len(lo)} morning-targets on {len({x['morning'] for x in lo})} mornings, strict prize on {sum(x['out'] == 'prize' for x in lo)}: "
                   + '; '.join(f"{ds(x['morning'])} {x['morning'][:4]} for {ds(x['target'])} (American {100 * x['american']:.0f}%, European {100 * x['european']:.0f}%: {OUTW.get(x['out'], str(x['out'])).split(' (')[0]})" for x in lo) + '.\n'
                   f"- American at 9 in 10 with the European under 6 in 10 for the same day: {len(lo2)} morning-targets on {len({x['morning'] for x in lo2})} mornings, strict prize on {sum(x['out'] == 'prize' for x in lo2)}.")
    rows = [[d(x['morning']), (x['european'] or {}).get('count', '-'), (x['european'] or {}).get('level', '-'), (x['american_same_day'] or {}).get('count', '-'), (x['american'] or {}).get('count', '-'), (x['american'] or {}).get('level', '-')] for x in G['nov_dec_2026']]
    w('diag_2026', tab(['Morning', 'European best count (3-8 days ahead)', 'European level', 'American count, same day', 'American best count', 'American level'], rows))
st_ = R['q6']['storms']
def stt(k):
    x = [t for t in st_ if k in t['called_9_by']]
    return f"{len(x)} storms, a strict prize on the clear day called or the day after on {sum(bool(t['strict_prize_days']) for t in x)} (none on: {', '.join(d(t['clear_days'][0]) for t in x if not t['strict_prize_days']) or '-'})"
w('q6_tally', f"- American count at 9 in 10 at some lead 2-8 days: {stt('A')}.\n- European count at 9 in 10 at some lead 2-8 days: {stt('E')}.")
s1p = os.path.join(HERE, 'results_s1_load.json')
if os.path.exists(s1p):
    S1 = json.load(open(s1p)); rows = []
    names = list(S1['coverage'])
    for wy in [k for k in S1['coverage'][names[0]] if k != 'total']:
        r = [f"{int(wy) - 1}-{str(wy)[2:]}", S1['coverage'][names[0]][wy]['winter_days'], S1['coverage'][names[0]][wy]['runs']]
        for nm in names:
            v = S1['coverage'][nm][wy]; r.append(f"{v.get('all_leads_3_8', 0)} / {v.get('some_lead', 0)} / {v.get('no_lead', 0)}")
        mem = [k[8:] for k in S1['coverage'][names[0]][wy] if k.startswith('members_')]
        r.append(' or '.join(mem)); rows.append(r)
    tot = []
    for nm in names:
        t = S1['coverage'][nm]['total']; tot.append(f"{t['all_leads_3_8']} / {t['some_lead']} / {t['no_lead']} ({100 * t['leads_judged'] / (6 * t['runs']):.1f}% of target days judged)")
    rows.append(['all', '', S1['coverage'][names[0]]['total']['runs']] + tot + [''])
    w('q1_cover', tab(['Winter', 'Days Nov-Mar', 'Morning runs in the files'] + [f'{nm}: all six target days judged / some / none' for nm in names] + ['Versions a run'], rows))
    w('q1_sanity', tab(['Morning', 'European best count (5 in+ then a dry day, any target 1-8 days ahead)', 'Middle version: snow on the floor, next 8 reports (in)', 'Station: new snow that morning (in)'],
                       [[d(x['morning']), x.get('best'), x.get('median_8day_snow_in', '-'), ('-' if x.get('station_new_snow_in') is None else round(x['station_new_snow_in'], 1))] for x in S1['sanity']]))
    w('q1_scale', tab(['Days used for the fit (chase.fit_scale)', 'Scale', 'Storm days observed', 'Days'], [[k, v[0], v[1], v[2]] for k, v in S1['scale_fits'].items()]))

tm = os.path.join(HERE, 'RESULTS.tmpl.md')
if os.path.exists(tm):
    t = open(tm).read()
    def sub(m):
        p = os.path.join(HERE, 'frag', m.group(1) + '.md')
        return open(p).read().rstrip() if os.path.exists(p) else f'(missing fragment {m.group(1)})'
    open(os.path.join(HERE, 'RESULTS.md'), 'w').write(re.sub(r'\{\{([a-z0-9_]+)\}\}', sub, t))
    print('RESULTS.md written')
