#!/usr/bin/env python3
"""The storm watch's morning message, built by code from the watcher's JSON (version 3, 24 Dec 2026).

Why code: two drills (studies/message_drill) showed that a message written each morning from prose instructions
varies from reader to reader and drops lines; every reader ended up scripting it. Here the same JSON always gives
the same message, and test_message.py checks it on replayed and built mornings.

  python3 message.py OUT.json --park open|closed|unread [--park-text "..."] [--away 2026-12-27 2027-01-04] [--rows FILE]
OUT.json = what watch.py printed (the VERDICT line may be left in). Prints one JSON object:
  {"message": text, "email": true/false, "subject": "...", "kind": "..."}
--rows: the earlier rows as JSON (tests); otherwise they are read from app_logs (the last 8 morning rows, today's excluded).
The only judgement left to the task is reading the park's page: open, closed (with a few words), or unread.
"""
import sys, os, json, datetime as dt

DAY = dt.timedelta(days=1)
NAME = {'gefs': 'American', 'ecmwf': 'European'}
QUIET = ('none', 'WATCHING', 'UNDER THE BAR')
MARCH_FROM, MARCH_TO = dt.date(2027, 1, 1), dt.date(2027, 2, 24)

def D(s): return s if isinstance(s, dt.date) else dt.date.fromisoformat(s)
def f(x): x = D(x); return f"{x:%a} {x.day} {x:%b}"
def inches(v):
    v = float(v)
    return f"{v:.1f}" if v < 5 else str(int(v + 0.5))
def other(src): return 'gefs' if src == 'ecmwf' else 'ecmwf'

def counts(W, bar=False):
    s = f"{W['calling']} of {W['counted']} {NAME[W['source']]} versions"
    if bar and W.get('strong_bar') is not None and W.get('above_strong_bar') is not None:
        a, b = W['above_strong_bar'], W['strong_bar']
        s += f" ({a} over the bar of {b})" if a > 0 else f" (right at the bar of {b})" if a == 0 else f" ({-a} short of the fly bar of {b})"
    o = W.get('other_forecast') or {}; on = NAME[other(W['source'])]
    if o.get('calling') is None or not o.get('counted'): s += f"; the {on} forecast was not read."
    else: s += f"; the {on} forecast {o['calling']} of {o['counted']}" + (", under 6 in 10." if o['calling'] / o['counted'] < 0.6 else ".")
    return s

def clear_line(W, home=True):
    likely = W['clear_day_most_likely']; alt = [x for x in W['clear_day_window'] if x != likely]
    s = f"Clear morning most likely {f(likely)}" + (f" (could be {f(alt[0])})" if alt else '') + '.'
    return s + (f" Stay through {f(W['stay_through'])}; fly home {f(W['fly_home_from'])} or later." if home else '')

def blend(out, start=None, own=False):
    """the Weather Service blend line; `start` = the day the call has the (real) snow starting, to compare with"""
    nb = out.get('nbm')
    if not isinstance(nb, dict) or 'error' in nb: return None
    st = nb.get('storm')
    if not st or st.get('total') is None:
        b3 = nb.get('largest_3day_floor_in')
        return "Weather Service blend: no storm of 3 in or more on the valley floor" + (f" (largest three days {inches(b3)} in)" if b3 is not None else '') + ". It reads lower."
    s = f"Weather Service blend: about {inches(st['total'])} in on the valley floor, snow from {f(st['starts'])}, clear around {f(st['clear_likely'])}."
    if float(st['total']) < 5: s += " It reads lower."
    elif start is not None:
        gap = (D(st['starts']) - D(start)).days
        s += " It agrees." if abs(gap) <= 1 else f" It agrees on the storm but starts the snow {'later' if gap > 0 else 'earlier'}."
    if own and out.get('nbm_own_fly_tomorrow'): s += " Its own timing also says fly tomorrow."
    return s

def closure(out, inside=False):
    cr = out.get('closure_risk') or {}; lv = cr.get('level', 'LOW')
    if lv == 'LOW': return None
    parts = sorted({a['event'] for a in (out.get('nws_alerts') or []) if a.get('event')})
    parts = [f"Weather Service {e}" for e in parts]
    s3 = cr.get('forecast_3day_snow_in') or {}; big = [(k, v) for k, v in s3.items() if v is not None and v >= 16]
    if big: parts.append("3-day snow about " + ', '.join(f"{inches(v)} in ({NAME[k]})" for k, v in sorted(big, key=lambda x: -x[1])))
    if not parts: parts = ['see the park page']
    return f"Closure risk {lv}: {'; '.join(parts)}. " + ("If the park closes, ask the front desk whether guests may stay." if inside else "Hold a refundable room in El Portal as a fallback.")

def risks(out, W, inside=False, rain=True):
    c = closure(out, inside); rr = (W or {}).get('rain_risk') or {}
    r = None
    if rain and rr.get('level') in ('some', 'high'):
        r = f"Rain risk {rr['level']}: about {rr.get('storm_temp_c')} C at snow level, {rr.get('versions_too_warm')} of {rr.get('counted')} versions too warm for snow on the floor. Storms this warm gave real snow about 1 time in 3."
    if not rain: return [c] if c else ["Closure risk low."]
    if c is None and r is None: return ["Closure risk low. Rain risk low."]
    return [c or "Closure risk low.", r or "Rain risk low."]

def half_read(out, verdict, W):
    """the lines for a read that is still degraded after the re-reads"""
    if not out.get('reread_advised'): return []
    items = out.get('degraded_items') or []
    if any(i.get('problem') == 'suspect' for i in items):
        return ["Half a read: the two forecasts disagree wildly on total water, so one may be misread. The level could be wrong either way: ask Claude for a re-read before acting."]
    def one(i):
        p = i['problem']
        return f"the {i['forecast']} forecast " + ('could not be read' if p == 'missing' else 'is a day old' if p == 'a day old' else f"is short ({i['versions']} of {i['expected']} versions)")
    head = "Half a read: " + ' and '.join(one(i) for i in items) + '.' if items else "Half a read: " + '; '.join(out.get('degraded') or ['a forecast was late or short']) + '.'
    bad = {i['forecast'] for i in items}; src = NAME.get((W or {}).get('source'))
    if verdict == 'FLY TOMORROW':
        if src in bad:
            m = (W or {}).get('if_missing_all_no')
            if m and not m['still_a_fly_call']: tail = f"{m['missing']} versions did not arrive: if they all said no, this would be {m['calling']} of {m['of']}, under the fly bar. Ask Claude for a re-read before you pay for the room."
            elif m: tail = "The call stands even if every missing version said no."
            else: tail = "The call rests on an older run: ask Claude for a re-read before you pay for the room."
        elif src == 'American': tail = "The call rests on the American forecast, as every tested fly call did."
        else: tail = "The American forecast, which made every tested fly call, is the one affected: ask Claude for a re-read later this morning."
    elif 'American' in bad:
        tail = "Every tested fly call came from the American forecast, so today may read LOWER than it really is" + (": this could be a fly call" if verdict in ('POSSIBLE', 'LATE') + QUIET else '') + ". Ask Claude for a re-read later this morning."
        if verdict in QUIET: tail += " This is not an all-clear."
    else:
        tail = "The American forecast, which makes the fly calls, was read in full."
    return [head + ' ' + tail]

def park_lines(park, text, kind):
    """kind: go (a message he might travel on), heads, inside (tracking)"""
    t = f" ({text.strip().rstrip('.')})" if text else ''
    if park == 'closed':
        if kind == 'go': return [f"The park is closed right now{t}. You may not get in: book only what you can cancel (the flight for credit, the car), not the valley room, and check the park's page again tonight."]
        if kind == 'heads': return [f"The park is closed right now{t}. Book only what you can cancel."]
        return [f"The park is closed right now{t}. If you are inside, ask the front desk whether guests may stay; if you are on the way, check the park's page before driving up."]
    if park == 'unread': return ["I could not read the park's alerts page: check it before you go."]
    return []

def heads_up_rows(rows, storm_start, days=8):
    """was a HEADS-UP sent in the earlier rows for a storm starting within 2 days of storm_start?"""
    for r in rows:
        w = r.get('why') or {}
        if r.get('verdict') == 'HEADS-UP' and w.get('storm_starts') and storm_start and abs((D(w['storm_starts']) - D(storm_start)).days) <= 2: return True
    return False

def flight_day(W, today):
    """HEADS-UP: the day to book = the earlier of the two forecasts' fly days (when the other one is at 5 in 10 or more)"""
    F = D(W['fly_on']); o = W.get('other_forecast') or {}; early = False
    if o.get('would_fly_on') and o.get('calling') is not None and o.get('counted') and o['calling'] / o['counted'] >= 0.5:
        G = D(o['would_fly_on'])
        if today < G < F: F, early = G, True
    return F, early

def away_overlap(away, a, b):
    return bool(away) and D(a) <= away[1] and D(b) >= away[0]

def build(out, rows=(), park='open', park_text='', away=None):
    """-> dict(message, email, subject, kind)"""
    rows = list(rows); today = D(out['read']); tom = today + DAY
    verdict = out['verdict']; W = (out.get('best') or {}).get('why') or {}
    L = []; flags = ''
    def done(kind, core, email=True):
        if out.get('season_over'): L.append("The storm season is over: this watch should be switched off.")
        return dict(message='\n'.join(x for x in L if x), email=bool(email), subject=f"Storm watch: {core}{flags}", kind=kind)
    hr = half_read(out, verdict, W)
    if hr: flags += ' [half a read]'
    def lead(kind):                       # the lines that follow the verdict line
        nonlocal flags
        pl = park_lines(park, park_text, kind)
        if park == 'closed': flags += ' [park closed]'
        return pl + hr
    def away_line(likely):
        L.append(f"A storm with a clear morning after it looks likely in Yosemite Valley around {f(likely)}, while you are away. Nothing to do.")
        return done('away', 'a storm while you are away', email=False)
    late_season = "Late season: the fresh snow melts fast. Be on the spot at first light on the clear morning." if out.get('late_season') else None
    spell = (out.get('long_spell') or {}).get('fires') is True
    yrow = next((r for r in rows if r.get('read') == str(today - DAY)), None)

    # ------------------------------------------------------------------ FLY TOMORROW and POSSIBLE
    if verdict in ('FLY TOMORROW', 'POSSIBLE'):
        if away_overlap(away, W['fly_on'], W['stay_through']): return away_line(W['clear_day_most_likely'])
        o = W.get('other_forecast') or {}; src = W['source']; on = NAME[other(src)]
        euro_only = src == 'ecmwf' and o.get('level') not in ('FLY TOMORROW', 'POSSIBLE')
        fly = verdict == 'FLY TOMORROW' and not euro_only
        if fly: L.append(f"Storm watch: FLY TOMORROW ({f(W['fly_on'])})."); core = f"FLY TOMORROW ({f(W['fly_on'])})"
        elif verdict == 'FLY TOMORROW':
            L.append(f"Storm watch: FLY TOMORROW by the European forecast alone ({f(W['fly_on'])}). It has no track record: treat it as a possible storm, your call."); core = f"fly tomorrow, European forecast only ({f(W['fly_on'])})"
        else: L.append("Storm watch: possible storm. Below your bar: your call."); core = f"possible storm (fly {f(tom)})"
        L.extend(lead('go'))
        # warnings
        if o.get('would_fly_on') == str(today) and o.get('calling') is not None:
            L.append(f"Warning: the {on} forecast ({o['calling']} of {o['counted']}) starts the snow tomorrow ({f(tom)}), your travel day. To be sure of being in before it, fly today.")
        elif W.get('timing_conflict'):
            pct = o.get('wet_tomorrow_share')
            L.append(f"Warning: the {on} forecast has snow or rain tomorrow ({f(tom)}), your travel day" + (f" ({round(pct * 100)}% of its versions)" if pct is not None else '') + ". Take the earliest flight you can.")
        if W.get('temperature_edge') and W.get('if_1c_warmer'):
            L.append(f"Warning: near the rain / snow line. If 1 C warmer, only {W['if_1c_warmer'][0]} of {W['if_1c_warmer'][1]} versions would call it.")
        if verdict == 'POSSIBLE' and W.get('short_run'):
            L.append("Enough versions agree for a fly call among those that arrived, but too few arrived. Ask Claude for a re-read later this morning.")
        if verdict == 'POSSIBLE' and euro_only:
            L.append("This comes from the European forecast alone, which has no track record.")
        act = f"get on a flight to Fresno tomorrow ({f(tom)}), book the valley room from tomorrow night through the night of {f(W['stay_through'])}, and pick up the AWD with chains."
        if park == 'closed': L.append("If the park reopens before the snow: " + act)
        elif fly: L.append("Do now: " + act)
        else: L.append("If you go: " + act)
        if fly and MARCH_FROM <= today <= MARCH_TO: L.append(f"Your March bookings (lodge 3-7 Mar, flight, Jeep) move for free only until {f(MARCH_TO)}.")
        L.append(f"Snow starts {f(W['storm_starts'])}. " + clear_line(W))
        L.append(counts(W, bar=True))
        if fly and W.get('storm_snow_in') is not None: L.append(f"Snow: about {inches(W['storm_snow_in'])} in on this reading, which runs low.")
        L.append(blend(out, W['storm_starts'], own=not fly))
        if fly: L.append("Odds: about 8 in 10 (8 of 8 in a small record); about 7 in 10 counting park closures.")
        elif verdict == 'FLY TOMORROW': L.append("Odds: unknown. Every tested fly call came from the American forecast.")
        else: L.append("Odds: about 1 in 4 with the park open.")
        L.extend(risks(out, W))
        if spell: L.append(f"A long snowy spell is building: the stay could run past {f(W['stay_through'])}.")
        L.append(late_season)
        if not fly:
            L.append("If you pass: keep the flight and car one more day in case tomorrow firms up, then cancel." if heads_up_rows(rows, W['storm_starts']) else "If you pass: nothing to cancel. Tomorrow's read may firm up.")
        L.append("Enter by Highway 140. Afternoon read after 3:45 PM Eastern, for information only." if fly else "Afternoon read after 3:45 PM Eastern, for information only.")
        return done('fly' if fly else 'fly_european_only' if verdict == 'FLY TOMORROW' else 'possible', core)

    # ------------------------------------------------------------------ HEADS-UP
    if verdict == 'HEADS-UP':
        F, early = flight_day(W, today)
        if away_overlap(away, F, W['stay_through']): return away_line(W['clear_day_most_likely'])
        yw = (yrow or {}).get('why') or {}
        if yrow and yrow.get('verdict') == 'HEADS-UP' and yw.get('storm_starts') and yw.get('fly_on') and abs((D(yw['storm_starts']) - D(W['storm_starts'])).days) <= 2:
            yF, _ = flight_day(yw, today - DAY)
            if yF == F:
                L.append(f"No change: still a heads-up for snow starting {f(W['storm_starts'])}. The fly-or-not call would come on the morning of {f(F - DAY)}, to fly {f(F)}.")
                return done('heads_up_no_change', 'heads-up, no change', email=False)
            L.append(f"Storm watch: heads-up update. Snow now looks set to start {f(W['storm_starts'])}, so the day to fly has moved to {f(F)} (it was {f(yF)}). The fly-or-not call would come on the morning of {f(F - DAY)}. Move the flight and the car.")
            L.extend(lead('heads')); L.append(f"Clear morning around {f(W['clear_day_most_likely'])}."); L.append(counts(W)); L.append(blend(out, W['storm_starts'])); L.extend(risks(out, W))
            return done('heads_up_moved', f"heads-up, fly day moved to {f(F)}")
        L.append(f"Storm watch: heads-up. Snow looks set to start {f(W['storm_starts'])}.")
        L.extend(lead('heads'))
        o = W.get('other_forecast') or {}
        if early: L.append(f"The {NAME[other(W['source'])]} forecast starts the snow earlier ({f(o['storm_starts'])}), so plan on its timing: a flight is easier to move later than earlier.")
        L.append(f"The fly-or-not call would come on the morning of {f(F - DAY)}, to fly {f(F)}. Clear morning around {f(W['clear_day_most_likely'])}.")
        L.append(f"Do now: (1) book a flight to Fresno for {f(F)} on a fare you can cancel for credit (main cabin, not basic economy); (2) hold a refundable AWD at Fresno with chains from that day; (3) look at valley rooms from that night but do not book yet; (4) tell your boss one may be building.")
        L.append(counts(W)); L.append(blend(out, W['storm_starts'])); L.extend(risks(out, W))
        L.append("About half of these go on to a fly call."); L.append(late_season)
        return done('heads_up', f"heads-up, snow from {f(W['storm_starts'])}")

    # ------------------------------------------------------------------ LATE
    if verdict == 'LATE':
        ft, ew = W.get('fly_today'), W.get('early_weather')
        src = NAME[W['source']]
        if ft:
            if away_overlap(away, today, W['stay_through']): return away_line(W['clear_day_most_likely'])
            L.append("Storm watch: late, but a flight TODAY still gets you in. An option, not a call: your choice.")
            L.extend(lead('go'))
            L.append(f"Strength: {W['calling']} of {W['counted']} {src} versions, " + ("as strong as a fly call, one day late." if ft.get('grade') == 'strong' else "a possible-grade bet, below your bar."))
            w1 = W.get('if_1c_warmer')
            if w1 and w1[1] and w1[0] / w1[1] < 0.6: L.append(f"Near the rain / snow line: if 1 C warmer, only {w1[0]} of {w1[1]} versions would call it.")
            L.append(f"The snow starts tomorrow ({f(W['storm_starts'])}). In the record a flight today was at the gate before any snow every time, but snow came later that day 7 times in 10: be at the gate by late morning.")
            act = f"fly to Fresno today, sleep in Fresno, Mariposa or El Portal, enter by Highway 140 tomorrow morning, valley room from tomorrow night through the night of {f(W['stay_through'])}, AWD with chains. Check the park and Highway 140 are open before driving up."
            L.append(("If the park reopens before the snow: " if park == 'closed' else "If you go: ") + act)
            L.append(clear_line(W)[:-1].replace('; fly home', '. Fly home') + '.')
            o = W.get('other_forecast') or {}; on = NAME[other(W['source'])]
            L.append(f"The {on} forecast " + ("was not read." if o.get('calling') is None else f"has {o['calling']} of {o['counted']}" + (", under 6 in 10." if o['calling'] / o['counted'] < 0.6 else ".")))
            if ew: L.append(f"Tomorrow's weather is forecast as only {'rain' if ew['late_only_by'] == 'rain' else 'a dusting'}; the real snow starts {f(ew['real_snow_starts'])}.")
            L.append(blend(out, (ew or {}).get('real_snow_starts') or W['storm_starts']))
            L.append("Odds: the prize followed about 3 times in 4 across strong and possible bets together (a small record; closures not counted)." + ("" if ft.get('grade') == 'strong' else " Expect less at this strength."))
            L.extend(risks(out, W)); L.append(late_season)
            return done('late_fly_today', 'late, but a flight today still works')
        if ew:
            if away_overlap(away, tom, W['stay_through']): return away_line(W['clear_day_most_likely'])
            what = 'rain' if ew['late_only_by'] == 'rain' else 'a dusting'
            L.append(f"Storm watch: late, but only by {what}. The real snow starts {f(ew['real_snow_starts'])}. Information, not a call: your choice.")
            L.extend(lead('go'))
            L.append("Without that light weather this would be a fly call." if ew.get('would_be_if_it_did_not_count') == 'strong' else "Without it this would be a possible storm.")
            L.append("Flying tomorrow means driving in through rain, not snow: a forecast of rain alone never came with an inch of snow on the valley floor in the record." if what == 'rain'
                     else "Flying tomorrow means driving in through a forecast dusting, which turned into an inch or more about 1 time in 12.")
            act = f"fly to Fresno tomorrow ({f(tom)}), valley room from tomorrow night through the night of {f(W['stay_through'])}, AWD with chains."
            L.append(("If the park reopens before the snow: " if park == 'closed' else "If you go: ") + act)
            L.append(clear_line(W)[:-1].replace('; fly home', '. Fly home') + '.')
            L.append(counts(W)); L.append(blend(out, ew['real_snow_starts'], own=True))
            L.append("Odds: thin. Counting mornings like this as on time added one prize in ten winters, and two misses in four on a longer record.")
            L.extend(risks(out, W)); L.append(late_season)
            return done('late_light_weather', f"late, but only by {what}")
        # storm under way
        L.append(f"A storm is under way in Yosemite Valley: {W['calling']} of {W['counted']} {src} versions call a clear day with 5 in or more around {f(W['clear_day_most_likely'])}. Too late to get in ahead of it: nothing to do.")
        mail = False
        went = next((r for r in rows[:3] if r.get('verdict') == 'LATE' and ((r.get('why') or {}).get('fly_today') or (r.get('why') or {}).get('early_weather'))), None)
        if went: L.append(f"If you travelled on the earlier option: clear morning most likely {f(W['clear_day_most_likely'])}; stay through {f(W['stay_through'])}."); mail = True
        elif any(r.get('verdict') == 'HEADS-UP' for r in rows[:4]): L.append("If you booked the flight at the heads-up, cancel it for credit, and release the car."); mail = True
        L.extend(hr)
        later = next((c for c in (out.get('calls') or []) if c.get('level') == 'HEADS-UP' and c.get('storm_starts')), None)
        if later and not away_overlap(away, flight_day(later, today)[0], later['stay_through']):
            F, _ = flight_day(later, today)
            L.append(f"Behind it, a heads-up: snow looks set to start again {f(later['storm_starts'])}. The fly-or-not call would come on the morning of {f(F - DAY)}, to fly {f(F)}. Book a flight for that day on a fare you can cancel for credit, and hold a refundable AWD with chains.")
            L.append(counts(later)); mail = True
        return done('late_under_way', 'storm under way', email=mail or bool(hr))

    # ------------------------------------------------------------------ TRACKING
    if verdict == 'TRACKING':
        ec = out.get('earlier_call') or {}; tr = out.get('tracking') or {}; fd = tr.get('first_dry_day_after_snow') or {}
        es = ec.get('source') if ec.get('source') in fd else next(iter(fd), None)
        if not es:
            L.append("Storm watch: today's forecast no longer shows the storm you were called for. The watch has nothing more to add: go by the sky and the park's page.")
            L.extend(lead('inside')); L.extend(risks(out, None, inside=True, rain=False))
            return done('tracking_lost', 'the storm has dropped out of the forecast')
        aim = D(fd[es]['day']); old = D(ec['clear_day']) if ec.get('clear_day') else None
        if old is None or aim == old: L.append("Storm watch: on track."); core = f"on track, clear morning {f(aim)}"
        else: L.append(f"Storm watch: the clear morning has moved to {f(aim)} (it was {f(old)})."); core = f"clear morning moved to {f(aim)}"
        L.extend(lead('inside'))
        s = f"Aim at {f(aim)}: {fd[es]['versions_dry']} of {fd[es]['counted']} {NAME[es]} versions have it dry"
        oo = other(es)
        if oo in fd: s += f"; the {NAME[oo]} forecast " + (f"{fd[oo]['versions_dry']} of {fd[oo]['counted']}" if fd[oo]['day'] == fd[es]['day'] else f"has {f(fd[oo]['day'])}")
        L.append(s + '.')
        keep = max(aim, D(ec['stay_through'])) if ec.get('stay_through') else aim
        if ec.get('stay_through') and keep == D(ec['stay_through']): L.append(f"Keep the room through {f(keep)}, as planned. If {f(aim)} comes up cloudy, the next morning is the fallback.")
        else: L.append(f"Extend the room through {f(keep)}. If {f(aim)} comes up cloudy, the next morning is the fallback.")
        L.append(blend(out)); L.extend(risks(out, None, inside=True, rain=False)); L.append(late_season)
        return done('tracking', core)

    # ------------------------------------------------------------------ quiet days
    ys = ((yrow or {}).get('why') or {}).get('storm_starts')
    if yrow and yrow.get('verdict') == 'HEADS-UP' and ys:
        L.append(f"The heads-up for snow starting {f(ys)} has faded. If you booked the flight, cancel it for credit, and release the car.")
        if W.get('storm_starts') and W.get('calling') is not None and D(W['storm_starts']) > today:
            L.append(f"A weaker signal remains for snow starting {f(W['storm_starts'])} ({W['calling']} of {W['counted']} {NAME[W['source']]} versions): nothing to act on yet.")
        L.extend(hr)
        return done('heads_up_faded', 'the heads-up has faded')
    nb = out.get('nbm') if isinstance(out.get('nbm'), dict) else {}
    st = nb.get('storm') or {}
    blend_note = bool(out.get('nbm_own_fly_tomorrow')) and st.get('total') is not None
    if (spell or blend_note) and not away_overlap(away, tom, tom + 6 * DAY):
        L.append("No fly call today, but worth knowing:")
        if spell:
            a = out['long_spell']['american']
            L.append(f"A long snowy spell is building: {a['versions']} of {a['counted']} American versions give 8 in or more over the next 7 days, and tomorrow ({f(tom)}) is the last dry day. Stays for spells like this ran about 8 days, up to 14, before a clear morning.")
        if blend_note:
            paid = "about 6 times in 10" if out.get('nbm_own_fly_size') == '5 in+' else "a bit over half the time"
            L.append(f"The Weather Service blend shows about {inches(st['total'])} in on the valley floor: tomorrow dry, snow from {f(st['starts'])}, clear around {f(st['clear_likely'])}. Its readings of this size paid {paid}.")
        L.append(f"Going on this would mean flying tomorrow ({f(tom)}). Information, not a call: your choice.")
        L.extend(hr)
        return done('quiet_note', 'no fly call, but worth knowing')
    L.append("No storm worth chasing in the forecast." + ('' if hr else " (Both forecasts read.)"))
    if yrow and yrow.get('verdict') in QUIET and (yrow.get('long_spell_fires') in (True, 'true') or yrow.get('nbm_own_fly_tomorrow') in (True, 'true')):
        L.append("Yesterday's note has run its course: its travel day was today, and the snow it described is now a day closer. Nothing to do.")
    L.extend(hr)
    return done('quiet', 'no storm, but only half a read' if hr else 'no storm', email=bool(hr) and 'not an all-clear' in ' '.join(hr))

def load_out(path):
    t = open(path).read()
    if 'VERDICT' in t: t = t[:t.rindex('VERDICT')]
    return json.loads(t)

def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('-'): print(__doc__); sys.exit(1)
    out = load_out(a[0])
    opt = lambda k, n=1: (a[a.index(k) + 1: a.index(k) + 1 + n] if k in a else None)
    park = (opt('--park') or ['unread'])[0]
    if park not in ('open', 'closed', 'unread'): park = 'unread'
    text = (opt('--park-text') or [''])[0]
    aw = opt('--away', 2); away = (D(aw[0]), D(aw[1])) if aw else None
    if '--rows' in a: rows = json.load(open(opt('--rows')[0]))
    else:
        import watch
        try:
            rows = watch.sql("select data->>'read' as read, data->>'verdict' as verdict, data->'long_spell'->>'fires' as long_spell_fires, data->>'nbm_own_fly_tomorrow' as nbm_own_fly_tomorrow, data->'best'->'why' as why from app_logs where message like 'yose_storm_watch3:%' "
                             f"and data->>'read' < '{out['read']}' order by created_at desc limit 8")
            for r in rows:
                if isinstance(r.get('why'), str): r['why'] = json.loads(r['why'])
            seen = set(); rows = [r for r in rows if not (r['read'] in seen or seen.add(r['read']))]      # the newest row of each morning
        except Exception as e:
            rows = []; print('earlier rows could not be read: ' + str(e)[:100], file=sys.stderr)
    print(json.dumps(build(out, rows, park, text, away), indent=1))

if __name__ == '__main__':
    main()
