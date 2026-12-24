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
# ---- mornings the reviewers built (drill 3)
oU = MSGSRC = None
o = syn('2027-01-19', 29, 45); o['best']['why']['rain_risk'] = dict(level='high', storm_temp_c=2.4, versions_too_warm=20, counted=31); case('AA_fly_rain_high_2027-01-19', o)
case('AB_fly_european_led_american_possible_2027-01-19', syn('2027-01-19', 21, 47))
case('AC_fly_home_first_away_day_2026-12-21', syn('2026-12-21', 30, 46))
oH1 = syn('2027-01-10', 20, 30, kwg=LATER, kwe=LATER)
case('AD_headsup_no_change_park_closed_2027-01-11', syn('2027-01-11', 20, 30, kwg=LATER1, kwe=LATER1), [row(oH1)], park='closed', text='closed by a rockfall on the El Portal Road')
case('AE_headsup_missed_morning_then_quiet_2027-01-13', syn('2027-01-13', 0, 0), [row(oH1)])
case('AF_headsup_then_quiet_next_day_2027-01-11', syn('2027-01-11', 0, 0), [row(oH1)])
TWO = dict(snow_days=(0, 1, 5, 6), mm=30.0)
oT = syn('2027-01-20', 29, 46, kwg=dict(snow_days=(0, 1), mm=30.0), kwe=dict(snow_days=(0, 1), mm=30.0))
case('AG_underway_plain_2027-01-20', oT)
case('AH_late_strong_european_only_2027-01-19', syn('2027-01-19', 5, 47, kwg=dict(snow_days=(1, 2, 3), mm=30.0), kwe=dict(snow_days=(1, 2, 3), mm=30.0)))
case('AI_late_strong_after_headsup_2027-01-19', syn('2027-01-19', 30, 47, kwg=dict(snow_days=(1, 2, 3), mm=30.0), kwe=dict(snow_days=(1, 2, 3), mm=30.0)), [dict(read='2027-01-18', verdict='HEADS-UP', why=dict(source='gefs', storm_starts='2027-01-21', fly_on='2027-01-20', other_forecast={}))])
case('AJ_late_flytoday_park_closed_2027-01-19', syn('2027-01-19', 30, 47, kwg=dict(snow_days=(1, 2, 3), mm=30.0), kwe=dict(snow_days=(1, 2, 3), mm=30.0)), park='closed', text='closed until further notice')
oM = copy.deepcopy(oK); oM['earlier_call'] = dict(oM['earlier_call'], clear_day='2024-03-02', stay_through='2024-03-03')
case('AK_tracking_moved_later_2024-02-29', oM, [row(oA)])
o = copy.deepcopy(oA); o['best']['why']['other_forecast']['counted'] = 0; case('AL_fly_other_counted_zero_2024-02-27', o)
case('AM_possible_park_closed_2027-01-12', syn('2027-01-12', 21, 33), park='closed', text='closed until further notice')

MSG = {}
for name, o, rws, park, text, away in CASES:
    m = M.build(o, rws, park, text, away); MSG[name] = m
    base = dt.date.fromisoformat(o['read']); bad = []
    for wd, dd, mon in re.findall(r'\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b', m['message'] + ' ' + m['subject']):
        ok_ = False
        for yr in (base.year - 1, base.year, base.year + 1):
            try: x = dt.datetime.strptime(f'{dd} {mon} {yr}', '%d %b %Y').date()
            except ValueError: continue
            if abs((x - base).days) <= 75 and x.strftime('%a') == wd: ok_ = True
        if not ok_: bad.append(f'{wd} {dd} {mon}')
    check(f'{name}: every weekday matches its date', not bad, bad)
    check(f'{name}: no unfilled field, no None, no doubled prefix or tag', not re.search(r'None|\{|\}|<|>|Storm watch: Storm watch|\[half a read\].*\[half a read\]|half a read \[half', m['message'] + m['subject']), m['message'][:80])
    two = [x for x in ('Do now:', 'If you go:') if m['message'].count(x) > 1]
    check(f'{name}: one action line at most, and never "Do now" with a held or on-hold call', not two and not ('Do now:' in m['message'] and ('ON HOLD' in m['message'] or 'not a fly call' in m['message'])), two)
    lines = [x for x in m['message'].split('\n')]
    check(f'{name}: the action, when there is one, is in the first four lines', not any(x.startswith(('Do now:', 'If you go:', 'Book only')) for x in lines[4:]), [x[:30] for x in lines[4:] if x.startswith(('Do now:', 'If you go:', 'Book only'))])
t = lambda n: MSG[n]['message']; first = lambda n: t(n).split('\n')[0]; sub = lambda n: MSG[n]['subject']; kind = lambda n: MSG[n]['kind']
a = t('A_fly_2024-02-27')
check('A: fly call: verdict first, action second or third, bar in words, odds, Highway 140', first('A_fly_2024-02-27') == 'Storm watch: FLY TOMORROW (Wed 28 Feb).' and 'Do now: book a flight to Fresno for tomorrow (Wed 28 Feb)' in a and 'right at the bar of 28' in a and 'Odds: about 8 in 10' in a and 'Highway 140' in a, a[:200])
check('A: the temperature close call says how far under the bar, and "Rain risk low" does not sit beside it', '27 of 31, 1 short of a fly call' in a and 'Rain risk low' not in a)
check('A: no March line on a 2024 replay', 'March' not in a.replace('Mar', ''))
l = t('L_american_missing_2024-02-27')
check('L: American missing on what is really a fly call: "could be a fly call", odds unknown, subject says half a read', 'this could be a fly call' in l and 'Odds: unknown' in l and '1 in 4' not in l and 'half a read' in sub('L_american_missing_2024-02-27'), l[:200])
b = t('B_possible_halfread_2023-02-19')
check('B: European missing on a possible: no false alarm; the pass line says tomorrow is the last dry day', 'could be a fly call' not in b and 'read in full' in b and 'Tomorrow is the last dry day' in b and 'may firm up' not in b)
c = t('C_late_flytoday_possible_2026-12-19')
check('C: a weak European-only late bet is called late and weak, with no 3-in-4 promise', first('C_late_flytoday_possible_2026-12-19').startswith('Storm watch: late and weak.') and 'European forecast alone, which has no track record' in c and 'well under the 3 in 4' in c and sub('C_late_flytoday_possible_2026-12-19').endswith('late, weak option to fly today'), c[:200])
check('C: the blend at 4.6 in prints 4.6 and reads lower; "only 2 of 31"', 'about 4.6 in' in c and 'It reads lower' in c and 'only 2 of 31' in c)
d = t('D_late_flytoday_strong_2022-12-07')
check('D: a strong late option says so, with the real count and the 3-in-4 record', first('D_late_flytoday_strong_2022-12-07').startswith('Storm watch: late, but a strong option') and '31 of 31 American versions, as strong as a fly call' in d and 'about 3 times in 4' in d and 'park entrance' in d and 'at the gate' not in d, d[:200])
e = t('E_late_dusting_2022-12-08')
check('E: late by a dusting: says why there is no fly call, names the real snow day, readable odds', first('E_late_dusting_2022-12-08').startswith('Storm watch: no fly call, because a dusting falls today and tomorrow, before you could arrive. The real snow starts Sat 10 Dec.') and 'Odds: not well known' in e and 'Without the dusting this would be a fly call' in e, e[:200])
check('F: storm under way names the forecast, no email', '47 of 50 European versions' in t('F_underway_2026-12-20') and MSG['F_underway_2026-12-20']['email'] is False)
f2 = t('F2_underway_after_flytoday_2026-12-20')
check('F2: the morning after a fly-today option: at home nothing to do; a traveller is told the extra night and the flight home', 'If you are at home' in f2 and 'one more night, through Wed 23 Dec (it was Tue 22 Dec), and fly home Thu 24 Dec or later' in f2 and MSG['F2_underway_after_flytoday_2026-12-20']['email'])
g = t('G_quiet_both_notes_2025-03-03')
check('G: the quiet-day note says nothing is needed, keeps its last line, and shows the forecasts are under the bar', first('G_quiet_both_notes_2025-03-03').startswith('No fly call today and nothing you need to do') and 'Going on this would mean flying tomorrow (Tue 4 Mar)' in g and 'not a call' in g and 'under your 5 in' in g, g)
check('G2: the morning after a note says the note is closed for anyone at home', kind('G2_quiet_notes_next_day_2025-03-04') != 'quiet' or "Yesterday's note: its day to fly was today" in t('G2_quiet_notes_next_day_2025-03-04'), t('G2_quiet_notes_next_day_2025-03-04'))
h = t('H_quiet_blend_2026-12-18')
check('H: last Friday: a blend note under 5 in, with the 3 in+ record, not emailed', '(under your 5 in)' in h and 'a bit over half the time' in h and '6 times in 10' not in h and MSG['H_quiet_blend_2026-12-18']['email'] is False)
check('I: a watched storm is named, not "no storm worth chasing"; no email', t('I_quiet_2024-02-23').startswith('Nothing to act on. Watching a possible storm around Sat 2 Mar (15 of 31 American') and MSG['I_quiet_2024-02-23']['email'] is False)
j = t('J_headsup_2025-03-07')
check("J: the heads-up plans on the earlier forecast: headline gives both dates, books Sun 9 Mar, decision Sat 8 Mar", 'between Mon 10 Mar and Wed 12 Mar' in first('J_headsup_2025-03-07') and 'book a flight to Fresno for Sun 9 Mar' in j and 'morning of Sat 8 Mar' in j and 'Tue 11 Mar' not in j and sub('J_headsup_2025-03-07').endswith('book a flight for Sun 9 Mar'), j[:300])
check('J: a blend of 31 in is not left beside a bare "Closure risk low"', 'closure-sized' in j)
o_ = t('O_headsup_moved_2025-03-08')
check('O: the same storm with a new fly day is an update that says which way it moved', kind('O_headsup_moved_2025-03-08') == 'heads_up_moved' and 'moved one day later, to Mon 10 Mar (it was Sun 9 Mar)' in o_ and MSG['O_headsup_moved_2025-03-08']['email'], o_[:200])
check('N1: a built heads-up days ahead', kind('N1_headsup_built_2027-01-10') == 'heads_up')
check('N2: the same heads-up a day later is one "No change" line with its dates, no email', kind('N2_headsup_no_change_2027-01-11') == 'heads_up_no_change' and t('N2_headsup_no_change_2027-01-11').count('\n') == 0 and MSG['N2_headsup_no_change_2027-01-11']['email'] is False)
p = t('P_headsup_faded_2024-02-23')
check('P: a faded heads-up says cancel, names what is still watched, emailed', p.startswith('The heads-up for snow starting Mon 26 Feb has faded') and 'Still being watched: a possible storm around Sat 2 Mar' in p and MSG['P_headsup_faded_2024-02-23']['email'])
k = t('K_tracking_2024-02-29')
check("K: tracking uses today's read: the extra night and the flight home are named", k.startswith('Storm watch: storm on track.') and 'Extend the room through Tue 5 Mar (it was Mon 4 Mar), and fly home Wed 6 Mar or later' in k and 'El Portal' not in k, k[:300])
q = t('Q_fly_park_closed_2027-02-10')
check('Q: park closed: the call is ON HOLD in line 1 and the subject starts PARK CLOSED; cancellable bookings only; no odds, no "Do now"', 'ON HOLD: the park is closed right now' in first('Q_fly_park_closed_2027-02-10') and sub('Q_fly_park_closed_2027-02-10').startswith('Storm watch: PARK CLOSED') and 'Not the valley room' in q and 'still closed = cancel both' in q and 'Odds' not in q and 'Do now' not in q and 'Highway 140' not in q, q[:300])
check('Q2: park page unread on a fly call: check before booking the room; closure HIGH is in the first four lines; subject tagged', 'before you book the room' in t('Q2_fly_park_unread_2027-02-10') and any(x.startswith('Closure risk HIGH') for x in t('Q2_fly_park_unread_2027-02-10').split('\n')[:4]) and 'park page unread' in sub('Q2_fly_park_unread_2027-02-10'))
check('R: a call whose fly day is in the away period is one line, no email', kind('R_fly_while_away_2026-12-27') == 'away' and MSG['R_fly_while_away_2026-12-27']['email'] is False and t('R_fly_while_away_2026-12-27').count('\n') == 0)
check('R2: a call whose stay runs into the away period is the away line too', kind('R2_fly_before_away_stay_overlaps_2026-12-24') == 'away')
check('AC: a call whose flight HOME is the first away day is the away line', kind('AC_fly_home_first_away_day_2026-12-21') == 'away', first('AC_fly_home_first_away_day_2026-12-21'))
check('S: after the season the quiet line asks for the switch-off, in the subject too, no email', 'Tell Claude to switch this watch off' in t('S_season_over_2027-04-20') and 'season is over' in sub('S_season_over_2027-04-20') and MSG['S_season_over_2027-04-20']['email'] is False)
u = t('U_fly_timing_conflict_2027-01-19')
check('U: the other forecast starts the snow on the travel day: ONE order, fly today if you can; both start days named', first('U_fly_timing_conflict_2027-01-19') == 'Storm watch: FLY, today if you can, tomorrow (Wed 20 Jan) at the latest.' and 'Do now: fly to Fresno TODAY if you can' in u and 'Snow starts Wed 20 Jan (European) or Thu 21 Jan (American)' in u and 'today if you can' in sub('U_fly_timing_conflict_2027-01-19') and 'book a flight to Fresno for tomorrow' not in u, u[:300])
v_ = t('V_late_rain_2027-01-26')
check('V: late by rain: why no fly call, rain never came with an inch, counts kept, no bare "Rain risk low"', first('V_late_rain_2027-01-26').startswith('Storm watch: no fly call, because rain falls today and tomorrow') and 'never came with an inch' in v_ and 'American versions' in v_ and 'not a call' in first('V_late_rain_2027-01-26') and '\nRain risk low' not in v_ and 'Rain risk for the storm itself' in v_, v_[:300])
w = t('W_fly_short_american_2027-02-02')
check('W: a fly call on a short run: subject to a re-read; flight and car now, the room after the re-read', 'subject to a re-read' in first('W_fly_short_american_2027-02-02') and 'under the fly bar' in w and 'Pay for the valley room' in w and 'once the re-read confirms' in w and 'this could be a fly call' not in w, w[:300])
x = t('X_fly_european_only_2027-02-16')
check('X: a European-only fly reading never opens with FLY TOMORROW: a possible, odds unknown', first('X_fly_european_only_2027-02-16').startswith('Storm watch: possible storm, not a fly call.') and 'FLY TOMORROW' not in x and 'FLY' not in sub('X_fly_european_only_2027-02-16') and 'Do now:' not in x and 'Odds: unknown' in x and 'Suspect read' in x, x[:300])
y = t('Y_under_bar_2027-01-05')
check('Y: a storm under the bar two days out is described, and says what tomorrow can bring', y.startswith('Nothing to act on. A storm is forecast from Thu 7 Jan') and '26 of 50 European' in y and 'same-day flight' in y and MSG['Y_under_bar_2027-01-05']['email'] is False, y)
z = t('Z_possible_after_headsup_2027-01-12')
check("Z: a possible after a heads-up: keep tomorrow's flight until tomorrow's message, cancel before it departs", "keep tomorrow's flight and the car until tomorrow's 7 AM message" in z and 'cancel both before the flight departs' in z)
check('ZA: quiet with the European missing: said, no false alarm, no email', 'Half a read: the European forecast could not be read' in t('ZA_quiet_european_missing_2027-01-08') and 'all-clear' not in t('ZA_quiet_european_missing_2027-01-08') and MSG['ZA_quiet_european_missing_2027-01-08']['email'] is False)
zb = t('ZB_quiet_american_missing_2027-01-08')
check('ZB: quiet with the American missing: opens "No all-clear", never "No storm worth chasing in the forecast", emailed, subject says so', zb.startswith('No all-clear today') and 'No storm worth chasing in the forecast.' not in zb and MSG['ZB_quiet_american_missing_2027-01-08']['email'] and 'NOT an all-clear' in sub('ZB_quiet_american_missing_2027-01-08'), zb)
zc = t('ZC_tracking_park_closed_2024-02-29')
check('ZC: tracking with the park closed: the notice is quoted, and no "If the park closes"', 'guests in the park may remain' in zc and 'If the park closes' not in zc and sub('ZC_tracking_park_closed_2024-02-29').startswith('Storm watch: PARK CLOSED'), zc[:300])
aa = t('AA_fly_rain_high_2027-01-19')
check('AA: a fly call with rain risk high says so on the odds line', 'A storm this warm lowers that' in aa and 'Rain risk high' in aa, aa[:300])
ab = t('AB_fly_european_led_american_possible_2027-01-19')
check('AB: a European-led fly call backed by the American at possible: a fly call, but odds "untested", never 8 of 8', kind('AB_fly_european_led_american_possible_2027-01-19') in ('fly', 'possible') and '8 past calls' not in ab, (kind('AB_fly_european_led_american_possible_2027-01-19'), ab[:200]))
ad = t('AD_headsup_no_change_park_closed_2027-01-11')
check('AD: "No change" with the park closed still says the park is closed, and is emailed', 'No change' in first('AD_headsup_no_change_park_closed_2027-01-11') and 'The park is closed right now (closed by a rockfall' in ad and MSG['AD_headsup_no_change_park_closed_2027-01-11']['email'])
check('AE: a heads-up, a missed morning, then quiet: still told to cancel', kind('AE_headsup_missed_morning_then_quiet_2027-01-13') == 'heads_up_faded' and 'cancel it for credit' in t('AE_headsup_missed_morning_then_quiet_2027-01-13'))
check('AF: a heads-up then quiet the next day: faded, cancel, emailed', kind('AF_headsup_then_quiet_next_day_2027-01-11') == 'heads_up_faded' and MSG['AF_headsup_then_quiet_next_day_2027-01-11']['email'])
check('AG: a storm under way with nothing held: nothing to do, no cancel line, no email', 'nothing to do' in t('AG_underway_plain_2027-01-20') and 'cancel' not in t('AG_underway_plain_2027-01-20') and MSG['AG_underway_plain_2027-01-20']['email'] is False, t('AG_underway_plain_2027-01-20'))
ah = t('AH_late_strong_european_only_2027-01-19')
check('AH: a late option at 9 in 10 from the European forecast alone is "late and weak", no 3-in-4', first('AH_late_strong_european_only_2027-01-19').startswith('Storm watch: late and weak') and 'no track record' in ah and 'about 3 times in 4' not in ah, ah[:300])
ai = t('AI_late_strong_after_headsup_2027-01-19')
check('AI: a strong late option after a heads-up says what to do with the held flight', 'The flight you hold from the heads-up is for a later day: move it to today' in ai, ai[:400])
aj = t('AJ_late_flytoday_park_closed_2027-01-19')
check('AJ: fly-today with the park closed: check before leaving for the airport, no "tonight"', 'before you leave for the airport' in aj and 'tonight' not in aj and 'If you go:' not in aj, aj[:300])
ak = t('AK_tracking_moved_later_2024-02-29')
check('AK: tracking with the clear morning moved later: says so, extends the room, names the flight home', first('AK_tracking_moved_later_2024-02-29').startswith('Storm watch: the clear morning has moved to Mon 4 Mar (it was Sat 2 Mar)') and 'Extend the room through Tue 5 Mar (it was Sun 3 Mar), and fly home Wed 6 Mar or later' in ak, ak[:300])
check('AL: a zero count for the other forecast does not crash and reads "was not read"', 'the European forecast was not read' in t('AL_fly_other_counted_zero_2024-02-27'))
am = t('AM_possible_park_closed_2027-01-12')
check('AM: a possible with the park closed: no "If you go", cancellable bookings only', 'The park is closed right now' in first('AM_possible_park_closed_2027-01-12') and 'If you go:' not in am and 'Not the valley room' in am, am[:300])
import subprocess, tempfile
tf = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump(dict(read='2027-01-12', verdict='FLY TOMORROW', best=dict(why={})), tf); tf.close()
r = subprocess.run([sys.executable, os.path.join(HERE, 'message.py'), tf.name, '--park', 'open', '--rows', tf.name.replace('.json', '.rows')], capture_output=True, text=True)
open(tf.name.replace('.json', '.rows'), 'w').write('[]')
r = subprocess.run([sys.executable, os.path.join(HERE, 'message.py'), tf.name, '--park', 'open', '--rows', tf.name.replace('.json', '.rows')], capture_output=True, text=True)
mm = json.loads(r.stdout) if r.stdout.strip().startswith('{') else {}
check('a JSON the builder cannot handle still gives a message: "could not be built ... not an all-clear", emailed', mm.get('kind') == 'error' and 'not an all-clear' in mm.get('message', '') and mm.get('email') is True, (r.stdout[:200], r.stderr[-200:]))
words = {n: len(m['message'].split()) for n, m in MSG.items()}
check('no message is over 280 words', max(words.values()) <= 280, {n: w_ for n, w_ in words.items() if w_ > 280})
check('a plain replayed fly call (A) is 230 words or fewer', words['A_fly_2024-02-27'] <= 230, words['A_fly_2024-02-27'])
if '--dump' in sys.argv:
    d = sys.argv[sys.argv.index('--dump') + 1]; os.makedirs(d + '/cases', exist_ok=True); os.makedirs(d + '/messages', exist_ok=True)
    for name, o, rws, park, text, away in CASES:
        o2 = {k: v for k, v in o.items() if k not in ('days', 'wet_day_share_by_date', 'legend', 'nws_note', 'nbm_note')}
        json.dump(dict(case=name, today=o['read'], earlier_rows=rws, park=park, park_text=text, away=[str(away[0]), str(away[1])], out=o2), open(f'{d}/cases/{name}.json', 'w'), indent=1)
        m = MSG[name]; open(f'{d}/messages/{name}.txt', 'w').write(m['message'] + f"\n---\nkind: {m['kind']} | email: {'yes' if m['email'] else 'no'} | subject: {m['subject']} | words: {words[name]}\n")
print(f"{len(H.RESULTS)} checks, {sum(1 for _, ok, _ in H.RESULTS if not ok)} failed")
sys.exit(1 if any(not ok for _, ok, _ in H.RESULTS) else 0)
