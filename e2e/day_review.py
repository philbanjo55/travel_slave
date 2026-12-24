"""End-of-day review on the test robot trip (Phil, 6 Dec 2026: "when a final stop is done or I mark the day done, I go
thru and review and mark etc."; app: screens/DayReviewScreen, services/dayReview, the day bar in planner/Option3).

The robot trip (7e57bed0-...-0004) is the only trip the test build may write, so here the test really calls today
done, marks stops in the review, types a note, saves, and reads the server back (table day_reviews, the stops' marks).
Teton Live is opened once at the end, read only: the review must open and survive every save being blocked.
Checks are named dr-*. The section starts from e2e_prepare() (which also empties the robot's day_reviews rows) and ends
with it, so later sections start clean.
"""
import base64, datetime, io, os, re, time
from zoneinfo import ZoneInfo
import crawl as C
import verify as V
import robot_planner as R

ROBOT = R.ROBOT
LIVE = '7e57bed0-0000-4000-8000-000000000003'
TZ = 'America/Denver'
BTN = ('Nailed it', 'Go back', 'Missed it')
STATUS = {'Nailed it': 'nailed', 'Go back': 'got', 'Missed it': 'missed'}
SHOT_N = [0]


# ---- server ------------------------------------------------------------------------------------------------
def mins(label):
    m = re.match(r'^~?\s*(\d{1,2}):(\d\d)\s*([AP]M)', (label or '').strip(), re.I)
    return None if not m else (int(m.group(1)) % 12 + (12 if m.group(3).upper() == 'PM' else 0)) * 60 + int(m.group(2))


def trip_days(trip):
    return R.rest(f'days?trip_id=eq.{trip}&select=id,day_number,date&order=day_number') or []


def day_stops(trip, date):
    day = next((d for d in trip_days(trip) if d['date'] == date), None)
    if day is None:
        return []
    return R.rest(f"stops?day_id=eq.{day['id']}&select=id,name,time_label,shot_type,duration_minutes,position&order=position") or []


def marks(ids):
    if not ids:
        return {}
    rows = R.rest(f"solver_stop_settings?stop_id=in.({','.join(ids)})&select=stop_id,tier,shot_status") or []
    return {r['stop_id']: r for r in rows}


def day_cards(trip, date):
    """The review's cards as the server has the day (the app's reviewStops): rated photo stops, one card per place
    name, in time order; marks and notes go to the place's first visit of the day."""
    stops = day_stops(trip, date)
    sets = marks([s['id'] for s in stops])
    rows = sorted(enumerate(stops), key=lambda p: (mins(p[1].get('time_label')) if mins(p[1].get('time_label')) is not None else 10 ** 6, p[0]))
    out = {}
    for _, s in rows:
        if not s.get('shot_type') or s['shot_type'] == 'logistics':
            continue
        st = sets.get(s['id']) or {}
        if not st.get('tier'):
            continue
        key = (s.get('name') or '').strip().lower() or s['id']
        if key in out:
            out[key]['ids'].append(s['id']); continue
        out[key] = {'name': s['name'], 'id': s['id'], 'ids': [s['id']], 'mark': st.get('shot_status')}
    return list(out.values())


def day_over(trip, date, now_min):
    """tripClock.dayOver: every photo stop of the day with a time has ended."""
    shoots = [x for x in day_stops(trip, date) if x.get('shot_type') and x['shot_type'] != 'logistics' and mins(x.get('time_label')) is not None]
    return bool(shoots) and all(mins(x['time_label']) + (x.get('duration_minutes') or 0) <= now_min for x in shoots)


def review_row(trip, date):
    try:
        rows = R.rest(f'day_reviews?trip_id=eq.{trip}&trip_date=eq.{date}&select=trip_date,done_at,reviewed_at,items,updated_at') or []
        return rows[0] if rows else None
    except Exception as e:
        print(f'INFO day_reviews read failed {e!r}', flush=True); return None


def wait_for(fn, secs=20, step=2):
    t0 = time.time(); v = None
    while time.time() - t0 < secs:
        v = fn()
        if v:
            return v
        time.sleep(step)
    return v


# ---- screen ------------------------------------------------------------------------------------------------
def shot(tag, s=None):
    """The screen's texts into the log and a small JPEG into e2e_shots (run '<run id>-dr'): the run's zip cannot be
    downloaded where the review of this test happens."""
    SHOT_N[0] += 1
    s = s or C.capture(0.5)
    print(f'TEXT [{tag}] ' + ' ¦ '.join(t.replace("\n", " ")[:110] for t in s.all_texts if t.strip())[:2600], flush=True)
    try:
        name = C.screenshot(tag)
        from PIL import Image
        im = Image.open(os.path.join(C.OUT, 'shots', name + '.png')).convert('RGB')
        im.thumbnail((720, 1600))
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=60)
        R.rpc('e2e_shot', {'p_run': os.environ.get('GITHUB_RUN_ID', 'local') + '-dr', 'p_seq': SHOT_N[0], 'p_tag': tag[:70],
                           'p_jpeg': base64.b64encode(buf.getvalue()).decode()})
    except Exception as e:
        print(f'INFO shot {tag}: not saved ({e!r})', flush=True)
    return s


def on_review(s):
    # the review's own heading, in its capitals: the trip page's button reads 'Review your day' (24 Dec 2026: after a blocked
    # Save the test took the trip page for the review and never saw it come back)
    return any(t.strip() == 'REVIEW YOUR DAY' for t in s.all_texts)


def clickable(s, prefix):
    return next((c for c in s.clickables if c['label'].split(' | ')[0] == prefix), None) or \
        next((c for c in s.clickables if c['label'].startswith(prefix)), None)


def tap(s, prefix, tag=''):
    c = clickable(s, prefix)
    if c is None:
        print(f'INFO no {prefix!r} to tap ({tag}): ' + ' | '.join(x['label'][:40] for x in s.clickables)[:700], flush=True)
        return False
    C.tap(c['xy'])
    print(f"INFO tapped {c['label'][:60]!r} at {c['xy']} ({tag})", flush=True)
    return True


def read_cards(s):
    """The review cards on this screen read, top to bottom: name, the three buttons (where, selected) and the note box."""
    items = []
    for n in (s.root.iter('node') if s.root is not None else []):
        if n.get('package') != V.PKG:
            continue
        d, t = (n.get('content-desc') or '').strip(), (n.get('text') or '').strip()
        x1, y1, x2, y2 = C.bounds(n)
        if y2 - y1 < 8 or x2 - x1 < 8:
            continue
        xy = ((x1 + x2) // 2, (y1 + y2) // 2)
        if d.startswith('Add a photo, '):
            items.append((y1, 0, 'card', d[len('Add a photo, '):], n, xy))
        elif n.get('clickable') == 'true' and d.split(',')[0].strip() in BTN:
            if y2 - y1 >= 50:   # (a sliver of a button at the list's edge is not tapped)
                items.append((y1, 1, 'btn', d.split(',')[0].strip(), n, xy))
        elif 'EditText' in (n.get('class') or ''):
            items.append((y1, 2, 'note', t, n, xy))
    items.sort(key=lambda i: (i[0], i[1]))
    cards, cur = [], None
    for y, _, kind, val, n, xy in items:
        if kind == 'card':
            cur = {'name': val, 'y': y, 'buttons': {}, 'note': None, 'note_xy': None}
            cards.append(cur)
        elif cur is None:
            continue
        elif kind == 'btn':
            cur['buttons'][val] = {'xy': xy, 'selected': n.get('selected') == 'true', 'raw': f"sel={n.get('selected')} chk={n.get('checked')}"}
        elif kind == 'note' and cur['note_xy'] is None:
            cur['note'], cur['note_xy'] = val, xy
    return cards


def review_top():
    for _ in range(3):
        C.adb('shell', 'input', 'swipe', '540', '900', '540', '1900', '250')
    time.sleep(0.8)


def all_cards():
    """Every card of the open review (scrolling from its top), in order; and the first screen read."""
    review_top()
    out, order, sigs, first = {}, [], set(), None
    for k in range(8):
        s = C.capture(1)
        first = first or s
        for c in read_cards(s):
            if c['name'] not in out:
                order.append(c['name']); out[c['name']] = c
            elif len(c['buttons']) > len(out[c['name']]['buttons']) or (len(c['buttons']) == 3 and c['note_xy'] and not out[c['name']]['note_xy']):
                out[c['name']] = c
        if s.sig in sigs and k > 0:
            break
        sigs.add(s.sig)
        C.swipe_up()
    review_top()
    return [out[n] for n in order], first


def status_of(card):
    on = [STATUS[b] for b, v in card['buttons'].items() if v['selected']]
    return on[0] if len(on) == 1 else (None if not on else '+'.join(on))


def counter(s):
    m = next((re.match(r'^(\d+) of (\d+) marked$', t.strip()) for t in s.all_texts if re.match(r'^\d+ of \d+ marked$', t.strip())), None)
    return (int(m.group(1)), int(m.group(2))) if m else None


def tap_button(name, which, tag):
    """Bring the card's button into view and tap it."""
    review_top()
    for _ in range(7):
        s = C.capture(1)
        c = next((c for c in read_cards(s) if c['name'] == name and which in c['buttons']), None)
        if c is not None:
            C.tap(c['buttons'][which]['xy'])
            print(f"INFO tapped {which!r} on {name!r} at {c['buttons'][which]['xy']} ({tag})", flush=True)
            return True
        C.swipe_up()
    print(f'INFO no {which!r} button for {name!r} ({tag})', flush=True)
    return False


def bar_top():
    """The trip page from its top (where the day bar is)."""
    R.scroll_top()
    return C.capture(1.5)


BAR_RX = re.compile(r'Today is done|reviewed|This day is over|\d+ stops? · |No rated stops|Review your day|Review this day|Not done yet|\d+ (nailed|go back|missed)|re-plan|Done for today', re.I)


def bar_words(s):
    return [t[:90] for t in s.all_texts if BAR_RX.search(t)]


def open_review_from_bar(button, tag):
    s = bar_top()
    if not tap(s, button, tag):
        return None
    for _ in range(6):
        r = C.capture(1.5)
        if on_review(r):
            return r
    return None


def leave_review(how='Later'):
    s = C.capture(0.5)
    if on_review(s):
        V.hide_kb()
        s = C.capture(0.5)
        if not tap(s, how, 'leave review'):
            V.back()
    for _ in range(6):
        s = C.capture(1.5)
        if not on_review(s):
            return s
    return s


def find_done_link():
    """'Done for today' sits under today's last stop: scroll down to it, tappable above the phone's own buttons."""
    nav = R.nav_top()
    s = C.capture(1)
    for _ in range(16):
        c = clickable(s, 'Done for today')
        if c is not None and c['xy'][1] < nav - 40:
            time.sleep(1.0); s = C.capture(0.5)
            return s if clickable(s, 'Done for today') else None
        C.swipe_up(); s = C.capture(1)
    return None


def call_done(tag):
    """Done for today -> Yes, done. The app saves the day as done and opens the review. Returns the review screen."""
    s = find_done_link()
    if s is None or not tap(s, 'Done for today', tag):
        return None
    a = C.capture(1.5)
    if not tap(a, 'Yes, done for today', tag):
        print('INFO after Done for today: ' + ' | '.join(a.all_texts[-14:])[:400], flush=True)
        return None
    for _ in range(6):
        r = C.capture(1.5)
        if on_review(r):
            return r
    return None


def open_trip(title, tag):
    for attempt in range(2):
        s = V.home()
        if not V.has(s, 'Training trips') and not V.find_scroll('Training trips'):
            continue
        s = C.capture(1)
        if V.has(s, 'Training trips'):
            V.tap_text(s, 'Training trips')
        t = C.capture(3)
        if not V.tap_text(t, title):
            V.find_scroll(title)
        for _ in range(6):
            p = C.capture(2)
            if V.has(p, 'Open the Planner') or V.has(p, 'DAY ') or any(c['label'].startswith('Trip menu') for c in p.clickables):
                return p
    print(f'INFO {title} did not open ({tag})', flush=True)
    return None


def title_of(date):
    d = datetime.date.fromisoformat(date)
    return f"{d.strftime('%A')} {d.day} {d.strftime('%b')}"


def parts_line(statuses):
    n, g, m = statuses.count('nailed'), statuses.count('got'), statuses.count('missed')
    return ' · '.join(x for x in (f'{n} nailed' if n else '', f'{g} go back' if g else '', f'{m} missed' if m else '') if x)


# ---- the section -------------------------------------------------------------------------------------------
def run(cut_off):
    try:
        _run(cut_off)
    finally:
        try:
            teton_readonly()
        except Exception as e:
            V.check('dr-teton-readonly', False, f'error {e!r}')
        R.prepare('day-review-undo')   # the robot back to the itinerary, its review rows and marks emptied


def _run(cut_off):
    prep = R.prepare('day-review')
    if not prep:
        return
    today = R.PREP.get('today')
    now = datetime.datetime.now(ZoneInfo(R.PREP.get('tz') or TZ))
    now_min = now.hour * 60 + now.minute
    dates = [d['date'] for d in trip_days(ROBOT)]
    if today not in dates:
        for n in ('dr-done-link', 'dr-done-confirm', 'dr-open', 'dr-mark', 'dr-note', 'dr-cut', 'dr-save', 'dr-reopen', 'dr-undo', 'dr-offline', 'dr-past'):
            V.check(n, None, f'today ({today}) is not a day of the robot trip ({dates[:1]}..{dates[-1:]})')
        return
    cards0 = day_cards(ROBOT, today)
    names = [c['name'] for c in cards0]
    n_cards = len(cards0)
    over = day_over(ROBOT, today, now_min)
    weekday = datetime.date.fromisoformat(today).strftime('%A')
    print(f"INFO dr: today {today} ({weekday}) {now.strftime('%I:%M %p')} there, over by the clock: {over}; cards on the server: {names}", flush=True)
    r0 = review_row(ROBOT, today)
    print(f'INFO dr: day_reviews row after the reset: {r0}', flush=True)
    if R.open_robot() is None or R.open_day(today, 'dr') is None:
        return
    if n_cards == 0:
        s = bar_top()
        for n in ('dr-done-link', 'dr-done-confirm', 'dr-open', 'dr-mark', 'dr-note', 'dr-cut', 'dr-save', 'dr-reopen', 'dr-undo', 'dr-offline'):
            V.check(n, None, f'no rated stop on the robot\'s today; bar: {bar_words(s)}')
        past_day(today, dates)
        return

    # ---- Done for today (only while today is not over by the clock) ----
    rv = None
    if over:
        V.check('dr-done-link', None, "today is over where the trip is: no 'Done for today' to tap")
        V.check('dr-done-confirm', None, 'today is over by the clock: the bar is checked instead')
        V.check('dr-undo', None, "the day was not called done early: no 'Not done yet'")
        s = bar_top()
        ok = V.has(s, 'Today is done') and clickable(s, 'Review your day') is not None and V.has(s, f"{n_cards} stop{'' if n_cards == 1 else 's'} · none marked yet")
        V.check('dr-bar-over', ok, f'bar: {bar_words(s)}')
        shot('dr-bar-done', s)
    else:
        s = find_done_link()
        V.check('dr-done-link', s is not None, "'Done for today' under today's last stop" if s is not None else
                'not found: ' + ' | '.join(C.capture(0.5).all_texts[-16:])[:400])
        if s is None:
            return
        shot('dr-done-link', s)
        rv = call_done('done-1')
        row = wait_for(lambda: (review_row(ROBOT, today) or {}).get('done_at') and review_row(ROBOT, today), 20)
        opened = rv is not None
        s = leave_review('Later')
        s = bar_top()
        want_sub = f"{n_cards} stop{'' if n_cards == 1 else 's'} · none marked yet"
        ok = opened and V.has(s, 'Today is done') and clickable(s, 'Review your day') is not None and V.has(s, want_sub) and bool(row)
        V.check('dr-done-confirm', ok, f"the review opened after Yes: {opened}; bar: {bar_words(s)} (want {want_sub!r}); server done_at {row and row.get('done_at')}")
        shot('dr-bar-done', s)
        # ---- Not done yet: undoes the early Done ----
        if clickable(s, 'Not done yet') is None:
            V.check('dr-undo', False, f"no 'Not done yet' on the bar of a day called done early: {bar_words(s)}")
        else:
            tap(s, 'Not done yet', 'undo')
            cleared = wait_for(lambda: not (review_row(ROBOT, today) or {}).get('done_at'), 20)
            s = bar_top()
            V.check('dr-undo', bool(cleared) and not V.has(s, 'Today is done'),
                    f"server done_at {(review_row(ROBOT, today) or {}).get('done_at')}; bar after: {bar_words(s)}")
            # done again, for the rest of the section
            rv = call_done('done-2')
            if rv is None:
                V.check('dr-done-again', False, "'Done for today' -> 'Yes, done' did not open the review the second time")
                return
            leave_review('Later')

    # ---- Review your day ----
    rv = open_review_from_bar('Review your day', 'open')
    if rv is None:
        V.check('dr-open', False, f"'Review your day' did not open the review: {bar_words(C.capture(0.5))}")
        return
    cards, first = all_cards()
    got_names = [c['name'] for c in cards]
    cnt = counter(first)
    three = [c['name'] for c in cards if len(c['buttons']) != 3]
    ok = (V.has(first, title_of(today)) and cnt == (0, n_cards) and got_names == names and not three)
    V.check('dr-open', ok, f"header {title_of(today)!r}: {V.has(first, title_of(today))}; counter {cnt} (want 0 of {n_cards}); cards {got_names} vs server {names}; "
                           f"cards without three buttons {three}")
    print('INFO dr buttons raw: ' + ' ; '.join(f"{c['name'][:18]}: " + ', '.join(f"{b} {v['raw']}" for b, v in c['buttons'].items()) for c in cards)[:600], flush=True)
    shot('dr-review-open', first)

    # ---- marks ----
    plan = [(0, 'Nailed it'), (1, 'Missed it'), (2, 'Go back')][:n_cards]
    tapped = []
    for i, which in plan:
        if tap_button(names[i], which, 'mark'):
            tapped.append((i, which)); time.sleep(2.5)
    want = {names[i]: STATUS[w] for i, w in tapped}
    cards, first = all_cards()
    cnt = counter(first)
    shown = {c['name']: status_of(c) for c in cards}
    sel_ok = any(v for v in shown.values())   # this build tells the screen read which button is chosen
    def server_ok():
        m = marks([cards0[i]['id'] for i, _ in tapped])
        row = review_row(ROBOT, today) or {}
        items = row.get('items') or {}
        bad = []
        for i, w in tapped:
            sid, st = cards0[i]['id'], STATUS[w]
            if st != 'missed' and (m.get(sid) or {}).get('shot_status') != st:
                bad.append(f"{names[i]}: stop mark {(m.get(sid) or {}).get('shot_status')!r}, want {st!r}")
            if st == 'missed' and (m.get(sid) or {}).get('shot_status') is not None:
                bad.append(f"{names[i]}: missed, yet the stop has mark {(m.get(sid) or {}).get('shot_status')!r}")
            if (items.get(sid) or {}).get('status') != st:
                bad.append(f"{names[i]}: day_reviews item {(items.get(sid) or {}).get('status')!r}, want {st!r}")
        return bad
    bad = ['not read']
    for _ in range(10):
        bad = server_ok()
        if not bad:
            break
        time.sleep(2)
    ok_screen = cnt == (len(tapped), n_cards) and (not sel_ok or all(shown.get(n) == st for n, st in want.items()))
    shot('dr-marked', first)
    # after a fresh start of the app the screen still shows them (Missed lives only in day_reviews.items)
    C.launch()
    again, cnt2, shown2 = False, None, {}
    if R.open_robot() is not None and R.open_day(today, 'dr-relaunch') is not None:
        s = bar_top()
        print(f'INFO dr bar after relaunch: {bar_words(s)}', flush=True)
        rv = open_review_from_bar('Review your day', 'relaunch')
        if rv is not None:
            cards2, first2 = all_cards()
            cnt2 = counter(first2)
            shown2 = {c['name']: status_of(c) for c in cards2}
            again = cnt2 == (len(tapped), n_cards) and (not sel_ok or all(shown2.get(n) == st for n, st in want.items()))
    V.check('dr-mark', len(tapped) == len(plan) and ok_screen and not bad and again,
            f"tapped {[(names[i], w) for i, w in tapped]}; counter {cnt}; shown {shown if sel_ok else 'chosen button not readable on this build'}; "
            f"server {bad or 'marks and items as tapped'}; after a relaunch counter {cnt2}, shown {shown2 if sel_ok else '-'}")
    if not on_review(C.capture(0.5)):
        rv = open_review_from_bar('Review your day', 'after relaunch')
        if rv is None:
            V.check('dr-note', False, 'the review did not open again'); return

    # ---- a note on the first card ----
    note_text = 'robot note 6x9'
    review_top()
    s = C.capture(1)
    c0 = next((c for c in read_cards(s) if c['name'] == names[0] and c['note_xy']), None)
    typed = False
    if c0 is not None:
        C.tap(c0['note_xy']); time.sleep(1.5)
        C.adb('shell', 'input', 'text', note_text.replace(' ', '%s'))
        time.sleep(1)
        C.adb('shell', 'input', 'keyevent', 'KEYCODE_ENTER'); time.sleep(1.5)
        V.hide_kb()
        typed = True
    note_now = wait_for(lambda: ((review_row(ROBOT, today) or {}).get('items') or {}).get(cards0[0]['id'], {}).get('note'), 14) if typed else None
    print(f'INFO dr note after leaving the field: {note_now!r} (typed: {typed})', flush=True)

    # ---- nothing under the bars ----
    review_top()
    s = C.capture(1)
    n0 = len(V.results)
    cut_off('day-review', s)
    cut = [(n, t, d) for n, t, d in V.results[n0:]]
    V.check('dr-cut', None if not cut else all(t != 'FAIL' for _, t, _ in cut), '; '.join(f'{n} {t} {d[:160]}' for n, t, d in cut))

    # ---- Save ----
    s = C.capture(0.5)
    save = next((c for c in s.clickables if c['label'].startswith('Save') and not c['label'].startswith('Saved')), None)
    if save is None:
        V.check('dr-save', False, 'no Save button: ' + ' | '.join(c['label'][:30] for c in s.clickables)[:400]); return
    save_label = save['label'].split(' | ')[0]
    replans = 'plan' in save_label.lower()
    seen_runs = {r['id'] for r in R.state().get('runs', [])}
    sent0 = len([l for l in R.robot_logs('planner_t_replan_one') if 'E2E_ROBOT' in l])
    t0 = time.time()
    C.tap(save['xy'])
    print(f'INFO tapped {save_label!r}', flush=True)
    s = None
    for _ in range(12):
        s = C.capture(1.5)
        if not on_review(s):
            break
    back_on_trip = s is not None and not on_review(s)
    secs_back = time.time() - t0
    row = wait_for(lambda: (review_row(ROBOT, today) or {}).get('reviewed_at') and review_row(ROBOT, today), 20) or review_row(ROBOT, today) or {}
    note_saved = (row.get('items') or {}).get(cards0[0]['id'], {}).get('note')
    V.check('dr-note', typed and note_saved == note_text,
            f"typed {note_text!r} on {names[0]}; on the server after leaving the field: {note_now!r}; after Save: {note_saved!r}")
    s = bar_top()
    want_parts = parts_line([STATUS[w] for _, w in tapped])
    bar_btn = clickable(s, f'{weekday} reviewed')
    line_ok = V.has(s, f'{weekday} reviewed') and (not want_parts or any(t.strip() == want_parts for t in s.all_texts)
                                                   or (bar_btn is not None and want_parts.replace(' · ', ', ') in bar_btn['label']))
    sent = len([l for l in R.robot_logs('planner_t_replan_one') if 'E2E_ROBOT' in l]) - sent0
    new_runs = [r for r in R.state().get('runs', []) if r['id'] not in seen_runs]
    started = sent >= 1 or bool(new_runs)
    line0 = next((t for t in s.all_texts if re.search(r'^T (is re-planning|re-planned|has not re-planned)', t)), None)
    busy = [r for r in new_runs if r['status'] not in ('done', 'error', 'stopped')]
    if replans and started:
        # while the later days are still being planned the bar must not say they have been
        V.check('dr-save-replan-line', None if not busy else (line0 or '').startswith('T is re-planning'),
                f"right after Save, T's later-days run {[(r.get('name'), r['status']) for r in new_runs]}: the bar says {line0!r}")
    V.check('dr-save', back_on_trip and line_ok and bool(row.get('reviewed_at')) and (started or not replans),
            f"{save_label!r}: back on the trip page {back_on_trip} ({secs_back:.0f} s); bar {bar_words(s)} (want {weekday + ' reviewed'!r} + {want_parts!r}); "
            f"server reviewed_at {row.get('reviewed_at')}; re-plan requests sent {sent}, new T runs {len(new_runs)}" + ('' if replans else ' (last day: nothing to re-plan)'))
    shot('dr-bar-reviewed', s)
    # the re-plan the Save started: it finishes, and the bar says so
    if replans and started:
        done = None
        for _ in range(30):
            time.sleep(10)
            runs = [r for r in R.state().get('runs', []) if r['id'] not in seen_runs and r.get('name') != 'app_T']
            if runs and all(r['status'] in ('done', 'error', 'stopped') for r in runs):
                done = runs; break
        line = None
        for _ in range(8):   # the page reads T's new plans when the planning strip ends
            s = bar_top()
            line = next((t for t in s.all_texts if re.search(r'^T (is re-planning|re-planned|has not re-planned)', t)), None)
            if not done or (line or '').startswith('T re-planned'):
                break
            time.sleep(8)
        print(f'INFO dr re-plan after Save: runs {done} after {time.time() - t0:.0f} s; bar line {line!r}; bar {bar_words(s)}', flush=True)
        V.check('dr-save-replan-done', bool(done) and done[-1]['status'] == 'done' and not any(r['status'] == 'error' for r in done) and (line or '').startswith('T re-planned'),
                f"T runs {[(r.get('name'), r['status']) for r in done or []]} in {time.time() - t0:.0f} s; the bar says {line!r}")
        shot('dr-bar-replanned', s)

    # ---- the reviewed bar opens the review again ----
    s = bar_top()
    rv = None
    if tap(s, f'{weekday} reviewed', 'reopen'):
        for _ in range(6):
            rv = C.capture(1.5)
            if on_review(rv):
                break
    if rv is None or not on_review(rv):
        V.check('dr-reopen', False, f'the reviewed bar did not open the review: {bar_words(s)}')
    else:
        cards3, first3 = all_cards()
        cnt3 = counter(first3)
        shown3 = {c['name']: status_of(c) for c in cards3}
        note3 = next((c['note'] for c in cards3 if c['name'] == names[0]), None)
        V.check('dr-reopen', cnt3 == (len(tapped), n_cards) and (not sel_ok or all(shown3.get(n) == st for n, st in want.items())),
                f"counter {cnt3}; shown {shown3 if sel_ok else 'chosen button not readable'}; note box on {names[0]}: {note3!r}")
        leave_review('Later')

    # ---- no signal: the bar and the review from the phone's copy; a mark tapped offline shows ----
    offline(today, weekday, names, cards0, sel_ok, n_cards)

    # ---- an earlier day never reviewed ----
    past_day(today, dates)


def offline(today, weekday, names, cards0, sel_ok, n_cards):
    V.net(False)
    target = None
    try:
        C.adb('shell', 'am', 'force-stop', V.PKG); time.sleep(2)
        if R.open_robot() is None or R.open_day(today, 'dr-offline') is None:
            V.check('dr-offline', False, 'the robot trip did not open with no signal'); return
        s = bar_top()
        bar_ok = V.has(s, f'{weekday} reviewed')
        words = bar_words(s)
        rv = None
        if tap(s, f'{weekday} reviewed', 'offline'):
            for _ in range(6):
                rv = C.capture(1.5)
                if on_review(rv):
                    break
        opened = rv is not None and on_review(rv)
        shown, waiting, cnt = {}, False, None
        if opened:
            i = 1 if n_cards > 1 else 0
            target = (cards0[i]['id'], names[i])
            if tap_button(names[i], 'Go back', 'offline mark'):
                time.sleep(3)
                cards, first = all_cards()
                cnt = counter(first)
                shown = {c['name']: status_of(c) for c in cards}
                waiting = V.has(first, 'Saved on this phone')
                shot('dr-offline', first)
        marked = (shown.get(target[1]) == 'got') if (target and sel_ok) else waiting
        V.check('dr-offline', bar_ok and opened and marked,
                f"no signal: bar from the phone {words}; the review opened {opened}; 'Go back' tapped on {target and target[1]}: shown {shown if sel_ok else '-'}, "
                f"counter {cnt}, 'Saved on this phone' line {waiting}")
        if opened:
            leave_review('Later')
    finally:
        V.net(True)
    # with the signal back the waiting mark is sent (the app retries every 45 s and when it comes to the front)
    if target:
        C.adb('shell', 'input', 'keyevent', 'KEYCODE_HOME'); time.sleep(2)
        C.adb('shell', 'monkey', '-p', V.PKG, '-c', 'android.intent.category.LAUNCHER', '1'); time.sleep(4)
        sent = wait_for(lambda: (marks([target[0]]).get(target[0]) or {}).get('shot_status') == 'got', 120, 6)
        item = ((review_row(ROBOT, today) or {}).get('items') or {}).get(target[0])
        V.check('dr-offline-sent', bool(sent), f"with the signal back, {target[1]}: stop mark {(marks([target[0]]).get(target[0]) or {}).get('shot_status')!r}, review item {item}")


def past_day(today, dates):
    i = dates.index(today)
    if i == 0:
        V.check('dr-past', None, "the robot trip's first day is today: no earlier day"); return
    prev = dates[i - 1]
    if not C.app_alive() or not V.has(C.capture(0.5), 'Re-plan'):
        if R.open_robot() is None:
            V.check('dr-past', False, 'the robot trip did not open'); return
    R.scroll_top()
    if R.open_day(prev, 'dr-past') is None:
        V.check('dr-past', False, f'no tile for {prev}'); return
    n_prev = len(day_cards(ROBOT, prev))
    s = bar_top()
    over_line = V.has(s, 'This day is over.')
    btn = clickable(s, 'Review this day')
    if n_prev == 0:
        V.check('dr-past', over_line and btn is None, f'{prev} has no rated stop: bar {bar_words(s)}'); return
    rv = None
    if btn is not None:
        C.tap(btn['xy'])
        for _ in range(6):
            rv = C.capture(1.5)
            if on_review(rv):
                break
    opened = rv is not None and on_review(rv)
    cnt = counter(rv) if opened else None
    V.check('dr-past', over_line and btn is not None and opened and V.has(rv, title_of(prev)) and cnt is not None and cnt[1] == n_prev,
            f"{prev}: bar {bar_words(s)}; the review opened {opened} with {title_of(prev)!r}, counter {cnt} (server: {n_prev} rated places); "
            f"buttons at the foot: {[c['label'][:28] for c in (rv.clickables[-2:] if opened else [])]}")
    if opened:
        shot('dr-past', rv)
        leave_review('Later')


SCORE_LINE = re.compile(r'^T said \d{1,3}% · (peaks out|peaks hidden|peaks hidden from the valley|hidden|peaks out, valley split|hidden, valley split)( · your report)?$')


def score_expect(trip, date):
    """Score check (7 Dec 2026): how many of the day's review cards should carry a 'T said N% · ...' line, from the
    server (t_score_check: the hour the visit starts, else the next hour, with a number). None = the RPC is not there."""
    try:
        sv = R.rpc('t_score_check', {'p_trip': trip})
    except Exception as e:
        print(f'INFO dr score server: {e!r}', flush=True); return None, []
    if not sv:
        return None, []
    hrs = {(h.get('date'), h.get('hour')): h for h in sv.get('hours') or [] if h.get('date') == date}
    times = {x['id']: mins(x.get('time_label')) for x in day_stops(trip, date)}
    want = []
    for c in day_cards(trip, date):
        m = times.get(c['id'])
        if m is None:
            continue
        h = hrs.get((date, m // 60)) or hrs.get((date, m // 60 + 1))
        if h and h.get('said') is not None:
            want.append((c['name'], h.get('said'), h.get('out')))
    return len(want), want


def score_lines():
    """Every 'T said N% · ...' line of the open review, scrolling from its top."""
    review_top()
    got, sigs = [], set()
    for k in range(8):
        s = C.capture(1)
        for t in s.all_texts:
            if SCORE_LINE.match(t.strip()) and t.strip() not in got:
                got.append(t.strip())
        if s.sig in sigs and k > 0:
            break
        sigs.add(s.sig)
        C.swipe_up()
    review_top()
    return got


def teton_readonly():
    """Teton Live is read only on the emulator: the bar and the review show, a mark and a Save are tried, and nothing
    reaches the server (the build's guard blocks every write)."""
    now = datetime.datetime.now(ZoneInfo(TZ))
    today = now.date().isoformat()
    dates = [d['date'] for d in trip_days(LIVE)]
    if today in dates and day_over(LIVE, today, now.hour * 60 + now.minute) and day_cards(LIVE, today):
        date, button = today, 'Review your day'
    else:
        earlier = [d for d in dates if d < today and day_cards(LIVE, d)]
        if not earlier:
            V.check('dr-teton-readonly', None, f"Teton Live: today ({today}) is not over and no earlier day has rated stops"); return
        date, button = earlier[-1], 'Review this day'
    cards0 = day_cards(LIVE, date)
    ids = [i for c in cards0 for i in c['ids']]
    marks0 = {k: v.get('shot_status') for k, v in marks(ids).items()}
    row0 = review_row(LIVE, date)
    C.launch()
    if open_trip('Teton Live', 'teton') is None:
        V.check('dr-teton-readonly', False, 'Teton Live did not open'); return
    R.scroll_top()
    if R.open_day(date, 'dr-teton') is None:
        V.check('dr-teton-readonly', False, f'no tile for {date}'); return
    s = bar_top()
    words = bar_words(s)
    bar_ok = clickable(s, button) is not None and (V.has(s, 'Today is done') if date == today else V.has(s, 'This day is over.'))
    rv = open_review_from_bar(button, 'teton')
    if rv is None:
        V.check('dr-teton-readonly', False, f"{date}: bar {words}; {button!r} did not open the review"); return
    cards, first = all_cards()
    shown0 = {c['name']: status_of(c) for c in cards}
    # score check: one line per card whose visit hour was graded with a number ('T said 63% · peaks hidden from the valley')
    n_want, want_lines = score_expect(LIVE, date)
    got_lines = score_lines()
    print(f'INFO dr score: server {want_lines}; screen {got_lines}', flush=True)
    if n_want is None:
        V.check('dr-score-line', None, 't_score_check not on the server (migration not applied?)')
    elif n_want == 0:
        V.check('dr-score-line', not got_lines, f'{date}: no graded visit hour, lines shown {got_lines}')
    else:
        # (two cards can share an hour and so the same words: count distinct lines against distinct expectations)
        distinct = {(sd, o) for _n, sd, o in want_lines}
        V.check('dr-score-line', len(got_lines) >= len(distinct) and all(any(l.startswith(f'T said {sd}% · ') for l in got_lines) for sd, _o in distinct),
                f'{date}: want {want_lines}, shown {got_lines}')
    pick = next((c for c in cards if not status_of(c) and len(c['buttons']) == 3), None) or (cards[0] if cards else None)
    blocked0 = V.blocked_count()
    after, said = [], []
    if pick is not None and tap_button(pick['name'], 'Nailed it', 'teton mark'):
        time.sleep(6)
        cards1, first1 = all_cards()
        after = {c['name']: status_of(c) for c in cards1}
        said = [t[:120] for t in first1.all_texts if re.search(r'block|read-only|could not|not saved|refus|signal|error|Saved on this phone', t, re.I)]
        shot('dr-teton-marked', first1)
    blocked1 = V.blocked_count()
    # Save: must come back to the trip page (never hang on the blocked save)
    s2 = C.capture(0.5)
    save = next((c for c in s2.clickables if c['label'].startswith('Save') and not c['label'].startswith('Saved')), None)
    t0 = time.time(); came_back = None
    if save is not None:
        C.tap(save['xy'])
        for _ in range(14):
            x = C.capture(1.5)
            if not on_review(x):
                came_back = time.time() - t0; break
    alive = C.app_alive()
    s3 = bar_top() if alive else C.capture(0.5)
    blocked2 = V.blocked_count()
    lines = [l[-150:] for l in V.logcat().splitlines() if 'E2E_BLOCKED' in l and re.search(r'day_review_save|mark_shot|planner_t_replan_one', l)][-6:]
    marks1 = {k: v.get('shot_status') for k, v in marks(ids).items()}
    row1 = review_row(LIVE, date)
    untouched = marks1 == marks0 and row1 == row0
    print(f'INFO dr teton: blocked lines {lines}', flush=True)
    print(f"INFO dr teton: {date} cards {[c['name'] for c in cards]} shown before {shown0}; after 'Nailed it' on {pick and pick['name']}: {after}; said {said}; "
          f"Save {save and save['label'][:30]!r} back in {came_back}; bar after: {bar_words(s3)}", flush=True)
    shot('dr-teton-after-save', s3)
    V.check('dr-teton-readonly', bar_ok and alive and untouched and blocked2 > blocked0 and (save is None or came_back is not None),
            f"{date}: bar {words}; the review opened with {len(cards)} cards; after 'Nailed it' the screen shows {after.get(pick['name']) if pick and after else None!r} and says {said}; "
            f"writes blocked {blocked2 - blocked0} (mark {blocked1 - blocked0}); Save came back in {came_back and round(came_back)} s; app alive {alive}; "
            f"server untouched {untouched} (marks {marks1 == marks0}, day_reviews row {row1 == row0}); bar after Save: {bar_words(s3)}")
