#!/usr/bin/env python3
"""The storm watch's morning message, built by code from the watcher's JSON (version 3, 24 Dec 2026).

Why code: two drills (studies/message_drill) showed that a message written each morning from prose instructions
varies from reader to reader and drops lines; every reader ended up scripting it. Here the same JSON always gives
the same message, and test_message.py checks it on replayed and built mornings.

  python3 message.py OUT.json --park open|closed|unread [--park-text "..."] [--away 2026-12-27 2027-01-04] [--roads roads.json] [--rows FILE]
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
    return f"{v:.1f}" if round(v, 1) < 5 else str(int(v + 0.5))
def other(src): return 'gefs' if src == 'ecmwf' else 'ecmwf'

def of(c, n): return f"only {c} of {n}" if n and c / n < 0.2 else f"{c} of {n}"

def counts(W, bar=False):
    s = f"{W['calling']} of {W['counted']} {NAME[W['source']]} versions"
    if bar and W.get('strong_bar') is not None and W.get('above_strong_bar') is not None:
        a, b = W['above_strong_bar'], W['strong_bar']
        s += f" ({a} over the bar of {b})" if a > 0 else f" (right at the bar of {b})" if a == 0 else f" ({-a} short of the fly bar of {b})"
    o = W.get('other_forecast') or {}; on = NAME[other(W['source'])]
    if o.get('calling') is None or not o.get('counted'): s += f"; the {on} forecast was not read."
    else: s += f"; the {on} forecast {of(o['calling'], o['counted'])}" + (", under 6 in 10." if 0.2 <= o['calling'] / o['counted'] < 0.6 else ".")
    return s

def clear_line(W, home=True, stay=True):
    likely = W['clear_day_most_likely']; win = W['clear_day_window']; alt = [x for x in win if x != likely]
    n_alt = None
    if alt: n_alt = W.get('versions_clear_only_the_day_after') if alt[0] == win[1] else W.get('versions_clear_on_first_day')
    s = f"Clear morning most likely {f(likely)}" + (f" (could be {f(alt[0])})" if alt and (n_alt is None or n_alt > 0) else '') + '.'
    if stay: s += f" Stay through {f(W['stay_through'])}."
    if home: s += f" Fly home {f(W['fly_home_from'])} or later."
    return s

def blend(out, start=None, own=False):
    """the Weather Service blend line; `start` = the day the call has the (real) snow starting, to compare with"""
    nb = out.get('nbm')
    if not isinstance(nb, dict): return None
    if 'error' in nb: return "Weather Service blend: not read today."
    st = nb.get('storm')
    if st and st.get('total') is not None and (not st.get('starts') or not st.get('clear_likely')):
        return f"Weather Service blend: about {inches(st['total'])} in on the valley floor (its dates were not read)."
    if not st or st.get('total') is None:
        b3 = nb.get('largest_3day_floor_in')
        return "Weather Service blend: no storm of 3 in or more on the valley floor" + (f" (largest three days {inches(b3)} in)" if b3 is not None else '') + ". It reads lower."
    s = f"Weather Service blend: about {inches(st['total'])} in on the valley floor, snow from {f(st['starts'])}, clear around {f(st['clear_likely'])}."
    if float(st['total']) < 5: s += " It reads lower."
    elif start is not None:
        gap = (D(st['starts']) - D(start)).days
        s += " It agrees." if abs(gap) <= 1 else f" It agrees on the storm but starts the snow {'later' if gap > 0 else 'earlier'}."
    if own and out.get('nbm_own_fly_tomorrow'): s += " On its own timing it would also fly tomorrow (information only)."
    return s

def closure(out, inside=False, closed=False, heads=False):
    cr = out.get('closure_risk') or {}; lv = cr.get('level', 'LOW'); nb = cr.get('nbm_largest_3day_floor_in')
    if lv == 'LOW':
        if nb is not None and nb >= 20 and not inside: return f"Closure risk low on the watcher's own reading, but the blend's {inches(nb)} in would be closure-sized: keep an El Portal fallback in mind."
        return None
    parts = sorted({a['event'] for a in (out.get('nws_alerts') or []) if a.get('event')})
    parts = [f"Weather Service {e}" for e in parts]
    s3 = cr.get('forecast_3day_snow_in') or {}; big = [(k, v) for k, v in s3.items() if v is not None and v >= 16]
    if big: parts.append("3-day snow about " + ', '.join(f"{inches(v)} in ({NAME[k]})" for k, v in sorted(big, key=lambda x: -x[1])))
    if not parts: parts = ['see the park page']
    s = f"Closure risk {lv}: {'; '.join(parts)}."
    if closed: return s
    return s + (" If the park closes, ask the front desk whether guests may stay." if inside else " If this becomes a fly call, add a refundable room in El Portal as a fallback." if heads else " Hold a refundable room in El Portal as a fallback.")

def risks(out, W, inside=False, rain=True, closed=False, heads=False, label='Rain risk', quiet_low=False):
    c = closure(out, inside, closed, heads); rr = (W or {}).get('rain_risk') or {}
    r = None
    if rain and rr.get('level') in ('some', 'high'):
        r = f"{label} {rr['level']}: about {rr.get('storm_temp_c')} C at snow level, {rr.get('versions_too_warm')} of {rr.get('counted')} versions too warm for snow on the floor. Storms this warm gave real snow about 1 time in 3."
    clow = None if closed else "Closure risk low."
    if not rain: return [c] if c else ([clow] if clow else [])
    low = None if quiet_low else f"{label} low."
    if c is None and r is None: return [' '.join(x for x in (clow, low) if x)] if (clow or low) else []
    return [x for x in (c or clow, r or low) if x]

def half_read(out, verdict, W):
    """the line for a read that is still degraded after the re-reads"""
    if not out.get('reread_advised'): return []
    items = out.get('degraded_items') or []
    if any(i.get('problem') == 'suspect' for i in items):
        tw = out.get('total_water_mm_to_day_9') or {}
        if len(tw) == 2:
            lo, hi = sorted(tw, key=tw.get)
            return [f"Suspect read: the {NAME[lo]} forecast shows {round(tw[lo])} mm of water over the next 9 days against {round(tw[hi])} mm in the {NAME[hi]}, so one of them is probably misread. The level could be wrong either way, and a real fly call could be hiding: ask Claude for a re-read before you decide."]
        return ["Suspect read: the two forecasts disagree wildly on total water, so one may be misread. The level could be wrong either way: ask Claude for a re-read before you decide."]
    def one(i):
        p = i['problem']
        return f"the {i['forecast']} forecast " + ('could not be read' if p == 'missing' else 'is a day old' if p == 'a day old' else f"is short ({i['versions']} of {i['expected']} versions)")
    head = "Half a read: " + ' and '.join(one(i) for i in items) + '.' if items else "Half a read: " + '; '.join(out.get('degraded') or ['a forecast was late or short']) + '.'
    bad = {i['forecast'] for i in items}; src = NAME.get((W or {}).get('source'))
    if verdict == 'FLY TOMORROW':
        if src in bad:
            m = (W or {}).get('if_missing_all_no')
            if m and not m['still_a_fly_call']: tail = f"{m['missing']} versions did not arrive: if they all said no, this would be {m['calling']} of {m['of']}, under the fly bar."
            elif m: tail = "The call stands even if every missing version said no."
            else: tail = "The call rests on an older run."
        elif src == 'American': tail = "The call rests on the American forecast, as every tested fly call did."
        else: tail = "The American forecast, which made every tested fly call, is the one affected: ask Claude for a re-read later this morning."
    elif 'American' in bad:
        tail = "Every tested fly call came from the American forecast, so today may read LOWER than it really is" + (": this could be a fly call" if verdict in ('POSSIBLE',) + QUIET else '') + (". Ask Claude for a re-read now if you are thinking of going." if verdict == 'LATE' else ". Ask Claude for a re-read later this morning.")
    else:
        tail = "The American forecast, which makes the fly calls, was read in full."
    return [head + ' ' + tail]

def half(r): return r.get('half') in (True, 'true')

def traveller(rows, today):
    """the newest earlier row (up to 9 back, whatever lies between) that offered a late option to travel on and whose
    stay has not ended"""
    for r in rows[:9]:
        w = r.get('why') or {}
        if r.get('verdict') == 'LATE' and (w.get('fly_today') or w.get('early_weather')) and w.get('stay_through') and D(w['stay_through']) + DAY >= today: return r
    return None

def held_flight(rows, storm_start):
    """is a flight probably held from a HEADS-UP for this storm (a heads-up in the earlier rows, newest first, for a
    storm starting within 2 days of storm_start, with no quiet morning since)?"""
    for r in rows:
        if r.get('verdict') in QUIET and not half(r): return False       # a full quiet read: the cancel was said then
        w = r.get('why') or {}
        if r.get('verdict') == 'HEADS-UP' and w.get('storm_starts') and storm_start and abs((D(w['storm_starts']) - D(storm_start)).days) <= 2: return True
    return False

def flight_day(W, today, away=None):
    """HEADS-UP: the day to book = the earlier of the two forecasts' fly days (when the other one is at 5 in 10 or more)"""
    F = D(W['fly_on']); o = W.get('other_forecast') or {}; early = False
    if o.get('would_fly_on') and o.get('calling') is not None and o.get('counted') and o['calling'] / o['counted'] >= 0.5:
        G = D(o['would_fly_on'])
        if today + DAY < G < F and not (away and away[0] <= G <= away[1] and not (away[0] <= F <= away[1])): F, early = G, True
    return F, early

def away_overlap(away, a, b):
    """does a trip from day a, flying home on day b, run into the away period? (home ON its first day is fine)"""
    return bool(away) and D(a) <= away[1] and D(b) > away[0]

ROAD_KINDS = ('fly', 'fly_european_only', 'possible', 'late_fly_today', 'late_light_weather', 'tracking', 'in_valley')
def build(out, rows=(), park='open', park_text='', away=None, roads=None):
    """-> dict(message, email, subject, kind)"""
    rows = list(rows); today = D(out['read']); tom = today + DAY
    verdict = out['verdict']; best = out.get('best') or {}; W = best.get('why') or {}
    L = []; tags = []
    ptext = f" ({park_text.strip().rstrip('.')})" if park_text else ''
    closed = park == 'closed'
    def done(kind, core, email=True):
        if out.get('season_over') and kind in ('quiet', 'quiet_note'): L.append("The storm season is over. Tell Claude to switch this watch off.")
        if roads is not None and kind in ROAD_KINDS:            # the highways right now: information, never part of the call (Phil, 25 Dec 2026)
            import roads as RD
            warn, last = RD.lines(roads)
            k = L.index('') if '' in L else len(L)
            L[k:k] = warn
            L.extend(['', last])
        sub = ('PARK CLOSED: ' if closed and kind not in ('quiet', 'away') else '') + core + ''.join(f" [{t}]" for t in tags)
        return dict(message='\n'.join(x for x in L if x is not None), email=bool(email), subject=f"Storm watch: {sub}", kind=kind)
    hr = half_read(out, verdict, W)
    if hr: tags.append('suspect read' if hr[0].startswith('Suspect') else 'half a read')
    unread = ["I could not read the park's alerts page: check it before you book the room."] if park == 'unread' else []
    if unread: tags.append('park page unread')
    hold = "Book only what you can cancel: the flight for credit and the AWD. Do not pay for a valley room. Check the park's page tonight; if it is still closed, going means waiting outside the gate (El Portal)."
    def away_line(likely, storm_start=None):
        tags.clear()
        held = held_flight(rows, storm_start) if storm_start else False
        L.append(f"A storm with a clear morning after it looks likely in Yosemite Valley around {f(likely)}, but the trip would run into your time away ({f(away[0])} to {f(away[1])}). " + ("Cancel the flight and car you hold from the heads-up." if held else "Nothing to do."))
        return done('away', 'a storm you cannot reach (away)' + ('; cancel the held flight' if held else ''), email=held)
    late_season = "Late season: the fresh snow melts fast. Be on the spot at first light on the clear morning." if out.get('late_season') else None
    spell = (out.get('long_spell') or {}).get('fires') is True
    yrow = next((r for r in rows if r.get('read') == str(today - DAY)), None)
    def march(a, b):
        if today <= MARCH_TO and today >= MARCH_FROM: return f"If this trip replaces your 3-7 March trip, move or cancel that lodge, flight and Jeep by {f(MARCH_TO)}; after that it costs."
        if away_overlap((dt.date(2027, 3, 3), dt.date(2027, 3, 7)), a, b) and today.year == 2027: return "This overlaps your 3-7 March bookings (lodge, flight, Jeep): they no longer move for free, so check what changing them costs before you book anything new."
        return None
    afternoon = "An afternoon read arrives by itself after 3:45 PM Eastern; it does not change the call."
    afternoon_hr = "An afternoon read arrives by itself after 3:45 PM Eastern; ask for the re-read before then."

    # ------------------------------------------------------------------ FLY TOMORROW and POSSIBLE
    if verdict in ('FLY TOMORROW', 'POSSIBLE'):
        if W.get('fly_on') != str(tom): raise ValueError(f"fly_on {W.get('fly_on')} is not tomorrow ({tom})")
        if away_overlap(away, W['fly_on'], W['fly_home_from']): return away_line(W['clear_day_most_likely'], W.get('storm_starts') or today)
        o = W.get('other_forecast') or {}; src = W['source']; on = NAME[other(src)]
        o_ok = o.get('calling') is not None and o.get('counted')
        euro_only = src == 'ecmwf' and o.get('level') not in ('FLY TOMORROW', 'POSSIBLE') and not (o_ok and o['calling'] / o['counted'] >= 0.6)
        fly = verdict == 'FLY TOMORROW' and not euro_only
        today_too = bool(o_ok and o.get('would_fly_on') == str(today) and o['calling'] / o['counted'] >= 0.5)       # the other forecast starts the snow on the travel day
        m = W.get('if_missing_all_no'); items = out.get('degraded_items') or []
        old_run = bool(hr) and any(i.get('forecast') == NAME[src] and i.get('problem') == 'a day old' for i in items)
        us_bad = bool(hr) and any(i.get('forecast') == 'American' for i in items)
        shaky = bool(fly and ((m and not m['still_a_fly_call']) or old_run or (hr and hr[0].startswith('Suspect')) or (src == 'ecmwf' and us_bad)))
        stay = f"the night of {f(W['stay_through'])}"
        warm = (W.get('rain_risk') or {}).get('level') in ('some', 'high')
        there = dt.date(2027, 3, 3) <= today <= dt.date(2027, 3, 7)          # he is in the valley on his own March trip
        us_missing = bool(hr) and any(i.get('forecast') == 'American' for i in items) and src == 'ecmwf'
        held = held_flight(rows, W['storm_starts'])
        if fly and closed: L.append(f"Storm watch: fly call for tomorrow ({f(W['fly_on'])}), ON HOLD: the park is closed right now{ptext}."); core = f"fly call for {f(W['fly_on'])} on hold"
        elif fly and today_too: L.append(f"Storm watch: FLY, today if you can, tomorrow ({f(W['fly_on'])}) at the latest." + (" Subject to a re-read." if shaky else '')); core = f"FLY, today if you can, {f(W['fly_on'])} at the latest" + (', warm storm' if warm else '')
        elif shaky: L.append(f"Storm watch: FLY TOMORROW ({f(W['fly_on'])}), subject to a re-read."); core = f"FLY TOMORROW ({f(W['fly_on'])}), subject to a re-read" + (', warm storm' if warm else '')
        elif fly:
            extra_ = ', '.join(x for x in ('a warm storm' if warm else '', 'led by the European forecast' if src == 'ecmwf' else '') if x)
            L.append(f"Storm watch: FLY TOMORROW ({f(W['fly_on'])})" + (f", {extra_}." if extra_ else '.'))
            core = f"FLY TOMORROW ({f(W['fly_on'])})" + (', warm storm' if warm else '') + (', European-led' if src == 'ecmwf' else '')
        elif verdict == 'FLY TOMORROW':
            L.append(f"Storm watch: possible storm, not a fly call. Only the European forecast says fly tomorrow ({f(W['fly_on'])}), and it has no track record. Your call."); core = f"possible storm, European forecast only (would fly {f(W['fly_on'])})"
        elif us_missing: L.append("Storm watch: possible storm on half a read: it could be a fly call." + (f" The park is closed right now{ptext}." if closed else '')); core = f"possible storm, could be a fly call: re-read needed (would fly {f(tom)})"
        else: L.append("Storm watch: possible storm. Below your bar: your call." + (f" The park is closed right now{ptext}." if closed else '')); core = f"possible storm, your call (would fly {'today or ' if today_too else ''}{f(tom)})"
        if closed and not fly and verdict == 'FLY TOMORROW': L.append(f"The park is closed right now{ptext}.")
        L.extend(unread); L.extend(hr)
        if today_too:
            L.append(f"Warning: the {on} forecast ({o['calling']} of {o['counted']}) starts the snow tomorrow ({f(tom)}), your travel day.")
        elif W.get('timing_conflict'):
            pct = o.get('wet_tomorrow_share')
            L.append(f"Warning: the {on} forecast has snow or rain tomorrow ({f(tom)}), your travel day" + (f" ({round(pct * 100)}% of its versions)" if pct is not None else '') + ". Take the earliest flight you can.")
        if fly and src == 'ecmwf' and o_ok:
            L.append(f"Note: this call is led by the European forecast, which has no track record of its own; the American forecast backs it at {o['calling']} of {o['counted']}.")
        rr = W.get('rain_risk') or {}
        if fly and warm:
            L.append(f"Warning: a warm storm. Rain risk {rr['level']}: {rr.get('versions_too_warm')} of {rr.get('counted')} versions are too warm for snow on the valley floor, and storms this warm gave real snow about 1 time in 3.")
        if verdict == 'POSSIBLE' and W.get('short_run'):
            L.append("Enough versions agree for a fly call among those that arrived, but too few arrived. Ask Claude for a re-read later this morning.")
        if verdict == 'POSSIBLE' and euro_only:
            L.append("This comes from the European forecast alone, which has no track record.")
        if there: L.append(f"You are in the valley on your March trip: stay for this one. Extend the room through {stay} and move the flight home to {f(W['fly_home_from'])} or later.")
        elif closed and fly: L.append("Book only what you can cancel: tomorrow's flight (for credit) and the AWD. Not the valley room. Check the park's page tonight: reopened" + (" and the re-read confirms" if shaky else '') + " = fly tomorrow and book the room then; still closed = cancel both.")
        elif closed: L.append("If you want to go: book only what you can cancel (tomorrow's flight for credit, the AWD), not the valley room, and check the park's page tonight: still closed = cancel both.")
        elif today_too:
            L.append(("Do now: " if fly else "If you go: ") + f"fly to Fresno TODAY if you can, sleep in Fresno, Mariposa or El Portal, and enter by Highway 140 tomorrow morning. If you cannot, take the first flight tomorrow and drive straight in: expect snow on the drive. Valley room from tomorrow night through {stay}, and an AWD with chains."
                     + (" Use a fare you can cancel, ask Claude for a re-read, and pay for the room once it confirms; if it does not, cancel the flight and the car." if shaky else ''))
        elif shaky:
            L.append(f"Do now: book a flight to Fresno for tomorrow ({f(tom)}) on a fare you can cancel for credit, and an AWD with chains, and ask Claude for a re-read. Pay for the valley room (tomorrow night through {stay}) once the re-read confirms; if it does not, cancel the flight and the car.")
        elif fly: L.append(f"Do now: book, in this order, the valley room from tomorrow night through {stay}, a flight to Fresno for tomorrow ({f(tom)}), and an AWD with chains.")
        else: L.append(f"If you go: a flight to Fresno tomorrow ({f(tom)}), the valley room from tomorrow night through {stay}, and an AWD with chains." + (" Book only what you can cancel until the re-read." if hr and hr[0].startswith('Suspect') else ''))
        if fly and held and not closed and not there: L.append("If you hold a flight from the heads-up for another day, move it to " + ("today or tomorrow." if today_too else "tomorrow."))
        if not fly and not there:
            L.append("If you pass: cancel the flight and car you hold from the heads-up before the flight departs. The afternoon read is the last look." if held
                     else "If you pass: nothing to cancel." + ('' if today_too else " Tomorrow is the last dry day, so the most tomorrow's message can offer is a same-day flight."))
        c_ = closure(out, closed=closed)
        if fly and (out.get('closure_risk') or {}).get('level') == 'HIGH': L.append(c_)
        if not closed: L.append(late_season)
        L.append('')
        if today_too: L.append(f"Snow starts {f(tom)} ({on}) or {f(W['storm_starts'])} ({NAME[src]}). " + clear_line(W))
        else: L.append(f"Snow starts {f(W['storm_starts'])}. " + clear_line(W))
        L.append(counts(W, bar=True))
        w1 = W.get('if_1c_warmer')
        if W.get('temperature_edge') and w1:
            short = (W.get('strong_bar') or 0) - w1[0]
            L.append(f"Close call on temperature: if 1 C warmer it is {w1[0]} of {w1[1]}" + (f", {short} short of a fly call." if fly and short > 0 else ", under this level's bar."))
        if fly and W.get('storm_snow_in') is not None: L.append(f"Snow: the forecast's own figure is about {inches(W['storm_snow_in'])} in; real totals in cold storms run about double.")
        L.append(blend(out, W['storm_starts'], own=not fly))
        if closed and fly: pass
        elif fly and warm: L.append("Odds: lower than the usual 8 in 10 for a fly call, because the storm is warm (see the warning above).")
        elif fly and src == 'gefs': L.append("Odds: about 8 in 10 (all 8 past calls like this paid, but 8 is few); about 7 in 10 counting park closures.")
        elif fly: L.append("Odds: close to the tested case when the American forecast also calls it: expect about 8 in 10 on paper, about 7 in 10 counting park closures. No European-led call has been tested on its own.")
        elif euro_only: L.append("Odds: unknown. Every tested fly call came from the American forecast.")
        else: L.append("Odds: about even. 5 of 8 past calls like this gave a shot morning you could reach, and 8 is few.")
        rk = risks(out, W, closed=closed, quiet_low=bool(W.get('temperature_edge')))
        if fly and warm: rk = [x for x in rk if not x.startswith('Rain risk')]
        L.extend([x for x in rk if not (fly and x == c_ and (out.get('closure_risk') or {}).get('level') == 'HIGH')])
        if fly: L.append(march(W['fly_on'], W['fly_home_from']))
        tight = bool(away) and D(W['fly_home_from']) == away[0]
        if tight:
            for k_, x_ in enumerate(L):
                if x_ and f"Fly home {f(W['fly_home_from'])} or later." in x_: L[k_] = x_.replace(f"Fly home {f(W['fly_home_from'])} or later.", f"Fly home {f(W['fly_home_from'])}, the day your time away starts: no spare day if the clear morning slips.")
        if spell and not tight: L.append(f"A long snowy spell is building: the stay could run past {f(W['stay_through'])}. Book a flight home you can move.")
        if closed: L.append(late_season)
        L.append(("Enter by Highway 140. " if fly and not today_too and not closed and not there else '') + (afternoon_hr if hr else afternoon))
        return done('fly' if fly else 'fly_european_only' if verdict == 'FLY TOMORROW' else 'possible', core)

    # ------------------------------------------------------------------ HEADS-UP
    if verdict == 'HEADS-UP':
        F, early = flight_day(W, today, away)
        if away_overlap(away, F, W['fly_home_from']): return away_line(W['clear_day_most_likely'], W.get('storm_starts') or today)
        o = W.get('other_forecast') or {}; on = NAME[other(W['source'])]; me = NAME[W['source']]
        extra = ([f"The park is closed right now{ptext}. Book only what you can cancel."] if closed else []) + unread + hr
        early_line = f"The {on} forecast starts the snow earlier ({f(o['storm_starts'])}) than the {me} ({f(W['storm_starts'])}): plan on the earlier, a flight is easier to move later than earlier." if early else None
        yrow = rows[0] if rows and 1 <= (today - D(rows[0]['read'])).days <= 3 else None
        yw = (yrow or {}).get('why') or {}
        if yrow and yrow.get('verdict') == 'HEADS-UP' and yw.get('storm_starts') and yw.get('fly_on') and abs((D(yw['storm_starts']) - D(W['storm_starts'])).days) <= 2:
            yF, _ = flight_day(yw, D(yrow['read']), away)
            same_clear = not yw.get('clear_day_most_likely') or yw['clear_day_most_likely'] == W['clear_day_most_likely']
            if yF == F and not same_clear:
                L.append(f"Storm watch: heads-up update. Same day to fly ({f(F)}), but the clear morning is now around {f(W['clear_day_most_likely'])} (it was {f(yw['clear_day_most_likely'])}): book the flight home for {f(W['fly_home_from'])} or later.")
                L.extend(extra); L.append(counts(W))
                return done('heads_up_moved', f"heads-up, clear morning moved to {f(W['clear_day_most_likely'])}")
            if yF == F:
                L.append(f"No change: still a heads-up for snow starting {f(W['storm_starts'])}. The fly-or-not call would come on the morning of {f(F - DAY)}, to fly {f(F)}.")
                L.extend(extra)
                return done('heads_up_no_change', 'heads-up, no change', email=bool(extra))
            L.append(f"Storm watch: heads-up update. The day to fly has moved {abs((F - yF).days)} day{'s' if abs((F - yF).days) != 1 else ''} {'later' if F > yF else 'earlier'}, to {f(F)} (it was {f(yF)}): move the flight and the car. The fly-or-not call would come on the morning of {f(F - DAY)}.")
            L.extend(extra); L.append(early_line)
            L.append(f"The earliest start for the snow is now {f(o['storm_starts'] if early else W['storm_starts'])}. Clear morning around {f(W['clear_day_most_likely'])}."); L.append(counts(W)); L.append(blend(out, W['storm_starts'])); L.extend(risks(out, W, closed=closed, heads=True))
            return done('heads_up_moved', f"heads-up, fly day moved to {f(F)}")
        L.append("Storm watch: heads-up. Snow looks set to start " + (f"between {f(o['storm_starts'])} and {f(W['storm_starts'])}." if early else f"{f(W['storm_starts'])}."))
        L.extend(extra)
        L.append(f"Do now: (1) book a flight to Fresno for {f(F)}, home {f(W['fly_home_from'])} or later, on a fare you can cancel for credit (main cabin, not basic economy); (2) hold a refundable AWD at Fresno with chains from that day; (3) look at valley rooms from that night but do not book yet; (4) tell your boss one may be building.")
        if held_flight(rows, W['storm_starts']) is False and any(r.get('verdict') == 'HEADS-UP' and (r.get('why') or {}).get('storm_starts') and abs((D(r['why']['storm_starts']) - D(W['storm_starts'])).days) > 2 for r in rows[:3]): L.append("This is a different storm from the earlier heads-up: if you hold a flight from that one, move it to this day.")
        L.append('')
        L.append(early_line)
        L.append(f"The fly-or-not call would come on the morning of {f(F - DAY)}, to fly {f(F)}. Clear morning around {f(W['clear_day_most_likely'])}.")
        L.append(counts(W)); L.append(blend(out, W['storm_starts'])); L.extend(risks(out, W, closed=closed, heads=True))
        L.append("About half of these go on to a fly call."); L.append(late_season)
        return done('heads_up', f"heads-up: book a flight for {f(F)}")

    # ------------------------------------------------------------------ LATE
    if verdict == 'LATE' and dt.date(2027, 3, 3) <= today <= dt.date(2027, 3, 7):
        L.append(f"Storm watch: a storm is arriving while you are in the valley on your March trip. {clear_line(W, home=False, stay=False)} Keep the room through {f(W['stay_through'])} and move the flight home to {f(W['fly_home_from'])} or later.")
        if closed: L.append(f"The park is closed right now{ptext}. If the notice does not say guests may stay, ask the front desk.")
        L.extend(hr); L.append(counts(W)); L.append(blend(out)); L.extend(risks(out, None, inside=True, rain=False, closed=closed))
        return done('in_valley', f"a storm while you are in the valley: clear morning {f(W['clear_day_most_likely'])}")
    if verdict == 'LATE':
        ft, ew = W.get('fly_today'), W.get('early_weather')
        src = NAME[W['source']]; o = W.get('other_forecast') or {}; on = NAME[other(W['source'])]
        o_ok = o.get('calling') is not None and o.get('counted')
        alone = W['source'] == 'ecmwf' and not (o_ok and o['calling'] / o['counted'] >= 0.6)
        if ft:
            if away_overlap(away, today, W['fly_home_from']): return away_line(W['clear_day_most_likely'], W.get('storm_starts') or today)
            strong = ft.get('grade') == 'strong' and not alone
            L.append(("Storm watch: late, but a strong option: a flight TODAY still gets you in. Not a call: your choice." if strong
                      else "Storm watch: late and weak. A flight TODAY would still get you in, but it rests on the European forecast alone. Not a call." if alone
                      else "Storm watch: late, but an option: a flight TODAY still gets you in. Below your bar. Not a call: your choice.") + (f" The park is closed right now{ptext}." if closed else ''))
            L.extend(unread); L.extend(hr)
            go = f"fly to Fresno today, sleep in Fresno, Mariposa or El Portal, enter by Highway 140 tomorrow morning, valley room from tomorrow night through the night of {f(W['stay_through'])}, AWD with chains."
            if closed: L.append("Check the park's page before you leave for the airport: still closed = do not go. If it has reopened and you go: " + go)
            else: L.append("If you go: " + go + " Check the park and Highway 140 are open before driving up.")
            if held_flight(rows, W['storm_starts']): L.append("If you hold a flight from the heads-up for a later day, move it to today; if you pass, cancel it for credit.")
            L.append('')
            L.append(f"Strength: {W['calling']} of {W['counted']} {src} versions" + ('' if alone else ", as strong as a fly call, one day late" if ft.get('grade') == 'strong' else ", under the fly bar") + f"; the {on} forecast " + ("was not read." if not o_ok else f"{of(o['calling'], o['counted'])}."))
            if alone: L.append("It rests on the European forecast alone, which has no track record.")
            w1 = W.get('if_1c_warmer')
            if w1 and w1[1] and w1[0] / w1[1] < 0.6: L.append(f"Close call on temperature: if 1 C warmer, only {w1[0]} of {w1[1]} versions would call it.")
            L.append(f"The snow starts tomorrow ({f(W['storm_starts'])}). Be at the park entrance by late morning tomorrow: in past cases the snow never began before then, but 7 times in 10 it began later that day.")
            L.append(clear_line(W))
            if ew: L.append(f"Tomorrow's weather is forecast as only {'rain' if ew['late_only_by'] == 'rain' else 'a dusting'}; the real snow starts {f(ew['real_snow_starts'])}.")
            L.append(blend(out, (ew or {}).get('real_snow_starts') or W['storm_starts']))
            if not closed:
                L.append("Odds: unknown for the European forecast alone. The record (about 3 in 4) is for bets the American forecast led." if alone
                         else "Odds: a clear morning with fresh snow followed about 3 times in 4 on late bets like this, strong or not (a small record; closures not counted).")
            L.extend(risks(out, W, closed=closed)); L.append(late_season)
            return done('late_fly_today', 'late, strong option to fly today' if strong else 'late, weak option to fly today (European forecast only)' if alone else 'late, option to fly today (below your bar)')
        if ew:
            if away_overlap(away, tom, W['fly_home_from']): return away_line(W['clear_day_most_likely'], W.get('storm_starts') or today)
            what = 'rain' if ew['late_only_by'] == 'rain' else 'a dusting'
            when_ = 'today and tomorrow' if ew.get('today') in ('rain', 'dusting') else 'tomorrow'
            L.append(f"Storm watch: no fly call, because {what} falls {when_}, before you could arrive. The real snow starts {f(ew['real_snow_starts'])}. Information, not a call: your choice." + (f" The park is closed right now{ptext}." if closed else ''))
            L.extend(unread); L.extend(hr)
            tv = traveller(rows, today)
            if tv: L.append(f"If you travelled on the late option of {f(tv['read'])}: you are in ahead of the real snow. {clear_line(W)}")
            L.append(f"Without the {'rain' if what == 'rain' else 'dusting'} this would be " + ("a fly call." if ew.get('would_be_if_it_did_not_count') == 'strong' else "a possible storm."))
            if closed: L.append(hold)
            else: L.append(f"If you go: a flight to Fresno tomorrow ({f(tom)}), the valley room from tomorrow night through the night of {f(W['stay_through'])}, and an AWD with chains.")
            if held_flight(rows, ew['real_snow_starts']): L.append("If you hold a flight from the heads-up and pass, cancel it for credit before it departs.")
            L.append('')
            L.append("Flying tomorrow means driving in through rain, not snow: a forecast of rain alone never came with an inch of snow on the valley floor in the record." if what == 'rain'
                     else "Flying tomorrow means driving in through a forecast dusting, which turned into an inch or more about 1 time in 12.")
            L.append(clear_line(W))
            L.append(counts(W)); L.append(blend(out, ew['real_snow_starts'], own=True))
            if not closed: L.append("Odds: not well known. Mornings like this are rare: one in ten winters on the main record, and 2 of 4 paid on the longer one.")
            L.extend(risks(out, W, closed=closed, label='Rain risk for the storm itself')); L.append(late_season)
            return done('late_light_weather', f"no fly call, late only by {what}")
        # storm under way
        went = traveller(rows, today)
        base = f"A storm is under way in Yosemite Valley: {W['calling']} of {W['counted']} {src} versions call a clear day with 5 in or more around {f(W['clear_day_most_likely'])}."
        mail = False
        if went:
            ow = went.get('why') or {}
            L.append(base + " If you are at home: too late to get in ahead of it, nothing to do.")
            s = f"If you travelled on the late option of {f(went['read'])}: clear morning most likely {f(W['clear_day_most_likely'])}. "
            if ow.get('stay_through') and D(W['stay_through']) > D(ow['stay_through']):
                nd = (D(W['stay_through']) - D(ow['stay_through'])).days
                s += f"The window is now {nd} day{'s' if nd != 1 else ''} later than on {f(went['read'])}: keep the room through {f(W['stay_through'])} (it was {f(ow['stay_through'])}), and fly home {f(W['fly_home_from'])} or later."
            else: s += f"Keep the room through {f(W['stay_through'])} and fly home {f(W['fly_home_from'])} or later."
            L.append(s); mail = True
            if closed: L.append(f"The park is closed right now{ptext}. If you are inside and the notice does not say guests may stay, ask the front desk; if you are on the way, check the park's page before driving up.")
            L.extend(unread)
        else:
            L.append(base + " Too late to get in ahead of it: nothing to do.")
            if held_flight(rows, today): L.append("If you booked the flight at the heads-up, cancel it for credit, and release the car."); mail = True
        L.extend(hr)
        later = next((c for c in (out.get('calls') or []) if c.get('level') == 'HEADS-UP' and c.get('storm_starts') and c.get('fly_on')), None)
        if later:
            F, _ = flight_day(later, today, away)
            if not away_overlap(away, F, later['fly_home_from']):
                L.append(f"Behind it, a heads-up: snow looks set to start again {f(later['storm_starts'])}. The fly-or-not call would come on the morning of {f(F - DAY)}, to fly {f(F)}. Book a flight for that day on a fare you can cancel for credit, and hold a refundable AWD with chains.")
                L.append(counts(later)); mail = True
        return done('late_under_way', f"storm under way; if you flew, keep the room through {f(W['stay_through'])}" if went else 'storm under way', email=mail or bool(hr))

    # ------------------------------------------------------------------ TRACKING
    if verdict == 'TRACKING':
        ec = out.get('earlier_call') or {}; tr = out.get('tracking') or {}; fd = tr.get('first_dry_day_after_snow') or {}
        old = D(ec['clear_day']) if ec.get('clear_day') else None; old_stay = D(ec['stay_through']) if ec.get('stay_through') else None
        if ec.get('fly_on') and ec.get('stay_through') and away_overlap(away, ec['fly_on'], D(ec['stay_through']) + DAY):
            tags.clear(); L.append("No storm you can act on: the one called earlier is running while you are away.")
            return done('away', 'a storm while you are away', email=False)
        park_in = ([f"The park is closed right now{ptext}. If you are inside and the notice does not say guests may stay, ask the front desk; if you are on the way, check the park's page before driving up."] if closed else []) + unread
        same = bool(W.get('clear_day_window')) and old is not None and -2 <= (D(W['clear_day_most_likely']) - old).days <= 3
        if same:
            aim = D(W['clear_day_most_likely']); keep = max(D(W['stay_through']), old_stay or aim); home = max(D(W['fly_home_from']), keep + DAY)
            detail = clear_line(W, home=False, stay=False) + f" {W['calling']} of {W['counted']} {NAME[W['source']]} versions call it."
        else:
            es = ec.get('source') if ec.get('source') in fd else next(iter(fd), None)
            if not es:
                if out.get('reread_advised'):
                    L.append("Storm watch: today's read was incomplete, so there is no update on your storm. Yesterday's plan stands.")
                else:
                    L.append("Storm watch: today's forecast no longer shows the storm you were called for. If you are there, go by the sky and the park's page. If you have not left, do not go on this one, and cancel any flight or car you still hold.")
                L.extend(park_in); L.extend(hr); L.extend(risks(out, None, inside=True, rain=False, closed=closed))
                return done('tracking_lost', 'no update on your storm' if out.get('reread_advised') else 'the storm has dropped out of the forecast')
            aim = D(fd[es]['day'])
            if old is not None and aim < old - DAY: aim = old            # a dry gap before the main snow is not the clear morning
            keep = max(aim + DAY, old_stay or aim); home = keep + DAY
            detail = f"Clear morning most likely {f(aim)}" + (f": {fd[es]['versions_dry']} of {fd[es]['counted']} {NAME[es]} versions have it dry." if D(fd[es]['day']) == aim else ", as first given.")
        moved = old is not None and aim != old
        longer = bool(old_stay and keep > old_stay)
        nn = (keep - old_stay).days if longer else 0
        L.append(f"Storm watch: the clear morning has moved to {f(aim)} (it was {f(old)})" + (f": {nn} more night{'s' if nn != 1 else ''} needed." if longer else '.') if moved else f"Storm watch: storm on track; {nn} more night{'s' if nn != 1 else ''} needed." if longer
                 else "Storm watch: storm on track." if same else "Storm watch: no fresh call on your storm today; the plan stands.")
        if ec.get('fly_on') == str(today):
            if closed: L.append("Travel day: the park is closed. Do not fly on this one; cancel the flight and the car unless the park's page shows it has reopened.")
            elif W.get('storm_under_way') or W.get('storm_starts') == str(today): L.append("Travel day: the forecast now has the storm starting today. If you have not left, you may be driving in through snow: check the park and Highway 140 before you commit.")
            elif W.get('storm_starts'): L.append(f"Travel day: snow still starts {f(W['storm_starts'])}. " + ("Go." if ec.get('level') == 'FLY TOMORROW' else "If you are going, go."))
        L.extend(park_in); L.extend(hr)
        L.append(detail)
        if old_stay and keep > old_stay: L.append(f"Extend the room through {f(keep)} (it was {f(old_stay)}), and fly home {f(home)} or later.")
        else: L.append(f"Keep the room through {f(keep)}, as planned, and fly home {f(home)} or later.")
        if away_overlap(away, keep, home): L.append(f"That runs into the days you are away (from {f(away[0])}): your call which gives.")
        L.append(blend(out)); L.extend(risks(out, None, inside=True, rain=False, closed=closed)); L.append(late_season)
        if ec.get('level') == 'POSSIBLE': L.append("If you passed on this one: nothing to do, apart from cancelling any flight or car you still hold from the heads-up.")
        return done('tracking', (f"clear morning moved to {f(aim)}" + (f", keep the room through {f(keep)}" if longer else '')) if moved else f"on track, keep the room through {f(keep)}" if longer else f"on track, clear morning {f(aim)}")

    # ------------------------------------------------------------------ quiet days
    if verdict not in QUIET: raise ValueError(f"unknown verdict {verdict!r}")
    us = next((i for i in (out.get('degraded_items') or []) if i.get('forecast') == 'American'), None) if out.get('reread_advised') else None
    prev = next((r for r in rows[:4] if not (r.get('verdict') in QUIET and half(r))), None)        # skip mornings that were not a full read
    if prev is not None and (today - D(prev['read'])).days > 4: prev = None
    pw = (prev or {}).get('why') or {}; ys = pw.get('storm_starts')
    prev_away = bool(prev and pw.get('fly_on') and pw.get('fly_home_from') and away_overlap(away, flight_day(pw, D(prev['read']), away)[0], pw['fly_home_from']))
    travelled = traveller(rows, today)
    if us:
        tags.clear()
        what = 'could not be read' if us['problem'] == 'missing' else 'is a day old' if us['problem'] == 'a day old' else f"is short ({us['versions']} of {us['expected']} versions)"
        seen = (f"What was read has a storm under your bar ({W['calling']} of {W['counted']} {NAME[W['source']]} versions" + (f", snow from {f(W['storm_starts'])}" if W.get('storm_starts') else '') + ")." if W.get('calling') is not None and W.get('source')
                else "What was read shows no storm worth chasing.")
        L.append(f"No all-clear today: the American forecast, which makes the fly calls, {what}. {seen} Ask Claude for a re-read later this morning.")
        if prev and prev.get('verdict') == 'HEADS-UP' and ys and not prev_away: L.append(f"The heads-up for snow starting {f(ys)} stands until a full read: keep any flight you booked.")
        if travelled:
            tw_ = travelled.get('why') or {}
            L.append(f"If you travelled on the late option of {f(travelled['read'])}: no update today. The plan stands: keep the room through {f(tw_['stay_through'])}.")
        return done('quiet', 'NOT an all-clear: American forecast not read in full', email=True)
    kept = bool(prev and prev.get('verdict') == 'POSSIBLE' and held_flight(rows[1:], ys))
    if kept: L.append("If you passed on yesterday's possible storm and still hold a flight or car from the heads-up, cancel them now.")
    if travelled:
        tw_ = travelled.get('why') or {}
        L.append(f"If you travelled on the late option of {f(travelled['read'])}: today's read has no call on that storm. The plan stands (keep the room through {f(tw_['stay_through'])}" + (f", fly home {f(tw_['fly_home_from'])} or later" if tw_.get('fly_home_from') else '') + "); ask Claude for a read on it.")
    if prev and prev.get('verdict') == 'HEADS-UP' and ys and not prev_away:
        if verdict == 'UNDER THE BAR' and W.get('storm_starts') and abs((D(W['storm_starts']) - D(ys)).days) <= 2 and W.get('storm_starts') == str(tom + DAY):
            L.append(f"The heads-up for snow starting {f(ys)} has not firmed up into a call: {counts(W)[:-1]}, under your bar. Tomorrow is the last dry day: the afternoon read is the last look. If it has not firmed up by then, cancel the flight before it departs, and release the car.")
        elif verdict == 'UNDER THE BAR' and W.get('storm_starts') and abs((D(W['storm_starts']) - D(ys)).days) <= 2:
            L.append(f"The heads-up for snow starting {f(ys)} did not firm up into a call: {counts(W)[:-1]}, under your bar, with the storm now too close to fly ahead of. If you booked the flight, cancel it for credit, and release the car.")
        else:
            L.append(f"The heads-up for snow starting {f(ys)} has faded. If you booked the flight, cancel it for credit, and release the car.")
            if W.get('storm_starts') and W.get('calling') is not None and D(W['storm_starts']) > today:
                L.append(f"A weaker signal remains for snow starting {f(W['storm_starts'])} ({W['calling']} of {W['counted']} {NAME[W['source']]} versions): nothing to act on yet.")
            elif best.get('first_day') and not W:
                p = {k: (best.get(k) or {}).get('payoff_5in') for k in ('gefs', 'ecmwf')}; bits = [f"{p[k][0]} of {p[k][1]} {NAME[k]}" for k in ('gefs', 'ecmwf') if p[k]]
                L.append(f"Still being watched: a possible storm around {f(best['first_day'])}" + (f" ({', '.join(bits)} versions)" if bits else '') + ". Keep the flight credit.")
        L.extend(hr)
        return done('heads_up_faded', 'the heads-up has faded: cancel the flight')
    nb = out.get('nbm') if isinstance(out.get('nbm'), dict) else {}
    st = nb.get('storm') or {}
    blend_note = bool(out.get('nbm_own_fly_tomorrow')) and st.get('total') is not None and bool(st.get('starts')) and bool(st.get('clear_likely'))
    if (spell or blend_note) and not away_overlap(away, tom, tom + 6 * DAY):
        L.append("No fly call today. For information:" if (kept or travelled) else "No fly call today and nothing you need to do. For information:")
        L.extend(hr)
        if spell:
            a = out['long_spell']['american']
            L.append(f"A long snowy spell is building: {a['versions']} of {a['counted']} American versions give 8 in or more over the next 7 days, and tomorrow ({f(tom)}) is the last dry day. Stays for spells like this ran about 8 days, up to 14, before a clear morning.")
        if blend_note:
            small = float(st['total']) < 5
            rec = "Readings of 5 in or more from the blend were followed by a clear morning with fresh snow about 6 times in 10." if out.get('nbm_own_fly_size') == '5 in+' else "Readings of 3 in or more from the blend were followed by a clear morning with fresh snow a bit over half the time."
            L.append(f"The Weather Service blend shows about {inches(st['total'])} in on the valley floor" + (" (under your 5 in)" if small else '') + f": tomorrow dry, snow from {f(st['starts'])}, clear around {f(st['clear_likely'])}. {rec}")
        p = {k: (best.get(k) or {}).get('payoff_5in') for k in ('gefs', 'ecmwf')} if not W else {}
        bits = [f"{NAME[k]} {p[k][0]} of {p[k][1]}" for k in ('gefs', 'ecmwf') if p.get(k)]
        if bits: L.append("Both forecasts are under your bar today (" + ', '.join(bits) + ").")
        L.append(f"Going on this would mean flying tomorrow ({f(tom)}). Information, not a call: your choice.")
        return done('quiet_note', ('cancel the held flight; ' if kept else '') + ('no fly call; a long snowy spell is building' if spell else f"no fly call; blend shows {inches(st['total'])} in from {f(st['starts'])}"), email=spell or out.get('nbm_own_fly_size') == '5 in+' or kept or bool(travelled))
    both = '' if hr else " (Both forecasts read.)"; watching = False
    if verdict == 'UNDER THE BAR' and W.get('calling') is not None:
        L.append(f"Nothing to act on. A storm is forecast" + (f" from {f(W['storm_starts'])}" if W.get('storm_starts') else ", already starting") + f", but only about half the versions give 5 in and a clear morning ({counts(W)[:-1]}): under your bar."
                 + (" Tomorrow is the last dry day, so the most tomorrow's message can offer is a same-day flight." if W.get('storm_starts') == str(tom + DAY) else ''))
        return done('quiet', ('cancel the held flight; ' if kept else '') + 'nothing to act on (a storm under your bar)', email=kept or bool(travelled))
    elif verdict == 'WATCHING' and best.get('first_day') and not W and any((best.get(k) or {}).get('payoff_5in') and best[k]['payoff_5in'][1] and best[k]['payoff_5in'][0] / best[k]['payoff_5in'][1] >= 0.3 for k in ('gefs', 'ecmwf')):
        p = {k: (best.get(k) or {}).get('payoff_5in') for k in ('gefs', 'ecmwf')}; bits = [f"{p[k][0]} of {p[k][1]} {NAME[k]}" for k in ('gefs', 'ecmwf') if p[k]]
        L.append(f"Nothing to act on. Watching a possible storm around {f(best['first_day'])}" + (f" ({', '.join(bits)} versions)" if bits else '') + ": too weak or too far off to call." + both)
        watching = True
    else:
        L.append("No storm worth chasing in the forecast." + both)
    if yrow and yrow.get('verdict') in QUIET and (yrow.get('long_spell_fires') in (True, 'true') or yrow.get('nbm_own_fly_tomorrow') in (True, 'true')):
        L.append("Yesterday's note is not repeated: its day to fly is today, and nothing new backs it. If you are travelling on it, ask Claude for a read on that storm.")
    L.extend(hr)
    return done('quiet', ('cancel the held flight; ' if kept else '') + ('nothing to act on (watching)' if watching else 'no storm') + ('; the season is over, switch the watch off' if out.get('season_over') else ''), email=kept or bool(travelled))

def load_out(path):
    t = open(path).read()
    k = t.rfind('\nVERDICT:')
    if k >= 0: t = t[:k]
    o = json.loads(t)
    if not isinstance(o, dict): raise ValueError('the watcher output is not a JSON object')
    return o

def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('-'): print(__doc__); sys.exit(1)
    verdict = '?'; note_ = ''
    try:
        out = load_out(a[0]); verdict = out.get('verdict')
        opt = lambda k, n=1: (a[a.index(k) + 1: a.index(k) + 1 + n] if k in a else None)
        park = (opt('--park') or ['unread'])[0]
        if park not in ('open', 'closed', 'unread'): park = 'unread'
        text = (opt('--park-text') or [''])[0]
        aw = opt('--away', 2); away = (D(aw[0]), D(aw[1])) if aw and len(aw) == 2 else None
        if '--rows' in a: rows = json.load(open(opt('--rows')[0]))
        else:
            try:
                import watch
                rows = watch.sql("select data->>'read' as read, data->>'verdict' as verdict, data->'long_spell'->>'fires' as long_spell_fires, data->>'nbm_own_fly_tomorrow' as nbm_own_fly_tomorrow, "
                                 "data->>'reread_advised' as half, data->'best'->'why' as why from app_logs where message like 'yose_storm_watch3:%' "
                                 f"and data->>'read' < '{out['read']}' order by created_at desc limit 24")
                for r in rows:
                    if isinstance(r.get('why'), str): r['why'] = json.loads(r['why'])
                seen = set(); rows = [r for r in rows if not (r['read'] in seen or seen.add(r['read']))]      # the newest row of each morning
            except Exception as e:
                rows = []; note_ = "Earlier mornings could not be read: if you hold a flight or are travelling on an earlier message, ask Claude."
                print('earlier rows could not be read: ' + str(e)[:100], file=sys.stderr)
        rd = None
        if '--roads' in a:                                      # a missing or broken file = "could not read", never "open"
            try: rd = json.load(open(opt('--roads')[0])); rd['roads']
            except Exception: rd = {'read': False}
        try: m = build(out, rows, park, text, away, rd)
        except Exception:
            if rd is None: raise
            m = build(out, rows, park, text, away)               # the roads must never cost him the message
        if note_: m['message'] += '\n' + note_
    except Exception as e:
        m = dict(message=f"Storm watch: the message could not be built (verdict: {verdict}; {type(e).__name__}: {str(e)[:80]}). This is not an all-clear: ask Claude to read today's storm watch.", email=True, subject='Storm watch: message could not be built', kind='error')
    print(json.dumps(m, indent=1))

if __name__ == '__main__':
    main()
