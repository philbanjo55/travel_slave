"""Planner end to end on the test robot trip (Phil, 27 Nov 2026: "I don't wanna keep seeing that things don't work so
make sure it covers everything and edge cases").

The older planner checks run on Teton Live with every write blocked, so they could only see that a request left the
phone. Trip 7e57bed0-...-0004 ("Test robot") is the test's own practice copy of the Grand Teton trip on Teton Live's
dates, with its own planner T: e2e/fetchGuard.ts lets writes through for it only. Here the test really accepts T's
plan, really re-plans, really saves and removes a Tell T note, and then reads the server to see that it happened and
that the screen shows it. Faults (server error, timeout, no signal) are switched on through RPC e2e_fault, which only
the test build reads. Every section starts from e2e_prepare(): the robot trip back to the main trip's itinerary.

Whatever the time of day, each check has something to check: when today's stops are over, the card must say so and
offer no Re-plan for today, and Accept / chips are checked on tomorrow instead.
"""
import json, os, re, sys, time, datetime, urllib.request
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
import crawl as C
import verify as V

ROBOT = '7e57bed0-0000-4000-8000-000000000004'
HOST = 'https://ohshrzlvvxyovcjmdajc.supabase.co'
KEY = 'sb_publishable_T0_nU1MSX1HaW3EOVZ4y_Q_07yC-Jb2'
# What a rated stop card says about its chance (walk-through fixes, 1 Dec 2026): a verdict word; "Fine in cloud" (no verdict);
# "No forecast yet · typical light"; "Before sunrise" / "After sunset"; a stop that is over: "Done" or its mark (was
# "Done · this time has passed"); a place nailed on another visit: "Already nailed".
# sweep 2 (#2): an unmarked visit that is over reads "Not marked" (was "Done"; "Done" kept for the old card).
VERDICTS = ('Good bet', 'Toss-up', 'Long shot', 'Skip', 'Not marked', 'Done', 'NAILED', 'GO BACK FOR BETTER', 'Already nailed', 'Fine in cloud',
            'No forecast yet', 'Before sunrise', 'After sunset',
            # round 10 (T11): a place's other visits name the day its mark was earned
            'Nailed Mon', 'Nailed Tue', 'Nailed Wed', 'Nailed Thu', 'Nailed Fri', 'Nailed Sat', 'Nailed Sun', 'Go back for better (')
# a mark on another visit of the place (round 10, T11): 'Nailed Sat' / 'Go back for better (Sat)'
MARK_ON = re.compile(r'^(Nailed|Go back for better \() ?(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b')
PREP = {}


# ---- server ------------------------------------------------------------------------------------------------
def _req(url, body=None, timeout=60):
    data = None if body is None else json.dumps(body).encode()
    rq = urllib.request.Request(url, data=data, method='POST' if body is not None else 'GET',
                                headers={'apikey': KEY, 'Authorization': f'Bearer {KEY}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(rq, timeout=timeout) as r:
        t = r.read().decode()
        return json.loads(t) if t else None


def rpc(name, args=None):
    return _req(f'{HOST}/rest/v1/rpc/{name}', args or {})


def rest(path):
    return _req(f'{HOST}/rest/v1/{path}')


def prepare(tag):
    try:
        j = rpc('e2e_prepare')
        PREP.clear(); PREP.update(j or {})
        print(f"INFO robot prepare ({tag}): today {j.get('today')} {j.get('local_time')} {j.get('tz')}, rated stops today "
              f"{j.get('rated_stops_today')}, weather rows {j.get('weather_rows')}, sync {json.dumps(j.get('sync'))[:300]}", flush=True)
        return j
    except Exception as e:
        V.check(f'robot-prepare-{tag}', False, f'e2e_prepare failed: {e!r}'); return None


def fault(kind, match, secs=90):
    try:
        rpc('e2e_fault', {'p_kind': kind, 'p_match': match, 'p_secs': secs})
        time.sleep(5)   # the build polls every 2 s
        print(f'INFO fault on: {kind} {match} for {secs} s', flush=True)
    except Exception as e:
        print(f'INFO fault {kind} {match} could not be set: {e!r}', flush=True)


def faults_off():
    try: rpc('e2e_fault_clear'); time.sleep(4)
    except Exception as e: print(f'INFO faults_off failed {e!r}', flush=True)


def state():
    try: return rpc('e2e_state') or {}
    except Exception as e:
        print(f'INFO e2e_state failed {e!r}', flush=True); return {}


def robot_days():
    return rest(f'days?trip_id=eq.{ROBOT}&select=id,day_number,date&order=day_number') or []


def robot_stops():
    return rest(f'stops?trip_id=eq.{ROBOT}&select=id,day_id,position,name,time_label,shot_type,duration_minutes&order=position') or []


def robot_tiers():
    ids = [s['id'] for s in robot_stops()]
    out = {}
    for i in range(0, len(ids), 40):
        part = ','.join(ids[i:i + 40])
        for r in rest(f'solver_stop_settings?stop_id=in.({part})&select=stop_id,tier') or []:
            out[r['stop_id']] = r['tier']
    return out


def robot_logs(word):
    return [l for l in V.logcat().splitlines() if word in l]


# ---- screen ------------------------------------------------------------------------------------------------
def open_robot():
    s = V.home()
    if not V.has(s, 'Training trips') and not V.find_scroll('Training trips'):
        V.check('robot-open', False, 'no Training trips row'); return None
    s = C.capture(1)
    if V.has(s, 'Training trips'):
        V.tap_text(s, 'Training trips')
    t = C.capture(3)
    if not V.tap_text(t, 'Test robot'):
        V.find_scroll('Test robot')
    p = None
    for _ in range(6):
        p = C.capture(2)
        if V.has(p, 'Open the Planner') or V.has(p, 'DAY '): break
    ok = p is not None and (V.has(p, 'Open the Planner') or V.has(p, 'DAY '))
    V.check('robot-open', ok, 'the robot trip page')
    return p if ok else None


def tap_day(s, short):
    """Open a day by its tab text ('Nov 28'), or, on the planner look round 2 (option 3), by its week tile, whose label
    reads 'Day 2, Sat Nov 28, ...'."""
    if V.tap_text(s, short, exact=True):
        return True
    rx = re.compile(r'^Day \d+, \w{3} ' + re.escape(short) + r'(,|$)')
    hit = next((c for c in s.clickables if rx.match(c['label'])), None)
    if hit is not None:
        C.tap(hit['xy']); return True
    return False


def tab_for(date_str):
    d = datetime.date.fromisoformat(date_str)
    return f"{d.strftime('%b')} {d.day}"


def open_day(date_str, tag):
    """The week strip opens scrolled to today, so a day before it (Day 1 on day 4 of the trip) sits off the left edge:
    swipe toward the past first for a past day (7 Dec 2026: 'no tab Dec 4', the swipes only ever went toward later
    days), then the other way."""
    want = tab_for(date_str)
    s = C.capture(1)
    try:
        today = datetime.datetime.now(ZoneInfo(PREP.get('tz') or 'America/Denver')).date()
    except Exception:
        today = datetime.date.today()
    later = ('900', '200')   # finger right to left: later days come in
    earlier = ('200', '900')
    ways = [earlier] * 4 + [later] * 8 if datetime.date.fromisoformat(date_str) < today else [later] * 5 + [earlier] * 8
    for i in range(len(ways) + 1):
        if tap_day(s, want):
            t = C.capture(4)
            V.check(f'robot-{tag}-tab', True, want); return t
        if i == len(ways): break
        a, b = ways[i]
        C.adb('shell', 'input', 'swipe', a, '700', b, '700', '300'); s = C.capture(0.8)
    V.check(f'robot-{tag}-tab', False, 'no tab ' + want); return None


def list_start():
    """Where a swipe starts inside the trip page's scrolling list: just below its fixed header (the day's MAP button /
    Delete day). Since round 5 the day's stop list under the date wraps to 3-4 lines, which pushed the list below y 1000
    on long days: the old fixed start (1000) swiped the fixed header, nothing scrolled, and the day was read from where
    the last one was left (emulator run 7, 1 Dec 2026: Sat never read from the top, so no "This day is over." (T7) and a
    hidden 7:05 AM row; Mon's Oxbow Bend never found (S8 / S5); the robot's bar after Accept never seen (walk-3)).
    Other screens (no MAP button): 1000 as before."""
    try:
        s = C.capture(0.3)
        nodes = [n for n in (s.root.iter('node') if s.root is not None else []) if n.get('package') == V.PKG]
        ys, title = [], False
        for n in nodes:
            t, d = (n.get('text') or '').strip(), (n.get('content-desc') or '').strip()
            if t == 'MAP' or d.startswith('Delete day '):
                ys.append(C.bounds(n)[3])
            elif title and t:   # the day's stop list right under its date
                ys.append(C.bounds(n)[3]); title = False
            if re.match(r'^(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day \d{1,2} [A-Z][a-z]+$', t):
                ys.append(C.bounds(n)[3]); title = True
        if ys:
            return max(1000, min(max(ys) + 90, 1500))
    except Exception as e:
        print(f'INFO list_start: {e!r}', flush=True)
    return 1000


def scroll_top(n=8):
    y = list_start()
    for _ in range(n):
        C.adb('shell', 'input', 'swipe', '540', str(y), '540', str(min(y + 850, 2250)), '250')
    time.sleep(1)


def find(needle, max_scrolls=12):
    s = C.capture(1)
    for _ in range(max_scrolls + 1):
        if V.has(s, needle): return s
        C.swipe_up(); s = C.capture(1)
    return None


def screen_h():
    try:
        m = re.search(r'(\d+)x(\d+)', C.adb('shell', 'wm', 'size') or '')
        return int(m.group(2)) if m else 2400
    except Exception:
        return 2400


def nav_top():
    """Where Android's own Home / Back buttons start (pixels from the top), from the window list; the screen height if none."""
    h = screen_h()
    try:
        out = C.adb('shell', 'dumpsys', 'window') or ''
        ys = [int(y1) for y1 in re.findall(r'type=navigationBars\s+frame=\[-?\d+,(-?\d+)\]', out) if h / 2 < int(y1) < h]
        return min(ys) if ys else h
    except Exception:
        return h


def button(s, prefix):
    return next((c for c in s.clickables if c['label'].startswith(prefix) or prefix.lower() in c['label'].lower()), None)


def safe_tap(prefix, tag, tries=4):
    """Bring a clickable whose label holds prefix to the middle of the screen, check that Android gives it a real
    box (a box under the day tabs comes back upside down and swallows the tap: run 174), then tap it."""
    h = screen_h()
    s = C.capture(1)
    for _ in range(tries):
        b = button(s, prefix)
        if b is None:
            C.swipe_up(); s = C.capture(1); continue
        y = b['xy'][1]
        # planner look round 2 (option 3): the Re-plan button sits in the trip page's fixed top, not in the list
        if b['label'].startswith('Re-plan: ') and 0.06 * h <= y < 0.35 * h:
            C.tap(b['xy'])
            print(f"INFO tapped {b['label'][:70]!r} at {b['xy']} ({tag}, fixed top)", flush=True)
            return b
        if 0.35 * h <= y <= 0.70 * h:
            time.sleep(1.5)   # let the list stop gliding
            s = C.capture(0.5); b = button(s, prefix) or b
            C.tap(b['xy'])
            print(f"INFO tapped {b['label'][:70]!r} at {b['xy']} ({tag})", flush=True)
            return b
        d = max(-600, min(600, int(y - 0.5 * h)))
        C.adb('shell', 'input', 'swipe', '540', str(int(0.6 * h)), '540', str(int(0.6 * h) - d), '600')
        s = C.capture(1.2)
    print(f'INFO no tappable {prefix!r} ({tag}): ' + ' | '.join(c["label"][:40] for c in s.clickables)[:900], flush=True)
    return None


def all_screen(scrolls=14):
    """Every app node's text and y, top to bottom over the whole day (absolute order by scroll step)."""
    scroll_top()
    out, seen_sig = [], set()
    for k in range(scrolls):
        s = C.capture(1)
        if s.sig in seen_sig and k > 0: break
        seen_sig.add(s.sig)
        for n in (s.root.iter('node') if s.root is not None else []):
            if n.get('package') != V.PKG: continue
            t = (n.get('text') or n.get('content-desc') or '').strip()
            if not t: continue
            x1, y1, x2, y2 = C.bounds(n)
            if y2 <= y1: continue
            out.append((k, y1, t))
        C.swipe_up()
    # de-duplicate: the same text at the same place on consecutive steps
    out.sort()
    return out


def day_choice():
    """Today while it still has a day card with something to do, else tomorrow. Returns (date, why)."""
    today = PREP.get('today')
    days = robot_days()
    dates = [d['date'] for d in days]
    if today not in dates:
        return (dates[0] if dates else None), 'today is not a trip day: the first day'
    # 29 Nov 2026: once today's stops are over (evening runs) the app treats today as done (no Tell T, no Accept, no
    # chances), so the evening runs use tomorrow.
    # Round 9 (run 10, 2:05 PM): the app's own rule (tripClock.dayOver): today is over once every shoot stop with a time
    # has ended (the robot's Tuesday is Taggart & Bradley 6:30 AM + 400 min = 1:10 PM), not at 5 PM. After that the day
    # bar says "This day is over" and has no Tell T (robot-tell-open failed) and no Use T's plan.
    now = datetime.datetime.now(ZoneInfo('America/Denver'))
    if dates.index(today) + 1 < len(dates) and (now.hour >= 17 or robot_today_over(days, today, now.hour * 60 + now.minute)):
        return dates[dates.index(today) + 1], 'today is over: tomorrow'
    return today, 'today'


def robot_today_over(days, today, now_min):
    """tripClock.dayOver on the robot trip's today: every shoot stop with a time ends by now."""
    day_id = next((d['id'] for d in days if d['date'] == today), None)
    def mins(label):
        m = re.match(r'^~?\s*(\d{1,2}):(\d\d)\s*([AP]M)', (label or '').strip(), re.I)
        if not m:
            return None
        h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == 'PM' else 0)
        return h * 60 + int(m.group(2))
    shoots = [x for x in robot_stops() if x.get('day_id') == day_id and x.get('shot_type') and x['shot_type'] != 'logistics'
              and mins(x.get('time_label')) is not None]
    return bool(shoots) and all(mins(x['time_label']) + (x.get('duration_minutes') or 0) <= now_min for x in shoots)


# ---- checks ------------------------------------------------------------------------------------------------
def chips_check(tag):
    """Every rated stop on the open day's timeline shows T's chance line (or 'Done' / its mark once over)."""
    rows = all_screen()
    stops = robot_stops(); tiers = robot_tiers()
    names = {s['name'] for s in stops if s.get('day_id') and tiers.get(s['id']) and s.get('shot_type') != 'logistics'}
    # walk the screen in order: a stop name opens a card, a verdict line before the next name belongs to it
    seq, cur = [], None
    TIME = re.compile(r'^\d{1,2}:\d\d\s?(AM|PM)\s', re.I)
    for k, y, t in rows:
        nm = next((n for n in names if TIME.match(t) and (t[TIME.match(t).end():] == n or t[TIME.match(t).end():].startswith(n + ','))), None)
        if nm:
            if cur is None or cur[0] != nm: cur = [nm, False]; seq.append(cur)
            continue
        if cur and t.startswith(VERDICTS): cur[1] = True
    # The day is read in overlapping scroll steps, so a card near a step's edge is read twice (run 1, 1 Dec 2026 listed
    # "Emily's Pond Levee, Glacier View Turnout, Snake River Overlook" twice; one screen read shows each once): the
    # names are listed once each, in order.
    shown = list(dict.fromkeys(n for n, _ in seq))
    missing = sorted({n for n, ok in seq if not ok} - {n for n, ok in seq if ok})
    print(f'INFO chips ({tag}): cards {shown} ({len(seq)} reads), without a chance line {missing}', flush=True)
    V.check(f'robot-chips-{tag}', bool(seq) and not missing,
            f'{len(shown)} rated places on the day, {len(missing)} without T\'s chance: {missing}' if seq else 'no rated stop card read on the day')
    V.check(f'robot-chips-{tag}-no-object-text', not any('[object Object]' in t for _, _, t in rows))
    return seq


def timeline_order_matches(day_id, tag):
    rows = all_screen()
    stops = [s for s in robot_stops() if s.get('day_id') == day_id]
    want = [s['name'] for s in sorted(stops, key=lambda s: s['position'])]
    got = []
    TIME = re.compile(r'^\d{1,2}:\d\d\s?(AM|PM)\s', re.I)
    for _, _, t in rows:
        m = TIME.match(t)
        nm = next((n for n in want if m and (t[m.end():] == n or t[m.end():].startswith(n + ','))), None)
        if nm and (not got or got[-1] != nm): got.append(nm)
    # the page is read in overlapping scroll steps: a name read again later is the same card, unless the day really
    # holds that place more than once (planner look round 2: its taller fixed top made the steps overlap more)
    got = [n for i, n in enumerate(got) if got[:i].count(n) < max(1, want.count(n))]
    ok = [n for n in got if n in want] == [n for n in want if n in got] and len(set(got)) >= max(1, len(set(want)) - 1)
    V.check(f'robot-{tag}-order', ok, f'screen {got} vs server {want}')
    if not ok: print('INFO order rows: ' + ' | '.join(f'{k}:{y}:{t[:40]}' for k, y, t in rows if TIME.match(t)), flush=True)


# ---- sections ----------------------------------------------------------------------------------------------
def robot_chips():
    if not prepare('chips'): return
    date, why = day_choice()
    if open_robot() is None or date is None: return
    if open_day(date, 'chips') is None: return
    print(f'INFO chips day {date} ({why})', flush=True)
    s = C.capture(1)
    if V.has(s, "Today's stops are done"):
        V.check('robot-day-over-no-replan', not any(c['label'].startswith('Re-plan: Today') for c in s.clickables),
                "today is over: no 'today + rest' Re-plan on today's card")
    chips_check('day')
    # tomorrow too: a later day has its chips from the week plan
    days = [d['date'] for d in robot_days()]
    if date in days and days.index(date) + 1 < len(days):
        if open_day(days[days.index(date) + 1], 'chips-next') is not None:
            chips_check('next-day')
    V.check('robot-chips-alive', C.app_alive())


def robot_accept():
    if not prepare('accept'): return
    date, why = day_choice()
    if open_robot() is None or date is None: return
    days = robot_days()
    # the first day from the chosen one that has T changes to show
    for d in [x for x in days if x['date'] >= date][:3]:
        if open_day(d['date'], 'accept') is None: return
        scroll_top()
        if find("Show T's changes on the timeline", 6) or find("See what T leaves out", 2):
            break
    else:
        V.check('robot-accept-shown', None, 'T matches the itinerary on the next 3 days: nothing to accept'); return
    day_id = d['id']
    before = {s['id']: (s['day_id'], s['position'], s['time_label']) for s in robot_stops()}
    seen0 = {str(a['id']) for a in state().get('applies', [])}
    if not (safe_tap("Show T's changes on the timeline", 'accept') or safe_tap('See what T leaves out', 'accept')):
        V.check('robot-accept-shown', False, "the card's button could not be tapped"); return
    # the preview line must come, not a spinner for ever. Since 28 Nov 2026 it reads "N moved or added · M new times ·
    # K set aside" (it was "N stops change"; run 1 of 1 Dec 2026 waited for the old words).
    # Round 13 (N5-3): the line leads with Accept's own total, "14 stops change: 4 moved or added · 4 new times · 6 only
    # reordered or new drive time" (it said "4 moved or added · 4 new times" before an Accept that changed 14).
    PREV = r'^(\d+) stops? change\b|(\d+) moved or added'
    s = None
    for _ in range(15):
        s = C.capture(2)
        if any(re.search(PREV, t) for t in s.all_texts): break
    line = next((t for t in s.all_texts if re.search(PREV, t)), None)
    # Say what the bar showed instead (run 10: 'no preview line' with nothing else to go on): the retry line, or the spinner.
    err = next((t for t in s.all_texts if t.startswith('Could not load what changes')), None) if s else None
    if line is None:
        print('INFO accept preview: bar texts ' + ' | '.join(t[:60] for t in (s.all_texts if s else []) if t)[-900:], flush=True)
    V.check('robot-accept-preview', line is not None, line or (f'the bar says {err!r}' if err else 'no preview line in 60 s (spinner)'))
    # Wanted, not today (5 Dec 2026, Phil): nothing Accept takes off a day loses its rating, so the words "set aside"
    # are gone from the preview; a rated place leaving every day reads "N to Wanted, not today"
    if line:
        V.check('robot-accept-wanted-words', 'set aside' not in line, line)
    n_pre = None
    if line:
        m = re.search(PREV, line)
        n_pre = int(m.group(1)) if m.group(1) else int(m.group(2)) + sum(int(x) for x in re.findall(r'(\d+) new times?\b', line))
    # double tap Accept: must apply once
    b = button(s, "Accept T's plan for the rest of the trip")
    if b is None:
        V.check('robot-accept-button', False, ' | '.join(c['label'][:40] for c in s.clickables)[:600]); return
    # The button must sit above Android's Home / Back buttons (run 1, 1 Dec 2026: the bar lost its bottom inset, the tap
    # landed on the system's buttons and Accept never ran).
    nav = nav_top()
    V.check('robot-accept-button-above-nav', b['xy'][1] < nav, f"Accept at y {b['xy'][1]}, phone's buttons from y {nav}")
    C.tap(b['xy']); time.sleep(0.3); C.tap(b['xy'])
    alert = None
    for _ in range(30):
        a = C.capture(2)
        if V.has(a, 'Plan accepted') or V.has(a, 'Not applied'): alert = a; break
    V.check('robot-accept-result', alert is not None and V.has(alert, 'Plan accepted'),
            ' | '.join(alert.all_texts)[:300] if alert else 'no answer in 60 s')
    # N5-3: the preview's total is what Accept then says it changed (both are the server's stops_changed)
    said = next((int(m.group(1)) for t in (alert.all_texts if alert else []) for m in [re.search(r'(\d+) stops? changed', t)] if m), None)
    V.check('robot-accept-count', None if said is None or n_pre is None else said == n_pre,
            f'preview {line!r}; Accept said {said} stops changed')
    if alert: V.dialog_ok(); time.sleep(2)
    after = {s['id']: (s['day_id'], s['position'], s['time_label']) for s in robot_stops()}
    moved = sum(1 for k, v in after.items() if before.get(k) != v)
    new_applies = [a for a in state().get('applies', []) if str(a['id']) not in seen0]
    print(f'INFO accept: preview said {n_pre}, server moved {moved} stops, new applies {new_applies}', flush=True)
    V.check('robot-accept-server', moved > 0 or n_pre == 0, f'{moved} stops changed on the server (preview said {n_pre})')
    V.check('robot-accept-once', len(new_applies) <= 1,
            f'{len(new_applies)} applies after a double tap')
    # the screen follows the server, and the chips are still there (27 Nov: chips vanished after Accept)
    if open_day(d['date'], 'accept-after') is not None:
        timeline_order_matches(day_id, 'accept')
        chips_check('after-accept')
    # Accept again right away: nothing left to accept, said in words (never a crash or a raw error)
    scroll_top()
    if find("Show T's changes on the timeline", 4) and safe_tap("Show T's changes on the timeline", 'accept-again'):
        a2 = C.capture(6)
        V.check('robot-accept-again-no-object-text', not V.has(a2, '[object Object]'))
        V.back()
    wanted_check()
    V.check('robot-accept-alive', C.app_alive())
    r = prepare('accept-undo')   # the robot back to the itinerary: the reset must undo what Accept moved
    if r:
        back = {s['id']: (s['day_id'], s['position'], s['time_label']) for s in robot_stops()}
        # A stop that is set aside (no day) shows on no screen: only its day counts. Run 2 of 1 Dec 2026 failed on 9
        # set-aside leftovers of earlier Accepts (entries with no main-trip twin): Accept reuses them (day, position, time),
        # the reset sets them aside again and leaves their old position / time, which nothing reads.
        def same(a, b):
            if a is None or b is None: return a == b
            return a == b if (a[0] is not None or b[0] is not None) else True
        diff = [k for k, v in before.items() if not same(back.get(k), v)]
        extra = [k for k, v in back.items() if k not in before and v[0] is not None]
        if diff:
            print('INFO reset differs: ' + '; '.join(f'{k[:8]} {before[k]} -> {back.get(k)}' for k in diff[:12]), flush=True)
        V.check('robot-accept-reset', len(diff) <= 1 and not extra,
                f"after the reset {len(diff)} stops differ from before Accept, {len(extra)} extra visits still on a day")


def wanted_check():
    """Wanted, not today (5 Dec 2026, Phil OK'd the look): after an Accept, every rated place that is on no day from
    today on shows faded at the bottom of today's page (the first day before the trip), labelled
    'Wanted, not today: <name>, <tier>. <line>', and a tap opens its stop page."""
    days, stops, tiers = robot_days(), robot_stops(), robot_tiers()
    dates = [d['date'] for d in days]
    today = PREP.get('today')
    show = today if today in dates else (dates[0] if dates and today and today < dates[0] else None)
    if show is None:
        V.check('robot-wanted-today', None, 'the trip is over: nothing shows'); return
    ahead = {d['id'] for d in days if d['date'] >= show}
    on_day = {(x['name'] or '').strip().lower() for x in stops if x['day_id'] in ahead}
    wanted = sorted({x['name'] for x in stops if x['day_id'] is None and tiers.get(x['id'])
                     and (x.get('shot_type') or '') != 'logistics' and (x['name'] or '').strip().lower() not in on_day})
    print(f'INFO wanted on the server after Accept: {wanted}', flush=True)
    if open_day(show, 'wanted') is None:
        return
    scroll_top()
    s = find('WANTED, NOT TODAY', 24)
    labels = []
    if s is not None:
        for _ in range(3):
            labels += [c['label'].split(' | ')[0] for c in s.clickables if c['label'].startswith('Wanted, not today: ')]
            C.swipe_up(); s = C.capture(1)
    labels = list(dict.fromkeys(labels))
    shown = [w for w in wanted if any(l.startswith(f'Wanted, not today: {w}'[:80]) for l in labels)]
    extra = [l[:60] for l in labels if not any(l.startswith(f'Wanted, not today: {w}'[:80]) for w in wanted)]
    if not wanted:
        V.check('robot-wanted-today', not labels, f'nothing wanted on the server; rows shown: {extra}')
        return
    V.check('robot-wanted-today', len(shown) == len(wanted) and not extra,
            f'server {wanted}; shown {shown}; extra rows {extra}')
    # The list sits at the very bottom of the page, so it can't be scrolled to mid-screen (run 47559226906):
    # tap it where it is once the page stops moving, as long as it is above the navigation buttons.
    tapped = None
    if shown:
        pre = f'Wanted, not today: {shown[0]}'[:60]
        s = C.capture(1)
        for _ in range(4):
            b = button(s, pre)
            if b is not None and b['xy'][1] < 0.88 * screen_h():
                time.sleep(1.0); s = C.capture(0.5); b = button(s, pre) or b
                C.tap(b['xy']); tapped = b
                print(f"INFO tapped {b['label'][:70]!r} at {b['xy']} (wanted-open)", flush=True)
                break
            C.swipe_up(); s = C.capture(1)
        if tapped is None:
            tapped = safe_tap(pre, 'wanted-open')
        if tapped is None:
            V.check('robot-wanted-opens-stop', False, 'the Wanted row could not be tapped')
    if shown and tapped:
        p = C.capture(4)
        # 7 Dec 2026 (fix F7): a Wanted row opens on its best day, T's time there, with the line
        # "T goes Mon 3:08 PM · not on a day of yours"; with no T visit ahead it still reads "Wanted, not today"
        V.check('robot-wanted-opens-stop', V.has(p, shown[0][:20]) and (V.has(p, 'Wanted, not today')
                or any(' · not on a day of yours' in t for t in p.all_texts)),
                ' | '.join(t[:40] for t in p.all_texts[:12]))
        V.check('robot-wanted-no-object-text', not V.has(p, '[object Object]'))
        V.back(); time.sleep(1)


def replan_button(s):
    return next((c for c in s.clickables if c['label'].startswith('Re-plan: ')), None)


def last_day_bar():
    """The trip's last day, today's new plan just saved: the bar must go back to normal, and never say it plans the later
    days (24 Dec 2026: it did for 90 s, with none to plan). Watched for up to 2 min; the app asks every 5 to 10 s."""
    t0 = time.time(); said = None; idle = None
    shot = getattr(sys.modules.get('verify_buttons') or sys.modules.get('__main__'), 'tour_shot', None)
    while time.time() - t0 < 120:
        st = C.capture(1); el = time.time() - t0
        if any('Planning the later days' in t or 'Getting the newest forecast' in t for t in st.all_texts):
            if said is None:
                said = el
                if shot: shot('lastday-later-words', st)
        if el > 8 and any(t.startswith('Re-plan from ') for t in st.all_texts):
            idle = el; break
        time.sleep(2)
    if shot: shot('lastday-bar-after')
    V.check('robot-replan-last-day-bar', said is None and idle is not None and idle < 30,
            f"today's plan saved, then the bar {'never went' if idle is None else f'was seen back to normal after {idle:.0f} s'}"
            + (f"; it said it plans the later days {said:.0f} s in" if said is not None else '; no later-days words'))


def robot_replan():
    if not prepare('replan'): return
    date, why = day_choice()
    if open_robot() is None or date is None: return
    if open_day(date, 'replan') is None: return
    scroll_top()
    s = find('Re-plan: ', 8)
    if s is None:
        over = find("Today's stops are done", 2)
        if over is None and find('The trip is over', 2) is not None:
            V.check('robot-replan-shown', None, 'the trip is over: nothing left to re-plan'); return
        V.check('robot-replan-shown', over is not None, "no Re-plan button and the card does not say today is over")
        return
    b = replan_button(s)
    mode = b['label'].split('.')[0] if b else '?'
    print(f'INFO replan mode: {mode}', flush=True)
    seen_runs = {r['id'] for r in state().get('runs', [])}
    sent0 = len(robot_logs('planner_t_replan_one'))
    last = trip_last_day(); before = (newest_t_run() or {}).get('id')
    if last: print("INFO replan: the trip's last day, so today's new plan is the whole re-plan", flush=True)
    t0 = time.time()
    b = safe_tap('Re-plan: ', 'replan')
    if b is None:
        V.check('robot-replan-tap', False, 'button never came to a tappable place'); return
    C.tap(b['xy'])   # a second, quick tap: must not start a second re-plan
    busy = None
    for k in range(6):
        st = C.capture(1)
        if V.has(st, 'Re-planning') or V.has(st, 'Progress:') or V.has(st, 'T is re-planning'): busy = st; break
        top = [x for x in st.all_texts if re.search(r're-plan|progress|planned|signal|error|could not', x, re.I)]
        print(f'INFO replan busy look {k} +{time.time() - t0:.1f}s: ' + ' | '.join(x[:90] for x in top)[:500], flush=True)
    V.check('robot-replan-busy-shown', busy is not None, 'the card shows it is working within ~10 s of the tap')
    sent = robot_logs('planner_t_replan_one')[sent0:]
    V.check('robot-replan-sent-once', len([l for l in sent if 'E2E_ROBOT' in l]) == 1, f'{len(sent)} requests after a double tap')
    # the result: a new T run (draft) for the robot on the server, and the card says it is done
    done = None
    for _ in range(36):   # up to 6 min
        time.sleep(10)
        if last:
            done = today_replanned(before)
            if done: break
            continue
        runs = [r for r in state().get('runs', []) if r['id'] not in seen_runs and r.get('name') != 'app_T']
        # a draft replaced by a newer one is 'stopped' (one-pass restarts the rest-of-trip draft from today's new plan)
        if runs and all(r['status'] in ('done', 'error', 'stopped') for r in runs):
            done = runs; break
    secs = time.time() - t0
    print(f'INFO replan runs: {done} after {secs:.0f} s', flush=True)
    if last and done: last_day_bar()
    V.check('robot-replan-time', done is not None and secs < 240, f'whole re-plan (today + rest of trip) took {secs:.0f} s (aim: under 4 min)')
    V.check('robot-replan-server', bool(done) and done[-1]['status'] == 'done' and not any(r['status'] == 'error' for r in done),
            f"{len(done or [])} new T runs, statuses {[r['status'] for r in done or []]}" if done else 'no new T run finished in 6 min')
    st = C.capture(2)
    V.check('robot-replan-idle-again', replan_button(st) is not None or find('Re-plan: ', 4) is not None, 'the button is back after the re-plan')
    V.check('robot-replan-no-object-text', not V.has(C.capture(1), '[object Object]'))
    V.check('robot-replan-alive', C.app_alive())


def robot_replan_restart():
    """Tap Re-plan, kill the app at once, start it again: the card must pick the re-plan up (it is remembered)."""
    if not prepare('restart'): return
    date, _ = day_choice()
    if open_robot() is None or date is None: return
    if open_day(date, 'restart') is None: return
    scroll_top()
    if find('Re-plan: ', 8) is None:
        V.check('robot-restart-shown', None, 'no Re-plan button on this day (day over)'); return
    if safe_tap('Re-plan: ', 'restart') is None:
        V.check('robot-restart-tap', False, 'not tappable'); return
    time.sleep(2)
    C.adb('shell', 'am', 'force-stop', V.PKG); time.sleep(2)
    if open_robot() is None or open_day(date, 'restart-again') is None: return
    seen = None
    for _ in range(20):
        st = C.capture(3)
        txt = ' | '.join(st.all_texts)
        if re.search(r'Re-planning|T is re-planning|re-planned|Progress:|Updated|done', txt, re.I): seen = txt; break
        scroll_top(2); find('Re-plan: ', 3)
    V.check('robot-restart-picked-up', seen is not None, (seen or 'nothing about the re-plan after the restart')[:300])
    V.check('robot-restart-alive', C.app_alive())


def robot_faults():
    if not prepare('faults'): return
    date, _ = day_choice()
    # 1. server error on the Re-plan call: said in words, the button comes back
    fault('error', 'planner_t_replan_one', 120)
    try:
        if open_robot() is not None and open_day(date, 'fault-error') is not None:
            scroll_top()
            if find('Re-plan: ', 8) and safe_tap('Re-plan: ', 'fault-error'):
                st = None
                for _ in range(10):
                    st = C.capture(2)
                    if replan_button(st) and not V.has(st, 'Re-planning'): break
                txt = ' | '.join(st.all_texts) if st else ''
                V.check('robot-fault-error-words', 'test fault' in txt.lower() or 'could not' in txt.lower() or 'error' in txt.lower(),
                        'an error line on the card: ' + next((t for t in (st.all_texts if st else []) if 'fault' in t.lower() or 'error' in t.lower()), 'none'))
                V.check('robot-fault-error-no-object-text', '[object Object]' not in txt)
                V.check('robot-fault-error-button-back', st is not None and replan_button(st) is not None, 'Re-plan can be tapped again')
            else:
                V.check('robot-fault-error-words', None, 'no Re-plan on this day')
    finally:
        faults_off()
    # 2. Accept's preview hangs: the bar must not spin for ever
    fault('timeout', 'apply_week', 150)
    try:
        if open_robot() is not None and open_day(date, 'fault-timeout') is not None:
            scroll_top()
            if find("Show T's changes on the timeline", 6) and safe_tap("Show T's changes on the timeline", 'fault-timeout'):
                st = None; t0 = time.time()
                while time.time() - t0 < 45:
                    st = C.capture(3)
                    if any(re.search(r'\d+ moved or added|\d+ stops change|could not|not reach|timed out|try again|error', t, re.I) for t in st.all_texts): break
                txt = ' | '.join(st.all_texts) if st else ''
                V.check('robot-fault-timeout-not-stuck', bool(re.search(r'could not|not reach|timed out|try again|error', txt, re.I)),
                        f'after {time.time() - t0:.0f} s: ' + txt[:300])
                V.back()
            else:
                V.check('robot-fault-timeout-not-stuck', None, "no T changes to show on this day")
    finally:
        faults_off()
    # 3. no signal at all: the day still shows from the phone, Re-plan says why it can't
    if open_robot() is None or open_day(date, 'offline') is None: return
    V.net(False)
    try:
        C.adb('shell', 'am', 'force-stop', V.PKG); time.sleep(2)
        p = open_robot()
        if p is not None and open_day(date, 'offline-day') is not None:
            seq = chips_check('offline')
            scroll_top()
            b0 = find('Re-plan: ', 8)
            if b0 is not None:
                print('INFO offline before tap: ' + ' | '.join(t for t in b0.all_texts if re.search(r'plan|Progress', t, re.I))[:800]
                      + ' / clickable: ' + ' | '.join(c['label'][:50] for c in b0.clickables if 'plan' in c['label'].lower()), flush=True)
            if b0 is not None and safe_tap('Re-plan: ', 'offline'):
                st = None
                for _ in range(15):
                    st = C.capture(2)
                    if any(re.search(r'signal|offline|network|could not|not reach', t, re.I) for t in st.all_texts): break
                txt = ' | '.join(st.all_texts) if st else ''
                if not re.search(r'signal|offline|network|could not|not reach', txt, re.I):
                    C.adb('shell', 'input', 'swipe', '540', '900', '540', '1500', '400'); st2 = C.capture(1.5)
                    txt += ' | ' + ' | '.join(st2.all_texts)
                    print('INFO offline log: ' + ' || '.join(l[-160:] for l in V.logcat().splitlines()
                          if re.search(r'E2E_|Re-plan|replan|Network|abort', l))[-2500:], flush=True)
                V.check('robot-offline-replan-says-why', bool(re.search(r'signal|offline|network|could not|not reach', txt, re.I)), txt[:300])
                V.check('robot-offline-no-object-text', '[object Object]' not in txt)
    finally:
        V.net(True)
    V.check('robot-faults-alive', C.app_alive())


def robot_tell():
    if not prepare('tell'): return
    date, _ = day_choice()
    if open_robot() is None or open_day(date, 'tell') is None: return
    scroll_top()
    if not find('Tell T about this day', 8) or not safe_tap('Tell T about this day', 'tell'):
        V.check('robot-tell-open', False, 'no Tell T button'); return
    sh = C.capture(2.5)
    V.check('robot-tell-open', V.has(sh, 'Send the note to T') or V.has(sh, 'Send to T'))
    # Round 13 (R3-8, can't tell on Teton Live: its today was over): on a day in progress the examples name only stops
    # still ahead or under way ("skip Taggart & Bradley Lakes today" sat on a card whose Taggart 6:30 AM-1:10 PM was over)
    if date == PREP.get('today'):
        now = datetime.datetime.now(ZoneInfo('America/Denver')); nm = now.hour * 60 + now.minute
        day_id = next((d['id'] for d in robot_days() if d['date'] == date), None)
        def lm(label):
            m = re.match(r'^~?\s*(\d{1,2}):(\d\d)\s*([AP]M)', (label or '').strip(), re.I)
            return None if not m else (int(m.group(1)) % 12 + (12 if m.group(3).upper() == 'PM' else 0)) * 60 + int(m.group(2))
        # Round 15 (R3-8 again: "skip T.A. Moulton Barn today" named the stop under way, "nailed Shane Cabins" a stop not yet
        # shot, and the robot's hint said both "skip Cunningham Cabin today" and "nailed Cunningham Cabin"): "skip X today"
        # names a stop not begun, "nailed Y" a stop already begun (5 min either way not judged).
        mine = [x for x in robot_stops() if x.get('day_id') == day_id and lm(x.get('time_label')) is not None]
        short = lambda n: re.split(r'\s+[—–-]\s+|\s+\+\s+|,\s+', n or '')[0].strip()
        ex = ' | '.join(t for t in sh.all_texts if 'skip ' in t or 'nailed ' in t)
        sk = re.search(r'skip (.+?) today', ex)
        nl = re.search(r'nailed (.+?)(?: ·|$| \|)', ex)
        bad = []
        if sk and not any(short(x['name']) == sk.group(1).strip() and lm(x['time_label']) > nm - 5 for x in mine):
            bad.append(f'skip names {sk.group(1)!r}, begun')
        if nl and not any(short(x['name']) == nl.group(1).strip() and lm(x['time_label']) <= nm + 5 for x in mine):
            bad.append(f'nailed names {nl.group(1)!r}, not begun')
        if sk and nl and sk.group(1).strip() == nl.group(1).strip():
            bad.append('skip and nailed name the same stop')
        V.check('robot-tell-R3-8', None if not ex else not bad, f'examples {ex[:200]!r}; {bad or "skip = not begun, nailed = begun"}')
    V.tap_text(sh, 'Your note for T'); time.sleep(1)
    # The note names the next day by its weekday: "Tomorrow" typed after midnight (run 1, 1 Dec 2026, 3:30 AM in
    # Jackson) made the note reader ask which day was meant, which is right of it, not an app fault.
    nd = datetime.date.fromisoformat(date) + datetime.timedelta(days=1)
    # run 19: the card was the trip's last day (Thu 3 Dec), so "Friday" was a day off the trip and the reader asked
    # which day; then the note names the card's own day
    try:
        end = (rest(f'trips?id=eq.{ROBOT}&select=end_date') or [{}])[0].get('end_date')
        if end and nd > datetime.date.fromisoformat(end):
            nd = datetime.date.fromisoformat(date)
    except Exception:
        pass
    C.adb('shell', 'input', 'text', f"{nd.strftime('%A')}%sback%sat%sthe%shotel%sby%s4%sPM")
    time.sleep(1)
    s = C.capture(1)
    V.tap_text(s, 'Send the note to T') or V.tap_text(s, 'Send to T')
    pv = None
    asked = False
    day_btn = f"{nd.strftime('%a')} {nd.day} {nd.strftime('%b')}"   # the sheet's day choice, "Wed 2 Dec"
    for _ in range(25):
        pv = C.capture(2)
        if V.has(pv, 'Looks right'): break
        # Still asked which day: answer with the day after the card's
        if not asked and V.has(pv, day_btn) and V.tap_text(pv, day_btn, exact=True):
            asked = True
            print(f'INFO tell: the note reader asked which day; answered {day_btn}', flush=True)
    V.check('robot-tell-preview', pv is not None and V.has(pv, 'Looks right'), ' | '.join(pv.all_texts)[:300] if pv else '')
    if not (pv and V.tap_text(pv, 'Looks right: tell T to go by this note')) and not (pv and V.tap_text(pv, 'Looks right')):
        return
    note = None
    for _ in range(30):
        time.sleep(3)
        rows = rest(f't_notes?trip_id=eq.{ROBOT}&status=eq.active&select=id,text,status') or []
        if rows: note = rows[0]; break
    V.check('robot-tell-saved', note is not None, f'note on the server: {note}')
    # the sheet closes, the note shows on the card, and T re-plans (a new robot run)
    for _ in range(8):
        st = C.capture(2)
        if not (V.has(st, 'Close Tell T') or V.has(st, 'Send the note to T') or V.has(st, 'Looks right')): break
        if not V.tap_text(st, 'Close Tell T'): V.back()
    st = None
    # The note is about tomorrow ("Tomorrow back at the hotel by 4 PM"), so it is listed on tomorrow's card, not today's.
    # nd = the day the note names: the day after the card's, or the card's own day on the trip's last day (24 Dec 2026)
    open_day(nd.isoformat(), 'tell-next')
    for _ in range(4):   # the card refreshes its notes after the sheet closes: give it a few tries
        scroll_top()
        st = find('YOUR NOTES FOR T', 8)
        if st is not None: break
        time.sleep(5)
    if st is None:
        rows = all_screen(8)
        print('INFO card after the note: ' + ' | '.join(t for _, _, t in rows if 'note' in t.lower() or 'T' in t[:2])[:1500], flush=True)
    V.check('robot-tell-on-card', st is not None, 'the note is listed on the card')
    if st is None or note is None: return
    rm = next((c for c in st.clickables if c['label'].startswith('Remove the note')), None)
    if rm is None:
        V.check('robot-tell-remove', False, 'no remove button'); return
    C.tap(rm['xy']); time.sleep(1.5)
    a = C.capture(1)
    V.tap_text(a, 'Remove', exact=True) or V.tap_text(a, 'REMOVE', exact=True) or V.dialog_ok()
    gone = False
    for _ in range(15):
        time.sleep(3)
        rows = rest(f't_notes?id=eq.{note["id"]}&select=status') or []
        if rows and rows[0]['status'] == 'cleared': gone = True; break
    V.check('robot-tell-removed', gone, 'the note is cleared on the server')
    V.check('robot-tell-no-object-text', not V.has(C.capture(1), '[object Object]'))
    V.check('robot-tell-alive', C.app_alive())


# ---- walk like Phil (Phil, 28 Nov 2026: "How can u check these things for me all the little things", "Build both") ----
# One pass the way Phil used the app that evening: Re-plan, watch the bar, read the week tiles and "T planned ...",
# mark a place nailed, Re-plan again, see it gone everywhere (plans, tiles, warnings), Use T's plan, then the button
# must say the week is already on T's plan. Each screen is saved as a picture (out/shots, walk-*). Every rule the
# server can judge comes from e2e_checks() (the same t_checks the server logs after each re-plan).
WALK_TZ = 'America/Denver'


def newest_t_run():
    rows = rest(f"solver_runs?trip_id=eq.{ROBOT}&select=id,created_at,plan_date,stats&order=created_at.desc&limit=40") or []
    rows = [r for r in rows if (r.get('stats') or {}).get('planner') == 'T' and (r.get('stats') or {}).get('kind') == 'day']
    return rows[0] if rows else None


def trip_last_day():
    """True on the robot trip's last day (24 Dec 2026): a re-plan then makes today's plan only. There are no later days,
    so no rest-of-trip draft ('draft_T') ever comes and the week has no tile ahead."""
    try:
        rows = rest(f"days?trip_id=eq.{ROBOT}&select=date&date=gt.{PREP.get('today')}") if PREP.get('today') else None
        return rows is not None and len(rows) == 0
    except Exception as e:
        print(f'INFO last day read failed {e!r}', flush=True); return False


def today_replanned(before):
    """Last day only: today's new T plan (another id than `before`), as a one-row runs list, else None."""
    r = newest_t_run()
    return [{'id': r['id'], 'name': 'today_T', 'status': 'done', 'created_at': r['created_at']}] if r and r['id'] != before else None


def day_plans():
    """The newest T plan per trip date (forecast before typical light, as the app picks), with light_only."""
    rows = rest(f"solver_runs?trip_id=eq.{ROBOT}&select=id,created_at,stats&order=created_at.desc&limit=200") or []
    out = {}
    for r in rows:
        st = r.get('stats') or {}
        if st.get('planner') != 'T' or st.get('kind') != 'day': continue
        d0 = (st.get('days') or [{}])[0]
        date = d0.get('trip_date'); light = bool(d0.get('light_only'))
        if not date: continue
        cur = out.get(date)
        if cur is None or (cur['light'] and not light):
            out[date] = {'id': r['id'], 'light': light, 'at': r['created_at']}
    return out


def clock(iso):
    import zoneinfo
    t = datetime.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(zoneinfo.ZoneInfo(WALK_TZ))
    return t.strftime('%-I:%M %p')


def wait_replan(tag, seen, limit=360, before=None):
    """After a Re-plan tap: the bar's words over time (no empty bar), then the server's new draft done."""
    t0 = time.time(); words = []; done = None; last = trip_last_day()
    while time.time() - t0 < limit:
        st = C.capture(1)
        hit = [x for x in st.all_texts if re.search(r'Getting the newest forecast|Planning the later days|Re-planning|T is re-planning|Progress:', x)]
        if hit:
            w = hit[0][:60]
            if not words or words[-1] != w: words.append(w)
        if last:
            done = today_replanned(before)
            if done: break
            time.sleep(4); continue
        runs = [r for r in state().get('runs', []) if r['id'] not in seen and r.get('name') == 'draft_T']
        if runs and all(r['status'] in ('done', 'error', 'stopped') for r in runs):
            done = runs; break
        time.sleep(4)
    secs = time.time() - t0
    print(f'INFO walk {tag}: bar said {words}, runs {done}, {secs:.0f} s', flush=True)
    V.check(f'walk-{tag}-bar-words', any(re.search(r'forecast|later days|re-planning', w, re.I) for w in words),
            f'what the bar said: {words}')
    V.check(f'walk-{tag}-done', done is not None and done[-1]['status'] == 'done' and secs < 300, f'{secs:.0f} s, {done}')
    return done


def walk_checks(tag):
    try:
        c = rpc('e2e_checks') or {}
    except Exception as e:
        V.check(f'walk-{tag}-server-checks', None, f'e2e_checks failed {e!r}'); return {}
    # A lower-tier place T leaves out of a full week is the tier rule working (lowest tier dropped first, 29 Nov 2026):
    # reported, not failed. A GOD or S place left out still fails. Stop weather is checked on the server, not here.
    def lower_tier_left_out(p):
        return p.get('check') == 'not_in_week' and not re.search(r'\((GOD|S)\)', p.get('what', ''))
    for p in c.get('problems', []):
        if lower_tier_left_out(p): print(f"INFO walk-{tag}: {p.get('what')}", flush=True)
    probs = [p for p in c.get('problems', []) if p.get('check') not in ('slow_replan', 'stale_weather') and not lower_tier_left_out(p)]
    V.check(f'walk-{tag}-server-checks', not probs, ' | '.join(p.get('what', '?') for p in probs)[:600] or 'all rules hold')
    return c


def tiles_vs_server(tag):
    """Each week tile's words against the server: a day with no forecast shows a dash and 'no forecast', a day with
    one shows a number out of 10."""
    s = C.capture(1)
    plans = day_plans(); bad = []; n = 0
    for c in s.clickables:
        m = re.match(r'^Day \d+, \w{3} (\w{3}) (\d+)', c['label'])
        if not m: continue
        date = next((d for d in plans if datetime.date.fromisoformat(d).strftime('%b') == m.group(1) and datetime.date.fromisoformat(d).day == int(m.group(2))), None)
        if date is None or date <= (PREP.get('today') or ''): continue
        n += 1
        light = plans[date]['light']
        says_none = 'no forecast' in c['label']
        says_num = re.search(r', \d+ out of 10', c['label']) is not None
        if light and not says_none: bad.append(f'{date} has no forecast but the tile says {c["label"][:70]!r}')
        if not light and not says_num: bad.append(f'{date} has a forecast but the tile says {c["label"][:70]!r}')
    if n == 0 and trip_last_day():
        V.check(f'walk-{tag}-tiles', None, "the trip's last day: no tile ahead to compare"); return
    V.check(f'walk-{tag}-tiles', n > 0 and not bad, ' | '.join(bad)[:600] or f'{n} tiles match the server')


def planned_label(tag):
    """The Re-plan bar's "T planned N min ago" names T's newest plan. The app reads the plans again when the status poll
    (every 10 s while T works) sees the new plan, so the bar gets up to 30 s to follow (run 1, 1 Dec 2026: 17 s after the
    re-plan it still said "11 min ago": the app re-read today's plan but took the week from its one-minute copy; fixed in
    the app the same day)."""
    scroll_top()  # the Re-plan bar is at the top; the checks before this one leave the page scrolled down
    line, want, ok = None, None, False
    t_end = time.time() + 30
    while True:
        line = None
        for _ in range(10):  # the bar says "Re-planning…" for a few seconds after a plan lands
            s = C.capture(1)
            line = next((t for t in s.all_texts if t.startswith('T planned ')), None)
            if line: break
            time.sleep(2)
        run = newest_t_run()
        # Since 29 Nov 2026 the bar says how long ago ("T planned 3 min ago · weather 5 min old"), not a clock time.
        if run and line:
            t = datetime.datetime.fromisoformat(run['created_at'].replace('Z', '+00:00'))
            mins = (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds() / 60
            want = f'{mins:.1f} min ago'
            m = re.match(r'T planned (just now|(\d+) min ago|(\d+) h ago)', line)
            if m:
                got = 0 if m.group(1) == 'just now' else int(m.group(2)) if m.group(2) else int(m.group(3)) * 60
                ok = abs(got - mins) <= (2 if m.group(3) is None else 45)
        if ok or time.time() > t_end:
            break
        time.sleep(5)
    if line is None:   # say what the bar showed instead (run 4, 1 Dec 2026: "bar: None" alone told nothing)
        s = C.capture(1)
        print(f'INFO walk-{tag} bar texts: ' + ' | '.join(t for t in s.all_texts[:24] if t.strip())[:700], flush=True)
    V.check(f'walk-{tag}-planned-newest', ok, f'bar: {line!r}, newest T plan: {want}')


def robot_walk():
    try:
        _robot_walk()
    finally:
        report_walk()


def _robot_walk():
    if not prepare('walk'): return
    if open_robot() is None: return
    C.screenshot('walk-start')
    # 1. Re-plan from now on
    seen = {r['id'] for r in state().get('runs', [])}
    before = (newest_t_run() or {}).get('id')
    b = safe_tap('Re-plan: ', 'walk-1')
    if b is None:
        if find('The trip is over', 2) is not None:
            V.check('walk-1-tap', None, 'the trip is over: nothing left to re-plan'); return
        V.check('walk-1-tap', False, 'no Re-plan button'); return
    time.sleep(2); C.screenshot('walk-1-bar')
    wait_replan('1', seen, before=before)
    time.sleep(8)   # the app re-reads the plans when the bar ends
    C.screenshot('walk-1-after')
    planned_label('1'); tiles_vs_server('1'); walk_checks('1')
    # 2. Mark a place nailed that T plans on a later day, then Re-plan again
    plans = day_plans(); today = PREP.get('today') or ''
    later = sorted(d for d in plans if d > today)
    target = None
    for d in later:
        pl = rest(f"solver_plans?run_id=eq.{plans[d]['id']}&rank=eq.1&select=visits") or []
        for v in (pl[0]['visits'] if pl else []):
            if v.get('stop_id') and v.get('p_good') is not None:
                target = (v['stop_id'], v.get('name') or '?'); break
        if target: break
    if target is None:
        V.check('walk-2-target', None, 'no later-day visit to nail'); return
    try:
        _req(f'{HOST}/functions/v1/solver-actions', {'action': 'mark_shot', 'stop_id': target[0], 'status': 'nailed'})
        print(f'INFO walk: nailed {target[1]} ({target[0]})', flush=True)
    except Exception as e:
        V.check('walk-2-nail', False, f'mark_shot failed {e!r}'); return
    seen = {r['id'] for r in state().get('runs', [])}
    before = (newest_t_run() or {}).get('id')
    if safe_tap('Re-plan: ', 'walk-2') is None:
        V.check('walk-2-tap', False, 'no Re-plan button'); return
    wait_replan('2', seen, before=before)
    time.sleep(8); C.screenshot('walk-2-after')
    c = walk_checks('2')
    nailed_again = [p for p in c.get('problems', []) if p.get('check') == 'nailed_again']
    V.check('walk-2-nailed-gone', not nailed_again, ' | '.join(p['what'] for p in nailed_again)[:400] or f'{target[1]} is in no later plan')
    # One screen line at a time: joined, the match ran on into the timeline, which names the nailed place.
    warn = next((m for m in (re.search(r"(?:Not in T's week|Left out for bigger shots): (.*)", t) for _, _, t in all_screen(10)) if m), None)
    V.check('walk-2-no-warning-for-nailed', not (warn and target[1].split(' ')[0] in warn.group(1)), warn.group(0)[:200] if warn else 'no warning')
    planned_label('2'); tiles_vs_server('2')
    # 3. Use T's plan, then the button must say it is already on T's plan
    scroll_top()
    if find("Show T's changes on the timeline", 6) and safe_tap("Show T's changes on the timeline", 'walk-3'):
        s = None
        for _ in range(15):
            s = C.capture(2)
            if button(s, "Accept T's plan"): break
        C.screenshot('walk-3-preview')
        b = button(s, "Accept T's plan") if s else None
        if b is None:
            V.check('walk-3-accept', False, 'no Accept button'); return
        C.tap(b['xy'])
        for _ in range(30):
            a = C.capture(2)
            if V.has(a, 'Plan accepted') or V.has(a, 'Not applied'): break
        V.check('walk-3-accept', V.has(a, 'Plan accepted'), ' | '.join(a.all_texts)[:300])
        V.dialog_ok(); time.sleep(6); scroll_top()
        s = find("Already on T's plan", 6)
        if s is None:   # once more from the top (the page reloads after Accept)
            time.sleep(4); scroll_top(); s = find("Already on T's plan", 3)
        if s is None:   # say what the day bar shows instead (run 7, 1 Dec 2026: neither the button nor the bar's heading seen)
            print('INFO walk-3 day bar after Accept: ' + ' | '.join(t for _, _, t in all_screen(3))[:900], flush=True)
            scroll_top()
        C.screenshot('walk-3-after')
        if s is not None:
            # Round 13 (T3 / NEWER-1, can't tell on Teton Live: no day there matched T's plan): on T's plan, the bar gives no
            # "than your own list" driving difference or "your own list N/10", and a THIS DAY bar has no row T leaves out
            scr = all_screen(4)
            txt = [t for _, _, t in scr]
            own = [t for t in txt if 'than your own list' in t or 'your own list ' in t or 'your order' in t]
            V.check('walk-3-T3', not own, f"on T's plan; own-list words {own[:3]}")
            if any(t == 'THIS DAY' for t in txt):
                out_rows = [t for t in txt if t.endswith(", not in T's plan")]
                V.check('walk-3-NEWER1', not out_rows, f'THIS DAY with rows T leaves out: {out_rows[:3]}')
            else:
                V.check('walk-3-NEWER1', None, 'no THIS DAY bar on the screen read (REST OF TODAY or a day ahead)')
            scroll_top()
        tiles = [c['label'] for c in C.capture(1).clickables if re.match(r'^Day \d+,', c['label'])]
        changed = [t for t in tiles if re.search(r'\d+ change|new times', t)]
        # 29 Nov 2026: Thursday still read "2 changes" right after Accept. Wait 30 s in case the page had not reloaded,
        # then open that day and record what the day bar lists, so the next run says which stops it counts.
        for _ in range(6):
            if not changed: break
            time.sleep(5)
            tiles = [c['label'] for c in C.capture(1).clickables if re.match(r'^Day \d+,', c['label'])]
            changed = [t for t in tiles if re.search(r'\d+ change|new times', t)]
        if changed:
            day = re.match(r'^(Day \d+),', changed[0]).group(1)
            t0 = next((c for c in C.capture(1).clickables if c['label'].startswith(day + ',')), None)
            if t0:
                C.tap(t0['xy']); time.sleep(3)
                lines = [t for _, _, t in all_screen(6) if re.search(r'change|→|from Day|moved|skips|add ', t, re.I)]
                print(f'INFO walk-3 {day} after Accept still lists: {lines[:12]}', flush=True)
                changed = [f'{changed[0]} :: ' + ' | '.join(lines[:8])]
                scroll_top()
        V.check('walk-3-on-t-plan', s is not None if not changed else None,
                "button says 'On T's plan'" if s is not None else f'tiles still show changes: {changed[:4]}')
        walk_this_day()
    else:
        V.check('walk-3-accept', None, "no 'Use T's plan' on this day (already the same)")
    walk_hold_mark()
    V.check('walk-no-object-text', not V.has(C.capture(1), '[object Object]'))
    V.check('walk-alive', C.app_alive())
    prepare('walk-undo')


ROW_RE = re.compile(r"^(\d{1,2}:\d\d [AP]M) (.+?)(, new in T's plan|, new time in T's plan|, not in T's plan)?$")   # round 15: "new time" = retimed


def walk_this_day():
    """Walk-through T3 and T5 (1 Dec 2026) on a day that IS T's plan. Teton Live's days ahead all differ from T, so the
    read-only proof run could only skip them (run 2: "no day ahead matches T"); after Accept the robot's day is T's plan.
    T3: the bar says THIS DAY and nothing compared with your own list. T5: the day number = the average of the chance
    numbers on its rated cards (x 10, within rounding), and the word is the number's band."""
    scroll_top()
    tx, cards = [], {}
    sigs = set()
    for k in range(14):
        s = C.capture(1)
        if s.sig in sigs and k > 0: break
        sigs.add(s.sig)
        tx += s.all_texts
        for n in (s.root.iter('node') if s.root is not None else []):
            if n.get('package') != V.PKG or n.get('clickable') != 'true': continue
            m = ROW_RE.match((n.get('content-desc') or '').strip())
            if not m or m.group(3) == ", not in T's plan": continue
            inner = C.texts(n)[1:]
            pct = next((int(x.group(1)) for t in inner for x in [re.match(r'^(\d{1,3})%$', t.strip())] if x), None)
            if pct is not None and any(t in ('GOD', 'S', 'A', 'B', 'C') for t in inner):   # a rated photo stop
                cards[m.group(2)] = max(cards.get(m.group(2), 0), pct)
            elif any(t in ('GOD', 'S', 'A', 'B', 'C') for t in inner) and not any(t in ('Not marked', 'Done', 'NAILED ✓', 'GO BACK FOR BETTER') or MARK_ON.match(t) for t in inner):
                cards.setdefault(m.group(2), None)
        C.swipe_up()
    # round 8 (NEWER-1): after an Accept on a day in progress the part that is over can still differ from T's plan (Accept
    # never moves a stop that has begun): the bar then says REST OF TODAY with one "Earlier today ..." line. That is T's
    # plan from now on, the same as THIS DAY for these checks.
    rest = 'REST OF TODAY' in tx and any('Earlier today' in t for t in tx)
    this_day, t_plan = 'THIS DAY' in tx or rest, "T'S PLAN" in tx
    walk_newer1(tx, rest)
    cmp_words = sorted({t[:50] for t in tx if re.search(r'than your|your order|your own list|Below: your list', t)})
    if this_day:
        V.check('proof-T3-robot', not cmp_words, f'THIS DAY after Accept; compare words {cmp_words}')
    else:
        V.check('proof-T3-robot', False if t_plan else None,
                "the bar still says T'S PLAN right after Accept" if t_plan else 'no THIS DAY / T\'S PLAN heading on the open day')
    num = next((int(m.group(1)) for t in tx for m in [re.match(r'^(\d+)\s*/10$', t.strip())] if m), None)
    word = next((t.split(' day')[0] for t in tx if re.match(r'^(Good bet|Toss-up|Long shot|Skip) day', t)), None)
    vals = [v for v in cards.values() if v is not None]
    if not this_day or not cards or None in cards.values() or num is None:
        V.check('proof-T5-robot', None, f'day number {num}, cards {cards} (needs THIS DAY and a chance on every rated card)')
        return
    avg = sum(vals) / len(vals) / 10
    band = 'Good bet' if num >= 7 else 'Toss-up' if num >= 4 else 'Long shot' if num >= 1 else 'Skip'
    # round 12 (T5 / R3-10): the tens of the cards' average percent, rounded to a whole percent (47% -> 4), so the number
    # and its word sit in the same band (the round-10 rule rounded 4.7 up to 5 = a Toss-up number over Long shot cards)
    want = int(sum(vals) / len(vals) + 0.5 + 1e-9) // 10
    V.check('proof-T5-robot', num == want and word == band,
            f'cards {cards} average {avg:.2f}, day number {num} (rounded: {want}), word {word!r} (band of {num}: {band})')


def walk_newer1(tx, rest):
    """NEWER-1 (round 14: proven only at 1-3 AM, when nothing of today was over): after Accept on a day in progress, the part
    of today that is over may differ from T's plan (Accept never moves a stop that has begun). Then the bar says REST OF
    TODAY with one "Earlier today ..." line that names only stops whose time has passed, and nothing still ahead reads as
    left out of T's plan; never "matches T" over a list that differs ahead."""
    try:
        now = datetime.datetime.now(ZoneInfo(PREP.get('tz') or 'America/Denver'))
    except Exception:
        now = datetime.datetime.now(ZoneInfo('America/Denver'))
    nm = now.hour * 60 + now.minute
    def mins(lbl):
        m = re.match(r'^(\d{1,2}):(\d\d) ([AP]M)$', lbl.strip())
        return None if not m else (int(m.group(1)) % 12 + (12 if m.group(3) == 'PM' else 0)) * 60 + int(m.group(2))
    rows = [ROW_RE.match(t) for t in tx]
    rows = [(mins(m.group(1)), m.group(2), m.group(3) or '') for m in rows if m]
    over = [r for r in rows if r[0] is not None and r[0] <= nm]
    if not over:
        V.check('proof-NEWER1-robot', None, f'nothing of the day read is over at {now.strftime("%I:%M %p")} (needs a run after the first stop)')
        return
    ahead_out = [f'{r[0] // 60}:{r[0] % 60:02d} {r[1][:20]}' for r in rows if r[0] is not None and r[0] > nm and r[2] == ", not in T's plan"]
    if rest:
        line = next((t for t in tx if 'Earlier today' in t), '')
        named = [mins(x) for x in re.findall(r'\((\d{1,2}:\d\d [AP]M)\)', line)]
        late = [x for x in named if x is not None and x > nm]
        V.check('proof-NEWER1-robot', not late and not ahead_out,
                f'REST OF TODAY at {now.strftime("%I:%M %p")}: {line[:160]!r}; named after now {late}; rows ahead left out of T {ahead_out[:3]}')
    else:
        V.check('proof-NEWER1-robot', not ahead_out,
                f'THIS DAY at {now.strftime("%I:%M %p")} with {len(over)} rows over (the earlier part matched T); rows ahead left out of T {ahead_out[:3]}')


def walk_hold_mark():
    """Hold a stop card -> the reaction bubble (Nailed / Go back / Missed) -> Nailed -> the card says NAILED and the
    server has it -> Undo -> the mark is gone (Phil, 29 Nov 2026: "make it pop up like holding down a message to react").
    Since the walk-through fixes (T12, 1 Dec 2026) the marks are offered only once a stop's time has come (a later stop
    says "has not happened yet"), so the stop held is on a day that is over, the most recent first."""
    today = PREP.get('today') or ''
    days = rest(f"days?trip_id=eq.{ROBOT}&date=lt.{today}&select=date,day_number,stops(id,name,shot_type,time_label)&order=date.desc") or []
    for d in days:
        shoots = [x for x in (d.get('stops') or []) if x.get('shot_type') and x['shot_type'] != 'logistics' and x.get('time_label')]
        st = rest(f"solver_stop_settings?stop_id=in.({','.join(x['id'] for x in shoots)})&tier=not.is.null&shot_status=is.null&select=stop_id") if shoots else []
        ok = {r['stop_id'] for r in (st or [])}
        shoots = [x for x in shoots if x['id'] in ok]
        if not shoots: continue
        scroll_top()
        dd = datetime.date.fromisoformat(d['date'])
        tile = f"Day {d['day_number']}, {dd.strftime('%a %b')} {dd.day}"
        tb = button(C.capture(1), tile)
        if tb is None:
            print(f'INFO hold: no tile {tile}', flush=True); continue
        C.tap(tb['xy'])
        time.sleep(3)
        card = None
        for _ in range(8):
            s = C.capture(1)
            card = next((c for c in s.clickables for x in shoots if x['name'] in c['label'] and 300 < c['xy'][1] < screen_h() - 300), None)
            if card: break
            C.swipe_up()
        if card is None: continue
        stop = next(x for x in shoots if x['name'] in card['label'])
        x, y = card['xy']
        print(f"INFO hold: pressing {card['label'][:60]!r} at {card['xy']}", flush=True)
        C.adb('shell', 'input', 'swipe', str(x), str(y), str(x), str(y), '1500'); time.sleep(2)
        b = C.capture(1); C.screenshot('walk-hold-bubble')
        # A button's label carries its glyph and text after ' | ' ("Nailed it | 🎯 | Nailed"); the current one ends ", now".
        lab = lambda c: c['label'].split(' | ')[0].removesuffix(', now')
        opts = [c['label'] for c in b.clickables if lab(c) in ('Nailed it', 'Got it, go back for better', 'Missed it')]
        if not opts:
            print('INFO hold screen: ' + ' | '.join(b.all_texts)[:900] + ' / clickables: ' + ' | '.join(c['label'][:40] for c in b.clickables)[:600], flush=True)
        # the bubble's words use the place's short name since round 5 (T18); its screen-reader label keeps the full name
        short = re.sub(r'\s*\(.*\)\s*$', '', re.split(r'\s+[—–-]\s+|\s+\+\s+|,\s+|–', stop['name'])[0]).strip()
        V.check('walk-hold-bubble', len(opts) == 3 and (V.has(b, f"How did {stop['name']} go?") or V.has(b, f"How did {short} go?")), f"{stop['name']}: {opts}")
        n = button(b, 'Nailed it')
        if n is None: return
        C.tap(n['xy']); time.sleep(3)
        t = C.capture(1); C.screenshot('walk-hold-marked')
        V.check('walk-hold-toast', V.has(t, 'Nailed it.') and button(t, 'Undo') is not None, ' | '.join(t.all_texts)[:300])
        srv = rest(f"solver_stop_settings?stop_id=eq.{stop['id']}&select=shot_status") or [{}]
        V.check('walk-hold-saved', srv[0].get('shot_status') == 'nailed', f"server: {srv}")
        # The note at the bottom lasts 12 s: read the card and tap Undo from one capture, at once.
        p = C.capture(1)
        # round 10 (T11): the pill sits on the visit that earned the mark; if that is another visit of the place (the latest
        # on or before today), this card names its day instead ("Nailed Tue")
        V.check('walk-hold-pill', V.has(p, 'NAILED') or V.has(t, 'NAILED') or any(MARK_ON.match(x) for x in p.all_texts + t.all_texts),
                'card shows NAILED or "Nailed <day>": ' + str([x for x in p.all_texts if 'NAILED' in x or MARK_ON.match(x)][:3]))
        u = button(p, 'Undo') or button(t, 'Undo')
        if u is not None:
            C.tap(u['xy']); time.sleep(4)
        else:
            print('INFO hold: Undo gone before the tap: ' + ' | '.join(p.all_texts)[:300], flush=True)
        srv = rest(f"solver_stop_settings?stop_id=eq.{stop['id']}&select=shot_status") or [{}]
        V.check('walk-hold-undo', srv[0].get('shot_status') is None, f"server after Undo: {srv}")
        return
    V.check('walk-hold-bubble', None, 'no unmarked rated stop on a day that is over')


def report_walk():
    """The walk's results into the database (e2e_reports), where the nightly review reads them."""
    try:
        rs = [{'name': n, 'tag': t, 'detail': (d or '')[:300]} for (n, t, d) in V.results if n.startswith('walk-')]
        rpc('e2e_report', {'p_section': 'robot_walk', 'p_results': rs})
        print(f'INFO walk report saved: {len(rs)} checks', flush=True)
    except Exception as e:
        print(f'INFO walk report not saved: {e!r}', flush=True)


SECTIONS = (robot_chips, robot_accept, robot_replan, robot_replan_restart, robot_tell, robot_faults, robot_walk)
