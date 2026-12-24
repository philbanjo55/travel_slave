#!/usr/bin/env python3
"""The morning message on replayed and built mornings (message.py). Every case is built by running the live watcher
code on stored or built forecasts, then message.build(). Checks the things two drills showed can go wrong.
  python3 test_message.py [--dump DIR]     (exit 1 on any failure; --dump writes each case's JSON and message)"""
import sys, os, json, copy, re, datetime as dt
import test_synth_lib as H
from test_synth_lib import rows, host, check, watch
import message as M
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'rule.json'))); FX = json.load(open(os.path.join(HERE, 'studies/message_drill/nbm_fixture.json')))
G = H.stored('gefs'); E = H.stored('ecmwf'); fn = lambda X: (lambda d, cyc=0: X.get(d.strftime('%Y%m%d'), []))
S = dict(snow_days=(2, 3, 4), mm=30.0); Q = {}
def addnbm(o, nb):
    if nb is None: return o
    o['nbm'] = nb
    if 'error' not in nb:
        o['closure_risk']['nbm_largest_3day_floor_in'] = nb.get('largest_3day_floor_in')
        f5, f3 = nb.get('level_5in') == 'FLY', nb.get('level_3in') == 'FLY'; o['nbm_own_fly_tomorrow'] = bool(f5 or f3)
        if f5 or f3: o['nbm_own_fly_size'] = '5 in+' if f5 else '3 in+'
    return o
def stored(d, nb='fx', **kw):
    o, v, c = H.run(d, fn(G), fn(E), **kw); return addnbm(o, FX.get(d) if nb == 'fx' else nb)
def syn(d, gy, ey, kwg=S, kwe=S, ng=31, ne=50, nb=None, **kw):
    o, v, c = H.run(d, gefs=host({d: rows('gefs', [(gy, kwg), (ng - gy, Q)])}) if ng else None, ecmwf=host({d: rows('ecmwf', [(ey, kwe), (ne - ey, Q)], first=1)}) if ne else None, **kw)
    return addnbm(o, nb)
def row(o, why=None): return dict(read=o['read'], verdict=o['verdict'], long_spell_fires=(o.get('long_spell') or {}).get('fires'), nbm_own_fly_tomorrow=o.get('nbm_own_fly_tomorrow'), why=why if why is not None else (o.get('best') or {}).get('why'))
def mixed(layout, light_days, light_mm, warm, n_yes, n, first=0):
    out = []
    for k in range(n):
        if k < n_yes:
            P, T = H.member(layout, **S); P2, _ = H.member(layout, snow_days=light_days, mm=light_mm); P = {h: round(P[h] + P2[h], 2) for h in P}
            if warm: T = {h: (281.0 if h < 72 else x) for h, x in T.items()}
        else: P, T = H.member(layout)
        out += [(k + first, 'p', h, x) for h, x in P.items()] + [(k + first, 't', h, x) for h, x in T.items()]
    return out
AWAY = (dt.date(2026, 12, 27), dt.date(2027, 1, 4))
CASES = []
def case(name, o, rws=(), park='open', text='', away=AWAY): CASES.append((name, o, list(rws), park, text, away)); return o

oA = case('A_fly_2024-02-27', stored('2024-02-27'))
case('B_possible_halfread_2023-02-19', stored('2023-02-19'))
oC = case('C_late_flytoday_possible_2026-12-19', stored('2026-12-19'))
case('D_late_flytoday_strong_2022-12-07', stored('2022-12-07'))
case('E_late_dusting_2022-12-08', stored('2022-12-08'))
case('F_underway_2026-12-20', stored('2026-12-20'))
case('F2_underway_after_flytoday_2026-12-20', stored('2026-12-20'), [row(oC)])
oG = case('G_quiet_both_notes_2025-03-03', stored('2025-03-03'))
case('G2_quiet_notes_next_day_2025-03-04', stored('2025-03-04'), [row(oG)])
case('H_quiet_blend_2026-12-18', stored('2026-12-18'))
oI = case('I_quiet_2024-02-23', stored('2024-02-23'))
oJ = case('J_headsup_2025-03-07', stored('2025-03-07'))
case('O_headsup_moved_2025-03-08', stored('2025-03-08'), [row(oJ)])
LATER = dict(snow_days=(5, 6, 7), mm=30.0); LATER1 = dict(snow_days=(4, 5, 6), mm=30.0)
oN1 = case('N1_headsup_built_2027-01-10', syn('2027-01-10', 20, 30, kwg=LATER, kwe=LATER))
case('N2_headsup_no_change_2027-01-11', syn('2027-01-11', 20, 30, kwg=LATER1, kwe=LATER1), [row(oN1)])
case('P_headsup_faded_2024-02-23', copy.deepcopy(oI), [dict(read='2024-02-22', verdict='HEADS-UP', why=dict(source='gefs', storm_starts='2024-02-26', fly_on='2024-02-25', other_forecast={}))])
wA = oA['best']['why']
oK, v, c = H.run('2024-02-29', fn(G), fn(E), extra=['--earlier'], sql=lambda q: [dict(read='2024-02-27', level='FLY TOMORROW', why=wA)])
case('K_tracking_2024-02-29', addnbm(oK, FX['2024-02-29']), [dict(read='2024-02-28', verdict='TRACKING', why=None), row(oA)])
o, v, c = H.run('2024-02-27', None, fn(E)); case('L_american_missing_2024-02-27', addnbm(o, FX['2024-02-27']))
case('M_fly_late_season_2027-03-24', syn('2027-03-24', 29, 44, nb=dict(error='timed out')))
o = syn('2027-02-10', 30, 47, alerts=[dict(event='Winter Storm Warning', headline='Winter Storm Warning', ends='2027-02-14')])
case('Q_fly_park_closed_2027-02-10', o, park='closed', text='closed for a winter storm until at least noon Fri 12 Feb')
case('Q2_fly_park_unread_2027-02-10', copy.deepcopy(o), park='unread')
case('R_fly_while_away_2026-12-27', syn('2026-12-27', 30, 46))
case('R2_fly_before_away_stay_overlaps_2026-12-24', syn('2026-12-24', 30, 46))
case('S_season_over_2027-04-20', syn('2027-04-20', 0, 0))
case('U_fly_timing_conflict_2027-01-19', syn('2027-01-19', 29, 45, kwe=dict(snow_days=(1, 2, 3, 4), mm=30.0)))
o, v, c = H.run('2027-01-26', gefs=host({'2027-01-26': mixed('gefs', (0, 1), 6.0, True, 29, 31)}), ecmwf=host({'2027-01-26': mixed('ecmwf', (0, 1), 6.0, True, 40, 50, first=1)}))
case('V_late_rain_2027-01-26', o)
case('W_fly_short_american_2027-02-02', syn('2027-02-02', 25, 33, ng=26))
case('X_fly_european_only_2027-02-16', syn('2027-02-16', 12, 47))
case('Y_under_bar_2027-01-05', syn('2027-01-05', 16, 26))
case('Z_possible_after_headsup_2027-01-12', syn('2027-01-12', 21, 33), [dict(read='2027-01-11', verdict='HEADS-UP', why=dict(source='gefs', storm_starts='2027-01-14', fly_on='2027-01-13', other_forecast={}))])
case('ZA_quiet_european_missing_2027-01-08', syn('2027-01-08', 0, 0, ne=0))
case('ZB_quiet_american_missing_2027-01-08', syn('2027-01-08', 0, 0, ng=0))
case('ZC_tracking_park_closed_2024-02-29', copy.deepcopy(oK), [row(oA)], park='closed', text='closed until further notice; guests in the park may remain')

MSG = {}
for name, o, rws, park, text, away in CASES:
    m = M.build(o, rws, park, text, away); MSG[name] = m
    # every date in a message is "Wdy D Mon" and the weekday is right for a date near the case's own day
    base = dt.date.fromisoformat(o['read']); bad = []
    for wd, dd, mon in re.findall(r'\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b', m['message']):
        ok_ = False
        for yr in (base.year - 1, base.year, base.year + 1):
            try: x = dt.datetime.strptime(f'{dd} {mon} {yr}', '%d %b %Y').date()
            except ValueError: continue
            if abs((x - base).days) <= 60 and x.strftime('%a') == wd: ok_ = True
        if not ok_: bad.append(f'{wd} {dd} {mon}')
    check(f'{name}: every weekday matches its date', not bad, bad)
    check(f'{name}: no unfilled field, no None, no doubled prefix', not re.search(r'None|\{|\}|<|>|Storm watch: Storm watch', m['message'] + m['subject']), m['message'][:80])
t = lambda n: MSG[n]['message']; first = lambda n: t(n).split('\n')[0]
check('A: a fly call leads with the verdict and the action is in the first four lines', first('A_fly_2024-02-27').startswith('Storm watch: FLY TOMORROW (Wed 28 Feb).') and 'Do now:' in '\n'.join(t('A_fly_2024-02-27').split('\n')[:4]))
check('A: right at the bar is said in words, and the odds and Highway 140 lines are there', 'right at the bar of 28' in t('A_fly_2024-02-27') and 'Odds: about 8 in 10' in t('A_fly_2024-02-27') and 'Highway 140' in t('A_fly_2024-02-27'))
check('A: no March-bookings line outside Jan-Feb 2027', 'March bookings' not in t('A_fly_2024-02-27'))
check('L: the same morning with the American forecast missing says it could be a fly call, and the subject carries both', 'this could be a fly call' in t('L_american_missing_2024-02-27') and 'half a read' in MSG['L_american_missing_2024-02-27']['subject'] and 'possible storm' in MSG['L_american_missing_2024-02-27']['subject'])
check('B: European missing on a possible: no "could be a fly call", no "not an all-clear"', 'could be a fly call' not in t('B_possible_halfread_2023-02-19') and 'all-clear' not in t('B_possible_halfread_2023-02-19') and 'read in full' in t('B_possible_halfread_2023-02-19'))
check('C: fly-today says "not a call" in its first line and "expect less" for a possible-grade bet', 'An option, not a call' in first('C_late_flytoday_possible_2026-12-19') and 'Expect less' in t('C_late_flytoday_possible_2026-12-19') and '32 of 50 European' in t('C_late_flytoday_possible_2026-12-19'))
check('C: the blend at 4.6 in prints 4.6 and reads lower', 'about 4.6 in' in t('C_late_flytoday_possible_2026-12-19') and 'It reads lower' in t('C_late_flytoday_possible_2026-12-19'))
check('D: strong fly-today gives the real count, not "9 in 10"', '31 of 31 American versions, as strong as a fly call' in t('D_late_flytoday_strong_2022-12-07') and 'Expect less' not in t('D_late_flytoday_strong_2022-12-07'))
check('E: late by a dusting names the real snow day and keeps "not a call" and the thin record', 'only by a dusting. The real snow starts Sat 10 Dec' in t('E_late_dusting_2022-12-08') and 'not a call' in first('E_late_dusting_2022-12-08') and 'Odds: thin' in t('E_late_dusting_2022-12-08'))
check('F: storm under way names the forecast, no email', '47 of 50 European versions' in t('F_underway_2026-12-20') and MSG['F_underway_2026-12-20']['email'] is False)
check('F2: the day after a fly-today option, the under-way message tells a traveller where to aim', 'If you travelled on the earlier option' in t('F2_underway_after_flytoday_2026-12-20') and MSG['F2_underway_after_flytoday_2026-12-20']['email'])
check('G: the quiet-day note keeps its last line (flying tomorrow, not a call)', 'Going on this would mean flying tomorrow (Tue 4 Mar)' in t('G_quiet_both_notes_2025-03-03') and 'not a call' in t('G_quiet_both_notes_2025-03-03'))
check('G2: the morning after a note, a quiet line says the note has run its course', MSG['G2_quiet_notes_next_day_2025-03-04']['kind'] != 'quiet' or "Yesterday's note has run its course" in t('G2_quiet_notes_next_day_2025-03-04'), t('G2_quiet_notes_next_day_2025-03-04'))
check('H: last Friday reads as a blend note with the 3 in+ record, not 6 in 10', 'a bit over half the time' in t('H_quiet_blend_2026-12-18') and '6 times in 10' not in t('H_quiet_blend_2026-12-18'))
check('I: a quiet day is exactly the quiet line, no email', t('I_quiet_2024-02-23') == 'No storm worth chasing in the forecast. (Both forecasts read.)' and MSG['I_quiet_2024-02-23']['email'] is False)
j = t('J_headsup_2025-03-07')
check('J: the heads-up books the earlier forecast\'s fly day and gives THAT flight\'s decision morning', 'to fly Sun 9 Mar' in j and 'morning of Sat 8 Mar' in j and 'book a flight to Fresno for Sun 9 Mar' in j and 'Tue 11 Mar' not in j, j[:300])
check('O: the next day the same storm with a new fly day is an update that says what moved', MSG['O_headsup_moved_2025-03-08']['kind'] == 'heads_up_moved' and 'has moved to Mon 10 Mar (it was Sun 9 Mar)' in t('O_headsup_moved_2025-03-08') and MSG['O_headsup_moved_2025-03-08']['email'], t('O_headsup_moved_2025-03-08')[:200])
check('N1: a built heads-up days ahead', MSG['N1_headsup_built_2027-01-10']['kind'] == 'heads_up', (MSG['N1_headsup_built_2027-01-10']['kind'], first('N1_headsup_built_2027-01-10')))
check('N2: the same heads-up a day later is one "No change" line with its dates, no email', MSG['N2_headsup_no_change_2027-01-11']['kind'] == 'heads_up_no_change' and t('N2_headsup_no_change_2027-01-11').count('\n') == 0 and MSG['N2_headsup_no_change_2027-01-11']['email'] is False, t('N2_headsup_no_change_2027-01-11')[:200])
check('P: a faded heads-up says so once and is emailed', t('P_headsup_faded_2024-02-23').startswith('The heads-up for snow starting Mon 26 Feb has faded') and MSG['P_headsup_faded_2024-02-23']['email'])
k = t('K_tracking_2024-02-29')
check('K: tracking never says late; aims at a day; keeps the room; no El Portal advice once inside', k.startswith('Storm watch: on track.') and 'Aim at Mon 4 Mar' in k and 'Keep the room through Mon 4 Mar' in k and 'El Portal' not in k and 'front desk' in k, k[:200])
q = t('Q_fly_park_closed_2027-02-10')
check('Q: park closed: verdict first, then the closure and what it means; no bare "Do now"', q.split('\n')[0].startswith('Storm watch: FLY TOMORROW') and q.split('\n')[1].startswith('The park is closed right now') and 'Do now:' not in q and 'If the park reopens before the snow' in q and 'not the valley room' in q and 'park closed' in MSG['Q_fly_park_closed_2027-02-10']['subject'])
check('Q: closure risk HIGH names the warning in under 25 words before the fallback', 'Closure risk HIGH: Weather Service Winter Storm Warning; 3-day snow about' in q)
check('Q2: park page unread on a fly call says to check it', 'could not read the park' in t('Q2_fly_park_unread_2027-02-10'))
check('R: a call whose fly day is in the away period is one line, no email', MSG['R_fly_while_away_2026-12-27']['kind'] == 'away' and MSG['R_fly_while_away_2026-12-27']['email'] is False and t('R_fly_while_away_2026-12-27').count('\n') == 0)
check('R2: a call whose STAY runs into the away period is the away line too', MSG['R2_fly_before_away_stay_overlaps_2026-12-24']['kind'] == 'away')
check('S: after the season the quiet line carries the switch-off line, no email', 'season is over' in t('S_season_over_2027-04-20') and MSG['S_season_over_2027-04-20']['email'] is False)
u = t('U_fly_timing_conflict_2027-01-19')
check('U: a timing conflict names the forecast, its count, the day and the action (fly today)', 'Warning: the European forecast (45 of 50) starts the snow tomorrow (Wed 20 Jan), your travel day. To be sure of being in before it, fly today.' in u, u[:300])
check('V: late by rain says rain never came with an inch, keeps the counts and "not a call"', 'only by rain' in first('V_late_rain_2027-01-26') and 'never came with an inch' in t('V_late_rain_2027-01-26') and 'American versions' in t('V_late_rain_2027-01-26') and 'not a call' in first('V_late_rain_2027-01-26'))
w = t('W_fly_short_american_2027-02-02')
check('W: a fly call on a short run says the count could fall under the bar, never "could be a fly call"', 'this could be a fly call' not in w and 'under the fly bar' in w and 'before you pay for the room' in w, w[:300])
x = t('X_fly_european_only_2027-02-16')
check('X: a European-only fly call is written as a possible: no "Do now", no "8 in 10"', 'European forecast alone' in first('X_fly_european_only_2027-02-16') and 'Do now:' not in x and '8 in 10' not in x and 'If you go:' in x and 'Odds: unknown' in x, x[:200])
check('Y: under the bar is a quiet line', MSG['Y_under_bar_2027-01-05']['kind'] == 'quiet')
check('Z: a possible after a heads-up says to keep the flight one more day', 'keep the flight and car one more day' in t('Z_possible_after_headsup_2027-01-12'))
check('ZA: quiet with the European missing: said, but not "not an all-clear", no email', 'Half a read: the European forecast could not be read' in t('ZA_quiet_european_missing_2027-01-08') and 'all-clear' not in t('ZA_quiet_european_missing_2027-01-08') and MSG['ZA_quiet_european_missing_2027-01-08']['email'] is False)
check('ZB: quiet with the American missing: "not an all-clear", emailed', 'This is not an all-clear' in t('ZB_quiet_american_missing_2027-01-08') and MSG['ZB_quiet_american_missing_2027-01-08']['email'])
check('ZC: tracking with the park closed tells a guest to ask the front desk', 'If you are inside, ask the front desk' in t('ZC_tracking_park_closed_2024-02-29'))
words = {n: len(m['message'].split()) for n, m in MSG.items()}
check('no message is over 250 words', max(words.values()) <= 250, {n: w_ for n, w_ in words.items() if w_ > 250})
check('a plain fly call (no half-read, park open) is 215 words or fewer', all(w_ <= 215 for n, w_ in words.items() if MSG[n]['kind'] == 'fly' and '[' not in MSG[n]['subject']), {n: w_ for n, w_ in words.items() if MSG[n]['kind'] == 'fly'})
if '--dump' in sys.argv:
    d = sys.argv[sys.argv.index('--dump') + 1]; os.makedirs(d + '/cases', exist_ok=True); os.makedirs(d + '/messages', exist_ok=True)
    for name, o, rws, park, text, away in CASES:
        o2 = {k: v for k, v in o.items() if k not in ('days', 'wet_day_share_by_date', 'legend', 'nws_note', 'nbm_note')}
        json.dump(dict(case=name, today=o['read'], earlier_rows=rws, park=park, park_text=text, away=[str(away[0]), str(away[1])], out=o2), open(f'{d}/cases/{name}.json', 'w'), indent=1)
        m = MSG[name]; open(f'{d}/messages/{name}.txt', 'w').write(m['message'] + f"\n---\nkind: {m['kind']} | email: {'yes' if m['email'] else 'no'} | subject: {m['subject']} | words: {words[name]}\n")
print(f"{len(H.RESULTS)} checks, {sum(1 for _, ok, _ in H.RESULTS if not ok)} failed")
sys.exit(1 if any(not ok for _, ok, _ in H.RESULTS) else 0)
