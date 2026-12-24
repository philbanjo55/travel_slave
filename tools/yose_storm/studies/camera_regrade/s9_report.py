#!/usr/bin/env python3
"""Writes RESULTS.md and missing_days.txt from the results_*.json of steps 0-7. The prose blocks below are fixed text;
the tables and the counts in them are filled from the JSON. The few figures taken from earlier studies (the eye audit of
the labels, the message's quoted odds) are named as such where they appear."""
import json, os, collections, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
import crlib as L                      # only for the camera file itself (labels, the list of unfetched movies, the storm list)
def J(n): return json.load(open(os.path.join(HERE, n)))
G = J('results_grid.json'); T = J('results_grid_trips.json'); P = J('results_predictors.json'); S = J('results_stay.json')
LV = J('results_levels.json'); EU = J('results_european.json'); X = J('results_extras.json'); R0 = J('results_s0_reproduce.json')
C = G['cells']; WB = G['meta']['winters_big']; WR = G['meta']['winters_r5_cam']
NEEDS = [2, 3, 4, 5, 6, 8]; SHARES = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
def cn(need, sh, win='3-8'): return f"{need:g} in | {sh:g} | {win}"
def tab(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for r in rows: out.append('| ' + ' | '.join(str(x) for x in r) + ' |')
    return '\n'.join(out)
def sh_txt(s): return f"{int(round(s * 10))} in 10"
def r5_txt(s): return {0.5: '3 of 5', 0.6: '3 of 5', 0.7: '4 of 5', 0.8: '4 of 5', 0.9: '5 of 5', 1.0: '5 of 5'}[s]
def name(need, sh): return f"{need:g} in, {sh_txt(sh)}"
def pct(a, b): return '-' if not b else f"{100 * a / b:.0f}%"
LIVE = cn(5, 0.9); LOW = cn(5, 0.6)
O = []
def w(s=''): O.append(s)

# ------------------------------------------------------------------ frontier helpers
cells = [(need, sh, C[cn(need, sh)]) for need in NEEDS for sh in SHARES]
def dominated(k, key='big', x='trips', y='cam_yes'):
    a = C[k][key]; out = []
    for need, sh, c in cells:
        b = c[key]
        if cn(need, sh) == k or not b['trips']: continue
        if b[x] <= a[x] and b[y] >= a[y] and (b[x] < a[x] or b[y] > a[y]): out.append(name(need, sh))
    return out
def frontier(key='big', x='trips', y='cam_yes'):
    return [(need, sh) for need, sh, c in cells if c[key]['trips'] and not dominated(cn(need, sh), key, x, y)]
def bins(key, per):
    out = collections.OrderedDict()
    for target in (0.5, 1.0, 1.5, 2.0):
        v = [(need, sh, c[key]) for need, sh, c in cells if c[key]['trips'] and target - 0.25 <= c[key]['trips'] / per < target + 0.25]
        v.sort(key=lambda t: (-t[2]['cam_yes'], t[2]['cam_no'] + t[2]['cam_unknown'], t[2]['trips']))
        out[target] = v
    return out
def row_big(need, sh, mark=''):
    b = C[cn(need, sh)]['big']; r = C[cn(need, sh)]['r5']
    flag = ' (under 10 trips)' if b['trips'] < 10 else ''
    return [f"{mark}{name(need, sh)}{flag}", b['trips'], f"{b['per_winter']:.1f}", b['prize'], b['open'], f"**{b['cam_yes']}**", b['cam_no'], b['cam_unknown'], b['cam_yes_open'], b['cam_yes_unanimous'],
            f"{b['shot_storms_covered']} / {b['shot_storms_5in_covered']}", b['days'], b['shot_mornings'], f"{100 * b['shot_mornings_per_day']:.0f}",
            f"{b['h1']['cam_yes']}/{b['h1']['trips']}", f"{b['h2']['cam_yes']}/{b['h2']['trips']}", f"{r['trips']} / {r['cam_yes']} / {r['cam_no']} / {r['cam_unknown']} ({r5_txt(sh)})"]
HEAD_BIG = ['Setting', 'Trips', 'A winter', 'Station: strict prize', 'Station: park open', 'Camera: trips with a shot morning', 'Camera: no shot morning', 'Camera: unknown (days missing)', 'Shot morning with the park open',
            'Shot morning all 3 labellers', 'Shot storms inside a stay, of 40 / of the 26 of 5 in+', 'Days on site', 'Shot mornings', 'Shot mornings per 100 days', '2017-21 shot/trips', '2022-26 shot/trips',
            '5-version set, same setting: trips / shot / no / unknown']
b9 = C[LIVE]['big']; b6 = C[LOW]['big']; pb = X['possible_band']; pbr = X['possible_band_r5']
b37 = C[cn(3, 0.7)]['big']; b38 = C[cn(3, 0.8)]['big']; b39 = C[cn(3, 0.9)]['big']; b47 = C[cn(4, 0.7)]['big']; b55 = C[cn(5, 0.5)]['big']; b25 = C[cn(2, 0.5)]['big']; b45 = C[cn(4, 0.5)]['big']
base6 = X['base']['big, 6 days']
am = LV['american']; hu = am['episodes']['HEADS-UP']; pe = am['possible_never_strong']; la = am['episodes']['LATE']
e56 = EU['interp']['cells']['5 in | 0.6 | A|E']; e39 = EU['interp']['cells']['3 in | 0.9 | A|E']; e59 = EU['interp']['cells']['5 in | 0.9 | A|E']
eE9 = EU['interp']['cells']['5 in | 0.9 | E']; eE6 = EU['interp']['cells']['5 in | 0.6 | E']; eE39 = EU['interp']['cells']['3 in | 0.9 | E']
sa = S['a']['tables']['all 71 shot storms']; sb = S['b']['all storms seen']
k56 = S['c']['5 in | 0.6 | big']['leave']; k56r = S['c']['5 in | 0.6 | r5']['leave']
def third_txt(grp, k=2, f='med_total'):
    t = P['sets'][f'{grp}|{k}']['uni'][f]['thirds']
    return t
def rng_auc(f):
    v = [P['sets'][f'{g}|{k}']['uni'][f]['auc'] for g in ('big', 'R5') for k in (2, 3, 4) if f in P['sets'][f'{g}|{k}']['uni']]
    return f"{min(v):.2f} to {max(v):.2f}"
def warm_split(key, thr=-3.0):
    rows_ = P['calls'][key]['rows']
    def g(f): 
        v = [r for r in rows_ if r['med_t_end'] is not None and f(r['med_t_end'])]
        return dict(n=len(v), yes=sum(r['camera'] == 'yes' for r in v), no=sum(r['camera'] == 'no' for r in v), unknown=sum(r['camera'] == 'unknown' for r in v))
    return g(lambda t: t > thr), g(lambda t: t <= thr)
def tot_split(key, thr=6.0):
    rows_ = P['calls'][key]['rows']; v = [r for r in rows_ if r['med_total'] is not None and r['med_total'] >= thr]
    return dict(n=len(v), yes=sum(r['camera'] == 'yes' for r in v))
BT = third_txt('big'); RT = third_txt('R5')
lowB = sum(P['sets'][f'big|{k}']['uni']['med_total']['thirds'][0]['shot'] for k in (2, 3, 4)); lowBn = sum(P['sets'][f'big|{k}']['uni']['med_total']['thirds'][0]['n'] for k in (2, 3, 4))
hiB = sum(t['shot'] for k in (2, 3, 4) for t in P['sets'][f'big|{k}']['uni']['med_total']['thirds'][1:]); hiBn = sum(t['n'] for k in (2, 3, 4) for t in P['sets'][f'big|{k}']['uni']['med_total']['thirds'][1:])
NEAR = sum(1 for d in L.CAM if L.lab(d) == 'near'); NYES = sum(1 for d in L.CAM if L.lab(d) == 'yes')
UNF = sorted(d for d in L.CAM if L.unfetched(d))
UNSEEN = [s_ for s_ in L.STORMS if not s_['seen']]; UNSEEN_U = [s_ for s_ in UNSEEN if any(L.unfetched(d) for d in s_['days'])]
NOSHOT_U = [s_ for s_ in L.STORMS if s_['seen'] and not s_['yes'] and any(L.unfetched(d) for d in s_['days'])]

# ------------------------------------------------------------------ missing days
MISS = collections.defaultdict(set)
def add(d, tag): MISS[d].add(tag)
for k, v in T.items():
    if not k.endswith('3-8'): continue
    short = k.replace(' | 3-8', '').replace(' in | ', 'in@')
    for t in v['big']:
        for d in t['missing_days']: add(d, f'big:{short}')
    for t in v['r5']:
        for d in t['missing_days']: add(d, f'r5:{short}')
    for t in v['big_C']:
        for d in t['missing_days']: add(d, f'big-camera-stay:{short}')
    for u in C[k]['big']['ungraded']:
        for d in u['missing_days']: add(d, f'big-ungraded-by-station:{short}')
    for u in C[k]['r5_all']['ungraded']:
        for d in u['missing_days']: add(d, f'r5-ungraded-by-station:{short}')
for k, v in EU['interp']['cells'].items():
    short = k.replace(' in | ', 'in@').replace(' | ', ':')
    for t in v['trips_list']:
        if t.get('led_by') == 'E' or k.endswith('| E'):
            for d in t['missing_days']: add(d, f'european:{short}')
for k, v in S['c'].items():
    short = k.replace(' in | ', 'in@').replace(' | ', ':')
    for rule in ('X+2', 'X+3'):
        for d in v['leave'][rule]['missing_list']: add(d, f'stay-through-{rule}:{short}')
for d in S['b_missing_R3']: add(d, 'storm:third-morning-after-the-last-snow-report')
KEYB = ['big:3in@0.9', 'big:3in@0.8', 'big:4in@0.8', 'big:4in@0.7', 'big:5in@0.7', 'big:2in@0.9', 'big:3in@0.7', 'big:4in@0.6', 'big:5in@0.5', 'big:5in@0.6', 'big:6in@0.5', 'big:4in@0.5']
def group(tags):
    if any(t in KEYB for t in tags): return 'A'
    if any(t.startswith('european:5in@0.6') or t.startswith('european:3in@0.9') or t.startswith('european:5in@0.9') for t in tags): return 'B'
    if any('ungraded-by-station' in t for t in tags): return 'C'
    if any(t.startswith('stay-through-') and t.endswith(':big') and t.split(':')[1] in ('5in@0.9', '5in@0.6', '3in@0.9', '3in@0.7') for t in tags): return 'D'
    if any(t.startswith('big:') or t.startswith('big-camera-stay') or t.startswith('european:') or (t.startswith('stay-through-') and t.endswith(':big')) for t in tags): return 'E'
    if any(t.startswith('r5') or t.endswith(':r5') for t in tags): return 'F'
    return 'G'
GT = {'A': 'a stay day of a big-forecast cell at or under about 2.4 trips a winter (the frontier cells): settles the frontier',
      'B': 'a stay day of a European-led trip in the key either-forecast cells',
      'C': 'a planned stay day of a morning the station cannot grade (the Dec 2025 storm on the big sets; five storms on the 5-version set)',
      'D': 'the second or third day after the aimed clear day of a trip of the key big-forecast cells (the stay question)',
      'E': 'a stay day, or the second / third day after the aimed clear day, of a looser big-forecast or European cell (the grid below the frontier)',
      'F': 'a stay day (or the second / third day after the aimed clear day) on the 5-version set only',
      'G': 'the third morning after a storm\'s last snow report (the storm-level stay question only)'}
by_g = collections.Counter(group(v) for v in MISS.values())
UNFS = {str(d) for d in UNF}; UNFETCHED_NEEDED = sorted(d for d in MISS if d in UNFS)
with open(os.path.join(HERE, 'missing_days.txt'), 'w') as f:
    f.write('# Camera days a variant of this study needs and studies/camera_truth/merged_all.csv does not hold.\n')
    f.write('# Written by s9_report.py. Nothing was fetched. One line per day: date, group, the variants that need it.\n')
    f.write(f'# {len(MISS)} days in all. Groups (fetch in this order):\n')
    for g in 'ABCDEFG': f.write(f'#   {g}  {by_g[g]:3} days  {GT[g]}\n')
    f.write('# Variant names: big / r5 = the forecast set, 3in@0.7 = snow bar and share, target day 3-8, stored timing, stored stay;\n')
    f.write('#   big-camera-stay = the stay that waits up to 3 more days for a shot morning; european:<cell>:E or A|E = step 7;\n')
    f.write('#   stay-through-X+2 = the day two after the aimed clear day. A day the camera was DOWN on is not listed (nothing to fetch).\n')
    f.write(f'# Fourth column: "not in the file" = never listed; "listed, movie not fetched" = a storm day that IS in merged_all.csv with no usable\n')
    f.write(f'#   valley picture because round 2 of the camera set stopped at its cap of 120 movies ({len(UNFETCHED_NEEDED)} of the days below; a storm day, so the likeliest to matter).\n')
    f.write(f'# Not needed by any variant here but also never fetched: {len(UNF) - len(UNFETCHED_NEEDED)} more listed storm days (at the end, group U).\n')
    for d in sorted(MISS):
        f.write(f"{d}\t{group(MISS[d])}\t{'; '.join(sorted(MISS[d]))}\t{'listed, movie not fetched' if d in UNFS else 'not in the file'}\n")
    for d in UNF:
        if str(d) not in MISS: f.write(f"{d}\tU\tstorm day of the camera set (no variant of this study stays on it)\tlisted, movie not fetched\n")
keyA = sorted(d for d, v in MISS.items() if group(v) == 'A')

# ------------------------------------------------------------------ RESULTS.md
w('# The storm rule graded by what the webcams showed (camera regrade, 24 Dec 2026)')
w()
w('Backtest only. Nothing in the live watcher, `rule.json`, `message.py`, `chase.py`, `ab.py`, `arrive.py` or any other folder was changed;')
w('every file of this study is in `tools/yose_storm/studies/camera_regrade/`. No picture was fetched and no label was changed.')
w('Scripts: `crlib.py` (harness), `s0_reproduce.py`, `s1_grid.py`, `s3_predictors.py`, `s4_stay.py`, `s5_levels.py`, `s6_european.py`,')
w('`s7_extras.py`, `s9_report.py` (writes this file and `missing_days.txt` from the `results_*.json`: the tables and counts are filled in, not typed).')
w()
w('Two truths side by side. **Station** = the test\'s strict prize (the first clear day with 3 in+ of new snow at the station), the thing the')
w('rule was tuned on. **Camera** = a "shot morning": a morning three labellers, by majority, called the photographer\'s scene (fresh snow on')
w('trees and ground, cliffs showing, sky open or breaking before noon; `studies/camera_truth/merged_all.csv`, 730 mornings). A trip is "yes"')
w('if any full day of its stay is a shot morning, "unknown" if none is and at least one stay day is not in the camera file, else "no".')
w()
w('## Verdict')
w()
w(f"1. **The live rule stands under the camera truth.** No setting in the grid has more shot-morning trips than the strong call (5 in, 9 in 10) at its own number of trips: it is on the frontier ({b9['cam_yes']} of {b9['trips']} trips with a shot morning, "
  f"the one without being March 2017, which the labellers called \"near\" on two mornings). No lower snow bar is clearly better at the same number of trips: at every trip count the best and the worst setting differ by one or two trips.")
w(f"2. **What the camera changes is the picture of the lower grade, not the bars.** The frontier is a straight line: from {b9['per_winter']:.1f} to about 2 trips a winter every setting has all but one or two of its trips with a shot morning "
  f"(strong {b9['cam_yes']} of {b9['trips']}; 6 in 10 {b6['cam_yes']} of {b6['trips']}; 3 in at 7 in 10 {b37['cam_yes']} of {b37['trips']} with 1 unknown). The station set the strong call apart ({b9['prize']} of {b9['trips']} against {b6['prize']} of {b6['trips']}); the camera does not. A stay of the same length with no forecast behind it holds a shot morning {base6['share']:.0%} of the time. "
  f"Past about 2.4 trips a winter it stops: {b45['trips']} trips give {b45['cam_yes']} shot trips, {b25['trips']} trips give {b25['cam_yes']}.")
w(f"3. **The POSSIBLE grade is better than the message says.** The calls between 6 and 9 in 10 had a shot morning on {pb['shot']} of {pb['trips']} trips ({pb['h1'][0]} of {pb['h1'][1]} in 2017-21, {pb['h2'][0]} of {pb['h2'][1]} in 2022-26; "
  f"{pbr['shot']} of {pbr['trips']} for 3 or 4 of 5 on the 5-version set), {pb['park_open']} of {pb['trips']} with the park open on a shot morning. The station said {pb['station_prize']} of {pb['trips']} and {pb['station_park_open']} with the park open; the message says \"about a 1 in 4 bet\". "
  f"By camera it is about 8 in 10 on the picture and about 6 in 10 with closures. Small sample ({pb['trips']} trips): a rate, not a promise.")
w(f"4. **The storms the camera adds to the list cannot be reached by lowering the bar.** {b25['shot_storms'] - b25['shot_storms_5in']} of the {b25['shot_storms']} shot storms of 2017-2026 were under 5 in. The loosest cell (2 in, 5 in 10: {b25['trips']} trips, {b25['per_winter']:.1f} a winter) "
  f"sits through {b25['shot_storms_covered'] - b25['shot_storms_5in_covered']} of them, with {b25['cam_unknown'] + b25['cam_no']} trips that had no shot morning or nothing in the file. The strong rule covers {b9['shot_storms_covered']} of {b9['shot_storms']} shot storms, 6 in 10 covers {b6['shot_storms_covered']}, "
  f"the best cell near 2 trips a winter {b37['shot_storms_covered']}, the loosest {b25['shot_storms_covered']}.")
w(f"5. **Only the amount predicts a shot storm.** Storm by storm, the forecast's snow total sorts shot storms from the rest (big forecasts, the run 2 days before the snow: a middle forecast up to {BT[0]['hi']:g} in, {BT[0]['shot']} of {BT[0]['n']} storms had a shot morning; over it, {BT[1]['shot'] + BT[2]['shot']} of {BT[1]['n'] + BT[2]['n']}). "
  f"A colder end, snow ending overnight, snow in the last 12 hours and the number of dry days add nothing (they make the leave-one-winter-out fit worse). No such term sorts the 6-8 in 10 calls: {pb['shot']} of {pb['trips']} were good, so there is one bad call to sort.")
w(f"6. **The stay is right.** {sa['grouped']['R']} of {sa['shot_mornings']} shot mornings fall on the morning of the storm's last snow report, {sa['grouped']['before_R_minus1'] + sa['grouped']['R_minus1']} earlier in the storm, {sa['grouped']['R_plus1']} the morning after, {sa['grouped']['R_plus2']} two mornings after. "
  f"For the rule's trips: leaving on the aimed clear day instead of the day after loses {k56['X+1']['shot_mornings'] - k56['X']['shot_mornings']} of {k56['X+1']['shot_mornings']} shot mornings and {k56['X+1']['trips_with_a_shot'] - k56['X']['trips_with_a_shot']} of {k56['X+1']['trips_with_a_shot']} shot trips; "
  f"staying one more day adds {k56['X+2']['shot_mornings'] - k56['X+1']['shot_mornings']} shot mornings in {S['c']['5 in | 0.6 | big']['trips']} trips and no trip.")
w()
w('**Changes with real support** (each holds in both halves and is not contradicted by the 5-version set; none is a threshold change):')
w()
w(f"- *Message, POSSIBLE odds.* Quote the camera record beside the station one: \"{pb['shot']} of {pb['trips']} such calls had a shot morning by the cameras ({pb['park_open']} of {pb['trips']} with the park open); the station test counted {pb['station_prize']} of {pb['trips']}\". "
  f"If Phil flies on POSSIBLE as well as FLY TOMORROW, the record is {b6['trips']} trips in {WB:.1f} winters instead of {b9['trips']}: +{b6['trips'] - b9['trips']} trips, +{b6['cam_yes'] - b9['cam_yes']} trips with a shot morning, +{b6['shot_mornings'] - b9['shot_mornings']} shot mornings, +{b6['days'] - b9['days']} days on site, "
  f"+{b6['cam_yes_open'] - b9['cam_yes_open']} shot trips with the park open. No camera day is missing for these trips.")
w(f"- *Message, HEADS-UP odds.* {hu['shot']} of {hu['episodes']} heads-up episodes were followed by a shot morning within 8 days ({hu['shot_park_open']} with the park open); {hu['became_fly']} of {hu['episodes']} went on to FLY TOMORROW "
  f"(the quoted \"about half\" holds) and {hu['became_fly_or_possible']} to FLY TOMORROW or POSSIBLE.")
w(f"- *Message, on site.* \"The scene most often comes on the last snow morning, not the clear day after: shoot the storm's last morning\" ({sa['first_shot']['before_R'] + sa['first_shot']['R']} of {sa['storms']} shot storms had their first shot morning by then).")
w()
w('**Leads, not changes** (support is thin or rests on days nobody has looked at):')
w()
w(f"- A third grade between POSSIBLE and nothing. 3 in at 7 in 10: {b37['trips']} trips ({b37['per_winter']:.1f} a winter), {b37['cam_yes']} with a shot morning, {b37['cam_unknown']} unknown, {b37['cam_no']} no; it flies {len(X['added']['3 in | 0.7 | 3-8']['new_vs_lower'])} storms the 6 in 10 rule does not "
  f"({sum(t['camera'] == 'yes' for t in X['added']['3 in | 0.7 | 3-8']['new_vs_lower'])} with a shot morning, among them both February 2019 storms) and drops {len(X['added']['3 in | 0.7 | 3-8']['lower_trips_not_flown'])} it does. "
  f"Against 5 in at 5 in 10 at the same {b55['trips']} trips: {b37['cam_yes']} against {b55['cam_yes']} shot trips. Two trips is not a result; {len(keyA)} camera days (group A of `missing_days.txt`) would settle the frontier cells.")
w(f"- A forecast warm end (850 hPa over -3 C at the end of the storm) among the loose calls: more of them had nothing (see step 4). It is the watcher's existing rain-risk line seen another way; it rests on trips whose days are not in the camera file.")
w(f"- Either forecast at the POSSIBLE grade: {e56['trips']} trips against {b6['trips']}, {e56['cam_yes']} with a shot morning against {b6['cam_yes']}, {e56['cam_unknown']} unknown. A European-only strong call still does not exist in the record.")
w()
w(f"**Camera days to fetch and label to confirm:** `missing_days.txt`, {len(MISS)} days in all; " + ', '.join(f"group {g} {by_g[g]}" for g in 'ABCDEFG') + '. Groups A to D (' + str(sum(by_g[g] for g in 'ABCD')) + ' days) are the ones that bear on anything above.')
w()
w('## The frontier')
w()
w(f"Big forecasts (American 21 versions Jan 2017 - Mar 2020, 31 versions Nov 2020 - Mar 2026; {WB:.1f} winters), target day 3-8 days ahead, stored timing and stay. For each number of trips a winter, every setting within a quarter of a trip of it, best first "
  "(most trips with a shot morning, then fewest without). **Live** = the strong call. The last column is the same setting on the 5-version set, camera period (stays from 2007).")
w()
rows = []
for target, v in bins('big', WB).items():
    rows.append([f"**about {target:g} a winter**"] + [''] * (len(HEAD_BIG) - 1))
    for need, sh, b in v:
        mark = '**Live** ' if (need, sh) == (5, 0.9) else ('*possible* ' if (need, sh) == (5, 0.6) else '')
        rows.append(row_big(need, sh, mark))
rows.append(['**more than 2.25 a winter**'] + [''] * (len(HEAD_BIG) - 1))
for need, sh, c in sorted(cells, key=lambda t: t[2]['big']['trips']):
    if c['big']['trips'] / WB >= 2.25: rows.append(row_big(need, sh))
w(tab(HEAD_BIG, rows))
w()
fr = frontier(); dom = dominated(LIVE)
w(f"- **Is the live setting on the frontier?** Yes. Settings no other setting beats on both counts (fewer or equal trips, more or equal shot trips): " + '; '.join(f"{name(n, s)} ({C[cn(n, s)]['big']['cam_yes']} of {C[cn(n, s)]['big']['trips']})" for n, s in sorted(fr, key=lambda t: C[cn(*t)]['big']['trips'])) + '. '
  + (f"The live setting is beaten by: {', '.join(dom)}." if dom else f"Nothing with {b9['trips']} trips or fewer has more than {b9['cam_yes']} shot trips; 8 in at 5 in 10 and 6 in at 7 in 10 tie with it ({C[cn(8, 0.5)]['big']['cam_yes']} of {C[cn(8, 0.5)]['big']['trips']} each)."))
w(f"- **Counting shot mornings per day on site** the live setting gives {100 * b9['shot_mornings_per_day']:.0f} per 100 days; the range over every setting with 5 trips or more is "
  f"{min(100 * c['big']['shot_mornings_per_day'] for n, s, c in cells if c['big']['trips'] >= 5):.0f} to {max(100 * c['big']['shot_mornings_per_day'] for n, s, c in cells if c['big']['trips'] >= 5):.0f}, and every setting up to 2 trips a winter is between "
  f"{min(100 * c['big']['shot_mornings_per_day'] for n, s, c in cells if 5 <= c['big']['trips'] <= 21):.0f} and {max(100 * c['big']['shot_mornings_per_day'] for n, s, c in cells if 5 <= c['big']['trips'] <= 21):.0f}.")
w(f"- **Is a lower snow bar clearly better at the same number of trips?** No. About 1 a winter: 3 in at 9 in 10 has {b39['cam_yes']} of {b39['trips']}, 5 in at 7 in 10 {C[cn(5, 0.7)]['big']['cam_yes']} of {C[cn(5, 0.7)]['big']['trips']}, 4 in at 8 in 10 {C[cn(4, 0.8)]['big']['cam_yes']} of {C[cn(4, 0.8)]['big']['trips']}. "
  f"About 1.5: 3 in at 8 in 10 {b38['cam_yes']} of {b38['trips']}, 4 in at 7 in 10 {b47['cam_yes']} of {b47['trips']}, 5 in at 6 in 10 {b6['cam_yes']} of {b6['trips']}, 6 in at 5 in 10 {C[cn(6, 0.5)]['big']['cam_yes']} of {C[cn(6, 0.5)]['big']['trips']}. "
  f"About 2: 3 in at 7 in 10 {b37['cam_yes']} of {b37['trips']}, 4 in at 6 in 10 {C[cn(4, 0.6)]['big']['cam_yes']} of {C[cn(4, 0.6)]['big']['trips']}, 5 in at 5 in 10 {b55['cam_yes']} of {b55['trips']}. "
  "At about 1 a winter there is nothing between them; at 1.5 and 2 the lower bar with a higher share has one fewer trip without a shot morning or two more with one; the 5-version set shows the same lean "
  f"(4 in at 4 of 5: {C[cn(4, 0.7)]['r5']['cam_yes']} of {C[cn(4, 0.7)]['r5']['trips']}, {C[cn(4, 0.7)]['r5']['cam_no']} no; 5 in at 3 of 5: {C[cn(5, 0.6)]['r5']['cam_yes']} of {C[cn(5, 0.6)]['r5']['trips']}, {C[cn(5, 0.6)]['r5']['cam_no']} no). A lean of one or two trips, in both sets: a lead, not a winner.")
w(f"- **Where unknown days could flip a result.** No setting at or under 1.5 trips a winter has an unknown trip except 2 in at 9 in 10 (1). At about 2 a winter there are 1 to 2: " + '; '.join(sorted({f"decided {t['decided']} (station {t['station']}, {len(t['missing_days'])} days never looked at, camera down on {len(t['camera_down_days'])})" for k_ in (cn(3, 0.7), cn(4, 0.6), cn(5, 0.5)) for t in T[k_]['big'] if t['camera'] == 'unknown'})) + '. '
  f"Each could add one shot trip to its cell and so close or widen a two-trip gap. "
  f"Below the frontier the unknown trips are the result: 3 in at 6 in 10 has {C[cn(3, 0.6)]['big']['cam_unknown']} of {C[cn(3, 0.6)]['big']['trips']} trips unknown, 2 in at 5 in 10 {b25['cam_unknown']} of {b25['trips']}. Nearly all of those are trips on which neither station reported an inch "
  f"(the camera file holds every day of every storm of 1 in+, so a day outside it is a day outside such a storm): of {X['outside_storm_windows']['days']} labelled days outside every storm window, {X['outside_storm_windows']['shot']} were shot mornings. So \"unknown\" there almost certainly means \"no\", "
  "and the true picture of the loose cells is closer to the \"unknown as no\" column.")
w()
w('5-version set (reforecast; stays from 1 Jan 2007, 13.0 winters; storm coverage counted on winters 2009-2019). Only three share levels exist (3, 4, 5 of 5).')
w()
rows = []
seen = set()
for need in NEEDS:
    for sh in (0.9, 0.7, 0.5):
        c = C[cn(need, sh)]; r = c['r5']; ra = c['r5_all']
        rows.append([f"{need:g} in, {r5_txt(sh)}" + (' (under 10 trips)' if r['trips'] < 10 else ''), f"{ra['trips']} / {ra['prize']} / {ra['nothing']}", r['trips'], f"{r['per_winter']:.1f}", r['prize'], f"**{r['cam_yes']}**", r['cam_no'], r['cam_unknown'], r['cam_yes_unanimous'],
                     f"{r['shot_storms_covered']} of {r['shot_storms']} / {r['shot_storms_5in_covered']} of {r['shot_storms_5in']}", r['days'], r['shot_mornings'], f"{100 * r['shot_mornings_per_day']:.0f}" if r['days'] else '-',
                     f"{r['h1']['cam_yes']}/{r['h1']['trips']}", f"{r['h2']['cam_yes']}/{r['h2']['trips']}", r['days_missing']])
w(tab(['Setting', 'All 20 winters, station: trips / prize / nothing', 'Trips, camera period', 'A winter', 'Station: strict prize', 'Camera: trips with a shot morning', 'no shot morning', 'unknown', 'all 3 labellers',
       'Shot storms inside a stay (2009-2019) / of 5 in+', 'Days on site', 'Shot mornings', 'per 100 days', '2007-13 shot/trips', '2014-19 shot/trips', 'Stay days not in the file'], rows))
w()
w(f"On this set the efficient cells are again a moderate bar with most versions agreeing: 5 in at 4 of 5 ({C[cn(5, 0.7)]['r5']['cam_yes']} of {C[cn(5, 0.7)]['r5']['trips']}), 3 in at 5 of 5 ({C[cn(3, 0.9)]['r5']['cam_yes']} of {C[cn(3, 0.9)]['r5']['trips']}), "
  f"4 in at 4 of 5 ({C[cn(4, 0.7)]['r5']['cam_yes']} of {C[cn(4, 0.7)]['r5']['trips']}). The stored strong rule (5 in, 5 of 5) fires {C[LIVE]['r5']['trips']} times in the camera period, so it cannot be judged here. "
  f"At 3 of 5 the trips without a shot morning appear ({C[cn(5, 0.5)]['r5']['cam_no']} of {C[cn(5, 0.5)]['r5']['trips']} at 5 in), and past about 2.5 trips a winter the unknown ones.")
w()

# ---- step 1
w('## Step 1. Reproduction')
w()
w('`s0_reproduce.py` stops with exit code 1 if any line fails; every later script would be run on a broken harness otherwise. All ' + str(sum(1 for k, v in R0.items() if isinstance(v, dict))) + ' checks pass:')
w()
for k, v in R0.items():
    if isinstance(v, dict): w(f"- {k}: {v['got']}")
w()

# ---- step 2
w('## Step 2. The grid under both truths')
w()
w('Snow bar 2, 3, 4, 5, 6, 8 in x share 0.5 to 1.0 x target window 3-8 and 2-8, stored timing (forecast: tomorrow dry, first snow day the day after; fly tomorrow), stored stay (through the aimed clear day + 1, then up to 3 more days while the station shows no strict prize). '
  'Every cell was run and is in `results_grid.json`; every trip of every cell, day by day, in `results_grid_trips.json`.')
w()
d28 = []
for k in C:
    if k.endswith('2-8'):
        k3 = k.replace('2-8', '3-8')
        a = [(t['decided'], t['aimed_clear_day'], t['stay_to']) for t in T[k]['big']]; b = [(t['decided'], t['aimed_clear_day'], t['stay_to']) for t in T[k3]['big']]
        ar = [(t['decided'], t['aimed_clear_day'], t['stay_to']) for t in T[k]['r5']]; br = [(t['decided'], t['aimed_clear_day'], t['stay_to']) for t in T[k3]['r5']]
        d28.append((k, a != b, ar != br))
w(f"**The window 2-8 is the window 3-8.** With the stored timing the storm has to start the day after tomorrow, so a first clear day two days ahead needs a storm of under a day. On the big forecasts the trips are identical, trip for trip, in all {len(d28)} cells "
  f"({sum(x[1] for x in d28)} differ). On the 5-version set one trip (decided 29 Mar 2012) aims a day earlier in {sum(x[2] for x in d28)} cells; no count changes. The tables below are therefore the 3-8 window.")
w()
w('Big forecasts, all 36 cells. Wasted by camera = no shot morning (unknown shown apart: counted as no, the wasted trips are the sum of the two columns; left out, the first alone). Storms sat through = storms of 1 in+ (any size, shot or not) with a snow day inside a stay.')
w()
rows = []
for need in NEEDS:
    for sh in SHARES:
        b = C[cn(need, sh)]['big']
        if not b['trips']:
            rows.append([name(need, sh), 0] + ['-'] * 18); continue
        rows.append([name(need, sh) + (' *' if b['trips'] < 10 else ''), b['trips'], f"{b['per_winter']:.1f}", b['prize'], b['open'], b['cam_yes'], b['cam_no'], b['cam_unknown'], b['cam_yes_open'], b['cam_yes_unanimous'],
                     f"{b['shot_storms_covered']}", f"{b['shot_storms_5in_covered']}", f"{b['shot_storms_covered'] - b['shot_storms_5in_covered']} of {b['shot_storms'] - b['shot_storms_5in']}", f"{b['storms_sat_through_with_shot']} of {b['storms_sat_through']}",
                     b['days'], f"{b['days_per_trip']}", b['shot_mornings'], f"{b['shot_mornings_per_trip']:.2f}", b['days_missing'], len(b['ungraded'])])
w(tab(['Setting (* under 10 trips)', 'Trips', 'A winter', 'Strict prize', 'Park-open prize', 'Camera yes', 'Camera no', 'Camera unknown', 'Yes with park open', 'Yes, all 3 labellers', 'Shot storms of 40', 'of the 26 of 5 in+', 'of the 14 under 5 in',
       'Storms sat through: with a shot / all', 'Days on site', 'Days a trip', 'Shot mornings', 'per trip', 'Stay days not in the file', 'Mornings the station cannot grade'], rows))
w()
ung = sorted({(u['decided'], u['aimed_clear_day']) for c in C.values() for u in c['big']['ungraded']})
w(f"- Mornings the station cannot grade (the rule fired, the timing worked, `arrive.simulate` drops the trip): on the big sets all of them are the storm of late December 2025 (decided {', '.join(sorted({u[0] for u in ung}))}; station reports missing). "
  "The camera file holds one day of those stays (27 Dec 2025, \"no\"); the rest are in `missing_days.txt` (group C).")
w(f"- With the stay decided by the camera instead of the station (wait up to 3 more days for a shot morning) or with the planned stay only, the counts barely move: strong {C[LIVE]['big_P']['cam_yes']} / {C[LIVE]['big_C']['cam_yes']} of {b9['trips']}, 6 in 10 {C[LOW]['big_P']['cam_yes']} / {C[LOW]['big_C']['cam_yes']} of {b6['trips']}, "
  f"3 in at 7 in 10 {C[cn(3, 0.7)]['big_P']['cam_yes']} / {C[cn(3, 0.7)]['big_C']['cam_yes']} of {b37['trips']} (planned stay / camera stay; `big_P`, `big_C` in the JSON).")
w(f"- Stricter camera reading (a morning all three labellers called the scene): strong {b9['cam_yes_unanimous']} of {b9['trips']} ({pct(b9['cam_yes_unanimous'], b9['trips'])}), 6 in 10 {b6['cam_yes_unanimous']} of {b6['trips']} ({pct(b6['cam_yes_unanimous'], b6['trips'])}), "
  f"3 in at 9 in 10 {b39['cam_yes_unanimous']} of {b39['trips']} ({pct(b39['cam_yes_unanimous'], b39['trips'])}), 3 in at 7 in 10 {b37['cam_yes_unanimous']} of {b37['trips']} ({pct(b37['cam_yes_unanimous'], b37['trips'])}), 4 in at 5 in 10 {b45['cam_yes_unanimous']} of {b45['trips']} ({pct(b45['cam_yes_unanimous'], b45['trips'])}), "
  f"2 in at 5 in 10 {b25['cam_yes_unanimous']} of {b25['trips']} ({pct(b25['cam_yes_unanimous'], b25['trips'])}). Lower throughout, and just as level along the frontier.")
w(f"- The two truths agree on the shape and disagree on the strong call. Station strict prize: strong {b9['prize']} of {b9['trips']}, 6 in 10 {b6['prize']} of {b6['trips']}, 3 in at 7 in 10 {b37['prize']} of {b37['trips']}, 4 in at 5 in 10 {b45['prize']} of {b45['trips']}, 2 in at 5 in 10 {b25['prize']} of {b25['trips']}: "
  f"level at about 8 in 10 from 1.5 to 2.4 trips a winter, with the strong call standing out at {b9['prize']} of {b9['trips']}. The camera does not set the strong call apart ({b9['cam_yes']} of {b9['trips']} against {b6['cam_yes']} of {b6['trips']}): "
  f"two of the three trips the station failed at 6 in 10 had shot mornings (Nov 2019, Feb 2023, both \"snow, no view\" by the station), and one the station passed at the strong bar did not (Mar 2017).")
w(f"- Base rates, so the camera count is not read as easy: a 6-day stay flown on every possible morning holds a shot morning {base6['with_a_shot']} times in {base6['stays']} ({base6['share']:.0%}); a 4-day stay {X['base']['big, 4 days']['share']:.0%}, an 8-day stay {X['base']['big, 8 days']['share']:.0%} "
  f"(a day not in the file counted as not a shot morning). The loosest cell of the grid is at {pct(b25['cam_yes'], b25['trips'])}.")
w()

# ---- step 3
w('## Step 3. What the camera says about the storms each setting flies into')
w()
w('### Trips with no shot morning: what went wrong')
w()
w('A mechanical reading of the labellers\' own columns over the stay (`crlib.why_no_shot`). Every separate trip of the big-forecast grid that had no shot morning or an unknown one, with the number of cells that fly it:')
w()
seenT = {}
for k, v in T.items():
    if not k.endswith('3-8'): continue
    for t in v['big']:
        if t['camera'] != 'yes': seenT.setdefault((t['decided'], t['stay_to']), [t, 0])[1] += 1
rows = []
for (d, st), (t, n) in sorted(seenT.items()):
    rows.append([d, f"{t['stay_from']} to {st}", t['station'], t['camera'], t['why_no_shot'], len(t['missing_days']), len(t['camera_down_days']), n, ' ; '.join(x.split(' (')[0] for x in t['strip'])])
w(tab(['Decided', 'Stay', 'Station', 'Camera', 'Why no shot morning', 'Days never looked at', 'Camera down', 'Cells', 'Each day (* = station strict prize day, =X the aimed clear day, ? never looked at)'], rows))
w()
cnt = collections.Counter(); cnt_no = collections.Counter()
for (d, st), (t, n) in seenT.items():
    cnt[(t['camera'], t['why_no_shot'])] += 1
w('Counted over those ' + str(len(seenT)) + ' separate trips: ' + '; '.join(f"{k[0]}, {k[1]}: {v}" for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])) + '.')
w()
nn = [(d, t) for (d, st), (t, n) in sorted(seenT.items()) if t['camera'] == 'no']
w(f"- **Only {len(nn)} separate trips of the whole big-forecast grid are a camera \"no\" with every day seen:** " + '; '.join(f"decided {d} ({t['why_no_shot']})" for d, t in nn) + '. '
  "March 2017 is in nearly every cell (all versions called it): a thin storm; 6 March has white trees, a cover and an opening sky and the majority still said \"near\". Late March 2023: the meadow never had a full cover.")
r5no = sorted({(t['decided'], t['why_no_shot']) for k_, v_ in T.items() if k_.endswith('3-8') for t in v_['r5'] if t['camera'] == 'no'})
w(f"- **\"Sky never opened\" and \"trees bare by the time it cleared\" do not show up as trip failures on the big forecasts.** They are how single mornings fail ({NEAR} \"near\" mornings in the file against {NYES} \"yes\"), but a stay that covers the storm's last morning and the day after nearly always finds one morning that works. "
  f"On the 5-version set they do appear. Its {len(r5no)} separate camera-\"no\" trips: " + '; '.join(f"decided {d} ({y})" for d, y in r5no) + '.')
unkT = [(d, t) for (d, st), (t, n) in sorted(seenT.items()) if t['camera'] == 'unknown']
ust = collections.Counter(t['station'] for d, t in unkT)
w(f"- **Everything else is \"unknown\"** ({len(unkT)} separate trips, flown only by the looser cells): by the station " + ', '.join(f"{v} \"{k}\"" for k, v in ust.most_common()) + ". "
  "The \"nothing\" ones are trips on which neither station reported snow, so their days were never in the camera set; the \"part\" ones had an inch or two, on days that are not in the set or whose movies were not fetched. The ones with a station strict prize and no camera confirmation: " +
  '; '.join(sorted({f"decided {d} (stay {t['stay_from']} to {t['stay_to']}: " + ', '.join(x.split(' (')[0] for x in t['strip'] if '?' not in x.split(': ')[1][:1]) + ')' for d, t in unkT if t['station'] == 'prize'})) + '. '
  "Where the prize day itself was seen and labelled \"no\" with a patchy meadow, the station prize was not the scene (the snow was at Hetch Hetchy, standing in for the valley station).")
w()
w('### Trips with a shot morning: which day, and how many')
w()
rows = []; done5 = set()
for need, sh in ((5, 0.9), (5, 0.6), (3, 0.9), (3, 0.8), (4, 0.7), (3, 0.7), (5, 0.5), (3, 0.6), (2, 0.5)):
    for g in ('big', 'r5'):
        if g == 'r5':
            if (need, r5_txt(sh)) in done5: continue
            done5.add((need, r5_txt(sh)))
        tr = T[cn(need, sh)][g]; b = C[cn(need, sh)][g]
        f = collections.Counter(t['first_shot_vs_aimed'] for t in tr if t['first_shot_vs_aimed'] is not None)
        n1 = collections.Counter(len(t['shot_mornings']) for t in tr if t['shot_mornings'])
        early = sum(v for k, v in f.items() if k <= -2)
        rows.append([f"{name(need, sh) if g == 'big' else f'{need:g} in, {r5_txt(sh)}'}, {'big' if g == 'big' else '5-version'}" + (' *' if b['trips'] < 10 else ''), b['trips'], b['cam_yes'], early, f[-1], f[0], f[1], sum(v for k, v in f.items() if k >= 2),
                     n1[1], n1[2], sum(v for k, v in n1.items() if k >= 3), b['shot_mornings'], f"{b['shot_mornings_per_trip']:.2f}", f"{100 * b['shot_mornings_per_day']:.0f}" if b['days'] else '-'])
w(tab(['Setting (* under 10 trips)', 'Trips', 'With a shot morning', 'First shot: 2+ days before the aimed clear day', 'the day before', 'on it', 'the day after', 'later (the extra days)', 'Trips with 1 shot morning', 'with 2', 'with 3+', 'Shot mornings', 'per trip', 'per 100 days on site'], rows))
w()
def fs(need, sh, g):
    tr = T[cn(need, sh)][g]; f = collections.Counter(t['first_shot_vs_aimed'] for t in tr if t['first_shot_vs_aimed'] is not None)
    return sum(v for k, v in f.items() if k < 0), f[0] + f[1], sum(v for k, v in f.items() if k >= 2), sum(f.values())
a_, b_, c_, n_ = fs(5, 0.6, 'big'); a5, b5, c5, n5 = fs(5, 0.6, 'r5')
w(f"- On the big forecasts the first shot morning comes on the aimed clear day or the day after on {b_} of {n_} shot trips at 6 in 10, before it (inside the storm) on {a_}, in the extra days on {c_}; the split is about the same on every setting. "
  f"On the 5-version set more come early ({a5} of {n5} before the aimed day, {b5} on it or the day after): with five versions the clear day is aimed later than the storm's first break.")
w(f"- Shot mornings a trip and a day on site are flat across the frontier: {b9['shot_mornings_per_trip']:.2f} a trip at the strong setting, {b6['shot_mornings_per_trip']:.2f} at 6 in 10, {b37['shot_mornings_per_trip']:.2f} at 3 in / 7 in 10; they fall only in the loose cells ({b25['shot_mornings_per_trip']:.2f} at 2 in / 5 in 10). "
  "A lower bar does not buy thinner trips until it starts buying empty ones.")
w()

# ---- step 4
w('## Step 4. Which forecast quantity predicts a shot morning, storm by storm')
w()
w('Every storm of the camera set the valley camera saw; y = it had a shot morning. The run of the morning 2, 3 and 4 days before the storm\'s first snow day; per version the storm total on the floor, the snow in the last 12 / 24 h before the first dry day, '
  'the 850 hPa temperature at 4 AM of that day, the dry days that follow, the hours from the last snow to sunrise; then medians and shares over the versions (`s3_predictors.py`, definitions in its header). AUC = the chance a shot storm has the larger value (0.5 = no information). '
  'Halves: big 2017-21 / 2022-26, 5-version 2009-13 / 2014-19. Thirds are by value.')
w()
FE = [('med_total', 'storm total, middle version (in)'), ('sh_total3', 'share of versions with 3 in+'), ('sh_end3', 'share with 3 in+ and a dry day after'), ('med_last24', 'snow in the last 24 h before the dry day (in)'), ('med_last12', 'snow in the last 12 h (in)'),
      ('med_t_end', '850 hPa temperature at the end (C; lower = colder)'), ('med_t_after', 'mean 850 hPa temperature the day after (C)'), ('med_gap', 'hours from the last snow to sunrise'), ('sh_overnight', 'share of versions ending overnight'), ('med_dry_days', 'dry days that follow'), ('med_hours', 'length of the storm (h)')]
for grp, title in (('big', 'Big forecasts'), ('R5', '5-version set')):
    s2 = P['sets'][f'{grp}|2']
    w(f"**{title}:** {s2['storms']} storms seen, {s2['shot']} with a shot morning.")
    w()
    rows = []
    for f, lab in FE:
        r = [lab]
        for k in (2, 3, 4):
            u = P['sets'][f'{grp}|{k}']['uni'].get(f)
            r.append('-' if not u else f"{u['auc']:.2f} ({u['auc_h1']:.2f} / {u['auc_h2']:.2f})")
        u = s2['uni'].get(f)
        r.append('-' if not u else ' ; '.join(f"{t['lo']:g} to {t['hi']:g}: {t['shot']} of {t['n']}" for t in u['thirds']))
        rows.append(r)
    w(tab(['Forecast quantity', 'AUC, run 2 days before (halves)', '3 days before', '4 days before', 'Shot storms by thirds of the value, run 2 days before'], rows))
    w()
    rows = []
    for m in P['models']:
        r = [m]
        for k in (2, 3, 4):
            x = P['sets'][f'{grp}|{k}']['models'].get(m)
            r.append('-' if not x else f"{x['brier']:.3f} vs {x['brier_base']:.3f} (AUC {x['auc']:.2f})")
        rows.append(r)
    w(tab(['Leave-one-winter-out logistic model', 'Brier score vs the base rate, run 2 days before (lower is better)', '3 days before', '4 days before'], rows))
    w()
b2 = P['sets']['big|2']['uni']['med_total']['thirds']; r2 = P['sets']['R5|2']['uni']['med_total']['thirds']
w(f"- **The amount is the predictor.** Big: a middle forecast up to {b2[0]['hi']:g} in: {b2[0]['shot']} of {b2[0]['n']} storms had a shot morning; {b2[1]['lo']:g} to {b2[1]['hi']:g} in: {b2[1]['shot']} of {b2[1]['n']}; over that: {b2[2]['shot']} of {b2[2]['n']}. "
  f"5-version: {r2[0]['shot']} of {r2[0]['n']}, {r2[1]['shot']} of {r2[1]['n']}, {r2[2]['shot']} of {r2[2]['n']}. The step is at about 2 in, not at 5 in: a storm forecast at 2 to 8 in was a shot storm as often as one forecast at 8 in or more on the big forecasts. "
  "(This is storms, not trips: most of those 2-5 in storms could not be flown, because the dry-day and travel-timing tests fail.) The signal is weaker in 2022-26 than in 2017-21 on the big forecasts and the other way round on the 5-version set.")
def skill(g, k, m):
    x = P['sets'][f'{g}|{k}']['models'][m]; return x['brier_base'] - x['brier']
combos = [(g, k) for g in ('big', 'R5') for k in (2, 3, 4)]
worse_than_amount = sum(skill(g, k, 'amount + cold end + overnight end') < skill(g, k, 'amount') for g, k in combos)
worse_than_base = sum(skill(g, k, 'amount + cold end + overnight end') < 0 for g, k in combos)
w(f"- **A colder ending does not predict a shot storm** (850 hPa temperature at the end: AUC {rng_auc('med_t_end')} over the three leads and both sets, where 0.5 is no information and under 0.5 would mean colder is better; by thirds flat). "
  f"**Snow ending overnight does not either** (hours from the last snow to sunrise: AUC {rng_auc('med_gap')}). Snow in the last 12 hours: AUC {rng_auc('med_last12')}. Dry days that follow: {rng_auc('med_dry_days')}. "
  f"Adding the cold end and the overnight end to the amount makes the leave-one-winter-out fit worse than the amount alone in {worse_than_amount} of {len(combos)} set-and-lead combinations and worse than the plain base rate in {worse_than_base}.")
w()
w('**The truth side of the photographers\' claim** (camera and station, no forecast):')
w()
tb = P['trees_by_noon']
w(tab(['Mornings with white trees at 08-10 h', 'Still white at noon', 'Shot mornings among them'], [[k, f"{v['still_white_at_noon']} of {v['n']} ({pct(v['still_white_at_noon'], v['n'])})", v['shot']] for k, v in tb.items()]))
w()
sm = P['storm_mornings_by_station_temperature']
w(tab(['Storm morning, valley station', 'Shot morning', 'Near', 'Mornings seen', 'Trees white at 08-10 h'], [[k.replace('after1:', 'the morning after the last snow report:'), v['shot'], v['near'], v['n'], v['trees_white']] for k, v in sm.items()]))
w()
et = P.get('end_time_reanalysis')
if et:
    w(tab(['When the precipitation ended (hourly reanalysis), before the last snow report morning', 'Storm had a shot morning', 'Storms', 'Shot on that last morning itself'], [[k, v['shot'], v['n'], v['shot_last_morning']] for k, v in et['table'].items()]))
    w()
a1c = sm['after1: day maximum 3 C or lower']; a1w = sm['after1: day maximum over 3 C']
w(f"- The claim is true and it is about the **day after**, not about whether the storm gives a shot at all. White trees at 08-10 h are still white at noon on {tb['all mornings with white trees at 08-10 h']['still_white_at_noon']} of {tb['all mornings with white trees at 08-10 h']['n']} mornings, "
  f"and on {tb['day maximum over 6 C']['still_white_at_noon']} of {tb['day maximum over 6 C']['n']} when the day's maximum goes over 6 C. The morning after the last snow report is a shot morning on {a1c['shot']} of {a1c['n']} when the day stayed at 3 C or lower and on {a1w['shot']} of {a1w['n']} when it did not. "
  f"But the storm's own last morning is a shot morning on {sm['last snow report morning: all']['shot']} of {sm['last snow report morning: all']['n']} whatever the temperature, and that is where the shot storms come from. So cold buys a second morning, not the first.")
if et: w(f"- When the precipitation ended carries no signal for the storm (AUC {et['auc_gap']:.2f}).")
w()
w('**Would such a term have sorted the lower-bar calls?** The same quantities on the decision morning of every call (first snow day = the day after tomorrow). AUC for a trip with a shot morning; unknown counted as no, and unknown left out:')
w()
rows = []
for k, v in P['calls'].items():
    a = v['auc']
    rows.append([v['text'], v['calls'], v['yes'], v['no'], v['unknown']] + [f"{a[f]['unknown_as_no']} / {a[f]['unknown_out']}" for f in ('share', 'med_total', 'med_t_end', 'med_gap', 'med_last12', 'med_dry_days')])
w(tab(['Calls', 'n', 'Camera yes', 'no', 'unknown', 'share of versions', 'storm total', 'temperature at the end (under 0.5 = colder is better)', 'hours to sunrise', 'last 12 h', 'dry days'], rows))
w()
KB = '5 in | 0.6 | 3-8 | big | 0.6-0.9'; KR = '5 in | 0.6 | 3-8 | r5 | 0.6-0.9'
bad = [r for r in P['calls'][KB]['rows'] if r['camera'] != 'yes']
w(f"- **The 6 to 8 in 10 calls cannot be sorted, because there is almost nothing to sort:** {pb['shot']} of {pb['trips']} had a shot morning. " + ' '.join(
  f"The one that did not (decided {r['decided']}) had a forecast middle total of {r['med_total']} in, an end at {r['med_t_end']} C and {r['sh_end3']:.0%} of versions with 3 in+ and a dry day after: nothing in the forecast marks it. What marks it is the date (late March)." for r in bad))
rb = P['calls'][KR]; t6 = tot_split(KR); wr, cr = warm_split(KR)
w(f"- On the 5-version set the same band has {rb['no'] + rb['unknown']} misses in {rb['calls']}. The storm total sorts them (AUC {rb['auc']['med_total']['unknown_as_no']}: {t6['yes']} of the {t6['n']} calls with a middle total of 6 in+ had a shot morning), "
  f"and a warm end goes with the misses ({wr['yes']} shot of {wr['n']} with the end over -3 C, {cr['yes']} of {cr['n']} colder).")
rowsW = []
for key, lab in (('5 in | 0.5 | 3-8 | big | 0.0-1.01', '5 in at 5 in 10 or more, big'), ('3 in | 0.5 | 3-8 | big | 0.0-1.01', '3 in at 5 in 10 or more, big'), ('2 in | 0.5 | 3-8 | big | 0.0-1.01', '2 in at 5 in 10 or more, big'),
                 (KR, '5 in at 3 or 4 of 5, 5-version'), ('3 in | 0.6 | 3-8 | r5 | 0.0-1.01', '3 in at 3 of 5 or more, 5-version'), ('2 in | 0.5 | 3-8 | r5 | 0.0-1.01', '2 in at 3 of 5 or more, 5-version')):
    a, b = warm_split(key)
    rowsW.append([lab, f"{a['yes']} / {a['no']} / {a['unknown']} of {a['n']}", f"{b['yes']} / {b['no']} / {b['unknown']} of {b['n']}"])
w()
w(tab(['Calls', 'Forecast end warmer than -3 C at 850 hPa: shot / no / unknown', 'Colder: shot / no / unknown'], rowsW))
w()
w("- On the loose cells a warm end goes with \"unknown\" trips, i.e. storms on which neither station reported snow (they rained). With the unknown trips left out the split is gone on the big forecasts and stays on the 5-version set. "
  "The -3 C line was picked once, before looking, and not tuned; it is the watcher's rain-risk line seen another way, and on the big forecasts it rests entirely on days nobody has looked at.")
w()

# ---- step 5
w('## Step 5. The stay')
w()
w('R = the morning whose station report holds the storm\'s last snow. The camera file has every storm day and the two mornings after; later mornings only by chance.')
w()
rows = []
for k, v in S['a']['tables'].items():
    if k.startswith('ALL'): continue
    g = v['grouped']; f = v['first_shot']
    rows.append([k, v['storms'], v['shot_mornings'], g['before_R_minus1'], g['R_minus1'], g['R'], g['R_plus1'], g['R_plus2'], f"{f['before_R']} / {f['R']} / {f['R_plus1']} / {f['R_plus2']}", ' ; '.join(f"{a}: {b}" for a, b in v['shot_mornings_per_storm'].items())])
w(tab(['Storms', 'n', 'Shot mornings', '2+ mornings before R', 'R-1', 'R (last snow report morning)', 'R+1', 'R+2', 'First shot morning: before R / on R / R+1 / R+2', 'Storms by number of shot mornings'], rows))
w()
al = S['a']['tables']['ALL storms seen (shot or not)']['by_day']
w('Chance that a morning is a shot morning, all 115 storms seen: ' + ' ; '.join(f"{k}: {v['shot']} of {v['seen']}" for k, v in al.items() if k in ('R-3', 'R-2', 'R-1', 'R', 'R+1', 'R+2')) +
  f". Mornings R+3 and R+4 that happen to be in the file and belong to no later storm: {S['a']['days_after_R2_in_file']['R+3']['shot']} of {S['a']['days_after_R2_in_file']['R+3']['seen']} and {S['a']['days_after_R2_in_file']['R+4']['shot']} of {S['a']['days_after_R2_in_file']['R+4']['seen']}.")
w()
w('Stay rules with perfect knowledge of the storm\'s dates (an upper bound; arrive the day before the first snow day), on every storm seen, shot or not:')
w()
LAB = {'R-1': 'leave before the last snow report morning', 'R+0': 'through the last snow report morning R', 'R+1': 'through R+1', 'R+2': 'through R+2', 'R+3': 'through R+3 (R+3 mostly not in the file)',
       'shot1|cap1': 'leave the day after the first shot morning, else through R+1', 'shot1|cap2': 'the same, else through R+2', 'shot2|cap1': 'leave the day after the second shot morning, else through R+1', 'shot2|cap2': 'the same, else through R+2', 'shot2|cap3': 'the same, else through R+3'}
rows = []
for rule, lab in LAB.items():
    a = S['b']['all storms seen'][rule]; b5 = S['b']['storms of 5 in+'][rule]; h1 = S['b']['all storms seen, 2009-2016'][rule]; h2 = S['b']['all storms seen, 2017-2026'][rule]
    rows.append([lab, a['days'], a['days_per_storm'], a['shot_mornings'], a['storms_with_a_shot'], a['per_100_days'], f"{b5['shot_mornings']} / {b5['days']} ({b5['per_100_days']})", h1['per_100_days'], h2['per_100_days']])
w(tab(['Stay rule', 'Days on site, 115 storms', 'a storm', 'Shot mornings', 'Storms with a shot', 'Shot mornings per 100 days', 'Storms of 5 in+: shot mornings / days (per 100)', 'per 100 days, 2009-16', '2017-26'], rows))
w()
w('The rule\'s own trips, relative to the aimed clear day X (the stored stay is "through X+1"):')
w()
rows = []
for k in ('5 in | 0.9 | big', '5 in | 0.6 | big', '3 in | 0.9 | big', '3 in | 0.7 | big', '5 in | 0.6 | r5', '3 in | 0.9 | r5', '3 in | 0.7 | r5'):
    v = S['c'][k]; lv = v['leave']; bd = v['by_day_vs_X']
    rows.append([k.replace(' | big', ', big').replace(' | r5', ', 5-version').replace(' | ', ' at ') + (' *' if v['trips'] < 10 else ''), v['trips'],
                 f"{lv['X']['trips_with_a_shot']} / {lv['X']['shot_mornings']} / {lv['X']['days']}", f"**{lv['X+1']['trips_with_a_shot']} / {lv['X+1']['shot_mornings']} / {lv['X+1']['days']}**", f"{lv['X+2']['trips_with_a_shot']} / {lv['X+2']['shot_mornings']} / {lv['X+2']['days']}",
                 f"{lv['X+3']['trips_with_a_shot']} / {lv['X+3']['shot_mornings']} / {lv['X+3']['days']} ({lv['X+3']['missing']} not in the file)",
                 f"{lv['shot1|X+1']['trips_with_a_shot']} / {lv['shot1|X+1']['shot_mornings']} / {lv['shot1|X+1']['days']}", f"{lv['shot2|X+1']['trips_with_a_shot']} / {lv['shot2|X+1']['shot_mornings']} / {lv['shot2|X+1']['days']}",
                 f"{bd['X+2']['shot']} of {bd['X+2']['seen']} seen ({bd['X+2']['missing']} not in the file)"])
w(tab(['Trips (* under 10)', 'n', 'Through X: shot trips / shot mornings / days', 'Through X+1 (stored)', 'Through X+2', 'Through X+3', 'Leave the day after the first shot morning, else X+1', 'After the second, else X+1', 'Is X+2 a shot morning'], rows))
w()
k9 = S['c']['5 in | 0.9 | big']['leave']; k37 = S['c']['3 in | 0.7 | big']['leave']
w(f"- **Where the shot mornings fall:** {sa['grouped']['R']} of {sa['shot_mornings']} on the last snow report morning, {sa['grouped']['before_R_minus1'] + sa['grouped']['R_minus1']} on earlier mornings of the storm, {sa['grouped']['R_plus1']} the morning after, {sa['grouped']['R_plus2']} two after. "
  f"{sa['first_shot']['before_R'] + sa['first_shot']['R']} of {sa['storms']} shot storms have their first shot morning by R. Storms under 5 in almost never give one before R ({S['a']['tables']['shot storms under 5 in']['first_shot']['before_R']} of {S['a']['tables']['shot storms under 5 in']['storms']}) and rarely after.")
w(f"- **Most shot mornings per day on site, with perfect knowledge:** stay through the last snow morning and leave ({sb['R+0']['per_100_days']} per 100 days, {sb['R+0']['storms_with_a_shot']} storms with a shot). Each further day adds little: R+1 +{sb['R+1']['shot_mornings'] - sb['R+0']['shot_mornings']} shot mornings for +115 days, R+2 +{sb['R+2']['shot_mornings'] - sb['R+1']['shot_mornings']}. "
  f"\"Leave the day after the first shot morning\" keeps every storm for {sb['shot1|cap1']['days']} days against {sb['R+1']['days']}, at the price of the second and third shot mornings ({sb['shot1|cap1']['shot_mornings']} against {sb['R+1']['shot_mornings']}).")
w(f"- **In practice the last snow morning is not known ahead; the forecast clear day X is its stand-in and it lands on R or R+1.** That is why the stored \"through X+1\" is right: leaving on X loses {k56['X+1']['shot_mornings'] - k56['X']['shot_mornings']} of {k56['X+1']['shot_mornings']} shot mornings and {k56['X+1']['trips_with_a_shot'] - k56['X']['trips_with_a_shot']} of {k56['X+1']['trips_with_a_shot']} shot trips at 6 in 10 "
  f"({k9['X+1']['shot_mornings'] - k9['X']['shot_mornings']} of {k9['X+1']['shot_mornings']} and {k9['X+1']['trips_with_a_shot'] - k9['X']['trips_with_a_shot']} of {k9['X+1']['trips_with_a_shot']} at the strong setting).")
w(f"- **Leaving on X+1 instead of X+2 loses** {k56['X+2']['shot_mornings'] - k56['X+1']['shot_mornings']} shot mornings in {S['c']['5 in | 0.6 | big']['trips']} trips and no trip on the big forecasts ({k9['X+2']['shot_mornings'] - k9['X+1']['shot_mornings']} in {S['c']['5 in | 0.9 | big']['trips']} at the strong setting), "
  f"for {k56['X+2']['days'] - k56['X+1']['days']} more days on site; on the 5-version set {k56r['X+2']['shot_mornings'] - k56r['X+1']['shot_mornings']} shot mornings and {k56r['X+2']['trips_with_a_shot'] - k56r['X+1']['trips_with_a_shot']} trip in {S['c']['5 in | 0.6 | r5']['trips']} (with five versions the clear day is aimed less sharply). X+2 is in the file for all but one of these trips, so this does not hang on missing days.")
w(f"- **Leaving the day after the first shot morning** keeps every shot trip and saves {k56['X+1']['days'] - k56['shot1|X+1']['days']} of {k56['X+1']['days']} days at 6 in 10, giving up {k56['X+1']['shot_mornings'] - k56['shot1|X+1']['shot_mornings']} further shot mornings. That is Phil's choice on the spot, not a rule: he can see the morning.")
w()

# ---- step 6
w('## Step 6. The heads-up and "possible" levels by camera')
w()
w(f"Every morning's level from the live watcher's own code replayed on the stored files (`s5_levels.py`, as `replay_fly.py`), American forecast, Jan 2017 - Mar 2026: {am['mornings']} mornings. Shot = a camera shot morning on any of the next 8 days. "
  f"The replay agrees with the test's own functions on all but {len(am['replay_vs_test_differences'])} mornings, all of them LATE readings for a clear day 2 days ahead (the watcher reads LATE outside the 3-8 window too).")
w()
rows = []
for lv in ('FLY TOMORROW', 'POSSIBLE', 'HEADS-UP', 'LATE', 'UNDER THE BAR', 'WATCHING', 'none'):
    v = am['by_level'][lv]
    rows.append([lv + (' *' if v['mornings'] < 10 else ''), v['mornings'], f"{v['shot']} ({pct(v['shot'], v['mornings'])})", v['no'], v['unknown'], f"{v['h1'].get('yes', 0)}/{sum(v['h1'].values())}", f"{v['h2'].get('yes', 0)}/{sum(v['h2'].values())}"])
rows.append(['any morning', am['mornings'], f"{am['base_rate'].get('yes', 0)} ({pct(am['base_rate'].get('yes', 0), am['mornings'])})", am['base_rate'].get('no', 0), am['base_rate'].get('unknown', 0), '', ''])
w(tab(['Level that morning (* under 10)', 'Mornings', 'A shot morning within 8 days', 'None', 'Unknown', '2017-21', '2022-26'], rows))
w()
rows = []
for lv in ('FLY TOMORROW', 'POSSIBLE', 'HEADS-UP', 'LATE'):
    v = am['episodes'][lv]
    rows.append([lv + (' *' if v['episodes'] < 10 else ''), v['episodes'], f"{v['shot']} ({pct(v['shot'], v['episodes'])})", v['shot_park_open'], v['became_fly'], v['became_fly_or_possible'], v['became_late_only'], f"{v['h1']['shot']}/{v['h1']['n']}", f"{v['h2']['shot']}/{v['h2']['n']}"])
w(tab(['Episodes (runs of mornings at the level)', 'Episodes', 'Followed by a shot morning within 8 days', 'with the park open that morning', 'Went on to FLY TOMORROW', 'to FLY TOMORROW or POSSIBLE', 'only to LATE', '2017-21', '2022-26'], rows))
w()
w(f"- **HEADS-UP:** the message says \"about half of these went on to a fly-tomorrow call\". Reproduced: {hu['became_fly']} of {hu['episodes']} episodes. By camera a heads-up is worth more than that sentence suggests: {hu['shot']} of {hu['episodes']} episodes were followed by a shot morning within 8 days "
  f"({hu['shot_park_open']} with the park open, {hu['unknown']} unknown). {hu['became_fly_or_possible']} of the {hu['episodes']} went on to a FLY TOMORROW or POSSIBLE morning and {hu['became_late_only']} more only to LATE (the storm came, too fast to fly for).")
w(f"- **POSSIBLE:** the message says \"4 or 5 of 8-9 got the prize on paper, 2 of 8 with the park open: about a 1 in 4 bet\". The {pe['episodes']} POSSIBLE episodes that never became a strong call: a shot morning within 8 days on {pe['shot']}, with the park open on {pe['shot_park_open']}. "
  f"As trips (stay as the rule would fly it): {pb['shot']} of {pb['trips']} with a shot morning, {pb['park_open']} with the park open, {pb['unanimous']} on a morning all three labellers agreed on. The two closure cases (Jan 2021, Mar 2023) are real losses: the scene was there and he could not have been.")
w(f"- **LATE:** {la['shot']} of {la['episodes']} LATE episodes had a shot morning within 8 days ({la['shot_park_open']} with the park open). The storms the rule sees but cannot fly for by its timing are nearly all shot storms. This is the largest pool of shot mornings the rule leaves, and it is the \"drive in late\" question the investigations already answered (access, not the forecast, is the problem).")
bt = LV['both']
w(f"- Both forecasts as live, Nov 2023 - Mar 2026 ({bt['mornings']} mornings): FLY TOMORROW {bt['by_level']['FLY TOMORROW']['shot']} of {bt['by_level']['FLY TOMORROW']['mornings']}, POSSIBLE {bt['by_level']['POSSIBLE']['shot']} of {bt['by_level']['POSSIBLE']['mornings']} (the other is 22 Dec 2025, unknown), "
  f"HEADS-UP {bt['by_level']['HEADS-UP']['shot']} of {bt['by_level']['HEADS-UP']['mornings']}. Too few to say more than \"the same\".")
w()

# ---- step 7
w('## Step 7. The European ensemble alone, and either forecast')
w()
fl = EU['interp']['temperature_fills']
w('`s6_european.py`, on `eulib` (WB2 months Jan 2016 - Mar 2023 + the stored files from Nov 2023), mornings from 1 Jan 2017, each forecast on its own timing. **Temperature gaps are interpolated in time** (a missing 850 hPa temperature is the straight line between its nearest known neighbours on both sides, bracket up to 36 h; '
  'the project\'s reader takes a single neighbour as it is). Member-hours filled: ' + '; '.join(f"{k}: {v}" for k, v in sorted(fl.items())) + '. The project\'s reading is run beside it.')
w()
rows = []
for need, sh in ((5, 0.9), (5, 0.6), (3, 0.9), (3, 0.6)):
    for nm, lab in (('A', 'American alone'), ('E', 'European alone'), ('A|E', 'either forecast')):
        v = EU['interp']['cells'][f'{need:g} in | {sh:g} | {nm}']; p = EU['project']['cells'][f'{need:g} in | {sh:g} | {nm}']
        rows.append([f"{name(need, sh)}, {lab}" + (' *' if v['trips'] < 10 else ''), v['trips'], f"{v['per_winter']:.1f}", v['prize'], v['open'], f"**{v['cam_yes']}**", v['cam_no'], v['cam_unknown'], v['cam_yes_open'], f"{v['shot_storms_covered']} / {v['shot_storms_5in_covered']}", v['days'], v['shot_mornings'],
                     f"{v['h1']['cam_yes']}/{v['h1']['trips']}", f"{v['h2']['cam_yes']}/{v['h2']['trips']}", ', '.join(f"{'American' if a == 'A' else 'European'} {b}" for a, b in v['led_by'].items()), v['days_missing'],
                     f"{p['trips']} / {p['prize']} / {p['cam_yes']} / {p['cam_no']} / {p['cam_unknown']}"])
w(tab(['Setting (* under 10 trips)', 'Trips', 'A winter', 'Strict prize', 'Park-open prize', 'Camera: shot-morning trips', 'no', 'unknown', 'Shot with park open', 'Shot storms of 40 / of 26', 'Days on site', 'Shot mornings', '2017-21', '2022-26', 'Led by', 'Days not in the file',
       'Project temperature reading: trips / prize / camera yes / no / unknown'], rows))
w()
dd = EU['difference_between_readings']
w(f"- American alone through the two-forecast machinery reproduces step 1 ({'yes' if EU['interp']['american_reproduces'] else 'NO'}).")
w(f"- **Strong (5 in, 9 in 10):** the European alone fires {eE9['trips']} time (26 Feb 2018, a shot morning; the American fired the same morning). Either forecast = the same {e59['trips']} trips. Nothing to add.")
w(f"- **6 in 10:** the European alone gives {eE6['trips']} trips, {eE6['cam_yes']} with a shot morning, {eE6['cam_no']} no, {eE6['cam_unknown']} unknown: the same quality as the American ({b6['cam_yes']} of {b6['trips']}). Either forecast: {e56['trips']} trips, {e56['cam_yes']} with a shot morning ({e56['cam_yes_open']} with the park open), "
  f"{e56['cam_no']} no, {e56['cam_unknown']} unknown: +{e56['trips'] - b6['trips']} trips and +{e56['cam_yes'] - b6['cam_yes']} shot trips over the American alone.")
w(f"- **3 in at 9 in 10:** European alone {eE39['trips']} trips, {eE39['cam_yes']} shot, {eE39['cam_no']} no, {eE39['cam_unknown']} unknown; either {e39['trips']} trips, {e39['cam_yes']} shot, against the American's {b39['cam_yes']} of {b39['trips']}.")
w("- **The temperature reading matters for the European set.** With gaps interpolated in time the European 6 in 10 list gains 16 Jan 2017 and 2 Mar 2017 (mornings the project's reader cannot judge) and 1 Mar 2023, and loses 2 Feb 2023: " +
  f"{eE6['trips']} trips / {eE6['prize']} prizes against {EU['project']['cells']['5 in | 0.6 | E']['trips']} / {EU['project']['cells']['5 in | 0.6 | E']['prize']} with the project's reader (the European study's 14 / 9). Trips that differ: " +
  '; '.join(f"{k}: only interpolated {[x[0] for x in v['only_interpolated']]}, only project {[x[0] for x in v['only_project']]}" for k, v in dd.items() if v['only_interpolated'] or v['only_project']) + '.')
un = [t for t in e56['trips_list'] if t['camera'] != 'yes']
w('- Either-forecast trips at 6 in 10 without a shot morning: ' + '; '.join(f"decided {t['decided']} (led by {'the European' if t['led_by'] == 'E' else 'the American'}, station {t['station']}, camera {t['camera']}, {len(t['missing_days'])} days not in the file)" for t in un) + '.')
w()

# ---- step 8
w('## Step 8. Does the live rule stand, and what has real support')
w()
w('The test for "real support": the change holds in both halves (2017-21 and 2022-26), the 5-version set does not contradict it, and it does not rest on one or two trips or on days nobody has looked at.')
w()
n56 = X['added']['5 in | 0.5 | 3-8']['new_vs_lower']
rows = [
 ['Keep the strong call as it is (5 in, 9 in 10, 3-8, fly tomorrow, stay through the clear day + 1)', f"{b9['cam_yes']} of {b9['trips']} by camera ({b9['h1']['cam_yes']}/{b9['h1']['trips']}, {b9['h2']['cam_yes']}/{b9['h2']['trips']}); on the frontier; no cell beats it at its trip count", 'stands', 'nothing new', 'none'],
 ['Keep the POSSIBLE bar at 6 in 10, the HEADS-UP bar at 5 in 10 and the 3-8 window', f"between 5 and 6 in 10 (5 in) the grid adds {len(n56)} trips: {sum(t['camera'] == 'yes' for t in n56)} with a shot morning, {sum(t['camera'] == 'unknown' for t in n56)} unknown, {sum(t['camera'] == 'no' for t in n56)} no; the 2-8 window gives the same trips as 3-8",
  'stand', 'nothing new', f"{sum(t['missing'] for t in n56)} days"],
 ['Quote POSSIBLE by camera in the message (and let Phil decide whether to fly on it)', f"{pb['shot']} of {pb['trips']} ({pb['h1'][0]}/{pb['h1'][1]}, {pb['h2'][0]}/{pb['h2'][1]}); 5-version {pbr['shot']} of {pbr['trips']}; park open {pb['park_open']} of {pb['trips']}", 'supported (a rate from 8 trips)',
  f"+{b6['trips'] - b9['trips']} trips, +{b6['cam_yes'] - b9['cam_yes']} shot trips, +{b6['shot_mornings'] - b9['shot_mornings']} shot mornings in {WB:.1f} winters if flown", 'none (every stay day is in the file)'],
 ['Quote HEADS-UP by camera', f"{hu['shot']} of {hu['episodes']} episodes ({hu['h1']['shot']}/{hu['h1']['n']}, {hu['h2']['shot']}/{hu['h2']['n']})", 'supported', 'no trips: information', 'none'],
 ['"Shoot the last snow morning" wording', f"{sa['first_shot']['before_R'] + sa['first_shot']['R']} of {sa['storms']} shot storms; both periods", 'supported', 'no trips', 'none'],
 ['Lower the snow bar at the strong share (3 in at 9 in 10)', f"{b39['cam_yes']} of {b39['trips']} ({b39['h1']['cam_yes']}/{b39['h1']['trips']}, {b39['h2']['cam_yes']}/{b39['h2']['trips']}); 5-version {C[cn(3, 0.9)]['r5']['cam_yes']} of {C[cn(3, 0.9)]['r5']['trips']}",
  'holds, but the 3 added trips are storms the message already calls POSSIBLE: same thing as the row above', f"+{b39['trips'] - b9['trips']} trips, +{b39['cam_yes'] - b9['cam_yes']} shot trips, +{b39['shot_mornings'] - b9['shot_mornings']} shot mornings", f"big: none; 5-version: {C[cn(3, 0.9)]['r5']['days_missing']} days"],
 ['A wider net near 2 trips a winter (3 in at 7 in 10)', f"{b37['cam_yes']} of {b37['trips']}, {b37['cam_unknown']} unknown ({b37['h1']['cam_yes']}/{b37['h1']['trips']}, {b37['h2']['cam_yes']}/{b37['h2']['trips']}); 5-version {C[cn(3, 0.7)]['r5']['cam_yes']} of {C[cn(3, 0.7)]['r5']['trips']}",
  'a lead: ahead of 5 in at 5 in 10 by 2 trips only', f"+{b37['trips'] - b6['trips']} trips, +{b37['cam_yes'] - b6['cam_yes']} shot trips, +{b37['shot_mornings'] - b6['shot_mornings']} shot mornings over flying POSSIBLE", f"{b37['days_missing']} days ({b37['trips_with_missing_days']} trips)"],
 ['A cold-end or overnight-end term', 'no signal storm by storm in either set; truth side: cold buys the day after, not the storm', 'not supported', '-', '-'],
 ['A longer stay (through X+2)', f"+{k56['X+2']['shot_mornings'] - k56['X+1']['shot_mornings']} shot mornings in {S['c']['5 in | 0.6 | big']['trips']} trips, no trip; 5-version +{k56r['X+2']['shot_mornings'] - k56r['X+1']['shot_mornings']} and {k56r['X+2']['trips_with_a_shot'] - k56r['X+1']['trips_with_a_shot']} trip", 'not worth a rule; the two sets disagree on size', '-', f"{len(set(k56['X+2']['missing_list']))} days (big, 6 in 10); {len(set(k56r['X+2']['missing_list']))} (5-version)"],
 ['Either forecast at 6 in 10', f"{e56['cam_yes']} of {e56['trips']} ({e56['h1']['cam_yes']}/{e56['h1']['trips']}, {e56['h2']['cam_yes']}/{e56['h2']['trips']})", 'a lead: 3 trips, one of them unknown', f"+{e56['trips'] - b6['trips']} trips, +{e56['cam_yes'] - b6['cam_yes']} shot trips", f"{e56['days_missing']} days"],
]
w(tab(['Change', 'Camera evidence (halves)', 'Verdict', 'What it buys', 'Camera days to fetch'], rows))
w()
w(f"**Camera days to fetch and label** (`missing_days.txt`, {len(MISS)} days):")
w()
for g in 'ABCDEFG': w(f"- Group {g}, {by_g[g]} days: {GT[g]}.")
w()
w(f"Group A, the {len(keyA)} days that settle the frontier cells: " + ', '.join(keyA) + '.')
w()
w('## Limits')
w()
w('- **Small numbers everywhere.** 8 strong trips, 15 at 6 in 10, 8 in the possible band; 40 shot storms. Every cell under 10 trips is marked. Ranges (90%): strong ' +
  f"{X['ranges']['5 in | 0.9 | 3-8 | big']['wilson_90']['lo']:.0%} to {X['ranges']['5 in | 0.9 | 3-8 | big']['wilson_90']['hi']:.0%}, 6 in 10 {X['ranges']['5 in | 0.6 | 3-8 | big']['wilson_90']['lo']:.0%} to {X['ranges']['5 in | 0.6 | 3-8 | big']['wilson_90']['hi']:.0%}, "
  f"possible band {pb['wilson_90']['lo']:.0%} to {pb['wilson_90']['hi']:.0%} (5-version band {pbr['wilson_90']['lo']:.0%} to {pbr['wilson_90']['hi']:.0%}), 3 in at 7 in 10 {X['ranges']['3 in | 0.7 | 3-8 | big']['wilson_90']['lo']:.0%} to {X['ranges']['3 in | 0.7 | 3-8 | big']['wilson_90']['hi']:.0%}.")
w('- **The grid is 72 cells on the ten winters every earlier test used.** The frontier is read as a whole; no cell is put forward as a winner, and one cell ahead by one or two trips will happen by luck.')
w('- **The camera label is softer than it looks.** By the eye audit (`camera_truth/checks/eye_audit_NOTES.md`, quoted, not recomputed) a majority "yes" was the scene on 33 of 40 mornings (the other 7 "near", none "no"), and a photographer would be fully happy on 30 of 40. Labellers worked from small tiles; 16 of the 129 yes mornings have a sky that never opens by noon on the labels. '
  'A trip with one two-vote yes morning is a weaker "yes" than the table shows; the "all 3 labellers" column is the stricter count.')
w('- **"A shot morning in the stay" is a wide target.** A 6-day stay catches one ' + f"{base6['share']:.0%}" + ' of the time with no forecast at all, and a shot morning inside the storm (a break) counts the same as the clear morning after.')
w(f"- **Storm days listed and never fetched.** {len(UNF)} storm days are in the camera file with no usable valley picture only because the second round of fetching stopped at its cap (not because the camera was down). This study counts them as never looked at. "
  f"{len(UNSEEN)} of the 128 storms were not seen at all; {len(UNSEEN_U)} of those have such days ({sum(s_['tot'] < 3 for s_ in UNSEEN_U)} of them storms under 3 in, {sum(s_['winter'] >= 2017 for s_ in UNSEEN_U)} in 2017-2026), and {len(NOSHOT_U)} storms counted here as \"no shot morning\" have one or more. So the 71 shot storms (40 in 2017-2026) are a floor, short by a few small storms, "
  f"and {len(UNFETCHED_NEEDED)} of these days sit inside a stay of some variant (marked in `missing_days.txt`).")
w('- **Unknown days.** The camera set holds the days of the stored rules\' trips, the test\'s prize days, the storms of 1 in+ since Nov 2008 and 40 control days. A new setting flies on other days: ' + str(len(MISS)) + ' of them are needed somewhere in this study. Up to 1.5 trips a winter nothing hangs on them; near 2 a winter one or two trips do; below that most trips do. '
  'The Dec 2025 storm is ungraded by the station and nearly unseen by the camera.')
w('- **Closures.** A shot morning with the park closed is no use. The park-open columns use `truth/closures.csv`, which is the closures found, not a complete record, and no road closure or chain control is counted.')
w('- **Stay.** The stored stay is extended by the STATION prize (up to 3 more days while no strict prize has come). The camera-decided stay and the planned stay are in the JSON and change no conclusion. Storm-level stay rules use perfect knowledge of the storm\'s dates.')
w(f"- **The storm predictor** uses {P['sets']['big|2']['storms']} storms (big) and {P['sets']['R5|2']['storms']} (5-version), the storm window is searched a day either side of the truth, and the 850 hPa temperature stands in for the valley floor. The reanalysis end time is hourly model precipitation, not an observation.")
w('- **The European set**: 50 versions against 51, a different grid before 29 Feb 2024, stored runs end at hour 234 (no target 8 days ahead), and the dry test was set on the American model.')
w('- **The 5-version set** has three share levels and stays from 2007 only where the camera file has them; storm coverage there starts in Nov 2008.')
w()
w('## Files')
w()
w('`crlib.py` harness (trips by `arrive.simulate` untouched; the camera grade; tallies). `s0_reproduce.py` -> `results_s0_reproduce.json`, `out_s0_reproduce.txt`. `s1_grid.py` -> `results_grid.json`, `results_grid_trips.json`, `out_s1_grid.txt`. '
  '`s3_predictors.py` -> `results_predictors.json`. `s4_stay.py` -> `results_stay.json`. `s5_levels.py` -> `results_levels.json`. `s6_european.py` -> `results_european.json`. `s7_extras.py` -> `results_extras.json`. `s9_report.py` -> `RESULTS.md`, `missing_days.txt`. '
  'Run order: s0, s1, s3, s4, s5, s6, s7, s9 (about 4 minutes in all; `PYTHONDONTWRITEBYTECODE=1`). The hourly reanalysis table of step 4 needs the cache outside the repo (`ERA_HOURLY_DIR`); without it that table is left out. The forecast pickles are read from the scratch cache the window-count study uses (`ARRIVE_CACHE`, outside the repo); `s5_levels.py` adds the stored European set to it (`arr_ecmwf.pkl`, the project\'s own cache format).')
open(os.path.join(HERE, 'RESULTS.md'), 'w').write('\n'.join(O) + '\n')
print('RESULTS.md', len('\n'.join(O)), 'chars | missing days', len(MISS), dict(by_g), '| group A', len(keyA))
