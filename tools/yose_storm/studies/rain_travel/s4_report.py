#!/usr/bin/env python3
"""Step 4: build the tables of RESULTS.md from results_variants.json, results_storms.json and results_travel_days.json.
RESULTS.md = RESULTS.head.md (hand-written reading) + every table, generated here + RESULTS.tail.md (hand-written: cameras, roads, what would make it unsafe, limits, what looked wrong, files)."""
import json, os, collections, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(HERE, 'results_variants.json')))
RUNS = J['runs']
ST = json.load(open(os.path.join(HERE, 'results_storms.json')))
TD = json.load(open(os.path.join(HERE, 'results_travel_days.json')))
ORDER = ['P', 'V1', 'V2', 'P|V1', 'P|V2', 'V1t', 'V2t', 'P|V1t', 'P|V2t', 'V1r', 'V2r', 'P|V1r', 'P|V2r', 'V3', 'V3r', 'P3', 'P>V3', 'P>P3', 'P|V1>V3', 'P|V1r>V3r']
NAME = {'P': 'Stored rule', 'V1': 'V1 alone', 'V2': 'V2 alone', 'P|V1': 'Stored OR V1', 'P|V2': 'Stored OR V2',
        'V1t': 'V1t alone (added after)', 'V2t': 'V2t alone (added after)', 'P|V1t': 'Stored OR V1t (added after)', 'P|V2t': 'Stored OR V2t (added after)',
        'V1r': 'V1r alone (rain only)', 'V2r': 'V2r alone (rain only)', 'P|V1r': 'Stored OR V1r', 'P|V2r': 'Stored OR V2r',
        'V3': 'V3 alone (fly today)', 'V3r': 'V3r alone (fly today, rain only)', 'P3': 'Earlier fly-today reading alone',
        'P>V3': 'Stored, then V3 fly-today', 'P>P3': 'Stored, then the earlier fly-today', 'P|V1>V3': 'Stored OR V1, then V3', 'P|V1r>V3r': 'Stored OR V1r, then V3r'}
def d(s): return dt.date.fromisoformat(s)
def dm(s): x = d(s); return f'{x.day} {x.strftime("%b %Y")}'
def dms(s): x = d(s); return f'{x.day} {x.strftime("%b")}'
def n(x, unit=''): return '?' if x is None else f'{x:g}{unit}'

def gate(t):
    """in before the first real snow, on the station reports (rtlib.floor_first). None = the report is missing"""
    return t['truth']['in_before_real_snow']
def disp(pol): return pol.replace('|', ' or ').replace('>', ' then ')
def wasted(t):
    w = t['wasted_by']; return ' / '.join(str(w.get(k, 0)) for k in ('nothing', 'snow no view', 'part')) + (f" (+{w['day off']} day off)" if w.get('day off') else '')

def summary(g, sh):
    other = 'R5' if g == 'big' else None
    L = []
    hdr = ['Variant', 'Trips', 'Prize on paper', 'Park open', 'Wasted: nothing / snow no view / part', 'Days on site a trip', 'In before the real snow (reports)', '1 in+ travel morning to next morning', 'Any snow then', '1 in+ in the 24 h before',
           'Park shut on the travel day', 'New vs strong (prizes)', 'New vs B (prizes)', 'Stored trips lost', ('2017-21' if g == 'big' else '2000-09') + ' prize/trips', ('2022-26' if g == 'big' else '2010-19') + ' prize/trips', 'Cameras: trips with a shot morning / trips with any graded day']
    if other: hdr += ['5-version set: trips / prize / nothing', '5-version set: 1 in+ on the travel day; in the 24 h before']
    hdr += ['Note']
    L.append('| ' + ' | '.join(hdr) + ' |'); L.append('|' + '---|' * len(hdr))
    for pol in ORDER:
        r = RUNS[f'{g}|{sh}|3-8|{pol}']; t = r['tally']; tr = r['trips']
        gk = [gate(x) for x in tr]; unk = sum(x is None for x in gk)
        cam_g = sum(x['camera']['graded'] > 0 for x in tr)
        row = [f"**{disp(pol)}**: {NAME[pol]}", t['trips'], t['prize'], t['open'] if g == 'big' else f"{t['open']} (no closure list before 2011)", wasted(t), t['days_per_trip'],
               f"{sum(bool(x) for x in gk)} of {t['trips']}" + (f' ({unk} unknown)' if unk else ''), t['snow_on_travel_day_1in'], t['snow_on_travel_day_any'], t['snow_before_travel_morning_1in'],
               t['park_closed_on_travel_day'], f"{r['new_vs_strong']} ({r['new_vs_strong_prize']})", f"{r['new_vs_B']} ({r['new_vs_B_prize']})", len(r['lost_vs_stored_same_bar']), r['first_half'], r['second_half'], f"{t['camera_shot']} / {cam_g}"]
        if other:
            o = RUNS[f'{other}|{sh}|3-8|{pol}']['tally']
            row += [f"{o['trips']} / {o['prize']} / {o['wasted_by'].get('nothing', 0)}", f"{o['snow_on_travel_day_1in']}; {o['snow_before_travel_morning_1in']}"]
        notes = []
        if t['trips'] < 10: notes.append('under 10 trips')
        if r['ungraded']: notes.append(f"{len(r['ungraded'])} ungraded")
        if t['fly_today']: notes.append(f"{t['fly_today']} fly-today")
        row.append('; '.join(notes))
        L.append('| ' + ' | '.join(str(x) for x in row) + ' |')
    return '\n'.join(L)

def fc_txt(t):
    f = t['forecast']
    s = f"**{f['travel_day_kind']}**: {round(100 * (f['share_any_snow'] or 0))}% of versions with any snow, {round(100 * (f['share_1in'] or 0))}% with 1 in+; middle version {n(f['median_snow_in'])} in"
    if f['median_water_mm'] is not None and f['median_water_mm'] >= 1: s += f" on {n(f['median_water_mm'])} mm of water" + (f" at {f['median_850_temp_c']:+g} C" if f['median_850_temp_c'] is not None else '')
    s += f". Today..+3: {', '.join(f['kinds'])}"
    return s
def truth_txt(t):
    tr = t['truth']
    w = tr['val_water_on_mm'] if tr['val_water_on_mm'] is not None else tr['het_water_on_mm']
    wsrc = 'valley' if tr['val_water_on_mm'] is not None else 'Hetch Hetchy (valley report missing)'
    s = f"floor snow {n(tr['snow_on_in'])} in (valley {n(tr['val_snow_on_in'])}, Hetch Hetchy {n(tr['het_snow_on_in'])}); water {n(w)} mm at {wsrc}"
    if tr['val_tmax_on_c'] is not None: s += f", valley high {tr['val_tmax_on_c']:g} C"
    s += f"; 24 h before: {n(tr['snow_before_in'])} in"
    if tr['val_depth_morning_in']: s += f"; {tr['val_depth_morning_in']:g} in on the ground"
    if tr['era_mm_08_20'] is not None: s += f". Reanalysis: {tr['era_mm_08_20']:g} mm 8 AM-8 PM, {tr['era_mm_20_32']:g} mm 8 PM-8 AM"
    return s
def road_txt(t):
    rd = t['road']; out = []
    if rd['park_closed_on_travel_day']: out.append('**PARK / VALLEY SHUT ON THE TRAVEL DAY: could not have got in**')
    if rd['park_closed_days']: out.append(f"closed on {len(rd['park_closed_days'])} of his days ({dms(rd['park_closed_days'][0])} to {dms(rd['park_closed_days'][-1])})")
    for x in rd['full_list_rows']:
        out.append(f"{dms(x['frm'])}-{dms(x['to'])}: {x['what'][:200].strip()}" + ('...' if len(x['what']) > 200 else '') + (' [covers the travel day]' if x['on_travel_day'] else ''))
    if not out: out.append('no closure on either list')
    if t['prize_days']: out.append('prize day reachable' if rd['prize_with_park_open'] else '**no prize day with the park open**')
    return '; '.join(out)
def cam_txt(t):
    c = t['camera']
    if c['graded'] == 0: return f"no day of the stay is in the camera file ({c['days']} days)"
    s = ('shot morning: ' + ', '.join(dms(x) for x in c['yes'])) if c['yes'] else 'no shot morning'
    if c['near']: s += '; near: ' + ', '.join(dms(x) for x in c['near'])
    if c['missing']: s += f"; not in the file: " + ', '.join(dms(x) for x in c['missing'])
    return s

def new_trips(g, picks, which, travel=None):
    """distinct trips, across the listed (bar, policy) runs, whose timing is not the stored one and that are new by `which`"""
    seen = {}
    for sh, pol in picks:
        for t in RUNS[f'{g}|{sh}|3-8|{pol}']['trips']:
            if t['by'] == 'P' or not t[which] or (travel and t['travel'] != travel): continue
            k = (t['decided'], t['fly'])
            e = seen.setdefault(k, dict(t=t, pols=[], alt=[]))
            tag = f"{disp(pol)} at {'9' if sh == 0.9 else '6'} in 10" if g == 'big' else f"{disp(pol)} at {'5 of 5' if sh == 0.9 else '3 of 5'}"
            e['pols'].append(tag)
            if (t['stay_to'], t['out']) != (e['t']['stay_to'], e['t']['out']): e['alt'].append(f"{tag}: stay to {dms(t['stay_to'])}, {t['days_on_site']} days, {t['out']}")
            e['t'] = e['t'] if e['t']['days_on_site'] <= t['days_on_site'] else t
    return [seen[k] for k in sorted(seen)]
def trip_table(g, picks, which, travel=None):
    hdr = ['Decision morning', 'Count', 'Fires in', 'Fly', 'Forecast for the travel day (decision morning)', 'What came, travel morning to next morning', 'Stay', 'Outcome (strict prize days)', 'Did the stored 6 in 10 rule (B) fly this storm?', 'Cameras', 'Park and roads']
    L = ['| ' + ' | '.join(hdr) + ' |', '|' + '---|' * len(hdr)]
    for e in new_trips(g, picks, which, travel):
        t = e['t']
        stay = f"{dms(t['stay_from'])} to {dms(t['stay_to'])}, {t['days_on_site']} days (aimed clear day {dms(t['aimed_clear_day'])}" + (f", stretched to {dms(t['final_clear_day'])} by {t['merged']} later call(s)" if t['merged'] else '') + ')'
        if e['alt']: stay += '. Other runs: ' + '; '.join(sorted(set(e['alt'])))
        out = f"**{t['out']}**" + (' ' + ', '.join(dms(x) for x in t['prize_days']) if t['prize_days'] else '')
        L.append('| ' + ' | '.join([f"{dm(t['decided'])} ({t['src']})", f"{t['count']} ({round(100 * t['share'])}%)", ', '.join(e['pols']), f"{dms(t['fly'])} ({t['travel']})", fc_txt(t), truth_txt(t), stay, out,
                                    'no: a new storm' if t['new_vs_B'] else 'yes, on its own morning', cam_txt(t), road_txt(t)]) + ' |')
    return '\n'.join(L)

def safety_table():
    stored = {g: {(t['decided'], t['fly']) for sh in (0.9, 0.6) for t in RUNS[f'{g}|{sh}|3-8|P']['trips']} for g in ('big', 'R5')}
    seen = {}
    for key, r in RUNS.items():
        g, sh, win, pol = key.split('|', 3)
        if win != '3-8': continue
        for t in r['trips']:
            tr = t['truth']
            if not ((tr['snow_on_in'] or 0) >= 0.1 or tr['real_snow_before_travel_morning'] or tr['snow_on_in'] is None): continue
            k = (g, t['decided'], t['fly'])
            e = seen.setdefault(k, dict(t=t, pols=set(), bars=set()))
            e['pols'].add(t['by']); e['bars'].add(sh)
    hdr = ['Set', 'Decision morning (count)', 'Fly', 'Timing; bars it fires at', 'Forecast for the travel day', 'Floor snow in the 24 h before', 'Floor snow, travel morning to next morning (valley / Hetch Hetchy)', 'Reanalysis water 8 AM-8 PM / 8 PM-8 AM', 'Reading', 'Outcome']
    L = ['| ' + ' | '.join(hdr) + ' |', '|' + '---|' * len(hdr)]
    cnt = {g: collections.Counter() for g in ('big', 'R5')}
    for k in sorted(seen):
        e = seen[k]; t = e['t']; tr = t['truth']; f = t['forecast']; is_stored = (k[1], k[2]) in stored[k[0]]
        on, bf = tr['snow_on_in'], tr['snow_before_in']; R_on = bool(tr['real_snow_on_travel_day']); R_bf = bool(tr['real_snow_before_travel_morning'])
        early = tr['era_mm_08_20'] is not None and tr['era_mm_08_20'] < 1.0
        if on is None: rd, cat = 'report missing: cannot be graded', 'ungraded'
        elif R_bf and R_on: rd, cat = '**NOT in first: storm under way, and real snow on the travel day**', 'not in first'
        elif R_bf: rd, cat = '**arrives on fresh snow: 1 in+ fell in the 24 h before** (under an inch on the day)', 'fresh snow before'
        elif R_on and early: rd, cat = 'real snow by the next morning, but the reanalysis has under 1 mm of water before 8 PM: probably fell after an evening arrival', 'overnight after arrival'
        elif R_on: rd, cat = '**NOT in first (probably): real snow, with water falling before 8 PM**', 'not in first'
        else: rd, cat = 'a dusting (under 1 in)', 'dusting'
        if not is_stored: cnt[k[0]][cat] += 1
        bars = ', '.join(('9 in 10' if b == '0.9' else '6 in 10') if k[0] == 'big' else ('5 of 5' if b == '0.9' else '3 of 5') for b in sorted(e['bars'], reverse=True))
        tim = 'the stored rule flies this trip' if is_stored else '/'.join(sorted(x for x in e['pols'] if x != 'P'))
        L.append('| ' + ' | '.join([k[0], f"{dm(t['decided'])} ({t['count']})", f"{dms(t['fly'])} ({t['travel']})", f"{tim}; {bars}",
                                    f"{f['travel_day_kind']}: {round(100 * (f['share_any_snow'] or 0))}% any snow, {round(100 * (f['share_1in'] or 0))}% 1 in+, middle {n(f['median_snow_in'])} in on {n(f['median_water_mm'])} mm" + (f" at {f['median_850_temp_c']:+g} C" if f['median_850_temp_c'] is not None else '') + f"; today {f['kinds'][0]}",
                                    n(bf, ' in'), f"{n(on, ' in')} ({n(tr['val_snow_on_in'])} / {n(tr['het_snow_on_in'])})", f"{n(tr['era_mm_08_20'])} / {n(tr['era_mm_20_32'])} mm", rd, t['out']]) + ' |')
    return '\n'.join(L), cnt

def storms_table():
    hdr = ['Storm (strict prize day)', 'Mornings on which a flight tomorrow still beats the real snow (V1 or V2 timing works): count', 'Mornings on which only a flight today does (V3): count', 'First morning at 6 in 10', 'First morning at 9 in 10', 'Stored timing ever workable at 6 in 10?']
    L = ['| ' + ' | '.join(hdr) + ' |', '|' + '---|' * len(hdr)]
    for name, v in ST.items():
        for ep in v.get('episodes', []):
            ms = [m for m in ep['mornings'] if m.get('count')]
            def lab(m): return f"{dms(m['morning'])} {m['count']} ({round(100 * m['share'])}%)"
            v12 = [lab(m) + (' [V2 only]' if 'V1' not in m['timing_ok'] else '') for m in ms if ('V1' in m['timing_ok'] or 'V2' in m['timing_ok'])]
            v3 = [lab(m) + f" (today {m['kinds'][0]})" for m in ms if 'V3' in m['timing_ok']]
            def first(bar):
                for m in ms:
                    if m['share'] + 1e-9 >= bar:
                        st = 'real snow ' + ('falling today' if m['real_snow_start'] == 0 else f"starts in {m['real_snow_start']} day(s)" if m['real_snow_start'] is not None else 'day not found')
                        return f"{lab(m)}: {st}; timing that works: {', '.join(m['timing_ok']) or 'none'}"
                return 'never'
            pok = [lab(m) for m in ms if 'P' in m['timing_ok'] and m['share'] + 1e-9 >= 0.6]
            L.append('| ' + ' | '.join([f"{name} ({', '.join(dms(x) for x in ep['prize_days'])})", '; '.join(v12) or 'none', '; '.join(v3) or 'none', first(0.6), first(0.9), '; '.join(pok) or 'no']) + ' |')
    return '\n'.join(L)

def lost_txt():
    L = []
    for g in ('big', 'R5'):
        for sh in (0.9, 0.6):
            for pol in ('V1', 'V2', 'V1t', 'V2t', 'V1r', 'V2r'):
                r = RUNS[f'{g}|{sh}|3-8|{pol}']
                if r['lost_vs_stored_same_bar']:
                    bar = ('9 in 10' if sh == 0.9 else '6 in 10') if g == 'big' else ('5 of 5' if sh == 0.9 else '3 of 5')
                    L.append(f"- {g}, {disp(pol)} alone at {bar}: loses {len(r['lost_vs_stored_same_bar'])}: " + '; '.join(f"{dm(t['decided'])} ({t['count']}, {t['out']})" for t in r['lost_vs_stored_same_bar']))
    return '\n'.join(L)

def window_txt():
    def k(t): return (t['decided'], t['fly'], t['final_clear_day'], t['out'], t['days_on_site'])
    def k2(t): return (t['decided'], t['fly'], t['out'])
    diff = []; counts_differ = []; other = []
    total = 0
    for key, r in RUNS.items():
        g, sh, win, pol = key.split('|', 3)
        if win != '3-8': continue
        total += 1
        r2 = RUNS[f'{g}|{sh}|2-8|{pol}']
        a = {k(t) for t in r['trips']}; b = {k(t) for t in r2['trips']}
        if a != b:
            diff.append(f"{g} {'9 in 10' if sh == '0.9' else '6 in 10'} {disp(pol)} ({len(a - b)})")
            if (r['tally']['trips'], r['tally']['prize']) != (r2['tally']['trips'], r2['tally']['prize']): counts_differ.append(key)
            if {k2(t) for t in r['trips']} != {k2(t) for t in r2['trips']}: other.append(f"{g} {sh} {disp(pol)}")
    txt = (f"{total - len(diff)} of the {total} runs (both sets, both bars, every variant) give exactly the same trips with the target day 2-8 days ahead. "
           f"In the other {len(diff)} the number of trips and of prizes is " + ('the same in every run' if not counts_differ else 'different in: ' + ', '.join(counts_differ)) +
           "; what changes is the aimed clear day, and with it the days on site, of a few trips"
           + ('' if not other else '; a decision morning or an outcome changes in: ' + ', '.join(other)) + ".\n\nRuns with such trips (number of trips affected): " + '; '.join(diff) + '.')
    return txt

def mornings_txt():
    L = ['| Set, bar, variant | Mornings the variant would fly and the stored timing would not | Forecast class of the travel day | 1 in+ on the travel day (to the next morning) | Any snow | Most | 1 in+ in the 24 h before |', '|---|---|---|---|---|---|---|']
    for key, v in TD['a'].items():
        g, sh, nm = key.split('|')
        bar = ('9 in 10' if sh == '0.9' else '6 in 10') if g == 'big' else ('5 of 5' if sh == '0.9' else '3 of 5')
        L.append(f"| {g}, {bar}, {nm} | {v['mornings']} ({v['graded']} graded) | {', '.join(f'{b} {a}' for a, b in v['by_class'].items())} | {v['with_1in_on_travel_day']} | {v['any_snow']} | {v['most_in']:.1f} in | {v['with_1in_in_24h_before']} |")
    return '\n'.join(L)
def dusting_txt():
    bins = ['colder than 0 C', '0 to +2 C', '+2 to +4 C', '+4 C or warmer', 'under 1 mm of water']
    L = ['| Forecast set | ' + ' | '.join(bins) + ' |', '|---|' + '---|' * len(bins)]
    for s in ('gefs', 'gefs11', 'reforecast', 'all'):
        L.append(f"| {s} | " + ' | '.join((f"{TD['b'][s][b]['with_1in']} of {TD['b'][s][b]['days']} (most {TD['b'][s][b]['most_in']:.1f} in)" if b in TD['b'][s] else '-') for b in bins) + ' |')
    return '\n'.join(L)

FLYTOM = [(sh, p) for sh in (0.9, 0.6) for p in ('V1', 'V2', 'P|V1', 'P|V2', 'V1t', 'V2t', 'V1r', 'V2r')]
FLYTOD = [(sh, p) for sh in (0.9, 0.6) for p in ('V3', 'V3r', 'P>V3', 'P|V1>V3')]
OLDTOD = [(sh, p) for sh in (0.9, 0.6) for p in ('P3', 'P>P3')]
saf, cnt = safety_table()
wtxt = window_txt()
out = []
out.append('## Summary table: big forecasts (American 21 versions Jan 2017 - Mar 2020, 31 versions Nov 2020 - Mar 2026; 9.6 winters), target day 3-8 days ahead\n')
out.append('### Bar 9 in 10 (the strong call)\n\n' + summary('big', 0.9))
out.append('\n### Bar 6 in 10 (B, the "possible" grade)\n\n' + summary('big', 0.6))
out.append('\n### Target day 2-8 days ahead instead of 3-8\n\n' + wtxt)
out.append('\n## The new trips, big forecasts\n')
out.append('### Fly TOMORROW on a wet travel day (V1, V2 and their t / r forms): trips the stored rule at the same bar does not fly\n')
out.append('At 9 in 10 (new against the strong rule):\n\n' + trip_table('big', [x for x in FLYTOM if x[0] == 0.9], 'new_vs_strong'))
out.append('\nAt 6 in 10 (new against B):\n\n' + trip_table('big', [x for x in FLYTOM if x[0] == 0.6], 'new_vs_B'))
out.append('\n### Fly TODAY (V3): trips the stored rule at the same bar does not fly\n')
out.append('At 9 in 10 (new against the strong rule):\n\n' + trip_table('big', [x for x in FLYTOD if x[0] == 0.9], 'new_vs_strong', 'today'))
out.append('\nAt 6 in 10 (new against B):\n\n' + trip_table('big', [x for x in FLYTOD if x[0] == 0.6], 'new_vs_B', 'today'))
out.append('\nFor comparison, the EARLIER fly-today reading (wet-day start tomorrow, today dry) in this harness, at 9 in 10 (new against the strong rule):\n\n' + trip_table('big', [x for x in OLDTOD if x[0] == 0.9], 'new_vs_strong'))
out.append('\n### Stored trips LOST when a variant replaces the stored timing (instead of being added to it)\n\n' + lost_txt())
out.append('\n## Safety table: every trip, any variant, either set, with snow around the travel day\n')
out.append('Listed: 0.1 in+ of floor snow from the travel morning to the next morning, or 1 in+ in the 24 h before, or the report missing. Station reports are read at 8 AM, so "travel morning to next morning" holds the travel day, the evening of arrival and that night together; the reanalysis columns (hourly water at the valley point, not rain or snow) are the only way to place it inside the day.\n\n' + saf)
out.append('\nDistinct trips of the new timings in this list (the stored rule\'s own trips left out; a trip is counted once whatever number of variants or bars fly it), by reading:\n\n' +
           '\n'.join(f"- {'big forecasts' if g == 'big' else '5-version set'}: " + ', '.join(f'{k} {v}' for k, v in sorted(cnt[g].items())) for g in ('big', 'R5')))
out.append('\n### The same question counted over mornings, not trips (`s3_travel_days.py`)\n\n' + mornings_txt())
out.append('\n### Added after looking (a lead, not a test): a forecast "dusting" day by how warm the forecast is\n\nDays with 1 in+ on the floor, of the days the forecast made the morning before classed as a dusting; split by the middle version\'s water-weighted 850 hPa temperature for that day. "all" adds the three sets; the 21-version and 5-version sets overlap in 2017-2019, so the days are not all separate.\n\n' + dusting_txt())
out.append('\n## The seven rain-led storms, morning by morning (`s2_storms.py`, `out_s2_storms.txt`)\n\n' + storms_table())
out.append('\n## The 5-version set (reforecast, winters 2000-2019, 20 winters), target day 3-8 days ahead\n')
out.append('### Bar 5 of 5 (stands in for 9 in 10)\n\n' + summary('R5', 0.9))
out.append('\n### Bar 3 of 5 (stands in for 6 in 10)\n\n' + summary('R5', 0.6))
out.append('\n### New trips on the 5-version set, fly tomorrow, at 5 of 5 (new against the stored 5 of 5 rule)\n\n' + trip_table('R5', [(0.9, p) for p in ('V1', 'V2', 'P|V1', 'P|V2', 'V1t', 'V2t', 'V1r', 'V2r')], 'new_vs_strong'))
out.append('\n### New trips on the 5-version set, fly today (V3), at 5 of 5\n\n' + trip_table('R5', [(0.9, p) for p in ('V3', 'V3r', 'P>V3', 'P|V1>V3')], 'new_vs_strong', 'today'))
head = os.path.join(HERE, 'RESULTS.head.md'); tail = os.path.join(HERE, 'RESULTS.tail.md')
if os.path.exists(head) and os.path.exists(tail):
    open(os.path.join(HERE, 'RESULTS.md'), 'w').write(open(head).read().rstrip() + '\n\n' + '\n'.join(out) + '\n\n' + open(tail).read())
    print('RESULTS.md written')
print('generated tables:', len('\n'.join(out).splitlines()), 'lines')
