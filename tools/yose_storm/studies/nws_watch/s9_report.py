#!/usr/bin/env python3
"""Builds RESULTS.md from RESULTS.tmpl.md: every {{NAME}} is replaced by a table made here from the results_*.json
files (so no number in a table is typed by hand). Also writes CACHE_LISTING.txt.
  python3 s9_report.py"""
import os, json, glob, hashlib, datetime as dt, collections
HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda n: json.load(open(os.path.join(HERE, n)))
INV, STO, CMB, CNF, AFD, TR0 = J('results_inventory.json'), J('results_storms.json'), J('results_combined.json'), J('results_confirm.json'), J('results_afd.json'), J('out_s0_trips.json')
def table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '|'.join('---' for _ in head) + '|']
    for r in rows: out.append('| ' + ' | '.join('' if x is None else str(x) for x in r) + ' |')
    return '\n'.join(out)
def yn(b): return 'yes' if b else 'no'
def d8(s): return dt.date.fromisoformat(s[:10]).strftime('%-d %b %Y')
def d5(s): return dt.date.fromisoformat(s[:10]).strftime('%-d %b')
T = {}

# ---- Q1
rows = []
ep = STO['episodes']['watch_per_winter']
for wy, v in sorted(INV['per_winter'].items(), key=lambda kv: int(kv[0])):
    e = ep.get(wy, {})
    if int(wy) > 2026: continue
    rows.append([f"{int(wy) - 1}-{wy[2:]}", v['zones'].replace('CAZ', ''), v['watch'], v['warning'], v['advisory'],
                 f"{v['names_valley']['watch']} / {v['names_valley']['warning']} / {v['names_valley']['advisory']}",
                 f"{v['height_le_4500_any']['watch']} / {v['height_le_4500_any']['warning']} / {v['height_le_4500_any']['advisory']}",
                 f"{v['median_lead_h']['watch']} / {v['median_lead_h']['warning']}",
                 f"{e.get('episodes', '')} / {e.get('under_1in', '')} / {e.get('under_5in', '')}"])
T['INV'] = table(['Winter', 'Zone (CAZ)', 'Watches', 'Warnings', 'Advisories', 'Text names Yosemite Valley (watch / warning / advisory)', 'Text names a height at or under 4,500 ft (watch / warning / advisory)',
                  'Median hours from sent to hazard start (watch / warning)', 'Watch episodes / with under 1 in on the floor / with under 5 in'], rows)
rows = []
for name, d in INV['by_era'].items():
    if '2027' in name: continue
    for lab in ('watch', 'warning', 'advisory'):
        v = d[lab]
        rows.append([name, lab, v['n'], v['per_winter'], v['names_valley'], v['height_le_4500'], v['height_le_4000'], v['no_height_named'], v['floor_1in'], v['floor_5in'], v['floor_under_1in'], v['median_lead_h']])
T['ERA'] = table(['Era', 'Product', 'Events', 'A winter', 'Name Yosemite Valley', 'Height at or under 4,500 ft', 'at or under 4,000 ft', 'No height named', '1 in+ on the floor during it', '5 in+', 'Under 1 in', 'Median hours sent to start'], rows)
rows = []
for wy, v in sorted(INV['park_zone'].items()):
    rows.append([f"{int(wy) - 1}-{wy[2:]}", f"{v['park']['watch']} / {v['park']['warning']} / {v['park']['advisory']}", f"{v['valley']['watch']} / {v['valley']['warning']} / {v['valley']['advisory']}", v['park_watch_warning_also_valley']])
T['PARK'] = table(['Winter', 'Park zone CAZ323: watches / warnings / advisories', 'Valley zone CAZ324: watches / warnings / advisories', 'Park watch / warning events that also covered the valley zone'], rows)
rows = [[z['zone'], z['name'] or '(county or fire-weather zone)', z['events'], z['first'][:10], z['last'][:10], z['winter_events']] for z in INV['zone_history']]
T['ZONES'] = table(['Zone code at the valley point', 'Name', 'Events of any kind', 'First', 'Last', 'Winter events'], rows)

# ---- Q2
S = STO['storms']
def lead(x): return '' if x is None else f'{x:.0f}'
rows = []
for r in S:
    if r['tot'] < 5: continue
    fa = r['floor_amt']
    rows.append([r['sid'], d8(r['first_report']) + (' to ' + d5(r['last_report']) if r['last_report'] != r['first_report'] else ''), f"{r['valley_in']:.1f} / {r['hetch_in']:.1f}",
                 'yes' if r['shot'] else ('not seen' if r['seen'] == 0 else 'no'),
                 lead(r['watch_lead_h']), yn(r['watch_out_m2']) if r['watch_n'] else '-', lead(r['warning_lead_h']),
                 r['ww_min_elev'] or '', f"{fa[0]:.0f}-{fa[1]:.0f}" if fa else '',
                 (lead(r['park_watch_lead_h']) + ' h, ' + str(r['park_min_elev']) + ' ft') if r.get('park_watch') else ('warning only, ' + str(r['park_min_elev']) + ' ft' if r.get('park_ww') else ''),
                 'strong' if r['covA'] else ('6 in 10' if r['covB'] else '')])
T['STORMS5'] = table(['Storm', 'Snow reports', 'Valley / Hetch Hetchy in', 'Shot morning', 'Watch lead h', 'Watch out on the last workable morning', 'Warning lead h', 'Lowest height in the text ft', 'Amount the text gives near that height, in (rough reading)', 'Park zone watch (2022 on)', 'Flown by'], rows)
PR = [('watch issued for the storm (any time)', 'Watch issued'), ('watch out 48 h+ ahead (last workable morning)', 'Watch out on the last workable morning (48 h+)'), ('warning issued for the storm', 'Warning issued'),
      ('watch, warning or advisory', 'Watch, warning or advisory'),
      ('watch / warning text names a height <= 4,500 ft', 'Watch / warning text names a height at or under 4,500 ft'), ('watch / warning text names a height <= 4,000 ft', '... at or under 4,000 ft'),
      ('watch / warning that speaks for the floor (<= 4,500 ft, or the valley zone with no height)', 'Watch / warning that speaks for the floor (4,500 ft, or the valley zone itself)'),
      ('watch or warning for the valley OR the park zone CAZ323 (2022 on)', 'Watch or warning, valley or park zone')]
OUTS = [('shot storm (camera)', 'Shot storm'), ('5 in+ (larger station total)', '5 in+ (either station)'), ('5 in+ at the valley station', '5 in+ at the valley station'), ('shot among 5 in+', 'Shot storm, among storms of 5 in+ only')]
SETS = [('all winters 2009-2026', 'All 2009-2026'), ('A+B big zone 2009-2021', 'Big zone 2009-2021'), ('C 2022-2026 CAZ324 (valley zone)', 'Valley zone 2022-2026'), ('ensemble winters 2017-2026', 'Ensemble winters 2017-2026')]
for ok, on in OUTS:
    rows = []
    for pk, pn in PR:
        row = [pn]
        for sk, sn in SETS:
            t = STO['two_by_two'][f'{sk}|{ok}|{pk}']
            small = '*' if t['yes_yes'] + t['yes_no'] < 10 else ''
            row.append(f"{t['yes_yes']} / {t['yes_no']} / {t['no_yes']} / {t['no_no']}{small}")
            row.append(f"{'' if t['precision'] is None else round(t['precision'] * 100)}% / {'' if t['recall'] is None else round(t['recall'] * 100)}%")
        rows.append(row)
    head = ['Predictor']
    for sk, sn in SETS: head += [sn + ': A / B / C / D', 'precision / recall']
    T['TWO_' + ok.split()[0].upper() + ('_AMONG' if 'among' in ok else '') + ('_VALLEY' if 'valley station' in ok else '')] = table(head, rows)
E = STO['episodes']
rows = []
for lab in ('watch', 'warning', 'watch or warning', 'advisory'):
    for era, v in E[lab].items():
        rows.append([lab, era, v['episodes'], v['with_1in'], v['with_5in'], v['under_1in'], v['with_shot_storm'] if '2006' not in era else '-', v['low_text'], v['low_text_with_1in'], v['low_text_with_5in'], v['low_text_with_shot'] if '2006' not in era else '-'])
T['EPIS'] = table(['Product', 'Era', 'Episodes', '1 in+ on the floor', '5 in+', 'Under 1 in', 'With a shot storm', 'Text at or under 4,500 ft', '... of them 1 in+', '... 5 in+', '... shot storm'], rows)
rows = [[f"{int(wy) - 1}-{wy[2:]}", v['episodes'], v['under_1in'], v['under_5in'], '' if v['no_shot'] is None else v['no_shot']] for wy, v in E['watch_per_winter'].items()]
T['WATCHFA'] = table(['Winter', 'Watch episodes', 'Under 1 in on the valley floor', 'Under 5 in', 'No shot storm (camera, 2009 on)'], rows)

# ---- Q3
TI = STO['timing']
rows = []
for sname in ('all storms', 'storms of 5 in+', 'shot storms of 5 in+'):
    for sk, sn in SETS:
        d = TI.get(f'{sname}|{sk}')
        if not d: continue
        wl = d['watch_lead_h']
        rows.append([sname, sn, d['n'], d['watch_any'], d['watch_m1'], d['watch_m2'], d['watch_m3'], d['watch_m4'], f"{d['ww_m2']} / {d['ww_m3']}", f"{d['low_m2']} / {d['low_m3']}",
                     f"{wl['median']:.0f} ({wl['q25']:.0f} to {wl['q75']:.0f})" if wl else '', f"{d['watch_main_m2']} / {d['watch_main_m3']}"])
T['TIMING'] = table(['Storms', 'Era', 'n', 'Watch ever', 'Watch out 1 morning before the snow (too late)', '2 mornings (last workable)', '3 mornings', '4 mornings', 'Watch or warning out: 2 / 3 mornings', 'With a text at or under 4,500 ft: 2 / 3 mornings',
                     'Watch lead h: median (quartiles)', 'Measured to the first 3 in+ day: 2 / 3 mornings'], rows)
rows = []
def dd(x): return '-' if x is None else x
for c in STO['vs_ensemble']:
    s = next(r for r in S if r['sid'] == c['sid'])
    rows.append([c['sid'], d8(c['first_report']), f"{c['valley_in']:.1f} / {c['hetch_in']:.1f}", yn(c['shot']), 'strong' if c['covA'] else ('6 in 10' if c['covB'] else (c['cat'] or '')),
                 dd(c['watch_days']), dd(c['ww_days']), dd(c['ens5_days']), dd(c['ens6_days']), dd(c['ens9_days']), f"{len(c['fly5'] or [])} / {len(c['fly6'] or [])} / {len(c['fly9'] or [])}", dd(c['ww_min_elev'])])
T['VSENS'] = table(['Storm', 'First snow report', 'Valley / Hetch Hetchy in', 'Shot', 'Flown by, or why not', 'Watch first out (mornings before the snow)', 'Watch or warning', 'Count first at 5 in 10', '6 in 10', '9 in 10', 'Mornings the count AND the timing worked: 5 / 6 / 9 in 10', 'Lowest height in the text ft'], rows)
T['VSENS_SUM'] = json.dumps(STO['vs_ensemble_summary'])

# ---- Q4
rows = []
for r in CNF['mornings']:
    st = r['nws']; f = r['trip']
    w = [x for x in st['watch'] if not x['started']]; ew = [x for x in st['warning'] if not x['started']]
    hh = lambda x: ('%.0f h' % x) if x >= 3 else ('%.1f h' % x)
    prod = ('watch, sent %s before' % hh(w[0]['hours_out'])) if w else (('early warning, sent %s before' % hh(ew[0]['hours_out'])) if ew else 'none')
    pk = ''
    if r.get('park_ahead'): pk = f"out {r['park_hours_out']:.0f} h, " + (f"{r['park_low']} ft" if r['park_low'] else 'no height') if r['park_hours_out'] >= 1 else f"out {r['park_hours_out'] * 60:.0f} min, " + (f"{r['park_low']} ft" if r['park_low'] else 'no height')
    elif r['morning'] >= '2021-10-01': pk = 'none'
    rows.append([d8(r['morning']), r['count'], r['role'], prod, dd(r['low_text']), pk, dd(r['afd_sl']), yn(r['afd_big']),
                 f['out'] if f else 'not graded', (yn(f['park_open_prize']) if f else ''), (f"{len(f['camera_yes'])} of {f['camera_seen']}" if f else '')])
T['CONFIRM'] = table(['Decision morning', 'Count', 'Trip', 'Valley-zone watch at 4 AM Pacific', 'Lowest height in its text ft', 'Park zone CAZ323 (2022 on)', 'Discussion: lowest snow level named ft', 'Discussion: heavy-snow words', 'Outcome on paper', 'Prize with the park open', 'Camera shot mornings / days seen'], rows)
rows = []
for g, d in CNF['separation'].items():
    for name in ('a watch out (hazard not started)', 'a watch / early warning for the valley OR the park zone', 'watch / warning text names a height <= 4,500 ft', 'discussion names a snow level <= 4,500 ft', 'discussion uses heavy-snow / winter-storm words', 'discussion names Yosemite Valley / valley floor with snow'):
        v = d[name]
        rows.append([g, name, f"{v['yes']['n']}: {v['yes']['prize']} / {v['yes']['park_open']} / {v['yes']['camera']}", f"{v['no']['n']}: {v['no']['prize']} / {v['no']['park_open']} / {v['no']['camera']}"])
T['SEP'] = table(['Trips', 'NWS statement on the decision morning', 'Yes: trips: strict prize / park open / camera shot', 'No: trips: strict prize / park open / camera shot'], rows)

# ---- Q5
rows = []
for name, r in CMB['variants'].items():
    t = r['tally']; F = r['trips']
    rows.append([name, t['trips'], t['prize'], dd(t['park_open']), f"{t['camera_shot']} / {t['camera_no']} / {t['camera_unseen']}", t['nothing'], t['in_first'], t['days'],
                 sum(f['new_vs_A0'] for f in F), sum(f['new_vs_B'] for f in F), len(r['a0_lost']) if '2009-2016' not in name else '-', f"{len(r['missed_covered'])} ({len(r['missed_covered_with_shot'])})" + (' ' + ', '.join(r['missed_covered']) if r['missed_covered'] else ''),
                 'under 10 trips' if t['trips'] < 10 else ''])
T['VARIANTS'] = table(['Variant', 'Trips', 'Strict prize', 'Park open', 'Camera: shot / none / cannot say', 'Nothing', 'In first', 'Days on site', 'Trips on storms A0 did not fly', 'on storms B did not fly', 'A0 storms lost', 'Missed storms of 5 in+ covered (with a shot morning inside)', 'Note'], rows)
keyB = {f['decided'] for f in TR0['B']}; keyA = {f['decided'] for f in TR0['A0']}
def added(names):
    rows = []; seen = set()
    for name in names:
        full = next(k for k in CMB['variants'] if k.split()[0] == name)
        for f in sorted(CMB['variants'][full]['trips'], key=lambda f: f['decided']):
            if not f['new_vs_B']: continue
            cam = f"{len(f['camera_yes'])} of {f['camera_seen']}" + (' (cannot say)' if not f['camera_yes'] and f['camera_seen'] * 2 < f['days_on_site'] else '')
            rows.append([name, d8(f['decided']), d5(f['fly']), f"{d5(f['stay_from'])} to {d5(f['stay_to'])}", f"{f['share']:.2f}" if f['share'] < 1 or name[0] != 'W' else '-',
                         ', '.join(f"{s} ({a:.0f} / {b:.0f} in)" for s, (a, b) in zip(f['storms'], f['storm_in'])) or 'no storm in the table', f['out'], dd(None if f['park_open_prize'] is None else yn(f['park_open_prize'])), cam, yn(f['in_first'])])
    return table(['Variant', 'Decided', 'Fly', 'Stay', 'Count', 'Storm (valley / Hetch Hetchy)', 'Outcome on paper', 'Prize with the park open', 'Camera shot mornings / days seen', 'In before the snow'], rows)
T['ADDED_ENS'] = added(['E5', 'S5w', 'C5pA', 'S5d', 'T6w', 'T5wl', 'T5wl12'])
T['ADDED_WATCH'] = added(['WAl', 'WAl4', 'WAp', 'WAl12'])
T['ADDED_EARLY'] = added(['WA']) if False else ''
rows = []
vs = {c['sid']: c for c in STO['vs_ensemble']}
for m in CMB['missed_storms']:
    s = next(r for r in S if r['sid'] == m['sid'])
    mm = {x['days_before']: x for x in m['mornings']}
    def cell(k):
        x = mm[k]
        nws = ('watch' if x['watch'] else ('early warning' if x['warning'] else 'no watch')) + (f" {x['low']} ft" if x['low'] else '')
        if x.get('park_zone'): nws += '; park zone ' + (f"{x['park_low']} ft" if x['park_low'] else 'product, no height')
        return f"{x['count'] or '-'} {x['level'] or ''}; {nws}; discussion {x['afd_snow_level'] or 'no level'}"
    cov = [k.split()[0] for k, r in CMB['variants'].items() if m['sid'] in r['missed_covered'] and '2009-2016' not in k]
    rows.append([m['sid'], d8(m['first_report']), f"{m['valley_in']:.1f} / {m['hetch_in']:.1f}", yn(m['shot']), m['cat'], lead(s['watch_lead_h']) or 'none', cell(4), cell(3), cell(2), ', '.join(cov) or 'none'])
T['MISSED'] = table(['Storm', 'First snow report', 'Valley / Hetch Hetchy in', 'Shot', 'Why the rules did not fly', 'Watch lead h', '4 mornings before the snow: count; NWS; discussion snow level', '3 mornings before', '2 mornings before (last workable)', 'Variants whose stay covers it'], rows)

# ---- Q6
SU = AFD['share_by_morning']
rows = []
for name, d in SU.items():
    for f, lab in (('sl45', 'snow level at or under 4,500 ft'), ('big', 'heavy-snow / winter-storm words'), ('valley', 'names the valley floor with snow')):
        v = d[f]
        rows.append([name, lab] + [f"{v[str(k)][0]} of {v[str(k)][1]}" for k in (1, 2, 3, 4, 5, 6, 7)] + [f"{v['lead_ge']['2']} / {v['lead_ge']['3']} / {v['lead_ge']['4']}"])
T['AFDK'] = table(['Storms', 'Discussion flag', '1 morning before the snow', '2', '3', '4', '5', '6', '7', 'Unbroken run of 2+ / 3+ / 4+ mornings'], rows)
B3 = AFD['ordinary_mornings_no_storm_3d']; C = AFD['vs_ensemble_mornings']
rows = []
for f, lab in (('sl45', 'snow level at or under 4,500 ft'), ('sl50', 'snow level at or under 5,000 ft'), ('big', 'heavy-snow words'), ('sl45big', 'both'), ('valley', 'names the valley floor with snow'), ('any_snow', 'any sentence about snow')):
    v = B3[f]
    rows.append([lab, v['mornings'], f"{v['then_4_7']} ({v['then_4_7'] / v['mornings']:.0%})" if v['mornings'] else '', f"{v['then_4_7']} of {v['all_4_7']}"])
T['AFDBASE'] = table(['Flag on a quiet morning (no storm starting in the next 3 days)', 'Mornings', 'A 5 in+ storm starts 4-7 days later', 'Of all such storm-ahead mornings it catches'], rows)
T['AFDBASE_N'] = f"{B3['sl45']['quiet']} mornings, a 5 in+ storm starting 4-7 days later on {B3['sl45']['all_4_7']} ({B3['sl45']['all_4_7'] / B3['sl45']['quiet']:.1%})"
rows = []
for k, v in C.items():
    if not isinstance(v, dict): continue
    rows.append([k, v['mornings'], f"{v['then_4_7']} ({(v['then_4_7'] / v['mornings'] if v['mornings'] else 0):.0%})", f"{v['then_4_7']} of {C['storm_4_7']}"])
T['AFDVS'] = table(['Signal on a quiet morning, winters 2017-2026', 'Mornings', 'A 5 in+ storm starts 4-7 days later', 'Catches'], rows)
T['AFDVS_N'] = f"{C['mornings']} mornings, {C['storm_4_7']} with a 5 in+ storm starting 4-7 days later ({C['storm_4_7'] / C['mornings']:.1%})"

T['NVAR'] = str(len(CMB['variants']))
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import nwlib as _N
T['NPROD'] = f"{sum(len(e['products']) for e in _N.events()):,}"
tmpl = open(os.path.join(HERE, 'RESULTS.tmpl.md')).read()
missing = []
import re
def sub(m):
    k = m.group(1)
    if k not in T: missing.append(k); return m.group(0)
    return T[k]
out = re.sub(r'\{\{(\w+)\}\}', sub, tmpl)
open(os.path.join(HERE, 'RESULTS.md'), 'w').write(out)
print('RESULTS.md written,', len(out), 'characters; placeholders not filled:', missing)

# ---- cache listing
lines = []; tot = 0
for root, dirs, files in os.walk(os.path.join(HERE, 'cache')):
    for f in sorted(files):
        p = os.path.join(root, f); n = os.path.getsize(p); tot += n
        lines.append((os.path.relpath(p, HERE), n))
lines.sort()
with open(os.path.join(HERE, 'CACHE_LISTING.txt'), 'w') as fh:
    fh.write(f'# cache/ is not committed (.gitignore). {len(lines)} files, {tot / 1e6:.1f} MB. Rebuild with f1_fetch_events.py and f2_fetch_afd.py (about 25 minutes, one request at a time).\n')
    fh.write('# cache/events/<year>_<phenomenon>_<significance>_<number>.json  one VTEC event from https://mesonet.agron.iastate.edu/json/vtec_event.py\n')
    fh.write('# cache/afd/<yyyy>-<mm>.txt  every AFDHNX of the month from https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py\n')
    fh.write('# cache/live/*.json  api.weather.gov as read on 24 Dec 2026 20:00 UTC (question 7)\n')
    by = collections.Counter(); sz = collections.Counter()
    for p, n in lines:
        d = os.path.dirname(p); by[d] += 1; sz[d] += n
    for d in sorted(by): fh.write(f'{d}: {by[d]} files, {sz[d] / 1e6:.2f} MB\n')
    fh.write('\n')
    for p, n in lines: fh.write(f'{n:>9}  {p}\n')
print('CACHE_LISTING.txt:', len(lines), 'files', round(tot / 1e6, 1), 'MB')
