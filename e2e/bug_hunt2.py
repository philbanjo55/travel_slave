"""Bug hunt 2 (7 Dec 2026): one check per app fix, on the test robot trip (7e57bed0-...-0004), checks bh2-*.

  R1  T's day plans read per date: a day 2+ back still has "T said NN%" on its review and a route on the old Planner's Map.
  R2  review marks per day: a mark earned on another day is a grey hint ("Go back · Sun"), not this day's lit button,
      and "Missed it" on this day never clears it.
  R3  a setting changed on the stop page re-plans even when the page is left within 1 s (the 4 s wait outlives the page).
  R4  today's stop page: the best window is the best LEFT today ("best left today", chart "BEST LEFT"); another day keeps
      "best of the day".
  R6  Accept on a weak signal: the apply's answer is held back past the app's 20 s wait (fault 'slow', fetchGuard): the
      bar says "No answer in time: it may have applied. Checking…", then "Plan accepted", never "Not applied".
  R7  partial photo uploads: not checked here (needs Android's photo picker and a fault on one picture of several).
  R8  a Tell T note kept offline and refused by the server once there is signal: "Not sent: “X” · <reason>" with Retry
      and ✕; Retry with the server back reads it exactly once.

The robot trip is the only trip the test build may write. Every part starts from e2e_prepare() and the section ends with
it; faults are cleared and the network is switched back on after every part, whatever happened.
"""
import datetime, re, time, urllib.parse
from zoneinfo import ZoneInfo
import crawl as C
import verify as V
import robot_planner as R
import day_review as DR

ROBOT = R.ROBOT
TZ = 'America/Denver'
TIME_ROW = re.compile(r'^(\d{1,2}:\d\d [AP]M) (.+)$')
HINT_RX = re.compile(r'^(Nailed|Go back) · (Mon|Tue|Wed|Thu|Fri|Sat|Sun)$')
SHOT = [None]   # verify_buttons.tour_shot, handed in by run()


def tour(tag, s=None):
    try:
        if SHOT[0] is not None:
            return SHOT[0](tag, s, run='ba')
    except Exception as e:
        print(f'INFO bh2 shot {tag}: {e!r}', flush=True)
    return s


# ---- server ------------------------------------------------------------------------------------------------
def tz():
    return R.PREP.get('tz') or TZ


def now_local():
    return datetime.datetime.now(ZoneInfo(tz()))


def q(v):
    return urllib.parse.quote(str(v), safe='')


def rated_rows():
    """The robot's rated photo stops on a day: (date, stop) pairs, plus {date: day id}."""
    days = R.robot_days()
    date_of = {d['id']: d['date'] for d in days}
    tiers = R.robot_tiers()
    rows = [(date_of[s['day_id']], s) for s in R.robot_stops()
            if s.get('day_id') in date_of and tiers.get(s['id']) and s.get('shot_type') and s['shot_type'] != 'logistics']
    return rows, date_of


def t_day_runs(date):
    """T's day plans of the robot for one date on the server (the app's fetchDayRunsFor): [(id, light_only)]."""
    path = (f"solver_runs?trip_id=eq.{ROBOT}&plan_date=eq.{date}&{q('stats->>planner')}=eq.T&{q('stats->>kind')}=eq.day"
            f"&select={q('id,created_at,lo:stats->days->0->>light_only')}&order=created_at.desc&limit=20")
    try:
        return [(r['id'], str(r.get('lo')).lower() == 'true') for r in R.rest(path) or []]
    except Exception as e:
        print(f'INFO bh2 t_day_runs {date}: {e!r}', flush=True); return []


def mark_of(stop_id):
    r = R.rest(f'solver_stop_settings?stop_id=eq.{stop_id}&select=stop_id,shot_status,shot_at') or []
    return r[0] if r else {}


def local_iso(date, minutes):
    d = datetime.date.fromisoformat(date)
    t = datetime.datetime(d.year, d.month, d.day, minutes // 60, minutes % 60, tzinfo=ZoneInfo(tz()))
    return t.astimezone(datetime.timezone.utc).isoformat()


def replan_requests():
    return len([l for l in R.robot_logs('planner_t_replan_one') if 'E2E_ROBOT' in l])


# ---- screen ------------------------------------------------------------------------------------------------
def open_row(date, names, tag):
    """On the robot trip, open the day and tap the timeline row of one of the places `names` (mid-screen). Returns the
    place's name and the stop page's first screen, or (None, None)."""
    if R.open_robot() is None or R.open_day(date, tag) is None:
        return None, None
    R.scroll_top()
    h = R.screen_h()
    s = C.capture(1)
    for _ in range(14):
        hit = None
        for c in s.clickables:
            m = TIME_ROW.match(c['label'].split(' | ')[0])
            if not m:
                continue
            nm = next((n for n in names if m.group(2) == n or m.group(2).startswith(n + ',') or m.group(2).startswith(n + ' ')), None)
            if nm and 0.3 * h <= c['xy'][1] <= 0.8 * h:
                hit = (nm, c); break
        if hit:
            time.sleep(1.0)
            C.tap(hit[1]['xy'])
            print(f"INFO bh2 {tag}: opened {hit[1]['label'][:70]!r}", flush=True)
            for _ in range(8):
                p = C.capture(1.5)
                if V.has(p, 'SUN & MOON') or any(c['label'].startswith('Stop settings:') for c in p.clickables):
                    return hit[0], p
            return hit[0], C.capture(1)
        C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1000', '500'); s = C.capture(1.2)
    print(f'INFO bh2 {tag}: no row of {names[:4]} on {date}: ' + ' | '.join(c['label'][:40] for c in s.clickables)[:600], flush=True)
    return None, None


def page_top():
    for _ in range(4):
        C.adb('shell', 'input', 'swipe', '540', '800', '540', '2000', '250')
    time.sleep(1)


def page_texts(steps=5):
    """Texts of the open page from its top over a few screens; and the screen holding the best line, if any."""
    page_top()
    out, best, sigs = [], None, set()
    for k in range(steps):
        s = C.capture(1)
        for t in s.all_texts:
            if t not in out:
                out.append(t)
        if best is None and any('· best left today,' in t or '· best of the day,' in t or t in ('BEST LEFT', 'BEST OF DAY') for t in s.all_texts):
            best = s
        if s.sig in sigs and k > 0:
            break
        sigs.add(s.sig)
        C.swipe_up()
    page_top()
    return out, best


def mid_tap(prefix, tag, tries=10):
    h = R.screen_h()
    s = C.capture(1)
    for _ in range(tries):
        b = next((c for c in s.clickables if c['label'].startswith(prefix)), None)
        if b is not None and 0.2 * h <= b['xy'][1] <= 0.8 * h:
            C.tap(b['xy']); print(f"INFO bh2 tapped {b['label'][:60]!r} ({tag})", flush=True); return b
        if b is not None and b['xy'][1] < 0.2 * h:
            C.adb('shell', 'input', 'swipe', '540', str(int(0.45 * h)), '540', str(int(0.65 * h)), '500')
        else:
            C.adb('shell', 'input', 'swipe', '540', str(int(0.65 * h)), '540', str(int(0.45 * h)), '500')
        s = C.capture(1.2)
    print(f'INFO bh2 {tag}: no {prefix!r}: ' + ' | '.join(c['label'][:40] for c in s.clickables)[:700], flush=True)
    return None


# ---- R4: today's best is what is left of today --------------------------------------------------------------
BEST_RX = re.compile(r'(\d{1,2}:\d\d [AP]M) [–-] (\d{1,2}:\d\d [AP]M) · (best left today|best of the day), .* · (\d{1,3})%')


def r4_best_left():
    if not R.prepare('bh2-r4'):
        return
    today = R.PREP.get('today')
    rows, _ = rated_rows()
    names_today = list(dict.fromkeys(s['name'] for d, s in rows if d == today))
    if not names_today:
        V.check('bh2-r4-best-left', None, f'today ({today}) has no rated stop on the robot trip'); return
    name, p = open_row(today, names_today, 'r4')
    if p is None:
        V.check('bh2-r4-best-left', False, f"today's stop page did not open ({names_today[:3]})"); return
    nm = now_local(); now_min = nm.hour * 60 + nm.minute
    tx, best = page_texts()
    left = [m for t in tx for m in [BEST_RX.search(t)] if m and m.group(3) == 'best left today']
    whole = [t for t in tx if '· best of the day,' in t]
    label_left = 'BEST LEFT TODAY' in tx or any('for the rest of today' in t for t in tx)
    chart_left, chart_day = 'BEST LEFT' in tx, 'BEST OF DAY' in tx
    if best is not None:
        tour('ba-bh2-r4-best-left', best)
    ends = [DR.mins(m.group(2)) for m in left]
    late_ok = all(e is not None and e > now_min for e in ends)
    detail = (f"{name} on {today} at {nm.strftime('%I:%M %p')}: best line {[m.group(0)[:80] for m in left] or None}; "
              f"'best of the day' lines {whole[:2]}; BEST LEFT TODAY number {label_left}; chart BEST LEFT {chart_left} / BEST OF DAY {chart_day}")
    if not left and not whole and not label_left:
        V.check('bh2-r4-best-left', None, detail + ' (no best window: no daylight left today, or no curve)')
    else:
        V.check('bh2-r4-best-left', (bool(left) or label_left) and not whole and late_ok, detail + f'; window ends after now: {late_ok}')
    V.check('bh2-r4-chart-label', None if not (chart_left or chart_day) else (chart_left and not chart_day), detail)
    # today's card in the day strip reads the best of what is left: never below the best-left line's number
    card = next((t for t in tx if re.match(rf"^{re.escape(datetime.date.fromisoformat(today).strftime('%A'))} \d{{1,2}} \w{{3}}: (\d{{1,3}}) percent chance", t)), None)
    q_card = int(re.search(r': (\d{1,3}) percent chance', card).group(1)) if card else None
    p_left = int(left[0].group(4)) if left else None
    V.check('bh2-r4-today-card', None if q_card is None or p_left is None else q_card >= p_left,
            f'TODAY card {card[:90] if card else None!r}; best-left line {p_left}%')
    V.back(); time.sleep(1.5)
    # another day keeps "best of the day"
    dates = sorted({d for d, _ in rows})
    later = [d for d in dates if d > today]
    if not later:
        V.check('bh2-r4-other-day', None, 'no later day on the robot trip'); return
    d2 = later[0]
    name2, p2 = open_row(d2, list(dict.fromkeys(s['name'] for d, s in rows if d == d2)), 'r4-next')
    if p2 is None:
        V.check('bh2-r4-other-day', False, f'no stop page opened on {d2}'); return
    tx2, best2 = page_texts()
    left2 = [t for t in tx2 if '· best left today,' in t or t in ('BEST LEFT TODAY', 'BEST LEFT')]
    whole2 = [t for t in tx2 if '· best of the day,' in t or t in ('BEST OF DAY', 'BEST THAT DAY')]
    if best2 is not None:
        tour('ba-bh2-r4-other-day', best2)
    V.check('bh2-r4-other-day', None if not (left2 or whole2) else (bool(whole2) and not left2),
            f"{name2} on {d2}: 'best of the day' {whole2[:2]}; 'best left' {left2[:2]}")
    V.back(); time.sleep(1)


# ---- R1: a day 2+ back still has T's plans ------------------------------------------------------------------
SCORE_LINE = DR.SCORE_LINE


def r1_days_back():
    if not R.prepare('bh2-r1'):
        return
    today = R.PREP.get('today')
    rows, _ = rated_rows()
    dates = sorted({d for d, _ in rows})
    cut = (datetime.date.fromisoformat(today) - datetime.timedelta(days=2)).isoformat() if today else None
    back = [d for d in dates if cut and d <= cut]
    pick = None
    for d in reversed(back):
        runs = t_day_runs(d)
        if any(not lo for _, lo in runs):
            pick = (d, runs); break
    if pick is None:
        for n in ('bh2-r1-review-odds', 'bh2-r1-map-route'):
            V.check(n, None, f'no robot day 2+ back with a forecast T plan (today {today}, days back {back})')
        return
    date, runs = pick
    print(f'INFO bh2 r1: {date}, T day plans on the server {len(runs)} (newest {runs[0][0]})', flush=True)
    # the review of that day
    if R.open_robot() is None or R.open_day(date, 'r1') is None:
        V.check('bh2-r1-review-odds', False, f'the robot day {date} did not open'); return
    s = DR.bar_top()
    btn = DR.clickable(s, 'Review this day')
    rv = None
    if btn is not None:
        C.tap(btn['xy'])
        for _ in range(6):
            rv = C.capture(1.5)
            if DR.on_review(rv):
                break
    if rv is None or not DR.on_review(rv):
        V.check('bh2-r1-review-odds', False, f'{date}: no review ({DR.bar_words(s)})')
    else:
        DR.review_top()
        got, sigs, first = [], set(), None
        for k in range(8):
            x = C.capture(1)
            first = first or x
            got += [t for t in x.all_texts if t not in got and ('T said' in t)]
            if x.sig in sigs and k > 0:
                break
            sigs.add(x.sig); C.swipe_up()
        DR.review_top()
        meta = [t for t in got if re.search(r'\bT said \d{1,3}%', t) and not SCORE_LINE.match(t.strip())]
        odds = [t for t in got if t.startswith('T said good odds at ')]
        score = [t for t in got if SCORE_LINE.match(t.strip())]
        tour('ba-bh2-r1-review', first)
        V.check('bh2-r1-review-odds', None if not (meta or odds) and score else bool(meta or odds),
                f"{date} ({len(runs)} T day plans on the server): card numbers {meta[:3]}, odds line {odds[:1]}, score lines {score[:2]}")
        DR.leave_review('Later')
    # the old Planner's Map tab on that day
    R.scroll_top()
    s = C.capture(1)
    menu = next((c for c in s.clickables if c['label'].startswith('Trip menu')), None)
    if menu is None:
        V.check('bh2-r1-map-route', False, 'no Trip menu button'); return
    C.tap(menu['xy'])
    m = C.capture(2)
    if not V.tap_text(m, 'Open the Planner'):
        V.check('bh2-r1-map-route', False, 'no Open the Planner in the menu'); return
    o = C.capture(5)
    if not (V.tap_text(o, 'Map', exact=True) or V.tap_text(o, 'MAP', exact=True)):
        V.check('bh2-r1-map-route', False, 'no Map tab'); return
    chip = datetime.date.fromisoformat(date)
    chip = f"{chip.strftime('%a')} {chip.day} {chip.strftime('%b')}"
    st = C.capture(3)
    found = False
    for k in range(10):
        if V.tap_text(st, chip, exact=True):
            found = True; break
        ys = [c['xy'][1] for c in st.clickables if re.match(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{1,2} [A-Z][a-z]{2}$', c['label'].split(' | ')[0])]
        y = str(ys[0]) if ys else '420'
        # the day chips scroll sideways: earlier days to the left
        C.adb('shell', 'input', 'swipe', '200', y, '900', y, '300') if k < 5 else C.adb('shell', 'input', 'swipe', '900', y, '200', y, '300')
        st = C.capture(0.8)
    if not found:
        V.check('bh2-r1-map-route', False, f'no day chip {chip!r} on the Map tab'); V.back(); return
    tx, cap = [], None
    for k in range(3):
        x = C.capture(3 if k == 0 else 1.2)
        cap = cap or x
        tx += [t for t in x.all_texts if t not in tx]
        if any(t.startswith('Not planned yet') for t in tx) or k == 2:
            break
        C.adb('shell', 'input', 'swipe', '540', '2000', '540', '1500', '400')
    # the plan's own places under the map (the map itself is blank on the emulator: no real Google key)
    visits = []
    try:
        pl = R.rest(f"solver_plans?run_id=eq.{runs[0][0]}&rank=eq.1&select=visits") or []
        visits = [v.get('name') for v in (pl[0].get('visits') if pl else []) or [] if v.get('name')]
    except Exception as e:
        print(f'INFO bh2 r1 plan read: {e!r}', flush=True)
    named = [v for v in visits if any(v[:16] in t for t in tx)]
    not_planned = any(t.startswith('Not planned yet') for t in tx)
    tour('ba-bh2-r1-map', cap)
    V.check('bh2-r1-map-route', not not_planned and V.has(cap, chip) and (bool(named) or not visits),
            f"{chip}: 'Not planned yet' {not_planned}; the plan's places shown {named[:4]} of {visits[:6]}")
    V.back(); time.sleep(1)


# ---- R2: a mark earned on another day is a hint on this day's review ------------------------------------------
def r2_marks_per_day():
    if not R.prepare('bh2-r2'):
        return
    today = R.PREP.get('today')
    rows, _ = rated_rows()
    by_name = {}
    for d, s in rows:
        by_name.setdefault(s['name'], []).append((d, s))
    nm = now_local()
    cand = None
    for name, vis in by_name.items():
        ds = sorted({d for d, _ in vis if today and d <= today})
        past = [d for d in ds if d < today]
        if len(ds) >= 2 and past:
            b, a = ds[0], ds[-1]   # review the earliest day; the mark is earned on the latest visit up to today
            if b < a and DR.day_cards(ROBOT, b) and any(c['name'] == name for c in DR.day_cards(ROBOT, b)):
                cand = (name, a, b, vis); break
    if cand is None:
        for n in ('bh2-r2-hint', 'bh2-r2-missed-keeps'):
            V.check(n, None, f'no rated place on two robot days up to today ({today}) with the earlier one over')
        return
    name, a, b, vis = cand
    sa = next(s for d, s in vis if d == a)
    am = DR.mins(sa.get('time_label'))
    at = local_iso(a, am) if am is not None else None
    if at is None or datetime.datetime.fromisoformat(at) > datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=1):
        at = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=2)).isoformat()
    try:
        R._req(f'{R.HOST}/functions/v1/solver-actions', {'action': 'mark_shot', 'stop_id': sa['id'], 'status': 'got', 'at': at})
    except Exception as e:
        V.check('bh2-r2-hint', False, f'mark_shot failed {e!r}'); return
    mk = mark_of(sa['id'])
    on = None
    if mk.get('shot_at'):
        on = datetime.datetime.fromisoformat(mk['shot_at'].replace('Z', '+00:00')).astimezone(ZoneInfo(tz())).date().isoformat()
    print(f"INFO bh2 r2: {name}: marked Go back as of {a} ({at}); server {mk}; reviewing {b}", flush=True)
    V.check('bh2-r2-dated', True if on == a else None,
            f"mark_shot with at={at}: server shot_at {mk.get('shot_at')} ({on} there){'' if on == a else ': the deployed solver-actions may not take at yet (then the mark is dated when sent)'}")
    if R.open_robot() is None or R.open_day(b, 'r2') is None:
        V.check('bh2-r2-hint', False, f'the robot day {b} did not open'); return
    s = DR.bar_top()
    btn = DR.clickable(s, 'Review this day')
    rv = None
    if btn is not None:
        C.tap(btn['xy'])
        for _ in range(6):
            rv = C.capture(1.5)
            if DR.on_review(rv):
                break
    if rv is None or not DR.on_review(rv):
        V.check('bh2-r2-hint', False, f'{b}: no review ({DR.bar_words(s)})'); return
    card, hint, cap = find_card_hint(name)
    b_day = datetime.date.fromisoformat(b).strftime('%a')
    lit = DR.status_of(card) if card else 'no card'
    hm = HINT_RX.match(hint or '')
    if cap is not None:
        tour('ba-bh2-r2-hint', cap)
    V.check('bh2-r2-hint', card is not None and lit is None and bool(hm) and hm.group(1) == 'Go back' and hm.group(2) != b_day,
            f"{b} review, {name}: buttons lit {lit!r} (want none); hint {hint!r} (want 'Go back · <a day other than {b_day}>', earned {on or a})")
    # Missed it on this day: this day's record only; the place's Go back stays
    first_b = next((c for c in DR.day_cards(ROBOT, b) if c['name'] == name), None)
    if not DR.tap_button(name, 'Missed it', 'r2 missed'):
        V.check('bh2-r2-missed-keeps', False, f"no 'Missed it' on {name}"); DR.leave_review('Later'); return
    item = DR.wait_for(lambda: (((DR.review_row(ROBOT, b) or {}).get('items') or {}).get(first_b['id']) or {}).get('status') if first_b else None, 25)
    time.sleep(4)
    ids = [s['id'] for _, s in vis]
    after = {k: v.get('shot_status') for k, v in DR.marks(ids).items()}
    card2, _, cap2 = find_card_hint(name)
    if cap2 is not None:
        tour('ba-bh2-r2-after-missed', cap2)
    V.check('bh2-r2-missed-keeps', item == 'missed' and all(v == 'got' for v in after.values()) and bool(after),
            f"{b} review item for {name}: {item!r} (want 'missed'); the place's marks on every visit {sorted(set(after.values()))} (want only 'got'); "
            f"the card shows {DR.status_of(card2) if card2 else None!r}")
    DR.leave_review('Later')


def find_card_hint(name):
    """The review card of `name` (scrolling from the top) and the hint line inside it (between its name and buttons)."""
    DR.review_top()
    for _ in range(8):
        s = C.capture(1)
        card = next((c for c in DR.read_cards(s) if c['name'] == name and len(c['buttons']) == 3), None)
        if card is not None:
            y_btn = min(b['xy'][1] for b in card['buttons'].values())
            hint = None
            for n in (s.root.iter('node') if s.root is not None else []):
                if n.get('package') != V.PKG:
                    continue
                d, t = (n.get('content-desc') or '').strip(), (n.get('text') or '').strip()
                x1, y1, x2, y2 = C.bounds(n)
                if not (card['y'] - 10 <= y1 <= y_btn):
                    continue
                if d.startswith('Marked on another day: '):
                    hint = d[len('Marked on another day: '):]; break
                if HINT_RX.match(t):
                    hint = t; break
            return card, hint, s
        C.swipe_up()
    return None, None, None


# ---- R3: leaving the stop page right after a change still re-plans --------------------------------------------
def r3_leave_fast():
    if not R.prepare('bh2-r3'):
        return
    date, why = R.day_choice()
    rows, _ = rated_rows()
    names = list(dict.fromkeys(s['name'] for d, s in rows if d == date))
    if not names:
        V.check('bh2-r3-replan-after-leaving', None, f'no rated stop on {date} ({why})'); return
    name, p = open_row(date, names, 'r3')
    if p is None:
        V.check('bh2-r3-replan-after-leaving', False, f'no stop page opened on {date}'); return
    fold = mid_tap('Stop settings:', 'r3 open settings')
    if fold is None:
        V.check('bh2-r3-replan-after-leaving', False, 'no folded settings row'); return
    nb = None
    for k in range(4):
        s = C.capture(1.5)
        nb = next((c for c in s.clickables if c['label'].split(' | ')[0] == 'Nailed it' and 0.15 * R.screen_h() <= c['xy'][1] <= 0.85 * R.screen_h()), None)
        if nb is not None:
            break
        C.adb('shell', 'input', 'swipe', '20', '1400', '20', '1100', '600')
    if nb is None:
        V.check('bh2-r3-replan-after-leaving', False, "no 'Nailed it' in the open settings: " + ' | '.join(c['label'][:30] for c in s.clickables)[:500]); return
    ids = [s2['id'] for d, s2 in rows if s2['name'] == name]
    sent0 = replan_requests()
    runs0 = {r['id'] for r in R.state().get('runs', [])}
    C.tap(nb['xy'])
    time.sleep(0.4)
    C.adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
    t0 = time.time()
    print(f'INFO bh2 r3: tapped Nailed it on {name} ({date}) and pressed Back 0.4 s later', flush=True)
    bar, sent, runs = None, 0, []
    while time.time() - t0 < 60:
        time.sleep(3)
        sent = replan_requests() - sent0
        runs = [r for r in R.state().get('runs', []) if r['id'] not in runs0 and r.get('name') != 'app_T']
        if bar is None:
            x = C.capture(0.3)
            if V.has(x, 'Re-planning') or V.has(x, 'T is re-planning') or V.has(x, 'Progress:'):
                bar = f'{time.time() - t0:.0f} s'
        if sent >= 1 or runs:
            break
    secs = time.time() - t0
    marks = {k: v.get('shot_status') for k, v in DR.marks(ids).items()}
    on_trip = not V.has(C.capture(0.5), 'SUN & MOON')
    V.check('bh2-r3-replan-after-leaving', (sent >= 1 or bool(runs)) and secs <= 60,
            f"{name}: left the page at once (back on the trip page: {on_trip}); re-plan requests {sent}, new T runs {[(r.get('name'), r['status']) for r in runs]} "
            f"after {secs:.0f} s; the trip page showed the re-plan {bar or 'not seen'}; the place's marks {sorted(set(marks.values()))}")
    V.check('bh2-r3-mark-saved', bool(marks) and all(v == 'nailed' for v in marks.values()), f'{name}: server marks {marks}')


# ---- R8: a refused Tell T note stays, with Retry --------------------------------------------------------------
def r8_tell_refused():
    if not R.prepare('bh2-r8'):
        return
    date, why = R.day_choice()
    if R.open_robot() is None or R.open_day(date, 'r8') is None:
        return
    nd = datetime.date.fromisoformat(date)
    text = f"{nd.strftime('%A')} back at the hotel by 5 PM"
    t_start = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=30)
    R.scroll_top()
    if not R.find('Tell T about this day', 8):
        V.check('bh2-r8-kept-offline', None, f'no Tell T on {date} ({why})'); return
    V.net(False)
    try:
        if not R.safe_tap('Tell T about this day', 'r8'):
            V.check('bh2-r8-kept-offline', False, 'Tell T could not be tapped'); return
        sh = C.capture(2.5)
        V.tap_text(sh, 'Your note for T'); time.sleep(1)
        C.adb('shell', 'input', 'text', text.replace(' ', '%s')); time.sleep(1)
        s = C.capture(1)
        V.tap_text(s, 'Send the note to T') or V.tap_text(s, 'Send to T')
        e = None
        for _ in range(10):
            e = C.capture(2)
            if V.has(e, 'No signal: T could not be reached'):
                break
        kept = V.tap_text(e, 'Keep the note and send it when there is signal') if e is not None else False
        time.sleep(2)
        R.scroll_top()
        w = R.find('Waiting for signal:', 10)
        wl = next((t for t in (w.all_texts if w else []) if t.startswith('Waiting for signal:')), None)
        V.check('bh2-r8-kept-offline', kept and wl is not None and text in wl,
                f"no signal: the sheet offered Keep {kept}; the card says {wl!r}")
        if not kept:
            return
        # the server refuses the note once there is signal
        R.fault('error', 't-notes', 240)
    finally:
        V.net(True)
    try:
        # back to the front: the app sends what waits (AppState active)
        C.adb('shell', 'input', 'keyevent', 'KEYCODE_HOME'); time.sleep(2)
        C.adb('shell', 'monkey', '-p', V.PKG, '-c', 'android.intent.category.LAUNCHER', '1'); time.sleep(5)
        line, st = None, None
        for k in range(12):
            R.scroll_top(3)
            st = R.find('Not sent:', 6)
            if st is not None:
                line = next((t for t in st.all_texts if t.startswith('Not sent:')), None)
                break
            if k == 5:   # once more to the front, in case the first come-back was before the network
                C.adb('shell', 'input', 'keyevent', 'KEYCODE_HOME'); time.sleep(2)
                C.adb('shell', 'monkey', '-p', V.PKG, '-c', 'android.intent.category.LAUNCHER', '1'); time.sleep(4)
            time.sleep(4)
        retry = next((c for c in (st.clickables if st else []) if c['label'].startswith('Retry sending the note')), None)
        drop = next((c for c in (st.clickables if st else []) if c['label'].startswith('Drop the waiting note')), None)
        if st is not None:
            tour('ba-bh2-r8-not-sent', st)
        want = f'Not sent: “{text}” · '
        V.check('bh2-r8-refused-card', line is not None and line.startswith(want) and len(line) > len(want) and retry is not None and drop is not None,
                f"card {line!r} (want {want!r} + the reason); Retry {retry is not None}; ✕ {drop is not None}")
        rows0 = notes_rows(text, t_start)
        R.faults_off()
        if retry is None:
            V.check('bh2-r8-retry-once', False, f'no Retry to tap (rows on the server {len(rows0)})'); return
        st = C.capture(1)
        retry = next((c for c in st.clickables if c['label'].startswith('Retry sending the note')), None) or retry
        C.tap(retry['xy'])
        got = DR.wait_for(lambda: notes_rows(text, t_start), 90, 5) or []
        time.sleep(15)   # a second read would land by now
        rows = notes_rows(text, t_start)
        R.scroll_top(3)
        x = C.capture(1)
        gone = not any(t.startswith('Not sent:') or t.startswith('Waiting for signal:') for t in x.all_texts)
        V.check('bh2-r8-retry-once', len(rows0) == 0 and len(rows) == 1,
                f"t_notes rows with the note: before Retry {len(rows0)}, after {len(rows)} ({[(r.get('id'), r.get('status')) for r in rows]}); "
                f"the card's waiting line gone {gone}")
    finally:
        R.faults_off()


def notes_rows(text, since):
    try:
        return R.rest(f"t_notes?trip_id=eq.{ROBOT}&text=eq.{q(text)}&created_at=gte.{q(since.isoformat())}&select=id,status,created_at") or []
    except Exception as e:
        print(f'INFO bh2 t_notes read: {e!r}', flush=True); return []


# ---- R6: Accept with no answer in time checks the server ------------------------------------------------------
def r6_accept_slow():
    if not R.prepare('bh2-r6'):
        return
    date, _ = R.day_choice()
    if R.open_robot() is None or date is None:
        return
    days = R.robot_days()
    for d in [x for x in days if x['date'] >= date][:3]:
        if R.open_day(d['date'], 'r6') is None:
            return
        R.scroll_top()
        if R.find("Show T's changes on the timeline", 6):
            break
    else:
        V.check('bh2-r6-checking', None, 'T matches the itinerary on the next 3 days: nothing to accept'); return
    if not R.safe_tap("Show T's changes on the timeline", 'r6'):
        V.check('bh2-r6-checking', False, "Use T's plan could not be tapped"); return
    s = None
    for _ in range(15):
        s = C.capture(2)
        if R.button(s, "Accept T's plan for the rest of the trip") is not None and any(re.search(r'\d+ stops? change\b|\d+ moved or added', t) for t in s.all_texts):
            break
    b = R.button(s, "Accept T's plan for the rest of the trip") if s else None
    if b is None:
        V.check('bh2-r6-checking', False, 'no Accept button after the preview'); return
    seen0 = {str(a['id']) for a in R.state().get('applies', [])}
    # the real apply only (the preview is the same action with "apply":false): sent at once, answered 25 s late
    R.fault('slow', 'apply_week&&"apply":true', 180)
    try:
        s = C.capture(0.5)
        b = R.button(s, "Accept T's plan for the rest of the trip") or b
        C.tap(b['xy'])
        t0 = time.time()
        checking, end, words = None, None, []
        while time.time() - t0 < 100:
            x = C.capture(1)
            if checking is None and V.has(x, 'No answer in time: it may have applied. Checking'):
                checking = time.time() - t0
                tour('ba-bh2-r6-checking', x)
            for t in x.all_texts:
                if re.search(r'Checking|Moving|No answer|Not applied|Not sure|accepted|Reloading', t) and t not in words:
                    words.append(t[:90])
            if V.has(x, 'Plan accepted') or V.has(x, 'Not applied') or V.has(x, 'Not sure it applied'):
                end = x; break
        secs = time.time() - t0
        accepted = end is not None and V.has(end, 'Plan accepted')
        refused = end is not None and (V.has(end, 'Not applied') or V.has(end, 'Not sure it applied'))
        if end is not None:
            tour('ba-bh2-r6-result', end)
        faults = [l[-120:] for l in V.logcat().splitlines() if 'E2E_FAULT' in l and ('slow' in l or 'apply_week' in l)][-4:]
        print(f'INFO bh2 r6: fault lines {faults}; bar words {words}', flush=True)
        V.check('bh2-r6-checking', checking is not None,
                f"'No answer in time: it may have applied. Checking…' seen {f'{checking:.0f} s after the tap' if checking else 'never'}; bar words {words[:6]}")
        V.check('bh2-r6-accepted', accepted and not refused,
                f"after {secs:.0f} s: {'Plan accepted' if accepted else 'Not applied / Not sure' if refused else 'no answer'}; "
                + (' | '.join(end.all_texts)[:200] if end else ''))
        if end is not None:
            V.dialog_ok(); time.sleep(2)
    finally:
        R.faults_off()
    new_applies = [a for a in R.state().get('applies', []) if str(a['id']) not in seen0]
    V.check('bh2-r6-server-once', len(new_applies) == 1, f'{len(new_applies)} applies on the server after one Accept: {new_applies}')


def r7_photo_upload():
    V.check('bh2-r7-partial-upload', None, "not on the emulator: it needs Android's photo picker with several pictures and a fault on "
            "one upload of them; the fix's logic is in tools/day_number/bug_hunt2_test.ts")


# ---- the section ---------------------------------------------------------------------------------------------
def step(name, fn):
    try:
        fn()
    except Exception as e:
        import traceback
        V.check(f'bh2-{name}', False, f'error {e!r} ' + traceback.format_exc().replace('\n', ' | ')[-500:])
    finally:
        try:
            R.faults_off()
        except Exception:
            pass
        try:
            V.net(True)
        except Exception:
            pass
    if not C.app_alive():
        try:
            C.launch()
        except Exception as e:
            print(f'INFO bh2 relaunch after {name}: {e!r}', flush=True)


def run(tour_shot=None):
    SHOT[0] = tour_shot
    try:
        step('r4', r4_best_left)
        step('r1', r1_days_back)
        step('r2', r2_marks_per_day)
        step('r3', r3_leave_fast)
        step('r8', r8_tell_refused)
        step('r6', r6_accept_slow)
        r7_photo_upload()
        V.check('bh2-alive', C.app_alive())
    finally:
        R.prepare('bh2-undo')   # the robot back to the itinerary: marks, notes, reviews and Accept's moves undone
