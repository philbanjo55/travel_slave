#!/usr/bin/env python3
"""Planner buttons on Teton Live (9 Nov 2026, Phil: test the buttons on the Android app).

Read-only: e2e/fetchGuard.ts turns every Supabase write into a 403, so the buttons
that start a plan (Re-plan now, Plan again) or change stops (Accept) can be pressed
without changing anything: each check looks for the button, presses the safe ones,
and then checks that the app is alive and the blocked request was the one expected
(E2E_BLOCKED in the log). Prints CHECK / TEXT / INFO lines to the job log.
"""
import os, re, sys, time, datetime, json, math
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
import crawl as C
import verify as V
import robot_planner as R
import day_review as DR
import bug_hunt2 as BH2


OFFLINE = False   # set by offline_3d(): the network is off and every check name gets an 'offline-' prefix
STOP_REF_PHOTOS = None   # set by sun_3d(): whether the opened stop page showed its reference photo thumbnail



def _plan_check_row_ahead(trip='7e57bed0-0000-4000-8000-000000000003', later=False):
    """True when the server holds a done plan check (t_reviews) for today or later on Teton Live (trip time).
    later=True (round 12, run 14: today was over, its own done row was found and the check judged a bar that has no
    plan check by design): only days after today count."""
    try:
        from zoneinfo import ZoneInfo
        today = datetime.datetime.now(ZoneInfo('America/Denver')).date().isoformat()
        rows = R.rest(f't_reviews?trip_id=eq.{trip}&plan_date={"gt" if later else "gte"}.{today}&status=eq.done&select=plan_date&limit=1')
        return bool(rows)
    except Exception as e:
        print('INFO plan-check row lookup failed:', e, flush=True)
        return True   # cannot tell: judge as before

def seen_has(seen, needle):
    return any(needle.lower() in t.lower() for t in seen)


def day_over_words(seen):
    """A finished day's bar: "This day is over." on an earlier day; on today "Today is done" (end-of-day review,
    6 Dec 2026), and "<Weekday> reviewed" once its review is saved."""
    return seen_has(seen, 'This day is over') or seen_has(seen, 'Today is done') or any(re.match(r'^[A-Z][a-z]+day reviewed', t) for t in seen)


def scroll_find(needle, max_scrolls=10):
    """Scroll down until a node holding needle is on screen; return the screen or None. No tap."""
    s = C.capture(1.0)
    for _ in range(max_scrolls + 1):
        if V.has(s, needle):
            return s
        C.swipe_up(); s = C.capture(1.0)
    return None


def scroll_top(n=8):
    # Start the swipe inside the list, below the trip page's fixed header (robot_planner list_start: the header grew past
    # y 1000 on days whose stop list wraps to 4 lines, emulator run 7, 1 Dec 2026).
    y = R.list_start()
    for _ in range(n):
        C.adb('shell', 'input', 'swipe', '540', str(y), '540', str(min(y + 850, 2250)), '250')
    time.sleep(1)


def mid_screen(s, needle):
    """Scroll by small steps until the button holding needle sits between 35% and 70% of the screen height."""
    h = 1920
    try:
        m = re.search(r'(\d+)x(\d+)', C.adb('shell', 'wm', 'size') or '')
        if m: h = int(m.group(2))
    except Exception:
        pass
    for _ in range(4):
        c = next((c for c in s.clickables if needle.lower() in c['label'].lower()), None)
        if c is not None:
            y = c['xy'][1]
        else:
            # Run 18: the plan-check row's text node held the needle but its clickable label did not, so the row stayed
            # under the navigation bar and the tap pressed Home. Fall back to any node with the needle.
            n = next((n for n in (s.root.iter('node') if s.root is not None else [])
                      if needle.lower() in (n.get('text') or n.get('content-desc') or '').lower()), None)
            if n is None:
                return s
            x1, y1, x2, y2 = C.bounds(n)
            y = (y1 + y2) // 2
        if 0.35 * h <= y <= 0.70 * h:
            return s
        d = int(y - 0.5 * h)  # > 0: move content up; < 0: move it down
        d = max(-500, min(500, d))
        C.adb('shell', 'input', 'swipe', '540', str(int(0.6 * h)), '540', str(int(0.6 * h) - d), '600')
        s = C.capture(1.2)
    return s


def nudge_up():
    # Move the content up a little so a target found at the bottom edge sits mid-screen before a tap.
    C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1050', '400')
    return C.capture(1.2)


# ---- Cut-off check (Phil, 12 Nov 2026: "the full screen mode I can't use any of the controls bc they go past my
# screen where I have buttons for home etc"). Android reports where its own bars are and where every control is, so
# a control that sits under the status bar or under the Home / Back buttons can be flagged. The run uses three-button
# navigation like Phil's phone (e2e/run.sh): the thin gesture bar would hide the problem. What this cannot see: text
# cut short with "..." and anything drawn inside a web view or a map.
def bars(s):
    """(status bar bottom, navigation bar top, width, height) in pixels."""
    w, h = 1080, 2400
    m = re.search(r'(\d+)x(\d+)', C.adb('shell', 'wm', 'size') or '')
    if m:
        w, h = int(m.group(1)), int(m.group(2))
    top, nav = 0, h
    out = C.adb('shell', 'dumpsys', 'window')
    for kind, x1, y1, x2, y2 in re.findall(r'type=(statusBars|navigationBars)\s+frame=\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]', out):
        y1, y2 = int(y1), int(y2)
        if kind == 'statusBars' and 0 < y2 < h / 2:
            top = max(top, y2)
        if kind == 'navigationBars' and h / 2 < y1 < h:
            nav = min(nav, y1)
    # second source: the system's own Home / Back buttons in the screen read
    for n in (s.root.iter('node') if s is not None and s.root is not None else []):
        if n.get('package') == 'com.android.systemui' and re.search(r'/(home|back|recent_apps|home_button)$', n.get('resource-id') or ''):
            y1 = C.bounds(n)[1]
            if h / 2 < y1 < h:
                nav = min(nav, y1)
    return top, nav, w, h


def cut_off(label, s=None, strict=True, within=None):
    """strict (a fixed screen or pop-up): a quarter of a control under a bar is a miss. Not strict (a scrolling page read at
    its end): only a control more than half under a bar. Sides (Phil: "and sides"): a control that touches the left or
    right edge of the screen without being a full-width row is running off the side (the screen read clips positions at
    the edge, so touching it is the sign). Rows that scroll sideways (day tabs, chips) are left out: their ends are
    meant to run off."""
    s = s or C.capture(1)
    top, nav, w, h = bars(s)
    bad, side, seen, edge = [], [], set(), []
    count = [0]

    def walk(n, sideways):
        cls = n.get('class') or ''
        sideways = sideways or 'HorizontalScrollView' in cls or 'ViewPager' in cls
        if n.get('package') == V.PKG:
            txt = (n.get('text') or n.get('content-desc') or '').strip()
            click = n.get('clickable') == 'true'
            x1, y1, x2, y2 = C.bounds(n)
            if (txt or click) and x2 - x1 >= 8 and y2 - y1 >= 8 and (y2 - y1) <= 0.45 * h:
                count[0] += 1
                name = (txt or ' | '.join(C.texts(n)) or '<no label>')[:44]
                key = (name, y1 // 20)
                under_nav, under_top = max(0, y2 - nav), max(0, top - y1)
                frac = (under_nav + under_top) / (y2 - y1)
                if frac >= (0.25 if strict else 0.5) and key not in seen:
                    seen.add(key)
                    bad.append(f"{name!r} y {y1}-{y2} ({'under the Home/Back buttons' if under_nav else 'under the status bar'})")
                at_left, at_right = x1 <= 0, x2 >= w
                if not sideways and (at_left != at_right) and (x2 - x1) < 0.9 * w and ('side', key) not in seen:
                    seen.add(('side', key))
                    edge.append((name, x1, y1, x2, y2, at_left))
        for c in list(n):
            walk(c, sideways)

    roots = list(s.root) if s.root is not None else []
    if within and s.root is not None:
        # Only the fixed bar holding `within` (13 Nov 2026): rows of the list scrolled behind an opaque bottom bar are
        # still in the screen read, though hidden, and were reported as cut off.
        parent = {c: p for p in s.root.iter() for c in p}
        hit = next((n for n in s.root.iter('node') if within.lower() in ((n.get('text') or n.get('content-desc') or '').lower())), None)
        box = hit
        while box is not None and box in parent:
            up = parent[box]
            if up.tag != 'node':
                break
            ux1, uy1, ux2, uy2 = C.bounds(up)
            if (uy2 - uy1) > 0.45 * h:
                break
            box = up
        roots = [box] if box is not None else roots
    for c in roots:
        walk(c, False)
    # A control at one edge whose row has a twin of the same size at the other edge is a row of equal boxes filling the
    # width (a tab bar, two chips side by side): flush by design, with its text inside. Anything else is reported.
    for name, x1, y1, x2, y2, at_left in edge:
        twin = any(abs(o[2] - y1) <= 6 and abs(o[4] - y2) <= 6 and o[5] != at_left and abs((o[3] - o[1]) - (x2 - x1)) <= 12 for o in edge)
        if not twin:
            side.append(f"{name!r} x {x1}-{x2} (runs off the {'left' if at_left else 'right'} side)")
    detail = f'bars: status to {top}, buttons from {nav} of {h}; {count[0]} controls read'
    if nav >= h:
        V.check(f'cut-{label}', None, 'could not find where the navigation buttons start')
    else:
        V.check(f'cut-{label}', not bad, (detail if not bad else f'{len(bad)} cut off: ' + '; '.join(bad[:6]) + ' [' + detail + ']')[:600])
    V.check(f'cut-{label}-sides', not side, (f'nothing runs off the left or right ({w} wide)' if not side else f'{len(side)} off the side: ' + '; '.join(side[:6]))[:600])


def stop_page_cut_offs():
    """On an open stop page: its pop-ups and its end, each checked for controls under the bars."""
    def popup(name, needle, exact=False):
        scroll_top(6)
        f = scroll_find(needle, 12)
        if f is None:
            print(f'INFO cut-{name}: no {needle!r} on the stop page', flush=True); return
        f = mid_screen(f, needle)
        if not V.tap_text(f, needle, exact=exact):
            print(f'INFO cut-{name}: could not tap {needle!r}', flush=True); return
        g = C.capture(3)
        cut_off(name, g)
        V.back(); time.sleep(1.5)
        if not C.app_alive() or C.focus_pkg() != V.PKG:
            print(f'INFO cut-{name}: Back left the app', flush=True)
    popup('stop-time-editor', 'Change time at this stop')
    popup('camera-view', 'Tap for the full picture')
    popup('vantage-editor', 'Edit shots')   # 'Edit vantages' until the walk-through fixes (S21, 1 Dec 2026)
    scroll_top(6)
    # To the very end: swipe until the screen stops changing (14 swipes fell short on a long page, and a note that
    # simply carried on below the screen was reported as cut off).
    # A swipe that starts on the stop's map pans the map, not the page, and the page looked "at its end" with the note
    # running on under the buttons (run 1, 1 Dec 2026; the same miss on the old app): when a swipe changes nothing, try
    # it from two other heights before calling it the end.
    last = None
    for _ in range(40):
        moved = False
        for y0, y1 in ((1700, 750), (2150, 1250), (1150, 350)):
            C.adb('shell', 'input', 'swipe', '540', str(y0), '540', str(y1), '450')
            now = tuple(C.capture(0.8).all_texts)
            if now != last:
                moved = True
                last = now
                break
        if not moved:
            break
    cut_off('stop-page-end', C.capture(1.5), strict=False)



def tap_open_planner():
    """The Planner screen: the trip page's sparkles icon, or (planner look round 2) the trip menu's 'All planner views'."""
    s = C.capture(1)
    if V.tap_text(s, 'Open the Planner'):
        return True
    m = next((c for c in s.clickables if c['label'].startswith('Trip menu')), None)
    if m is None:
        return False
    C.tap(m['xy'])
    return V.tap_text(C.capture(2), 'Open the Planner')


def blocked_lines():
    return [l for l in V.logcat().splitlines() if 'E2E_BLOCKED' in l]


def open_live():
    # Round 13 (run 15): after a stop page with the 3D view the app could take longer than V.home() waits to come back to
    # the trips list (btn-training-row failed, the next call a minute later opened it), and Teton Live's page once took over
    # 6 s to draw (btn-live-open failed on the first try only). One more try from a fresh app before either is judged; the
    # failing screen is printed.
    for attempt in range(2):
        s = V.home()
        if not V.has(s, 'Training trips') and not V.find_scroll('Training trips'):
            if attempt == 0:
                print('INFO open_live: no Training trips row on ' + ' | '.join(C.capture(0.5).all_texts)[:300] + ': fresh app, once more', flush=True)
                try:
                    C.launch()
                except Exception as e:
                    print(f'INFO open_live relaunch failed: {e!r}', flush=True)
                continue
            V.check('btn-training-row', False, 'no Training trips row: ' + ' | '.join(C.capture(0.5).all_texts)[:200]); return None
        if V.has(s, 'Training trips'):
            V.tap_text(s, 'Training trips')
        t = C.capture(3)
        V.show('btn-training', t)
        if not V.tap_text(t, 'Teton Live'):
            if attempt == 0:
                print('INFO open_live: no Teton Live row: once more', flush=True); continue
            V.check('btn-live-open', False, 'no Teton Live row'); return None
        p = C.capture(6)
        ok = False
        for _ in range(4):
            ok = V.has(p, 'Open the Planner') or V.has(p, 'DAY ') or any(c['label'].startswith('Trip menu') for c in p.clickables)
            if ok:
                break
            p = C.capture(3)
        if not ok and attempt == 0:
            print('INFO open_live: Teton Live not drawn in 18 s: ' + ' | '.join(p.all_texts)[:300] + ': once more', flush=True)
            continue
        V.check('btn-live-open', ok, '' if ok else ' | '.join(p.all_texts)[:200])
        V.show('btn-live-top', p)
        return p if ok else None
    return None


def open_today(live_day=False):
    """Tap today's day tab (labels read like 'DAY 3, Nov 9'); Teton Live is on Mountain time. live_day: tomorrow once
    today's stops are over (evening runs: the app treats today as done, with no Tell T / Accept)."""
    d = datetime.datetime.now(ZoneInfo('America/Denver'))
    if live_day and d.hour >= 17:
        d = d + datetime.timedelta(days=1)
    want = f", {d.strftime('%b')} {d.day}"
    s = C.capture(1)
    short = want.strip(', ')  # 'Nov 9': the tab's own date line (exact match, so 'Nov 19' never matches)
    for _ in range(4):
        if R.tap_day(s, short):
            t = C.capture(4)
            V.check('btn-today-tab', True, short); return t
        C.adb('shell', 'input', 'swipe', '900', '700', '200', '700', '300'); s = C.capture(0.8)
    V.check('btn-today-tab', False, 'no tab ending ' + want); return None


def replan_now_card():
    if open_live() is None or open_today() is None:
        return
    s = scroll_find('Re-plan now with the cameras')
    if s is None:
        scroll_top()
        if scroll_find("Today's stops are done") is not None:
            V.check('btn-replan-now-on-card', None, "today's stops are over: the card rightly has no Re-plan now"); return
        scroll_top()
        if V.has(C.capture(1), 'The trip is over'):
            V.check('btn-replan-now-on-card', None, 'the trip is over: nothing left to re-plan'); return
    V.check('btn-replan-now-on-card', s is not None, "today's card on the trip page")
    if s is None:
        seen, _ = V.texts_all(6)
        print('INFO trip page: ' + ' | '.join(seen)[:1500], flush=True); return
    V.show('btn-replan-now-card', s)
    seen0, _ = V.texts_all(2)
    mine = [t for t in seen0 if t.startswith('Your day as planned:')]
    print('INFO your-day line: ' + ' | '.join(mine), flush=True)
    V.check('btn-your-day-no-bare-zero', not any(t.strip().endswith(': 0.0') for t in mine), ' | '.join(mine)[:200] or 'line not shown')
    scroll_top()  # texts_all scrolled past the button (the card is taller since the plan-check line)
    s = scroll_find('Re-plan now with the cameras')
    if s is None:
        seen3, _ = V.texts_all(6, up_first=6)
        print('INFO page after scrolling back up: ' + ' | '.join(t for t in seen3 if len(t) > 3)[:2500], flush=True)
        V.check('btn-replan-now-refind', False, 'button not found again after scrolling back up'); return
    s2 = nudge_up()
    if V.has(s2, 'Re-plan now with the cameras'):
        s = s2
    before = len(blocked_lines())
    # tap the button itself (its label 'Re-plan now with the cameras: the rest of today'), between the bars, and say where
    # since 18 Nov 2026 the card's button is the one-pass Re-plan: label 'Re-plan: <today + the rest>. Plan again and
    # Re-plan now with the cameras in one' (OnePassButton); the older build's 'Re-plan now with the cameras: the rest of today'
    def rbtn(st):
        cs = [c for c in st.clickables if c['label'].startswith(('Re-plan: ', 'Re-plan now with the cameras'))]
        print('INFO Re-plan buttons: ' + ' ; '.join(f"{c['label'][:60]} @ {c['xy']}" for c in cs)[:600], flush=True)
        if cs:
            return cs[0]
        for nd in (st.root.iter('node') if st.root is not None else []):   # not clickable + enabled: say what it is
            t = nd.get('content-desc') or nd.get('text') or ''
            if nd.get('package') == V.PKG and t.startswith(('Re-plan: ', 'Re-plan now with the cameras')):
                x1, y1, x2, y2 = C.bounds(nd)
                print(f"INFO Re-plan node not tappable as listed: {t[:60]!r} clickable={nd.get('clickable')} enabled={nd.get('enabled')} "
                      f"selected={nd.get('selected')} bounds {[x1, y1, x2, y2]}", flush=True)
                return {'label': t, 'xy': ((x1 + x2) // 2, (y1 + y2) // 2), 'y': y1}
        return None
    top, nav, _, _ = bars(s)
    # 27 Nov 2026 (run 174): 'between the bars' let the button sit under the day tabs, where Android reports an upside-down
    # box and the tap lands on the tabs. Bring it to the middle third of the screen, as a listed (real-box) clickable.
    h = R.screen_h()
    for _ in range(5):
        btn = rbtn(s)
        listed = btn is not None and any(c['label'] == btn['label'] and c['xy'] == btn['xy'] for c in s.clickables)
        if listed and 0.35 * h <= btn['xy'][1] <= 0.70 * h:
            break
        d = int(btn['xy'][1] - 0.5 * h) if listed else (-500 if btn is not None else 300)   # not listed = under the header: move down
        C.adb('shell', 'input', 'swipe', '540', str(int(0.6 * h)), '540', str(int(0.6 * h) - max(-600, min(600, d))), '600'); s = C.capture(1.2)
    time.sleep(2)   # 23 Nov 2026: a tap while the page still glides after the swipe only stops the glide
    sent = lambda: any(('planner_t_now' in a) or ('planner_t_replan_one' in a) for a in blocked_lines()[before:])
    after = []
    for k in range(3):
        if btn is not None:
            C.tap(btn['xy'])
        else:
            V.tap_text(s, 'Re-plan now with the cameras')
        print(f"INFO Re-plan now tap {k + 1}: {(btn['label'][:70] + ' at ' + str(btn['xy'])) if btn else 'no clickable, tapped by text'} (bars {top}-{nav})", flush=True)
        for _ in range(5):
            time.sleep(2)
            if sent(): break
        st_k = C.capture(0.5)
        print('INFO after tap ' + str(k + 1) + ': ' + ' | '.join(c['label'][:50] for c in st_k.clickables if c['label'].startswith('Re-plan'))
              + ' / texts ' + ' | '.join(t[:50] for t in st_k.all_texts if 'plan' in t.lower())[:400], flush=True)
        if sent(): break
        btn = rbtn(st_k) or btn
    after = blocked_lines()[before:]
    if not after:
        aft0 = C.capture(0.5)
        print('INFO after the tap: ' + ' | '.join(t for t in aft0.all_texts if 'plan' in t.lower() or 'blocked' in t.lower())[:600], flush=True)
    print('INFO blocked after Re-plan now: ' + ' | '.join(a[-160:] for a in after)[:800], flush=True)
    try:
        lc = C.adb('logcat', '-d', '-s', 'ReactNativeJS:*', capture=True) if 'capture' in C.adb.__code__.co_varnames else None
    except Exception as ex: lc = None
    import subprocess
    try:
        out = subprocess.run(['adb', 'logcat', '-d', '-s', 'ReactNativeJS:*'], capture_output=True, text=True, timeout=30).stdout
        print('INFO REPLAN logcat: ' + ' || '.join(l[-200:] for l in out.splitlines() if 'E2E_REPLAN' in l)[:3000], flush=True)
    except Exception as ex: print('INFO REPLAN logcat failed ' + str(ex), flush=True)
    # the one Re-plan button (18 Nov 2026) sends planner_t_replan_one (Re-plan now + the rest of the trip)
    V.check('btn-replan-now-sent', any(('planner_t_now' in a) or ('planner_t_replan_one' in a) for a in after), 'the tap sent planner_t_now / planner_t_replan_one (blocked)')
    V.check('btn-replan-now-alive', C.app_alive())
    aft = C.capture(1)
    V.show('btn-replan-now-after', aft)
    V.check('btn-replan-now-no-object-text', not V.has(aft, '[object Object]'), 'the refusal reads as words on the card')


def ghost_accept():
    if open_live() is None or open_today(live_day=True) is None:
        return
    s = C.capture(1)
    hit = None
    for _ in range(10):
        if V.tap_text(s, "Show T's changes on the timeline"):
            hit = True; break
        C.swipe_up(); s = C.capture(1)
    if not hit:
        V.check('btn-accept-shown', None, "no 'Show T's changes' line (T may match your day)"); return
    a = C.capture(5)
    for k in range(5):   # an empty read means Android's screen reader was busy (16 Nov run: 0 controls), not an empty screen
        if a.all_texts:
            break
        print(f'INFO ghost screen read empty, retry {k + 1}', flush=True)
        time.sleep(2); a = C.capture(2)
    V.show('btn-ghost', a)
    if not a.all_texts:
        V.check('btn-accept-shown', None, 'screen could not be read (Android busy)'); return
    seen, _ = V.texts_all(4)
    V.check('btn-accept-shown', seen_has(seen, "Accept T's plan from now on") or seen_has(seen, 'preview'), 'Accept bar in ghost mode')
    cut_off('accept-bar', C.capture(1), within="Accept T's plan" if seen_has(seen, "Accept T's plan from now on") else 'preview')
    V.check('btn-ghost-alive', C.app_alive())


def plans_tab():
    p = open_live()
    if p is None:
        return
    scroll_top()
    if not tap_open_planner():
        V.check('btn-planner-open', False); return
    o = C.capture(5)
    V.check('btn-planner-open', V.has(o, 'Plans'))
    cut_off('planner', o)
    if not V.tap_text(o, 'Plans', exact=True):
        V.check('btn-plans-tab', False); return
    t = C.capture(5)
    V.show('btn-plans', t)
    seen, _ = V.texts_all(4)
    V.check('btn-plan-again-shown', seen_has(seen, 'Plan again'))
    V.check('btn-plans-replan-now-shown', seen_has(seen, 'Re-plan now'), "on today's plan only")
    scroll_top()
    before = len(blocked_lines())
    s = C.capture(1)
    tapped = V.tap_text(s, 'Plan again') or V.find_scroll('Plan again')
    time.sleep(8)
    after = blocked_lines()[before:]
    print('INFO blocked after Plan again: ' + ' | '.join(a[-160:] for a in after)[:800], flush=True)
    V.check('btn-plan-again-sent', bool(tapped) and any('planner_t_replan' in a or 'solver-actions' in a for a in after), 'the tap sent a plan request (blocked)')
    V.check('btn-plan-again-alive', C.app_alive())
    seen2, _ = V.texts_all(2)
    V.check('btn-no-object-text', not seen_has(seen2, '[object Object]'), 'no raw [object Object] on screen after the blocked request')
    V.show('btn-plan-again-after', C.capture(1))


def today_auto_open():
    """The trip page opens on today's day and marks its tab TODAY (10 Nov 2026)."""
    p = open_live()
    if p is None:
        return
    s = C.capture(2)
    V.show('today-open', s)
    V.check('today-badge', V.has(s, 'TODAY'), "today's tab marked")
    r = scroll_find('Re-plan now with the cameras')
    if r is None:
        scroll_top()
        # In the evening (after today's last stop) the card says the day is done and has no Re-plan now.
        r = scroll_find("Today's stops are done")
    if r is None:
        scroll_top()
        if V.has(C.capture(1), 'The trip is over'):
            # sweep 2 (C-1): after the last day the page says the trip is over and has no today's card
            V.check('today-auto-open', None, "the trip is over: no today's card to open on"); V.check('today-alive', C.app_alive()); return
    V.check('today-auto-open', r is not None, "opened on today's card without tapping a tab")
    V.check('today-alive', C.app_alive())


def plan_check_card():
    """Claude's plan check on today's day card (10 Nov 2026): the line shows, opens, and lists what was checked."""
    if open_live() is None or open_today() is None:
        return
    s = scroll_find('Plan check')
    if s is None:   # planner look round 2: the check sits on the card only when it found something, else under Details
        scroll_top()
        d = scroll_find('Details')
        if d is not None and V.tap_text(mid_screen(d, 'Details'), 'Details'):
            time.sleep(1.5); s = scroll_find('Plan check')
    today_over = False
    if s is None:
        # Round 11 (run 12, 5:45 PM Jackson): today's stops were all over, so today's bar is history ("This day is
        # over.", T7) and has no plan check by design. The next day's check is made with its evening plan (~8:50 PM
        # Jackson, t_reviews), so between today's last stop and then no day ahead has one yet. Then: today must show
        # no plan-check row (hidden, not lost), and the next day is tried; with no row there the check is not judged.
        # Round 12 (run 14): "This day is over" was not in the texts read after the Details search had scrolled the page,
        # so today's own done row was then counted; today's tile ("..., today, done") says it at the top of the page.
        seen, _ = V.texts_all(6)
        scroll_top()
        top = C.capture(1)
        today_over = any(re.search(r', today, done\b', c['label']) for c in top.clickables) or day_over_words(seen)
        if today_over:
            V.check('plan-check-over-day-hidden', not any(t.startswith("Claude's plan check") or t.startswith('Plan check') for t in seen),
                    "today is over: no plan-check row on its bar")
            scroll_top()
            if _o3_today_tile():
                C.capture(4)
                s = scroll_find('Plan check')
                if s is None:
                    scroll_top()
                    d = scroll_find('Details')
                    if d is not None and V.tap_text(mid_screen(d, 'Details'), 'Details'):
                        time.sleep(1.5); s = scroll_find('Plan check')
            if s is None and not _plan_check_row_ahead(later=True):
                V.check('plan-check-shown', None, "today is over and the next day's check is made with its evening plan (~8:50 PM Jackson): none yet")
                return
    if s is None and not _plan_check_row_ahead(later=today_over):
        # Run 13 (7:50 PM Jackson): no t_reviews row for today or any later day yet (the next one comes with the
        # evening plan, ~8:50 PM Jackson), so there is nothing to show: not judged.
        V.check('plan-check-shown', None, "no plan check on the server for today or later yet (made with the evening plan)")
        return
    V.check('plan-check-shown', s is not None, "today's card on the trip page (or its Details), or the next day's once today is over")
    if s is None:
        seen, _ = V.texts_all(6)
        print('INFO trip page: ' + ' | '.join(seen)[:1500], flush=True); return
    V.show('plan-check-line', s)
    s = mid_screen(s, "Claude's plan check")   # at the top edge the tap landed on the fixed header (16 Nov runs)
    V.check('plan-check-open-tap', V.tap_text(s, "Claude's plan check"), 'tap the line')
    t = C.capture(2)
    V.show('plan-check-open', t)
    prow = next((c for c in t.clickables if c['label'].startswith("Claude's plan check")), None)
    # Labels are cut at 90 characters, so "Hide details" at the end of a long headline is not seen: the details' own
    # words say it is open ("Claude checks the plan only", the summary, "What was checked").
    opened = (prow is not None and 'hide details' in prow['label'].lower()) or V.has(t, 'Claude checks the plan only')
    # The amber warning row on the day bar (a check that found something) opens a second row, the check itself; the
    # app opens it at once since 1 Dec 2026, an older build needs a second tap on it (run 1: "details" failed).
    rows2 = [c for c in t.clickables if c['label'].startswith("Claude's plan check")]
    if not opened and len(rows2) >= 2:   # the second row (lower down) is the check itself; the first is the warning
        # Since 1 Dec 2026 that second row opens already open (startOpen): its body is below the screen, so look for it
        # before tapping. Run 2 of 1 Dec 2026 tapped the open row and closed it (the summary was on screen, the
        # footer "Claude checks the plan only" just below it).
        f = scroll_find('Claude checks the plan only', max_scrolls=4)
        if f is not None:
            opened = True
        else:
            scroll_top(8)
            t = scroll_find("Claude's plan check", max_scrolls=6) or C.capture(1)
            rows2 = [c for c in t.clickables if c['label'].startswith("Claude's plan check")]
            if len(rows2) >= 2:
                C.tap(max(rows2, key=lambda c: c['y'])['xy'])
                opened = scroll_find('Claude checks the plan only', max_scrolls=4) is not None
    print(f"INFO plan check row after tap: {(prow or {}).get('label', 'not on screen')[:160]}; open {opened}", flush=True)
    seen, _ = V.texts_all(3)
    # texts_all leaves the page three screens down, past the link (run 3 of 1 Dec 2026: the review held 7 checks, the
    # footer under the link was found, the link itself was above the screen and the check skipped). From the top.
    w = scroll_find('What was checked', max_scrolls=4)
    if w is None and opened:
        scroll_top(8)
        w = scroll_find('What was checked', max_scrolls=10)
    V.check('plan-check-details', opened or w is not None or seen_has(seen, 'Claude checks the plan only'), 'details shown after the tap')
    V.check('plan-check-checks-link', True if w is not None else (None if opened else False),
            'link found' if w is not None else ('details open, no checks list on this review' if opened else 'not found'))
    if w is not None:
        # The link itself: the card around it is also a button whose label holds the same words and comes first, so
        # centring on "What was checked" centred the card and, with a long list of flags, left the link off screen
        # (the tap then closed the card). Step down until the link itself is in the middle of the screen.
        # The link is not listed as a button of its own (it sits inside the card, which is one), so find its text and
        # tap that spot, once it is in the middle of the screen.
        def link_xy(st):
            for nd in (st.root.iter('node') if st.root is not None else []):
                if nd.get('package') == V.PKG and (nd.get('text') or nd.get('content-desc') or '').strip().startswith('What was checked'):
                    x1, y1, x2, y2 = C.bounds(nd)
                    if x2 - x1 > 8 and y2 - y1 > 8:
                        return ((x1 + x2) // 2, (y1 + y2) // 2)
            return None
        # Start from the top of the page and step down: the search above can end below the link (the card's own label
        # holds the same words, so it is "found" while the link itself is already above the screen; from there the old
        # loop only went further down and never met it).
        scroll_top(8)
        w = C.capture(1.2)
        link = None
        for _ in range(30):
            link = link_xy(w)
            if link is not None and 0.30 * 2400 <= link[1] <= 0.72 * 2400:
                break
            if link is not None and link[1] < 0.30 * 2400:
                C.adb('shell', 'input', 'swipe', '540', '1000', '540', '1300', '500')
            else:
                C.adb('shell', 'input', 'swipe', '540', '1400', '540', '1050', '500')
            w = C.capture(1.2); link = None
        if link is not None:
            C.tap(link)
        else:
            print('INFO plan check: the What-was-checked link never came on screen', flush=True)
        time.sleep(1.5)
        seen2, _ = V.texts_all(3)
        ok = seen_has(seen2, 'Weather warnings') or seen_has(seen2, 'Avalanche') or seen_has(seen2, 'Hide what was checked')
        V.check('plan-check-checks-list', ok, 'checked items listed')
        if not ok:
            print('INFO after What-was-checked tap: ' + ' | '.join(t for t in seen2 if len(t) > 3)[:2500], flush=True)
        V.show('plan-check-checks', C.capture(1))
    V.check('plan-check-no-object-text', not seen_has(seen, '[object Object]'))
    V.check('plan-check-alive', C.app_alive())


def type_text(t):
    """Type into the focused box (adb wants %s for a space)."""
    C.adb('shell', 'input', 'text', t.replace(' ', '%s').replace("'", ''))
    time.sleep(1.0)


def wait_text(needle, secs=40):
    s = C.capture(1.5)
    for _ in range(int(secs / 2.5)):
        if V.has(s, needle):
            return s
        s = C.capture(2.5)
    return None


def tell_logs():
    return [l for l in V.logcat().splitlines() if 'E2E_TELL' in l]


def open_tell_sheet():
    """From the trip page: today's card -> Tell T sheet. Returns the sheet screen or None."""
    s = scroll_find('Tell T about this day')
    if s is None:
        return None
    s = mid_screen(s, 'Tell T about this day')
    V.tap_text(s, 'Tell T about this day')
    sh = C.capture(2.5)
    return sh if (V.has(sh, 'Send the note to T') or V.has(sh, 'Send to T')) else None


def tell_send(note):
    """Tap the box, type, send. Returns nothing; the caller waits for what comes next."""
    s = C.capture(1)
    V.tap_text(s, 'Your note for T')
    time.sleep(1.2)
    type_text(note)
    s = C.capture(1.2)
    seen = ' | '.join(c['label'] for c in s.clickables)[:300]
    print('INFO tell before send: ' + seen, flush=True)
    return V.tap_text(s, 'Send the note to T') or V.tap_text(s, 'Send to T')


def close_tell_sheet():
    s = C.capture(1)
    if not V.tap_text(s, 'Close Tell T'):
        V.back()
    time.sleep(1.5)


def tell_t():
    """Tell T on today's day card (11 Nov 2026). The test build says notes are on, reads are dry and saves are blocked:
    the box opens, a typed note comes back as plain-words rules, the OK is sent (and blocked), a question is answered,
    a quick button is sent (and blocked), and the app stays up."""
    if open_live() is None or open_today(live_day=True) is None:
        return
    sh = open_tell_sheet()
    V.check('tell-button-on-card', sh is not None, "today's card on the trip page -> sheet")
    if sh is not None:
        cut_off('tell-sheet', sh)
    if sh is None:
        seen, _ = V.texts_all(6)
        print('INFO trip page: ' + ' | '.join(seen)[:1500], flush=True); return
    V.show('tell-sheet', sh)
    V.check('tell-quick-buttons', V.has(sh, 'Sleep in') and V.has(sh, 'Day off'), 'one-tap buttons shown')
    # 1. A typed note -> what T understood, before anything changes.
    sent = tell_send('dinner at 7')
    p = None
    if sent:
        s = C.capture(1.5)
        for _ in range(20):
            if V.has(s, 'Looks right') or V.has(s, 'Which day'):
                break
            s = C.capture(2.5)
        if V.has(s, 'Which day'):
            # An evening run: the time in the note has passed, so T first asks which day. Pick tomorrow.
            day = (datetime.datetime.now(ZoneInfo('America/Denver')) + datetime.timedelta(days=1))
            label = f"{day.strftime('%a')} {day.day} {day.strftime('%b')}"
            V.check('tell-asks-which-day', V.tap_text(s, label), f'time already passed: asked which day, tapped {label}')
            p = wait_text('Looks right', 50)
        elif V.has(s, 'Looks right'):
            p = s
    V.check('tell-preview', p is not None, 'preview with Looks right' if sent else 'Send not tapped')
    print('INFO tell reads: ' + ' | '.join(l[-300:] for l in tell_logs() if 'read' in l)[-900:], flush=True)
    if p is None:
        V.show('tell-no-preview', C.capture(1))
    else:
        V.show('tell-preview', p)
        seen = [c['label'] for c in p.clickables] + [t for t in getattr(p, 'texts', [])]
        seen2, _ = V.texts_all(0)
        seen = seen + list(seen2)
        V.check('tell-preview-plain-words', seen_has(seen, 'Be back at') and seen_has(seen, 'T WILL'), ' | '.join(t for t in seen if len(t) > 3)[:400])
        V.check('tell-preview-no-object-text', not seen_has(seen, '[object Object]') and not seen_has(seen, 'undefined'))
        before = len(blocked_lines())
        V.tap_text(C.capture(1), 'Looks right')
        time.sleep(5)
        after = blocked_lines()[before:]
        print('INFO blocked after Looks right: ' + ' | '.join(a[-160:] for a in after)[:600], flush=True)
        V.check('tell-ok-sent', any('t-notes action=save' in a for a in after), 'the OK sent a save (blocked)')
        e = C.capture(1)
        V.show('tell-after-ok', e)
        V.check('tell-ok-error-shown', V.has(e, 'blocked by emulator test') or V.has(e, 'Back to the note'), 'the refusal is shown, not swallowed')
    V.check('tell-alive-1', C.app_alive())
    close_tell_sheet()
    # 2. A question changes nothing and gets an answer from T's own plans.
    scroll_top()
    sh = open_tell_sheet()
    if sh is None:
        V.check('tell-question-answered', False, 'sheet did not reopen')
    else:
        sent = tell_send('what is the best day for Oxbow Bend?')
        a = wait_text('T SAYS', 50) if sent else None
        V.check('tell-question-answered', a is not None, 'T SAYS shown')
        if a is None:
            V.show('tell-no-answer', C.capture(1))
        else:
            V.show('tell-answer', a)
            seen, _ = V.texts_all(0)
            V.check('tell-answer-text', seen_has(seen, 'Oxbow Bend') and seen_has(seen, 'A question changes nothing'), ' | '.join(t for t in seen if len(t) > 3)[:500])
        close_tell_sheet()
    V.check('tell-alive-2', C.app_alive())
    # 3. A quick button is sent at once (blocked here).
    scroll_top()
    sh = open_tell_sheet()
    if sh is None:
        V.check('tell-quick-sent', False, 'sheet did not reopen')
    else:
        before = len(blocked_lines())
        tapped = V.tap_text(sh, 'Quick: Day off') or V.tap_text(sh, 'Day off')
        time.sleep(6)
        after = blocked_lines()[before:]
        print('INFO blocked after Day off: ' + ' | '.join(x[-160:] for x in after)[:500], flush=True)
        V.check('tell-quick-sent', bool(tapped) and any('t-notes action=quick' in x for x in after), 'Day off sent a quick note (blocked)')
        V.show('tell-after-quick', C.capture(1))
        close_tell_sheet()
    V.check('tell-alive-3', C.app_alive())


def tell_t_setup():
    """Planner Setup tab lists the trip rules from notes (empty here: says so)."""
    p = open_live()
    if p is None:
        return
    scroll_top()
    if not tap_open_planner():
        V.check('tell-setup-planner-open', False); return
    o = C.capture(5)
    if not V.tap_text(o, 'Setup', exact=True):
        V.check('tell-setup-tab', False, 'no Setup tab'); return
    t = C.capture(4)
    V.show('tell-setup', t)
    seen, _ = V.texts_all(2)
    V.check('tell-trip-rules-shown', seen_has(seen, 'TRIP RULES'), 'trip rules box on the Setup tab')
    V.check('tell-setup-alive', C.app_alive())


def side_by_side_card():
    """The day card as YOUR DAY VS T'S DAY (12 Nov 2026, Phil: crowded card, "how do I view T?"): two columns, Details opens."""
    if open_live() is None or open_today() is None:
        return
    s = scroll_find("YOUR DAY VS T'S DAY")
    V.check('card-side-by-side', s is not None, "today's card on the trip page")
    if s is None:
        seen, _ = V.texts_all(6)
        print('INFO trip page: ' + ' | '.join(seen)[:1500], flush=True); return
    V.show('card-side-by-side', s)
    seen, _ = V.texts_all(2)
    V.check('card-columns', seen_has(seen, 'YOURS') and seen_has(seen, "T'S"), ' | '.join(t for t in seen if len(t) > 2)[:600])
    V.check('card-no-old-crowd', not seen_has(seen, 'moved here from your') and not seen_has(seen, 'Week from today'), 'the long lists are not on the card until Details is opened')
    scroll_top()
    s = scroll_find('Details')
    if s is None:
        V.check('card-details-open', False, 'no Details link'); return
    s = mid_screen(s, 'Details')
    V.check('card-details-tap', V.tap_text(s, 'Details'), 'tap Details')
    time.sleep(1.5)
    seen2, _ = V.texts_all(4)
    V.check('card-details-open', seen_has(seen2, 'open the plan'), ' | '.join(t for t in seen2 if len(t) > 3)[:900])
    V.show('card-details', C.capture(1))
    V.check('card-no-object-text', not seen_has(seen2, '[object Object]') and not seen_has(seen2, 'undefined'))
    V.check('card-alive', C.app_alive())


def sun3d_find_row(s, row):
    """Step down the day's timeline until a shot-stop row sits mid-screen, tap it, return its label (None if none)."""
    for _ in range(24):
        # Only tap a row that sits in the middle of the screen, from the capture it was found in: a stale position
        # near the bottom edge is Android's own Home button (the second run tapped it and left the app).
        hit = next((c for c in s.clickables if row.match(c['label'])), None)
        if hit is not None and 0.30 * 1920 <= hit['xy'][1] <= 0.72 * 1920:
            C.tap(hit['xy']); return hit['label']
        if hit is not None and hit['xy'][1] < 0.30 * 1920:
            C.adb('shell', 'input', 'swipe', '540', '900', '540', '1200', '500')   # a little back down
        else:
            C.adb('shell', 'input', 'swipe', '540', '1300', '540', '950', '500')   # a little further up
        s = C.capture(1.2)
    return None


def sun_3d():
    """3D sun view on a stop page (12 Nov 2026): Sun & Moon -> 3D draws the terrain, shows first / last light, opens full screen."""
    if open_live() is None or open_today() is None:
        return
    # Open a stop from the TIMELINE under the day card (its rows read "6:30 AM Taggart & Bradley Lakes"); the same
    # names inside the card's two columns are not links (the first run tapped one of those and opened nothing).
    names = ('Oxbow Bend', 'Taggart & Bradley Lakes', 'Snake River Overlook', 'Cunningham Cabin', 'Teton Point Turnout', 'Glacier View Turnout')
    row = re.compile(r'^\d{1,2}:\d{2} [AP]M .*(' + '|'.join(re.escape(n) for n in names) + ')')
    stop = None
    s = C.capture(1.0)
    d0 = datetime.datetime.now(ZoneInfo('America/Denver'))
    for k in range(4):   # today first; a ski day may hold no shot stop (16 Nov), so try the next days
        if k:
            want = d0 + datetime.timedelta(days=k)
            short = f"{want.strftime('%b')} {want.day}"
            scroll_top(6); t = C.capture(1.0)
            if not R.tap_day(t, short):
                C.adb('shell', 'input', 'swipe', '900', '384', '300', '384', '300'); t = C.capture(0.8)
                if not R.tap_day(t, short):
                    continue
            print(f'INFO sun3d: no shot stop on the day before, trying {short}', flush=True)
            s = C.capture(3.0)
        stop = sun3d_find_row(s, row)
        if stop is not None:
            break
    V.check('sun3d-stop-tap', stop is not None, (stop or "no timeline row with a shot stop on today's list")[:80])
    if stop is None:
        seen, _ = V.texts_all(6)
        print('INFO trip page: ' + ' | '.join(seen)[:1500], flush=True); return
    # What Android itself says happened in the seconds after the tap (the first three runs lost the app here).
    for wait in (1.5, 2.5):
        time.sleep(wait)
        act = [l.strip() for l in C.adb('shell', 'dumpsys', 'activity', 'activities').splitlines()
               if 'ResumedActivity' in l or 'mFocusedApp' in l or 'topResumedActivity' in l]
        print(f'INFO sun3d after tap +{wait}s: focus={C.focus_pkg()} pid={C.adb("shell", "pidof", V.PKG).strip()} ' + ' ¦ '.join(act)[:500], flush=True)
    pid = C.adb('shell', 'pidof', V.PKG).strip()
    full = C.adb('logcat', '-d', '-t', '4000', timeout=90).splitlines()
    mine = [l for l in full if f' {pid} ' in l[:40]] if pid else full
    # Run 4 showed React Native tearing its runtime down right after the tap; its log began mid-trace. Print the head:
    # from 25 lines before the first ReactHost error to 40 after, then every JS error line.
    first = next((i for i, l in enumerate(mine) if 'unknown:ReactHost' in l or 'JavascriptException' in l or 'FATAL' in l), None)
    if first is None:
        print('INFO sun3d log: no ReactHost error line in the app log', flush=True)
    else:
        for line in mine[max(0, first - 25): first + 40]:
            print('INFO sun3d head ' + line[:400], flush=True)
    for line in [l for l in full if 'ReactNativeJS' in l][-30:]:
        print('INFO sun3d js ' + line[:600], flush=True)
    for line in C.adb('logcat', '-d', '-b', 'crash', '-t', '60', timeout=60).strip().splitlines()[-40:]:
        print('INFO sun3d crash ' + line[:300], flush=True)
    t = C.capture(1)
    V.show('sun3d-stop-page', t)
    global STOP_REF_PHOTOS
    STOP_REF_PHOTOS = V.has(t, 'Open reference photos')   # the thumbnail next to the stop's name (refphoto-* below)
    texts = [x for x in t.all_texts if x.strip()]
    opened = len(texts) > 3 and not V.has(t, 'Open the Planner')   # app still on screen, and not the trip page
    V.check('sun3d-stop-open', opened, 'stop page on screen' if opened else ('the app is not on screen' if len(texts) <= 3 else 'still on the trip page'))
    if not opened:
        return
    time.sleep(3)
    s = scroll_find('SUN & MOON', 14)
    V.check('sun3d-section', s is not None, 'Sun & Moon section on the stop page')
    if s is None:
        seen, _ = V.texts_all(8)
        print('INFO stop page: ' + ' | '.join(seen)[:1500], flush=True); return
    # Bring the section's heading up to about a third of the screen: the search above stops as soon as the heading
    # peeks in at the very bottom (offline it sat under the Home / Back buttons at y 2371, with its tabs off screen,
    # so the 3D tab was never tapped; the heading is plain text, so mid_screen, which looks at buttons, did nothing).
    def text_y(st, needle):
        for nd in (st.root.iter('node') if st.root is not None else []):
            t = (nd.get('text') or nd.get('content-desc') or '')
            if nd.get('package') == V.PKG and needle.lower() in t.lower():
                x1, y1, x2, y2 = C.bounds(nd); return (y1 + y2) // 2
        return None
    H = 2400
    for _ in range(5):
        y = text_y(s, 'SUN & MOON')
        if y is None or 0.22 * H <= y <= 0.45 * H:
            break
        d = max(-600, min(600, int(y - 0.33 * H)))
        C.adb('shell', 'input', 'swipe', '540', str(int(0.6 * H)), '540', str(int(0.6 * H) - d), '600')
        s = C.capture(1.2)
    # 3D is the first tab and the one open (Phil, 16 Nov 2026, branch claude/sun-3d-first): it must be selected before
    # any tap. (The tap below stays: on a build without the change it opens the tab, here it does nothing.)
    sec = os.path.join(os.path.dirname(__file__), '..', 'src', 'components', 'sun', 'SunPlannerSection.tsx')
    if os.path.exists(sec) and ("['3d', 'map'" in open(sec, encoding='utf-8').read() or "['3d', 'overhead'" in open(sec, encoding='utf-8').read()):
        names = ('3D', 'Map', 'Overhead', 'Horizon', 'Photo')
        sel, on = [], []
        for nd in (s.root.iter('node') if s.root is not None else []):
            if nd.get('package') != V.PKG:
                continue
            here = [(x.get('text') or x.get('content-desc') or '').strip() for x in nd.iter('node')]
            tabs = [t for t in here if t in names]
            if len(tabs) == 1 and len([t for t in here if t]) == 1:   # a tab (the text itself, or its touchable)
                sel.append(tabs[0])
                if nd.get('selected') == 'true':
                    on.append(tabs[0])
        # the selected state may sit on the tab's touchable (its parent), not the text: fall back to the 3D panel itself
        first3d = '3D' in on or (not on and (V.has(s, '3D loads here') or V.has(s, 'Open the 3D view full screen') or V.has(s, 'Finding the terrain') or V.has(s, 'Drawing the terrain') or V.has(s, 'Looking ')))
        V.check('sun3d-tab-default', first3d, f'tabs {sel} selected {on}'[:120])
    V.check('sun3d-tab', V.tap_text(s, '3D', exact=True), 'tap the 3D tab')
    # The caption under the picture ("Looking W 259 ...") is what says it has drawn; bring it onto the screen first
    # (run 6 drew fine, but the caption sat below the fold while this loop waited).
    t0 = time.time()
    # Put the 3D picture in the middle of the screen (its full-screen button is the handle): a fixed swipe left the
    # caption off screen on one run, and the view was marked not ready although it had drawn.
    # Without a signal the panel may need a moment before its full-screen button exists; the search below scrolls on
    # down the page when it does not find it at once, and the first offline run ended up staring at the page's end.
    if OFFLINE:
        for _ in range(12):
            tab = C.capture(3)
            if V.has(tab, 'Open the 3D view full screen') or V.has(tab, 'Looking '):
                break
        def where(st, words=('SUN & MOON', 'Looking ', 'millimetre lens', '3D terrain', 'terrain', 'Horizon', 'Photo', 'NO SUN', 'full screen')):
            out = []
            for nd in (st.root.iter('node') if st.root is not None else []):
                t = (nd.get('text') or nd.get('content-desc') or '').strip()
                if nd.get('package') == V.PKG and t and (t == '3D' or any(w.lower() in t.lower() for w in words)):
                    x1, y1, x2, y2 = C.bounds(nd); out.append(f'{t[:40]}@y{y1}-{y2}{"*" if nd.get("selected") == "true" else ""}')
            return ' ; '.join(out)[:900]
        print('INFO sun3d offline, at the tab tap (old capture): ' + where(s), flush=True)
        print('INFO sun3d offline, 36 s after the tab tap: ' + where(tab), flush=True)
        print('INFO sun3d offline, all texts then: ' + ' | '.join(x for x in tab.all_texts if len(x.strip()) > 2)[:5000], flush=True)
    f0 = scroll_find('Open the 3D view full screen', 8)
    if f0 is not None:
        mid_screen(f0, 'Open the 3D view full screen')
    t = C.capture(2); ok = False; why = ''
    for _ in range(40):   # the first time it downloads the terrain (a few MB), then draws
        if V.has(t, 'Looking '):
            ok = True; print(f'INFO sun3d drawn within {time.time() - t0:.0f} s of the tab tap', flush=True); break
        bad = [x for x in ("couldn't start", 'too old', "Couldn't get the terrain", 'No 3D terrain', 'outside the 3D terrain') if V.has(t, x)]
        if bad:
            why = bad[0]; break
        t = C.capture(3)
    V.show('sun3d-view', t)
    if not ok:   # what the web view itself said (its console and errors land in logcat as chromium lines)
        seen_now, _ = V.texts_all(2)
        print('INFO sun3d not ready, on screen: ' + ' | '.join(x for x in seen_now if len(x) > 3)[-1200:], flush=True)
        web = [l for l in C.adb('logcat', '-d', '-t', '4000', timeout=90).splitlines()
               if any(w in l for w in ('chromium', 'WebView', 'RNCWebView', 'cr_', 'Console', 'WebGL', 'GL error'))]
        for line in web[-40:]:
            print('INFO sun3d web ' + line[:300], flush=True)
    if not ok and why in ("couldn't start", 'too old'):
        V.check('sun3d-ready', None, "the emulator's web view can't draw it: " + why)
    else:
        V.check('sun3d-ready', ok, why or 'drawn: caption with the looking direction shown')
    if ok:
        # Real foreground, round 3 (laser survey, 12 Nov 2026): the plain view is up first (checked above), then the
        # foreground arrives behind it. Either it comes in (the note under the view then names the laser survey) or the
        # view says it was too heavy and stays plain: both are fine for the app, only a dead view is not.
        fg_label = 'Foreground (trees and buildings near you)'
        # The button's own label carries the state ("on, showing" / "on, loading" / "off"), so nothing is scrolled
        # here: the earlier version swiped down for the note each time and could drift the page or miss a tap.
        def fg_now():
            c = C.capture(1.5)
            return c, next((x['label'] for x in c.clickables if fg_label in x['label']), None)
        def fg_wait(ok, secs):
            t0 = time.time(); c, lab = fg_now()
            while time.time() - t0 < secs:
                if ok(c, lab):
                    break
                time.sleep(3); c, lab = fg_now()
            return c, lab, time.time() - t0
        def fg_tap(expect):   # tap until the label says so: a tap can miss while the page is still settling
            for _ in range(3):
                c, lab = fg_now()
                if lab is None:
                    return False
                if expect in lab:
                    return True
                V.tap_text(c, fg_label); time.sleep(2.5)
            c, lab = fg_now()
            return lab is not None and expect in lab
        def fg_say(c):
            print('INFO foreground, on screen: ' + ' | '.join(x for x in c.all_texts if len(x.strip()) > 2)[:1500], flush=True)
            for line in [l for l in C.adb('logcat', '-d', '-t', '4000', timeout=90).splitlines() if 'chromium' in l and ('ERROR' in l or 'CONSOLE' in l or 'Renderer' in l)][-10:]:
                print('INFO foreground web ' + line[:260], flush=True)
        gave_up = lambda c: V.has(c, 'foreground was too heavy') or V.has(c, "foreground didn't load")
        f, lab0 = fg_now()
        if lab0 is not None:
            V.check('fg-button', ': on' in lab0, lab0[:100])
            c, lab, took = fg_wait(lambda c, lab: (lab is not None and ', showing' in lab) or gave_up(c), 170)
            if lab is not None and ', showing' in lab:
                V.check('fg-in', True, f'foreground drawn {took:.0f} s after the plain view')
            elif gave_up(c):
                V.check('fg-in', None, f'the view fell back to the plain one after {took:.0f} s and said so')
            else:
                V.check('fg-in', False, f'no foreground and no fallback line after {took:.0f} s: {(lab or "button gone")[:90]}'); fg_say(c)
            V.check('fg-view-alive', V.has(c, 'Looking '), 'the picture is still up')
            if lab is not None and ', showing' in lab:
                # Three states (16 Nov 2026): on -> buildings only, no trees (no restart; sun times unchanged) -> off -> on
                three = 'buildings only, no trees' in open(os.path.join(os.path.dirname(__file__), '..', 'src', 'components', 'sun', 'Sun3DPanel.tsx'), encoding='utf-8').read()
                if three:
                    def moments_now(st):
                        return sorted(t for t in st.all_texts if t.startswith(('First sun on', 'Sun reaches you', 'You lose the sun', 'Last sun on')) and ':' in t)
                    m0 = moments_now(c)
                    V.tap_text(c, fg_label); time.sleep(2.5)
                    c, lab, took = fg_wait(lambda c, lab: lab is not None and 'no trees' in lab, 30)
                    if lab is not None and ': on' in lab:   # the tap missed: once more
                        V.tap_text(c, fg_label); time.sleep(2.5)
                        c, lab, took = fg_wait(lambda c, lab: lab is not None and 'no trees' in lab, 30)
                    ok_nt = lab is not None and 'buildings only, no trees' in lab and ', showing' in lab and V.has(c, 'Looking ')
                    V.check('fg-notrees', ok_nt, f'{(lab or "button gone")[:90]} after {took:.0f} s')
                    time.sleep(3); m1 = moments_now(C.capture(1))
                    if m0 and m1:
                        V.check('fg-notrees-moments', m0 == m1, f'before {m0} | after {m1}'[:150])
                    else:
                        print(f'INFO fg-notrees moments not on screen (before {m0}, after {m1})', flush=True)
                    V.check('fg-notrees-alive', C.app_alive() and V.has(C.capture(1), 'Looking '), 'view still up with trees hidden')
                tapped = fg_tap(': off')
                c, lab, took = fg_wait(lambda c, lab: lab is not None and ': off' in lab and V.has(c, 'Looking '), 90)
                ok_off = tapped and lab is not None and ': off' in lab and V.has(c, 'Looking ')
                V.check('fg-off', ok_off, f'{(lab or "button gone")[:70]} / plain picture back after {took:.0f} s')
                if not ok_off:
                    fg_say(c)
                tapped = fg_tap(': on')
                c, lab, took = fg_wait(lambda c, lab: (lab is not None and ', showing' in lab) or gave_up(c), 170)
                ok_on = tapped and lab is not None and ', showing' in lab and V.has(c, 'Looking ')
                V.check('fg-on-again', ok_on, f'{(lab or "button gone")[:70]} after {took:.0f} s')
                if not ok_on:
                    fg_say(c)
            V.check('fg-alive', C.app_alive())
        else:
            print('INFO foreground: no Foreground button on screen (no detail box for this spot, or this build has none)', flush=True)
        # HD (Google's picture, 12 Nov 2026): the button shows only while the door says it is switched on. One tap on
        # = one counted view. No screenshots are taken while Google's picture is up (it must not be stored).
        def peek():
            # texts here and one screen further down, then back where we were (the HD button must stay on screen)
            out = list(C.capture(1.2).all_texts)
            C.adb('shell', 'input', 'swipe', '540', '1500', '540', '800', '500')
            out += C.capture(1.2).all_texts
            C.adb('shell', 'input', 'swipe', '540', '800', '540', '1500', '500')
            time.sleep(1)
            return out
        f = C.capture(1)
        hd_label = 'HD picture from Google'
        if any(hd_label in c['label'] for c in f.clickables):
            V.check('sun3d-hd-button', True, 'HD button on the 3D view')
            V.tap_text(f, hd_label)
            t2 = time.time(); on = False; note = ''
            for _ in range(30):
                time.sleep(3)
                seen_hd = peek()
                if seen_has(seen_hd, 'Picture: Google Maps'):
                    on = True; break
                bad = [x for x in seen_hd if "HD picture couldn't load" in x or "HD picture isn't available" in x]
                if bad:
                    note = bad[0]; break
            V.check('sun3d-hd-on', on, f'Google picture up after {time.time() - t2:.0f} s' if on else (note or 'the HD page never took over')[:120])
            if on:
                time.sleep(20)   # let tiles stream in; it must still be up, not fallen back
                seen_hd = peek()
                still = seen_has(seen_hd, 'Picture: Google Maps') and not seen_has(seen_hd, "couldn't load")
                V.check('sun3d-hd-stays', still, 'still on Google after 20 s' if still else 'fell back to the offline view')
                V.check('sun3d-hd-caption', seen_has(seen_hd, 'Looking '), 'caption shown in HD')
                print('INFO sun3d hd texts: ' + ' | '.join(x for x in seen_hd if 'HD' in x or 'Google' in x or 'Looking' in x or 'First sun' in x or 'Sun reaches' in x)[:900], flush=True)
            web = [l for l in C.adb('logcat', '-d', '-t', '3000', timeout=90).splitlines() if 'chromium' in l and ('ERROR' in l or 'CONSOLE' in l)]
            for line in web[-12:]:
                print('INFO sun3d hd web ' + line[:260], flush=True)
            f = C.capture(1)
            off_ok = V.tap_text(f, hd_label)
            time.sleep(6)
            seen_off = peek()
            V.check('sun3d-hd-off', off_ok and not seen_has(seen_off, 'Picture: Google Maps') and seen_has(seen_off, 'Looking '), 'back to the offline view')
        else:
            print('INFO sun3d hd: no HD button (the door says it is off or unreachable)', flush=True)
        if OFFLINE:
            V.check('sun3d-hd-hidden', not any(hd_label in c['label'] for c in f.clickables), 'no HD button without a signal (it needs one)')
        # Full screen, while the button is on screen with the caption.
        # Full screen is open when the full-screen Close button is listed ("Close the 3D view"); a plain 'Close' also
        # matched "close to you" in the note under the view, so a full screen that never opened passed (12 Nov 2026,
        # and the Back press that followed then left the stop page). Tap up to three times and say how long it took.
        in_full = lambda st: any('Close the 3D view' in c['label'] for c in st.clickables)
        # Bring the full-screen button back on screen first: online, the weather card and camera picture above the
        # section finish loading during the HD test and push the 3D view below the screen (13 Nov 2026: three taps
        # on a button that was not on screen).
        for _ in range(6):
            s_ = C.capture(1)
            if any('Open the 3D view full screen' in c['label'] for c in s_.clickables):
                break
            y = text_y(s_, 'SUN & MOON')
            d = 600 if y is None else max(-600, min(600, int(y - 0.25 * H)))
            if abs(d) < 40:
                d = 400
            C.adb('shell', 'input', 'swipe', '540', str(int(0.6 * H)), '540', str(int(0.6 * H) - d), '600')
            time.sleep(1.5)
        opened = False; t_open = time.time(); tries = 0; g = C.capture(1)
        for tries in range(1, 4):
            f = C.capture(1)
            btn = next((c for c in f.clickables if 'Open the 3D view full screen' in c['label']), None)
            print(f'INFO full screen tap {tries}: button at {btn["xy"] if btn else None}', flush=True)
            if not V.tap_text(f, 'Open the 3D view full screen'):
                break
            for _ in range(8):
                g = C.capture(1.5)
                if in_full(g):
                    opened = True; break
            if opened:
                break
            # Not open: what is on screen, is the app answering, what did it log (13 Nov 2026 diagnosis)
            print('INFO full screen not open, clickables: ' + ' | '.join(f"{c['label'][:40]}@{c['xy']}" for c in g.clickables[:25]), flush=True)
            print('INFO full screen not open, focus: ' + ' '.join(l.strip() for l in C.adb('shell', 'dumpsys', 'window', timeout=30).splitlines() if 'mCurrentFocus' in l or 'mFocusedApp' in l)[:300], flush=True)
            for line in [l for l in C.adb('logcat', '-d', '-t', '400', timeout=60).splitlines() if 'ReactNativeJS' in l or 'ANR' in l or 'chromium' in l][-10:]:
                print('INFO full screen log ' + line[:240], flush=True)
        if tries:
            print(f'INFO full screen: {"open" if opened else "not open"} after {tries} tap(s), {time.time() - t_open:.0f} s', flush=True)
        if tries and opened:
            V.show('sun3d-full', g)
            V.check('sun3d-full-open', True, f'full screen with Close ({tries} tap(s), {time.time() - t_open:.0f} s)')
            t1 = time.time(); drawn = False
            for _ in range(12):
                if V.has(g, 'Looking '):
                    drawn = True; break
                g = C.capture(3)
            V.check('sun3d-full-drawn', drawn, f'full-screen view drawn within {time.time() - t1:.0f} s' if drawn else 'no caption in full screen')
            # Smoothness line (12 Nov 2026): a drag across the picture, then the page reports its frame time under the view.
            # Only shown by builds with the smoothness pass; the emulator's software graphics say nothing about a phone,
            # so the number is printed, not judged.
            if drawn:
                sm = None
                for k in range(5):   # the page reports after a moving burst; give the full-screen page time to finish loading
                    C.adb('shell', 'input', 'swipe', '300', '700', '800', '700', '1200'); time.sleep(4)
                    sc = C.capture(1.5)
                    # since the walk-through fixes (S21, 1 Dec 2026) the line is a test reading and sits under "About ›"
                    if k == 0 and not any(t.startswith('Smoothness:') for t in sc.all_texts):
                        about = next((c for c in sc.clickables if c['label'].startswith('About this view')), None)
                        if about is not None:
                            C.tap(about['xy']); sc = C.capture(1.5)
                    sm = next((t for t in sc.all_texts if t.startswith('Smoothness:')), None)
                    if sm:
                        break
                print('INFO smoothness: ' + (sm or 'no Smoothness line (build without the smoothness pass, or no frame reported)'), flush=True)
                panel = os.path.join(os.path.dirname(__file__), '..', 'src', 'components', 'sun', 'Sun3DPanel.tsx')
                if os.path.exists(panel) and 'Smoothness:' in open(panel, encoding='utf-8').read():   # this build has it
                    V.check('sun3d-smoothness-line', sm is not None, (sm or 'no Smoothness line after a drag')[:100])
            cut_off('3d-full-screen', g)
            # Walk mode (12 Nov 2026, branch claude/sun3d-walk): the arrows move the viewpoint. Save is never tapped here.
            g2 = C.capture(1)
            if V.tap_text(g2, 'Walk mode: move your viewpoint'):
                time.sleep(1.5); w0 = C.capture(1)
                arrows = ('Walk forward', 'Step left', 'Step right', 'Walk back')
                V.check('walk-arrows', all(V.has(w0, a) for a in arrows), 'four arrows in full screen')
                fwd = next((c for c in w0.clickables if 'Walk forward' in c['label']), None)
                if fwd is not None:
                    x, y = fwd['xy']
                    C.tap((x, y)); time.sleep(2)   # one tap = a fine 25 cm step (16 Nov 2026)
                    wt = C.capture(1)
                    tline = next((t for t in wt.all_texts if "You've walked" in t), None)
                    m_ = re.search(r"walked ([\d.]+) m", tline or '')
                    V.check('walk-fine-tap', m_ is not None and 0.1 <= float(m_.group(1)) <= 0.6, (tline or 'no "You have walked" line after one tap')[:110])
                    C.adb('shell', 'input', 'swipe', str(x), str(y), str(x), str(y), '2500')   # hold the arrow for 2.5 s
                    time.sleep(2.5)
                    w1 = C.capture(1)
                    line = next((t for t in w1.all_texts if "You've walked" in t), None)
                    m2 = re.search(r"walked ([\d.]+) m", line or '')
                    V.check('walk-moved', line is not None, (line or 'no "You have walked" line after holding the forward arrow')[:110])
                    V.check('walk-hold-faster', m2 is not None and m_ is not None and float(m2.group(1)) >= float(m_.group(1)) + 0.5, f'hold walked on: {(m_.group(1) if m_ else "?")} -> {(m2.group(1) if m2 else "?")} m')
                    try:
                        walk_height_and_keep(m2.group(1) if m2 else None)
                    except Exception as e:
                        V.check('walk-extra-run', False, f'height / keep checks stopped: {e!r}'[:120])
                    w1 = C.capture(1)
                    V.check('walk-save-offered', V.has(w1, 'Save this as my stand spot for the shot'), 'Save as my spot button (not tapped)')
                    cut_off('walk-mode', w1)
                    hb = next((c for c in w1.clickables if c['label'].split(' | ')[0] == 'Back to my saved spot'), None)
                    if hb is not None: C.tap(hb['xy'])
                    else: V.tap_text(w1, 'Back to my saved spot')
                    back_ok = False; w2 = None; t_b = time.time()
                    for _ in range(8):   # the page answers with its new eye a moment later (software graphics: seconds)
                        time.sleep(1.5); w2 = C.capture(0.5)
                        back_ok = V.has(w2, 'Hold an arrow to walk') or V.has(w2, 'Tap the ground to jump there')
                        if back_ok: break
                    wl = next((t for t in (w2.all_texts if w2 else []) if t.startswith(("You've walked", 'Tap the ground', "That's as far", 'That is the edge', 'Saved'))), None)
                    V.check('walk-back', back_ok, f'back on the saved spot ({time.time() - t_b:.0f} s)' if back_ok else
                            f'walk line {wl!r} {time.time() - t_b:.0f} s after tapping Back to my saved spot (button {"found" if hb else "not found, tapped by text"})')
                    # tap to go (18 Nov 2026): a tap on the ground low in the picture jumps there
                    if back_ok and V.has(w2, 'Tap the ground to jump there'):
                        # well below the middle of the picture (1180 was just under the horizon: the ray met the
                        # ground past the old 6 km reach and the page said 'not the sky')
                        # inside the picture: level with the walk arrows' bottom button, on the right half (the
                        # full-screen picture is only the top part of the screen; 1180 / 1320 px were below it, on the
                        # buttons under the picture)
                        wb = next((c for c in w2.clickables if c['label'].split(' | ')[0] == 'Walk back'), None)
                        ty = wb['xy'][1] - 40 if wb else int(0.35 * H)
                        print(f'INFO walk-tapgo tap at 820,{ty} (walk back button at {wb["xy"] if wb else None})', flush=True)
                        C.adb('shell', 'input', 'tap', '820', str(ty)); time.sleep(3)
                        w3 = C.capture(1); line = next((t for t in w3.all_texts if "You've walked" in t), None)
                        if line is None:
                            print('INFO walk-tapgo texts: ' + ' | '.join(t for t in w3.all_texts if 'Tap' in t or 'walk' in t.lower())[:300], flush=True)
                        V.check('walk-tapgo', line is not None, (line or 'no jump after a tap on the ground')[:70])
                        # Back (18 Nov 2026): undoes the jump, back where the tap was made (the saved spot)
                        bk = next((c for c in w3.clickables if c['label'].split(' | ')[0].startswith('Back: undo the last jump')), None)
                        if line is not None and bk is not None:
                            V.tap_text(w3, 'Back: undo the last jump'); time.sleep(2)
                            w4 = C.capture(1)
                            V.check('walk-undo-jump', not any("You've walked" in t for t in w4.all_texts), 'Back took the jump back' if not any("You've walked" in t for t in w4.all_texts) else 'still away after Back')
                        elif line is not None:
                            V.check('walk-undo-jump', False, 'no Back button after a jump')
                        V.tap_text(C.capture(1), 'Back to my saved spot'); time.sleep(2)
                V.check('walk-alive', C.app_alive())
            else:
                print('INFO walk: no walk button in full screen (this build has no walk mode)', flush=True)
            try:
                ground_glass()
            except Exception as e:
                V.check('glass-run', False, f'ground glass checks stopped: {e!r}'[:120])
            try:
                frame_only_and_pins()
            except Exception as e:
                V.check('frameonly-run', False, f'frame only / pins checks stopped: {e!r}'[:120])
            try:
                framing()
            except Exception as e:
                V.check('frame-run', False, f'framing checks stopped: {e!r}'[:120])
            try:
                crop_checks()
            except Exception as e:
                V.check('crop-run', False, f'crop checks stopped: {e!r}'[:120])
            try:
                refphoto()
            except Exception as e:
                V.check('refphoto-run', False, f'reference photo checks stopped: {e!r}'[:120])
            try:
                split_view()
            except Exception as e:
                V.check('split-run', False, f'split view checks stopped: {e!r}'[:120])
            V.show('sun3d-full-drawn', g)
            c_ = C.capture(1)
            closed = V.tap_text(c_, 'Close the 3D view')
            if not closed:
                V.back()
            time.sleep(2)
            print(f'INFO sun3d close: {"tapped Close" if closed else "no Close button, pressed Back"}', flush=True)
            ac = C.capture(1)
            V.show('sun3d-after-close', ac)
            # the photo button in the small view too (Phil, 18 Nov 2026)
            sb = next((c for c in ac.clickables if c['label'].split(' | ')[0].strip() == 'Reference photo'), None)
            if REF_SEEN[0]:
                V.check('refphoto-small-button', sb is not None, 'photo button in the small view' if sb else 'no photo button in the small view')
                if sb is not None:
                    V.tap_text(ac, 'Reference photo'); time.sleep(2)
                    sv = C.capture(1)
                    V.check('refphoto-small-see', V.has(sv, 'See-through'), 'see-through bar in the small view')
                    V.tap_text(sv, 'Close see-through'); time.sleep(1)
                    ac = C.capture(1)
            after_close_texts = list(ac.all_texts)
        else:
            V.show('sun3d-full', g)
            V.check('sun3d-full-open', False, 'full screen did not open' if tries else 'no full-screen button on screen')
        time.sleep(4)
        # 13 Nov 2026: the notes, credits and saved line sit behind "About" (Phil: too much text under the picture)
        if V.find_scroll('About this view', 6):
            time.sleep(1.5)
        seen, _ = V.texts_all(2)
        # 14 Nov 2026: in both today's app and the new build the page was gone ~30 s after closing full screen while the
        # test scrolled for "About this view"; the chips were on screen right after closing, so count that screen too
        try:
            seen = list(seen) + list(after_close_texts)
        except NameError:
            pass
        V.check('sun3d-moments', seen_has(seen, 'First sun on') and seen_has(seen, 'Sun reaches you'), 'first / last light chips')
        if not (seen_has(seen, 'First sun on') and seen_has(seen, 'Sun reaches you')):   # 13 Nov 2026: where did the page go?
            V.show('sun3d-moments-screen', C.capture(1))
            keys = ('ReactHost', 'FATAL', 'has died', 'Killing', 'lowmemorykiller', 'ANR in', 'Start proc', 'onRenderProcessGone', 'Renderer process')
            for line in [l for l in C.adb('logcat', '-d', '-t', '6000', timeout=90).splitlines()
                         if any(k in l for k in keys) and ('philmframe' in l or 'chromium' in l or 'ReactHost' in l or 'lowmemory' in l)][-15:]:
                print('LOGCAT ' + line[:240], flush=True)
            for line in C.adb('logcat', '-d', '-b', 'crash', '-t', '40', timeout=60).strip().splitlines()[-20:]:
                print('CRASH ' + line[:240], flush=True)
        # Teton winter colour (13 Nov 2026): builds that know the region's colour file show its credit line under the view
        tsrc = os.path.join(os.path.dirname(__file__), '..', 'src', 'services', 'terrain.ts')
        if os.path.exists(tsrc) and 'color_credit' in open(tsrc, encoding='utf-8').read():
            V.check('sun3d-colour-credit', seen_has(seen, 'Ground colour: Copernicus'), 'Sentinel-2 / NAIP credit line under the view')
        V.check('sun3d-status', seen_has(seen, 'You: '), 'in the sun / in shade line')
        # 12 Nov 2026: Phil's 4x5 lenses, the frame box button and the Street View link
        V.check('sun3d-lenses-4x5', all(seen_has(seen, f'{f} millimetre lens') for f in (75, 90, 135, 300)), '75 / 90 / 135 / 300 lens buttons')
        V.check('sun3d-frame-button', seen_has(seen, '4x5 frame box'), 'frame box button')
        V.check('sun3d-street-view', seen_has(seen, 'Street View'), 'Street View link')
        V.check('sun3d-no-object-text', not seen_has(seen, '[object Object]') and not seen_has(seen, 'undefined'))
        line = next((x for x in seen if '3D terrain' in x), None)
        V.check('sun3d-saved-line', line is not None, (line or 'no "3D terrain saved for this trip" line')[:110])
    try:
        if not OFFLINE: stop_page_cut_offs()
    except Exception as e:
        print(f'INFO cut-off checks on the stop page stopped: {e}', flush=True)
    V.check('sun3d-alive', C.app_alive())


def framing():
    """Framing and next / previous shot in the full-screen 3D view (14 Nov 2026, branch claude/sun3d-framing).
    Runs inside sun_3d's full screen on Teton Live (a practice trip). Save framing is tapped only to see its question,
    which is always CANCELLED: a shot (vantage row) is shared by the practice copy and the real Grand Teton trip, so a
    saved framing here would change the real trip too (fetchGuard would refuse the write anyway). Checks frame-*."""
    panel = os.path.join(os.path.dirname(__file__), '..', 'src', 'components', 'sun', 'Sun3DPanel.tsx')
    if os.path.exists(panel) and 'Save framing' not in open(panel, encoding='utf-8').read():
        print('INFO framing: this build has no framing controls', flush=True); return
    s = C.capture(1)
    # Walk mode off first: its row sits above the framing row inside the short scrolling area under the picture
    walk_on = next((c for c in s.clickables if 'Walk mode: move your viewpoint' in c['label']), None)
    if walk_on is not None and (V.has(s, 'Hold an arrow to walk') or V.has(s, 'Tap the ground to jump there') or V.has(s, "You've walked") or V.has(s, 'Back to my saved spot')):
        C.tap(walk_on['xy']); time.sleep(1.5); s = C.capture(1)
    H = 2400
    def framing_row(st):
        return next((t for t in st.all_texts if t.startswith(('Framing: ', 'Not framed yet', 'Framed ', 'Saved on the phone')) or re.match(r'Framing \d+ of \d+', t)), None)
    # a framed shot: the old "Framed ..." line, or (24 Nov 2026, several framings) a chip "Framing 1 of n: 4×5 · 135. ..."
    framed = lambda t: (t or '').startswith('Framed ') or bool(re.match(r'Framing \d+ of \d+', t or ''))
    for _ in range(4):   # the row may sit below the fold of the area under the picture: a small swipe inside it
        if framing_row(s) and any('Save framing for this shot' in c['label'] for c in s.clickables):
            break
        C.adb('shell', 'input', 'swipe', '540', str(int(0.80 * H)), '540', str(int(0.70 * H)), '500'); s = C.capture(1.2)
    line = framing_row(s)
    V.check('frame-line', line is not None, (line or 'no "Not framed yet" / "Framed ..." line in full screen')[:110])
    # Save framing greys out while the view is the saved framing (16 Nov 2026): a greyed button is not clickable, so look
    # for the node itself; on a framed shot it must start greyed, then Aim at subject changes the view and lights it.
    node = next((nd for nd in (s.root.iter('node') if s.root is not None else []) if nd.get('package') == V.PKG
                 and 'Save framing for this shot' in (nd.get('content-desc') or '')), None)
    lit = any('Save framing for this shot' in c['label'] for c in s.clickables)
    V.check('frame-save-button', node is not None or lit, 'Save framing button')
    if framed(line):
        chips = [c for c in s.clickables if re.match(r'Framing \d+ of \d+', c['label'])]
        V.check('frame-chips', len(chips) > 0 or (line or '').startswith('Framed '), f'{len(chips)} framing chip(s): ' + ' / '.join(c['label'].split('. ')[0] for c in chips)[:90])
        plus_node = next((nd for nd in (s.root.iter('node') if s.root is not None else []) if nd.get('package') == V.PKG
                          and 'Add this view as another framing' in (nd.get('content-desc') or '')), None)
        if chips:
            V.check('frame-plus', plus_node is not None, '"+" (add another framing) next to the chips')
            # long press on the first chip: its menu (Delete / Cancel), always cancelled
            C.adb('shell', 'input', 'swipe', str(chips[0]['xy'][0]), str(chips[0]['xy'][1]), str(chips[0]['xy'][0]), str(chips[0]['xy'][1]), '900')
            m = C.capture(1.5)
            menu = V.has(m, 'Delete') and V.has(m, 'practice copies included')
            V.check('frame-chip-menu', menu, 'long press: menu with Delete' if menu else 'no menu after a long press on the chip')
            if menu:
                V.tap_text(m, 'Cancel', exact=True); time.sleep(1.2)
            else:
                V.back(); time.sleep(1)
            s = C.capture(1)
    if framed(line) and not lit:
        V.check('frame-save-grey-unchanged', True, 'greyed while the view is the saved framing')
        if V.tap_text(s, 'Aim at subject'):
            time.sleep(2.5); s = C.capture(1)
        lit = any('Save framing for this shot' in c['label'] for c in s.clickables)
        V.check('frame-save-lights-after-change', lit, 'Save framing lights up once the view moves')
        # "+" lights up too: its question, always cancelled (it would add a framing to the real trip's shot)
        if V.tap_text(s, 'Add this view as another framing'):
            q = C.capture(1.5)
            asked = V.has(q, 'Add another framing?')
            V.check('frame-plus-asks', asked, 'question before adding' if asked else 'no "Add another framing?" question')
            if asked:
                V.tap_text(q, 'Cancel', exact=True); time.sleep(1.2)
            else:
                V.back(); time.sleep(1)
            s = C.capture(1)
    V.check('frame-aim-button', any('Aim at subject' in c['label'] for c in s.clickables), 'Aim at subject button')
    cut_off('3d-framing', s)
    # Save framing: its question, then Cancel (never Save, see above)
    if V.tap_text(s, 'Save framing for this shot'):
        q = None
        for _ in range(5):
            q = C.capture(1.2)
            if V.has(q, 'Save this framing?'):
                break
        asked = q is not None and V.has(q, 'Save this framing?')
        V.check('frame-save-asks', asked, 'question before saving' if asked else 'no "Save this framing?" question')
        if asked:
            V.check('frame-save-shared-note', V.has(q, 'practice copies included'), 'says it changes the shot on every trip')
            print('INFO framing question: ' + ' | '.join(t for t in q.all_texts if len(t) > 3)[:400], flush=True)
            cancelled = V.tap_text(q, 'Cancel', exact=True)
            time.sleep(1.5); a = C.capture(1)
            V.check('frame-save-cancel', cancelled and not V.has(a, 'Save this framing?'), 'cancelled, nothing saved')
            after = framing_row(a)
            if after is None:
                C.adb('shell', 'input', 'swipe', '540', str(int(0.80 * H)), '540', str(int(0.72 * H)), '500'); after = framing_row(C.capture(1.2))
            V.check('frame-line-unchanged', (after == line) if after is not None else None, f'before: {(line or "")[:50]} | after: {(after or "not on screen")[:50]}')
        else:
            V.back(); time.sleep(1)
    # Aim at subject: the view stays up
    a = C.capture(1)
    if V.tap_text(a, 'Aim at subject'):
        time.sleep(2); b = C.capture(1)
        V.check('frame-aim', V.has(b, 'Looking ') and C.app_alive(), 'view still drawn after Aim at subject')
        # Reset framing (18 Nov 2026): on a framed shot, back to the saved framing; Save framing greys out again
        if framed(line):
            rb = next((c for c in b.clickables if c['label'].split(' | ')[0].startswith('Reset framing')), None)
            V.check('frame-reset-button', rb is not None, 'Reset framing button on a framed shot')
            if rb is not None and V.tap_text(b, 'Reset framing'):
                time.sleep(2.5); r = C.capture(1)
                grey = any(t.startswith('Back to your saved framing') for t in r.all_texts)
                V.check('frame-reset-back', grey and V.has(r, 'Looking ') and C.app_alive(), 'back on the saved framing' if grey else 'no "Back to your saved framing" line')
    # Next / previous shot ("Shot 5 of 38 · Oxbow Bend · main" over the time slider)
    pat = re.compile(r'Shot (\d+) of (\d+)')
    def where(st):
        for t in st.all_texts:
            m = pat.search(t)
            if m:
                return int(m.group(1)), int(m.group(2)), t
        return None
    st = C.capture(1); w0 = where(st)
    V.check('frame-tour-line', w0 is not None, (w0[2] if w0 else 'no "Shot n of m" line in full screen')[:110])
    if w0 is None or w0[1] < 2:
        return
    n0, total, _ = w0
    first, back_ = ('Next shot', 'Previous shot') if n0 < total else ('Previous shot', 'Next shot')
    want = n0 + 1 if first == 'Next shot' else n0 - 1
    if not V.tap_text(st, first, exact=True):
        V.check('frame-next', False, f'no {first} button'); return
    t0 = time.time(); w1 = None; drawn = False
    for _ in range(30):   # another stop may need its terrain read from the phone first
        c = C.capture(3); w1 = where(c)
        if w1 and w1[0] == want and V.has(c, 'Looking '):
            drawn = True; break
    V.check('frame-next', w1 is not None and w1[0] == want, f'{first}: {(w1[2] if w1 else "no line")[:90]}')
    V.check('frame-next-drawn', drawn, f'view drawn {time.time() - t0:.0f} s after {first}' if drawn else 'no "Looking" caption after the switch')
    V.check('frame-next-alive', C.app_alive())
    c = C.capture(1)
    if V.tap_text(c, back_, exact=True):
        w2 = None
        for _ in range(30):
            c = C.capture(3); w2 = where(c)
            if w2 and w2[0] == n0 and V.has(c, 'Looking '):
                break
        V.check('frame-prev', w2 is not None and w2[0] == n0, f'{back_}: {(w2[2] if w2 else "no line")[:90]}')
    else:
        V.check('frame-prev', False, f'no {back_} button')
    cut_off('3d-tour', C.capture(1))


def frame_only_and_pins():
    """Frame only (black outside the frame box) and the stop's other stand spots as pins (17 Nov 2026). Checks
    frameonly-* / pins-*. Runs in sun_3d's full screen."""
    s = C.capture(1)
    b = next((c for c in s.clickables if c['label'].split(' | ')[0].startswith('Frame only:')), None)
    if b is None:
        print('INFO frameonly: no Frame only button (frame box off, or this build has none)', flush=True)
    else:
        C.tap(b['xy']); time.sleep(1.5); s2 = C.capture(1)
        on = next((c for c in s2.clickables if c['label'].startswith('Frame only: on')), None)
        V.check('frameonly-on', on is not None and V.has(s2, 'Looking ') and C.app_alive(), 'outside the frame blacked out, view still drawn')
        V.show('frameonly-on', s2)
        if on is not None: C.tap(on['xy']); time.sleep(1.2)
        V.check('frameonly-off', any(c['label'].startswith('Frame only: off') for c in C.capture(1).clickables), 'back to the whole view')
    s = C.capture(1)
    pb = next((c for c in s.clickables if c['label'].startswith('Other stand spots')), None)
    if pb is None:
        V.check('pins-button', None, 'this stop has one shot: no other stand spots to show')
    else:
        was = pb['label'].split(' | ')[0]; C.tap(pb['xy']); time.sleep(1.2); s3 = C.capture(1)
        now = next((c['label'].split(' | ')[0] for c in s3.clickables if c['label'].startswith('Other stand spots')), None)
        V.check('pins-toggle', now is not None and now != was and C.app_alive(), f'{was[:40]} -> {(now or "gone")[:40]}')
        back = next((c for c in s3.clickables if c['label'].startswith('Other stand spots')), None)
        if back: C.tap(back['xy']); time.sleep(1)


def walk_height_and_keep(walked):
    """Walk mode extras (17 Nov 2026): the camera height control (1 inch a tap, quick heights) and that switching the
    foreground off and on again keeps the walked-to spot. Checks walkh-* / walk-keep-*."""
    s = C.capture(1)
    def height(st):
        return next((t for t in st.all_texts if t.startswith('Camera ') and ' m' in t), None)
    h0 = height(s)
    if h0 is None:
        for _ in range(3):   # the row may be below the fold of the area under the picture
            C.adb('shell', 'input', 'swipe', '540', '2050', '540', '1850', '400'); s = C.capture(1); h0 = height(s)
            if h0: break
    V.check('walkh-line', h0 is not None, (h0 or 'no "Camera 5\'8"" line in walk mode')[:60])
    up = next((c for c in s.clickables if c['label'].startswith('Raise the camera')), None)
    if up is not None:
        C.tap(up['xy']); time.sleep(1.2); h1 = height(C.capture(1))
        V.check('walkh-inch', h1 is not None and h1 != h0 and "5'9" in h1, f'{h0} -> {h1}')
    low = next((c for c in C.capture(1).clickables if c['label'].startswith('Camera Low')), None)
    if low is not None:
        C.tap(low['xy']); time.sleep(1.5); hl = height(C.capture(1))
        V.check('walkh-low', hl is not None and "1'8" in hl and V.has(C.capture(1), 'Looking '), f'{hl}')
        eye = next((c for c in C.capture(1).clickables if c['label'].startswith('Camera Eye')), None)
        if eye: C.tap(eye['xy']); time.sleep(1)
    # foreground off and on: the view restarts; the walked-to spot must stay
    fg_label = 'Foreground (trees and buildings near you)'
    def fg(st): return next((c for c in st.clickables if fg_label in c['label']), None)
    def walked_line(st): return next((t for t in st.all_texts if "You've walked" in t), None)
    before = walked_line(C.capture(1))
    went_off = False
    for _ in range(3):
        b = fg(C.capture(1))
        if b is None: break
        if ': off' in b['label']: went_off = True; break
        C.tap(b['xy']); time.sleep(4)
    if not went_off:
        V.check('walk-keep-after-restart', None, 'could not switch the foreground off here'); return
    after = None
    for _ in range(20):
        st = C.capture(3)
        if V.has(st, 'Looking '): after = walked_line(st); break
    V.check('walk-keep-after-restart', after is not None, f'before: {(before or "")[:40]} | after restart: {(after or "back on the saved spot")[:40]}')
    for _ in range(3):   # foreground back on
        b = fg(C.capture(1))
        if b is None or ', showing' in b['label'] or 'on, loading' in b['label']: break
        C.tap(b['xy']); time.sleep(4)


def shot_checks_hold():
    """Shot checklist (18 Nov 2026): hold a shot chip = done (greyed, label says 'shot done'), hold again = undone.
    The test build blocks the database write, so the phone keeps the change (as offline). Checks shotcheck-*."""
    def chips(st):
        return [c for c in st.clickables if 'Hold to mark' in c['label']]
    st = C.capture(1); cs = chips(st)
    if not cs:
        V.check('shotcheck-chips', None, 'no shot chips here (needs the build with the checklist)'); return
    c = cs[-1]; name = c['label'].split('. Hold')[0].replace(', shot done', '')
    was = 'shot done' in c['label']
    x, y = c['xy']; C.adb('shell', 'input', 'swipe', str(x), str(y), str(x), str(y), '900'); time.sleep(1.5)
    now = next((k for k in chips(C.capture(1)) if k['label'].startswith(name)), None)
    V.check('shotcheck-hold', now is not None and (('shot done' in now['label']) != was), f"{name[:30]}: {'done' if was else 'not done'} -> {('done' if 'shot done' in now['label'] else 'not done') if now else 'gone'}")
    if now is not None:
        x, y = now['xy']; C.adb('shell', 'input', 'swipe', str(x), str(y), str(x), str(y), '900'); time.sleep(1.5)
        back = next((k for k in chips(C.capture(1)) if k['label'].startswith(name)), None)
        V.check('shotcheck-undo', back is not None and (('shot done' in back['label']) == was), 'held again: back as it was')
    V.check('shotcheck-alive', C.app_alive())



def split_view():
    """Split view (24 Nov 2026, Phil: 'view both overhead and 3d at the same time'): in full-screen 3D a button puts the
    3D view over a map from above (Terrain = the same page draws both halves; Satellite = Google's map under a shorter
    web view). A tap on the map moves the eye there (Back chip undoes it). Checks split-*; leaves split off."""
    lab = lambda c: c['label'].split(' | ')[0]
    def root_mode(st):   # the view's own label is not listed by uiautomator: read the divider and the chip marked selected
        nodes = list(st.root.iter('node')) if st.root is not None else []
        if not any((n.get('content-desc') or '').startswith('Drag to resize') for n in nodes): return 'off'
        sel = [(n.get('content-desc') or '') for n in nodes if n.get('selected') == 'true']
        return 'satellite' if any(x.startswith('Satellite:') for x in sel) else 'terrain' if any(x.startswith('Terrain:') for x in sel) else 'on (no chip selected)'
    def wait(test, tries=8):
        st = C.capture(1)
        for _ in range(tries):
            if test(st): return st, True
            time.sleep(2); st = C.capture(1)
        return st, False
    s = C.capture(1)
    b = next((c for c in s.clickables if lab(c).startswith('Split view')), None)
    if b is None and any('Google' in x for x in s.all_texts):   # (run 153: full screen opened on the HD page, where split is hidden)
        hd = next((c for c in s.clickables if 'HD picture from Google' in c['label']), None)
        print(f'INFO split: full screen is on the HD page, {"turning HD off" if hd else "no HD button to turn off"}', flush=True)
        if hd is not None:
            C.tap(hd['xy']); time.sleep(8); s = C.capture(1)
            b = next((c for c in s.clickables if lab(c).startswith('Split view')), None)
    if b is None:
        print('INFO split: no split button (this build has none)', flush=True); return
    V.check('split-button', True, lab(b)[:70])
    C.tap(b['xy'])
    g, ok = wait(lambda st: root_mode(st) == 'terrain' and any(lab(c).startswith('Terrain') for c in st.clickables))
    V.check('split-terrain-on', ok and C.app_alive(), f'mode {root_mode(g)}')
    V.show('split-terrain', g)
    cut_off('3d-split', g)
    div = next((n for n in g.root.iter('node') if (n.get('content-desc') or '').startswith('Drag to resize')), None) if g.root is not None else None
    V.check('split-divider', div is not None, 'divider bar' if div is not None else 'no "Drag to resize" bar')
    V.check('split-hint', V.has(g, 'Tap the map to stand there'), 'hint line on the map')
    if div is not None:
        x1, y1, x2, y2 = C.bounds(div)
        zin = next((c for c in g.clickables if lab(c).startswith('Zoom the map in')), None)
        ty = y2 + 260
        C.tap(((x1 + x2) * 3 // 10, ty)); 
        m, moved = wait(lambda st: any(lab(c).startswith('Back: undo the last move') for c in st.clickables), 6)
        V.check('split-map-tap', moved and C.app_alive(), 'Back chip after a tap on the map' if moved else 'no Back chip after a tap on the map')
        if moved:
            bk = next(c for c in m.clickables if lab(c).startswith('Back: undo the last move'))
            C.tap(bk['xy'])
            m2, gone = wait(lambda st: not any(lab(c).startswith('Back: undo the last move') for c in st.clickables), 5)
            V.check('split-map-back', gone, 'Back took the move back' if gone else 'Back chip still there')
        if zin is not None:
            C.tap(zin['xy']); time.sleep(2)
            V.check('split-zoom-alive', C.app_alive() and root_mode(C.capture(1)) == 'terrain', 'zoom in, still split')
    sat = next((c for c in C.capture(1).clickables if lab(c).startswith('Satellite')), None)
    V.check('split-sat-chip', sat is not None, 'Satellite chip')
    if sat is not None:
        C.tap(sat['xy'])
        h, ok = wait(lambda st: root_mode(st) == 'satellite')
        mapv = any(x.startswith('Satellite map under the 3D view') for x in h.all_texts)
        V.check('split-satellite-on', ok and C.app_alive(), f'mode {root_mode(h)}' + ('' if mapv else ' (map view not listed)'))
        V.show('split-satellite', h)
        cut_off('3d-split-sat', h)
        V.check('split-sat-3d-drawn', V.has(h, 'Looking '), '3D caption still there over the satellite map')
        ter = next((c for c in h.clickables if lab(c).startswith('Terrain')), None)
        if ter is not None:
            C.tap(ter['xy']); time.sleep(3)
    s2 = C.capture(1)
    b2 = next((c for c in s2.clickables if lab(c).startswith('Split view')), None)
    if b2 is not None:
        C.tap(b2['xy'])
        o, ok = wait(lambda st: root_mode(st) == 'off')
        # the caption comes back once the single view has drawn again (a few seconds on the emulator's software graphics)
        for _ in range(6):
            if not ok or V.has(o, 'Looking '):
                break
            time.sleep(2); o = C.capture(1)
        V.check('split-off', ok and V.has(o, 'Looking ') and C.app_alive(), f'mode {root_mode(o)}, caption {"back" if V.has(o, "Looking ") else "missing"}, alive {C.app_alive()}')
        if not V.has(o, 'Looking '):
            print('INFO split-off screen: ' + ' | '.join(t for t in o.all_texts if len(t.strip()) > 1)[:600], flush=True)
    else:
        V.check('split-off', False, 'no split button to turn it off')

def ground_glass():
    """Ground glass (16 Nov 2026): in full-screen 3D a button turns the picture (and the shot's photo) upside down and
    left-right; the buttons stay upright and the view stays drawn. Checks glass-*."""
    s = C.capture(1)
    b = next((c for c in s.clickables if c['label'].split(' | ')[0].startswith('Ground glass')), None)
    if b is None:
        print('INFO glass: no ground glass button (this build has none)', flush=True); return
    V.check('glass-button', True, b['label'][:60])
    C.tap(b['xy']); time.sleep(2); g = C.capture(1)
    for _ in range(4):   # an empty read (0 controls) while the view redraws upside down
        if g.clickables: break
        time.sleep(2); g = C.capture(1)
    on = next((c for c in g.clickables if c['label'].startswith('Ground glass on')), None)
    if on is None:
        b2 = next((c for c in g.clickables if c['label'].split(' | ')[0].startswith('Ground glass')), None)
        if b2: C.tap(b2['xy']); time.sleep(3); g = C.capture(1)
        on = next((c for c in g.clickables if c['label'].startswith('Ground glass on')), None)
    V.check('glass-on', on is not None and V.has(g, 'Looking ') and C.app_alive(), 'picture turned, view still drawn')
    V.show('glass-on', g)
    cut_off('3d-glass', g)
    if on is not None:
        C.tap(on['xy']); time.sleep(1.5)
    off = C.capture(1)
    for _ in range(4):   # an empty read (0 controls: the screen reader busy while the view redraws) is not an answer
        if off.clickables: break
        time.sleep(2); off = C.capture(1)
    labs = [c['label'].split(' | ')[0] for c in off.clickables if c['label'].startswith('Ground glass')]
    V.check('glass-off', any(l.startswith('Ground glass: turn') for l in labs) and C.app_alive(),
            'back the right way up' if any(l.startswith('Ground glass: turn') for l in labs) else f'glass button now {labs} ({len(off.clickables)} controls read, tapped {"on" if on else "nothing"})')


def overhead_walk():
    """Overhead tab (satellite) and Walk to shot (16 Nov 2026) on a Teton Live stop with shots. Checks over-* / walkto-*.
    The emulator's GPS is set far away (run.sh geo fix), so Walk to shot shows a distance in km, never "You're there"."""
    sec = os.path.join(os.path.dirname(__file__), '..', 'src', 'components', 'sun', 'SunPlannerSection.tsx')
    if os.path.exists(sec) and "'overhead'" not in open(sec, encoding='utf-8').read():
        print('INFO overhead: this build has no Overhead tab', flush=True); return
    if open_live() is None or open_today() is None:
        return
    names = ('Oxbow Bend', 'Taggart & Bradley Lakes', 'Snake River Overlook', 'Cunningham Cabin', 'Teton Point Turnout', 'Glacier View Turnout')
    row = re.compile(r'^\d{1,2}:\d{2} [AP]M .*(' + '|'.join(re.escape(n) for n in names) + ')')
    stop = None; s = C.capture(1.0)
    d0 = datetime.datetime.now(ZoneInfo('America/Denver'))
    for k in range(4):
        if k:
            want = d0 + datetime.timedelta(days=k); short = f"{want.strftime('%b')} {want.day}"
            scroll_top(6); t = C.capture(1.0)
            if not R.tap_day(t, short):
                C.adb('shell', 'input', 'swipe', '900', '384', '300', '384', '300'); t = C.capture(0.8)
                if not R.tap_day(t, short):
                    continue
            s = C.capture(3.0)
        stop = sun3d_find_row(s, row)
        if stop is not None:
            break
    V.check('over-stop-tap', stop is not None, (stop or 'no shot stop on the next days')[:80])
    if stop is None:
        return
    time.sleep(3)
    s = scroll_find('SUN & MOON', 14)
    if s is None:
        V.check('over-section', False, 'no Sun & Moon section'); return
    for _ in range(3):   # the tabs a third of the way down
        y = next((C.bounds(nd)[1] for nd in (s.root.iter('node') if s.root is not None else []) if (nd.get('text') or '') == 'SUN & MOON'), None)
        if y is None or 500 <= y <= 1000:
            break
        C.adb('shell', 'input', 'swipe', '540', '1440', '540', str(1440 - (y - 750)), '600'); s = C.capture(1.2)
    V.check('over-tab', V.tap_text(s, 'Overhead', exact=True), 'tap the Overhead tab')
    def label(st, start=('Overhead satellite', 'Overhead 3D')):
        if st is None or st.root is None:
            return None
        return next(((nd.get('content-desc') or nd.get('text') or '') for nd in st.root.iter('node')
                     if (nd.get('content-desc') or nd.get('text') or '').startswith(start)), None)
    def look_tab(st, name):
        return next((c for c in st.clickables if c['label'].split(' | ')[0].startswith(f'Overhead look: {name}')), None)
    # 3D from above is the default look (16 Nov 2026); wait for it to draw (software graphics: up to ~90 s)
    o = None; lab = None; t0 = time.time()
    for _ in range(45):
        o = C.capture(2); lab = label(o)
        if lab and (lab.startswith('Overhead satellite') or ' ready' in lab or 'failed' in lab or 'error' in lab):
            break
        if overhead_look(o) in (('3d', None), ('sat', None)):   # the panel's label is not in dumps: compass up, cover gone
            break
    if lab is None and o is not None and any(c['label'].startswith('Picture faces the shot') or c['label'].startswith('Tap to face the shot') for c in o.clickables):
        lab = 'Overhead 3D (its compass is up)'
    V.check('over-shown', lab is not None, (lab or 'no overhead view')[:80])
    if lab and lab.startswith('Overhead 3D'):
        lk, cv = overhead_look(o)
        drawn = ' ready' in lab or (lk == '3d' and cv is None)
        V.check('over-3d-ready', True if drawn else None, f'{lab[:60]} after {time.time() - t0:.0f} s' + ('' if ' ready' in lab else ', loading cover gone' if drawn else f', still {cv!r}'))
    V.check('over-look-switch', look_tab(o, '3D') is not None and look_tab(o, 'satellite') is not None, '3D / Satellite switch under the view')
    V.show('over-inline', o)
    sun = next((c for c in o.clickables if c['label'].split(' | ')[0] in ('Sun on', 'Sun off')), None)
    if sun is not None:
        before = sun['label'].split(' | ')[0]; C.tap(sun['xy']); time.sleep(1); o2 = C.capture(1)
        after = next((c['label'].split(' | ')[0] for c in o2.clickables if c['label'].split(' | ')[0] in ('Sun on', 'Sun off')), None)
        V.check('over-sun-toggle', after is not None and after != before, f'{before} -> {after}')
        sun2 = next((c for c in o2.clickables if c['label'].split(' | ')[0] == after), None)
        if sun2: C.tap(sun2['xy']); time.sleep(0.8)
    else:
        V.check('over-sun-toggle', False, 'no Sun button')
    o = C.capture(1)
    cone = None   # 17 Nov 2026: CONE on / off is checked in full screen below
    if cone is not None:
        was = cone['label'].split(' | ')[0]; C.tap(cone['xy']); time.sleep(1.2); o3 = C.capture(1)
        now = next((c['label'].split(' | ')[0] for c in o3.clickables if c['label'].startswith('Cone and sun arrows')), None)
        V.check('over-cone-toggle', now is not None and now != was and C.app_alive(), f'{was[:30]} -> {(now or "gone")[:30]}')
        back = next((c for c in o3.clickables if c['label'].startswith('Cone and sun arrows')), None)
        if back: C.tap(back['xy']); time.sleep(0.8)
    o = C.capture(1)
    full = next((c for c in o.clickables if 'Open the overhead view full screen' in c['label']), None)
    if full is not None:
        C.tap(full['xy']); time.sleep(3); f = C.capture(1)
        closer = next((c for c in f.clickables if 'Close the overhead view' in c['label']), None)
        V.check('over-full-open', closer is not None and C.app_alive(), 'full screen overhead')
        V.show('over-full', f); cut_off('overhead-full', f)
        cone = next((c for c in f.clickables if c['label'].startswith('Cone and sun arrows')), None)
        if cone is not None:
            was = cone['label'].split(' | ')[0]; C.tap(cone['xy']); time.sleep(1.5); f3 = C.capture(1)
            now = next((c['label'].split(' | ')[0] for c in f3.clickables if c['label'].startswith('Cone and sun arrows')), None)
            V.check('over-cone-toggle', now is not None and now != was and C.app_alive(), f'{was[:30]} -> {(now or "gone")[:30]}')
            back = next((c for c in f3.clickables if c['label'].startswith('Cone and sun arrows')), None)
            if back: C.tap(back['xy']); time.sleep(1)
            f = C.capture(1)
        else:
            V.check('over-cone-toggle', False, 'no CONE button in full screen')
        if closer is not None:
            C.tap(closer['xy']); time.sleep(1.5)
        else:
            V.back(); time.sleep(1)
    else:
        V.check('over-full-open', False, 'no full screen button')
    V.check('over-alive', C.app_alive())
    # Satellite look, then back to 3D (the choice is kept on the phone: leave it on the default)
    o = C.capture(1); sat = look_tab(o, 'satellite')
    if sat is not None:
        C.tap(sat['xy']); s2 = None
        for _ in range(6):
            s2 = C.capture(1.5)
            if label(s2, ('Overhead satellite',)): break
        V.check('over-sat-shown', label(s2, ('Overhead satellite',)) is not None, 'satellite look after the switch')
        V.show('over-sat', s2)
        back = look_tab(s2, '3D')
        if back is not None:
            C.tap(back['xy']); b3 = None
            for _ in range(30):
                b3 = C.capture(2); l3 = label(b3, ('Overhead 3D',))
                if l3 and ' ready' in l3: break
            compass = any(c['label'].startswith(('Picture faces the shot', 'Tap to face the shot')) for c in b3.clickables)
            V.check('over-3d-again', (label(b3, ('Overhead 3D',)) is not None or compass) and C.app_alive(), (label(b3, ('Overhead 3D',)) or ('3D overhead controls back' if compass else 'no 3D overhead after switching back'))[:60])
    V.check('over-alive-2', C.app_alive())
    # Walk to shot
    w = C.capture(1)
    wb = next((c for c in w.clickables if c['label'].startswith('Walk to')), None)
    if wb is None:
        for _ in range(4):
            C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1100', '500'); w = C.capture(1)
            wb = next((c for c in w.clickables if c['label'].startswith('Walk to')), None)
            if wb: break
    V.check('walkto-button', wb is not None, (wb['label'] if wb else 'no Walk to button')[:60])
    try:
        shot_checks_hold()
    except Exception as e:
        V.check('shotcheck-run', False, f'shot checklist checks stopped: {e!r}'[:120])
    w = C.capture(1); wb = next((c for c in w.clickables if c['label'].startswith('Walk to')), wb)
    if wb is None:
        return
    Hh = 2400
    for _ in range(3):
        if 0.3 * Hh <= wb['xy'][1] <= 0.75 * Hh: break
        d = int(wb['xy'][1] - 0.5 * Hh); C.adb('shell', 'input', 'swipe', '540', '1500', '540', str(1500 - d), '600'); w = C.capture(1.2)
        nb = next((c for c in w.clickables if c['label'].startswith('Walk to')), None)
        if nb is None: break
        wb = nb
    C.tap(wb['xy'])
    got = None
    for _ in range(10):
        got = C.capture(1.5)
        allow = next((c for c in got.clickables if c['label'].lower().startswith(('while using the app', 'only this time'))), None)
        if allow is not None:
            C.tap(allow['xy']); continue
        if any(re.fullmatch(r'[\d.]+ (km|m)', t.strip()) for t in got.all_texts) or V.has(got, "You're there") or V.has(got, 'Location is off'):
            break
    dist = next((t for t in got.all_texts if re.fullmatch(r'[\d.]+ (km|m)', t.strip())), None)
    V.check('walkto-open', V.has(got, 'Walk to'), 'walk screen open')
    V.check('walkto-distance', dist is not None, (dist or 'no distance (' + ' | '.join(got.all_texts)[:120] + ')'))
    V.check('walkto-aim', V.has(got, 'aim ') or V.has(got, 'Aim '), 'the way to aim once there')
    vs = next((t for t in got.all_texts if re.search(r'(left|right) of |straight at ', t, re.I)), None)   # 17 Nov 2026
    V.check('walkto-vs-subject', (vs is not None) if not V.has(got, 'Location is off') else None, (vs or 'no "left / right of the subject" words')[:80])
    V.check('walkto-directions', any('Walking directions in Google Maps' in c['label'] for c in got.clickables), 'Directions button (not tapped)')
    V.show('walkto', got); cut_off('walk-to-shot', got)
    cl = next((c for c in got.clickables if 'Close walk to shot' in c['label']), None)
    if cl: C.tap(cl['xy'])
    else: V.back()
    time.sleep(1.5)
    V.check('walkto-closed', not V.has(C.capture(1), 'Walking directions') and C.app_alive(), 'back on the stop page')


REF_SEEN = [False]   # the shot has its own photo (refphoto found the button): the small view should show it too

def crop_checks():
    """Crop ratios in the full-screen 3D view (20 Nov 2026, branch claude/crop-ratios). Nothing is saved: the crop panel is
    opened, 3:2 picked, the print long side stepped, the crop put back to the whole frame and the panel closed. Checks crop-*."""
    panel = os.path.join(os.path.dirname(__file__), '..', 'src', 'components', 'sun', 'CropOverlay.tsx')
    if not os.path.exists(panel):
        print('INFO crop: this build has no crop ratios', flush=True); return
    s = C.capture(1)
    btn = next((c for c in s.clickables if c['label'].startswith('Crop: ')), None)
    V.check('crop-button', btn is not None, 'Crop button in the top row' if btn else 'no "Crop:" button (frame box off?)')
    if btn is None:
        return
    C.tap(btn['xy']); time.sleep(1.2); s = C.capture(1)
    V.check('crop-panel', V.has(s, 'CROP') and V.has(s, 'PRINT, LONG SIDE'), 'crop chips and the print calculator')
    if V.tap_text(s, 'Crop 3 to 2'):
        time.sleep(1.2); s = C.capture(1)
        line = next((t for t in s.all_texts if '3:2 print:' in t), None)
        V.check('crop-3-2', line is not None, (line or 'no "3:2 print:" line after picking 3:2')[:110])
        V.check('crop-film-line', any(t.startswith('Uses ') and 'negative' in t for t in s.all_texts), 'what the crop uses of the film')
        # the long side steps 0.5 in a tap since 7f9d369 ("30.5 in"), so a decimal counts
        isin = lambda t: re.fullmatch(r'\d+(\.\d+)? in', t.strip()) is not None
        before = next((t for t in s.all_texts if isin(t)), None)
        if V.tap_text(s, 'Longer print'):
            time.sleep(1); s2 = C.capture(1)
            after = next((t for t in s2.all_texts if isin(t)), None)
            V.check('crop-long-step', before is not None and after is not None and after != before, f'{before} -> {after}')
            V.tap_text(s2, 'Shorter print'); time.sleep(0.8)
        cut_off('3d-crop-panel', C.capture(1))
        s3 = C.capture(1)
        V.tap_text(s3, 'No crop, the whole'); time.sleep(1)
    else:
        V.check('crop-3-2', False, 'no "Crop 3 to 2" chip')
    s4 = C.capture(1)
    b2 = next((c for c in s4.clickables if c['label'].startswith('Crop: ')), None)
    if b2 is not None:
        C.tap(b2['xy']); time.sleep(1)
    V.check('crop-closed', not V.has(C.capture(1), 'PRINT, LONG SIDE') and C.app_alive(), 'panel closed, app alive')


def refphoto():
    """Reference photo in the full-screen 3D view (15 Nov 2026, branch claude/sun3d-ref-photo): the photo button opens a
    small card of the stop's photos, X closes it, a tap on the card lays the photo see-through over the picture with an
    amount slider, its X goes back to the card. None of it may restart the view: the caption's heading must be the same
    after. Runs inside sun_3d's full screen (online and offline). Checks refphoto-*."""
    panel = os.path.join(os.path.dirname(__file__), '..', 'src', 'components', 'sun', 'Sun3DPanel.tsx')
    if os.path.exists(panel) and 'RefPhotoCard' not in open(panel, encoding='utf-8').read():
        print('INFO refphoto: this build has no reference photo card', flush=True); return
    look = re.compile(r'Looking (\S+ \d+)°')
    def heading(st):
        for t in st.all_texts:
            m = look.search(t)
            if m:
                return m.group(1)
        return None
    def clickable(st, label, exact=False):
        # a button's label is its texts joined by ' | ', and an icon glyph counts as a text: compare the first part
        return next((c for c in st.clickables if ((c['label'].split(' | ')[0].strip().lower() == label.lower()) if exact else (label.lower() in c['label'].lower()))), None)
    def wait_for(test, tries=6):
        st = C.capture(1)
        for _ in range(tries):
            if test(st):
                return st, True
            st = C.capture(1.2)
        return st, False
    s = C.capture(1)
    h0 = heading(s)
    btn = clickable(s, 'Reference photo', exact=True)
    if btn is None:
        if STOP_REF_PHOTOS and 'ownRef' not in open(panel, encoding='utf-8').read():
            V.check('refphoto-button', False, 'the stop page shows reference photos, but there is no photo button in full screen')
            print('INFO refphoto: panel says ' + ' | '.join(t for t in s.all_texts if '3D view' in t or 'photos ' in t)[:300], flush=True)
            print('INFO refphoto: buttons ' + ' | '.join(c['label'][:30] for c in s.clickables)[:600], flush=True)
        else:
            V.check('refphoto-button', None, 'this shot has no photo of its own: no photo button (as designed)')
        return
    V.check('refphoto-button', True, f'photo button in full screen (heading {h0})')
    REF_SEEN[0] = True
    def tap_btn():
        b = clickable(C.capture(1), 'Reference photo', exact=True)
        if b: C.tap(b['xy'])
        return b is not None
    # One tap = the photo see-through over the view (16 Nov 2026: no card in between); its amount is kept
    tap_btn()
    c, ok = wait_for(lambda st: V.has(st, 'See-through amount') and clickable(st, 'Close see-through') is not None)
    V.check('refphoto-see-open', ok and clickable(c, 'Close reference photo') is None, 'one tap: see-through with the amount slider, no card')
    if not ok:
        V.show('refphoto-see', c); return
    V.show('refphoto-see', c)
    cut_off('3d-refphoto-see', c)
    V.check('refphoto-move-btn', any((nd.get('content-desc') or '').startswith('Move photo') for nd in (c.root.iter('node') if c.root is not None else [])),
            'Move photo toggle on the see-through bar')
    def amount(st):
        nd = next((n for n in (st.root.iter('node') if st.root is not None else []) if (n.get('content-desc') or '') == 'See-through amount'), None)
        return nd
    node = amount(c)
    if node is not None:
        x1, y1, x2, y2 = C.bounds(node)
        C.tap((x1 + int(0.85 * (x2 - x1)), (y1 + y2) // 2)); time.sleep(1)
        d = C.capture(1)
        V.check('refphoto-slider', V.has(d, 'See-through amount') and V.has(d, 'Looking ') and C.app_alive(), 'slider moved, bar and view still up')
    # the photo button again turns it off
    tap_btn()
    c, gone = wait_for(lambda st: clickable(st, 'Close see-through') is None)
    h1 = heading(c)
    V.check('refphoto-closed', gone and clickable(c, 'Reference photo', exact=True) is not None, 'photo button turns the overlay off, button still there')
    V.check('refphoto-spot-kept', h0 is not None and h1 == h0, f'heading before: {h0} | after: {h1}')
    # on again: straight back to see-through (amount kept), then off with the X on the bar
    tap_btn()
    c, ok = wait_for(lambda st: clickable(st, 'Close see-through') is not None)
    V.check('refphoto-see-again', ok, 'second tap: see-through again')
    if ok:
        V.tap_text(c, 'Close see-through')
        c, gone = wait_for(lambda st: clickable(st, 'Close see-through') is None)
        V.check('refphoto-x-off', gone and V.has(c, 'Looking '), 'X on the bar turns it off, view still up')
    V.check('refphoto-alive', C.app_alive())


def stops_page(fresh=True):
    """Stops tab on the trip page (TEST app, design FINAL, 16 Nov 2026): a first tab 'ALL <n> / Stops' before the days
    shows every rated place once under rank headings (GOD TIER, S TIER, ...), two cards a row; a card opens its stop page
    and Back comes back to the Stops view."""
    h = 2400
    m = re.search(r'(\d+)x(\d+)', C.adb('shell', 'wm', 'size') or '')
    if m:
        h = int(m.group(2))
    if fresh:
        if open_live() is None:
            return
    s = C.capture(1.5)
    tab = next((c for c in s.clickables if c['label'].lower().startswith('stops: all')), None)
    if tab is None:   # the tab row may have scrolled to today's tab: swipe it back to its start
        day = next((c for c in s.clickables if re.match(r'day \d', c['label'].lower())), None)
        if day is None:   # offline the page fills in a moment later
            s = C.capture(2.5); day = next((c for c in s.clickables if re.match(r'day \d', c['label'].lower())), None)
        ty = str(day['xy'][1]) if day else '384'   # swipe on the tab row itself (it scrolls to today's tab); 384 = its height in run 106
        print(f'INFO stops tab row at y {ty}', flush=True)
        for _ in range(3):
            C.adb('shell', 'input', 'swipe', '150', ty, '1000', ty, '300'); s = C.capture(0.8)
            tab = next((c for c in s.clickables if c['label'].lower().startswith('stops: all')), None)
            if tab is not None:
                break
    if tab is None and not fresh and open_live() is not None:
        s = C.capture(1.5)
        tab = next((c for c in s.clickables if c['label'].lower().startswith('stops: all')), None)
    V.check('stops-tab', tab is not None, (tab['label'] if tab else 'no Stops tab before the day tabs')[:80])
    if tab is None:
        print('INFO stops trip page: ' + ' | '.join(t for t in s.all_texts if len(t.strip()) > 1)[:900], flush=True); return
    n = re.search(r'all (\d+)', tab['label'].lower())
    V.check('stops-tab-count', bool(n and int(n.group(1)) > 0), tab['label'][:60])
    C.tap(tab['xy'])
    v = C.capture(2.5)
    V.show('stops-view', v)
    heads = [t for t in v.all_texts if re.fullmatch(r'(GOD|S|A|B|C|D|F) TIER', t.strip())]
    order = ['GOD', 'S', 'A', 'B', 'C', 'D', 'F']
    ranks = [t.split()[0] for t in heads]
    V.check('stops-headings', bool(heads) and ranks == sorted(ranks, key=order.index), ', '.join(heads) or 'no rank heading')
    # sweep 2 (C-3): a place whose visits are all over and unmarked reads "N not marked" (order: to shoot · not marked · to redo · nailed)
    tally = [t for t in v.all_texts if re.search(r'\d+ (to shoot|not marked|to redo|nailed)', t)]
    V.check('stops-tally', bool(tally), (tally[0] if tally else 'no "N to shoot" line')[:80])
    cards = [c for c in v.clickables if 'stop card:' in c['label'].lower()]
    V.check('stops-cards', len(cards) > 0, f'{len(cards)} cards on screen: ' + ', '.join(c['label'].split('|')[0].replace('Stop card: ', '') for c in cards[:6])[:300])
    xs = sorted({c['xy'][0] // 100 for c in cards})
    V.check('stops-two-columns', len(xs) >= 2 if len(cards) > 1 else None, f'card columns at x ~{[x * 100 for x in xs]}')
    lines = [t for t in v.all_texts if re.search(r'\d+/\d+ framed', t)]
    V.check('stops-framed-line', not lines, 'no "n/m framed" count on the cards (taken off 25 Nov 2026)' if not lines else lines[0][:80])
    # No day on screen while the Stops view is shown (its MAP button and timeline belong to a day)
    V.check('stops-no-day', not V.has(v, 'MAP'), 'day header hidden' if not V.has(v, 'MAP') else 'MAP button still on screen')
    # Open a card that sits in the middle of the screen; Back must come back to the Stops view
    pick = next((c for c in cards if 0.25 * h <= c['xy'][1] <= 0.75 * h), cards[0] if cards else None)
    if pick is not None:
        name = pick['label'].split('|')[0].replace('Stop card: ', '').strip()
        C.tap(pick['xy'])
        t = C.capture(3)
        V.show('stops-stop-page', t)
        opened = V.has(t, name) and not any('stop card:' in c['label'].lower() for c in t.clickables)
        V.check('stops-card-opens', opened, name[:60])
        V.back(); time.sleep(1)
        b = C.capture(2)
        back_ok = any('stop card:' in c['label'].lower() for c in b.clickables)
        V.check('stops-back', back_ok, 'Back returns to the Stops view' if back_ok else 'not on the Stops view after Back')
        if not back_ok:
            print('INFO stops after back: ' + ' | '.join(t for t in b.all_texts if len(t.strip()) > 1)[:600], flush=True); return
        # Long press = yellow / green mark (17 Nov 2026). The test build blocks every write, so the app says it was not
        # saved and puts the old mark back: that alert (or the new mark) proves the long press path.
        if not OFFLINE:
            card = next((c for c in b.clickables if c['label'].lower().startswith('stop card:') and 0.25 * h <= c['xy'][1] <= 0.75 * h), None)
            if card is not None:
                x, y = card['xy']; C.adb('shell', 'input', 'swipe', str(x), str(y), str(x), str(y), '900'); time.sleep(1.5)
                m_ = C.capture(1)
                marked = any(c['label'].lower().startswith('stop card:') and ('working on it' in c['label'] or 'reviewed' in c['label']) for c in m_.clickables)
                alert = V.has(m_, 'Not saved')
                V.check('stops-mark-longpress', marked or alert, 'mark shown' if marked else ('"Not saved" (writes are blocked in the test build)' if alert else 'nothing happened'))
                if alert: V.tap_text(m_, 'OK', exact=True); time.sleep(1)
                V.check('stops-mark-alive', C.app_alive())
    # The view's end: nothing under the Home / Back buttons once scrolled to the bottom
    last = None
    for _ in range(25):
        C.swipe_up()
        now = tuple(C.capture(0.8).all_texts)
        if now == last:
            break
        last = now
    e = C.capture(1.5)
    V.show('stops-view-end', e)
    cut_off('stops-view-end', e, strict=False)
    # A day tab still works: tap the first 'Day N' tab and the day comes back
    scroll_top(4)
    d = C.capture(1)
    day = next((c for c in d.clickables if re.match(r'^day \d+', c['label'].lower())), None)
    if day is not None:
        C.tap(day['xy'])
        g = C.capture(2)
        V.check('stops-day-tab-back', V.has(g, 'MAP') and not any('stop card:' in c['label'].lower() for c in g.clickables), day['label'][:40])
    else:
        V.check('stops-day-tab-back', None, 'no Day tab on screen')


def offline_3d():
    """12 Nov 2026 (Phil: "add to the test an offline check as well to see what features would still work. I'm hoping
    all of the 3d ones"). Runs last: by now the trip, the sun plan and the 3D terrain are saved on the phone. Network
    off, app started fresh (nothing in memory), then the whole 3D pass again; every check is named offline-<name>."""
    global OFFLINE
    orig = V.check
    C.adb('shell', 'svc', 'wifi', 'disable'); C.adb('shell', 'svc', 'data', 'disable'); time.sleep(6)
    ping = (C.adb('shell', 'ping', '-c', '1', '-W', '2', '8.8.8.8') or '').strip().splitlines()
    print('INFO offline: wifi and mobile data off; ping: ' + (ping[-1] if ping else 'no answer')[:140], flush=True)
    gone = not any(' 0% packet loss' in l for l in ping)
    orig('offline-network-off', gone, 'the emulator has no way out' if gone else 'the network is still up: the offline checks below prove nothing')
    OFFLINE = True
    V.check = lambda name, ok=None, note='': orig('offline-' + name, ok, note)
    try:
        C.launch()
        first = C.capture(2)
        print('INFO offline first screen: ' + ' | '.join(t for t in first.all_texts if len(t.strip()) > 2)[:900], flush=True)
        sun_3d()
        # What else is on a stop page and the trip page without a signal (read by a person, not judged here)
        seen, _ = V.texts_all(3)
        print('INFO offline stop page end: ' + ' | '.join(t for t in seen if len(t) > 3)[-1500:], flush=True)
        V.back(); time.sleep(2)
        top = C.capture(2)
        print('INFO offline trip page: ' + ' | '.join(t for t in top.all_texts if len(t.strip()) > 2)[:1800], flush=True)
        stops_page(fresh=False)
        C.launch(); emily_3d()
    finally:
        V.check = orig; OFFLINE = False
        C.adb('shell', 'svc', 'wifi', 'enable'); C.adb('shell', 'svc', 'data', 'enable'); time.sleep(10)


def emily_3d():
    """Emily's Pond Levee close-up box with water (22 Nov 2026, Phil: "I just don't see any water ... can't tell if I'm close
    or not to that s curve"): Teton Live Day 2 (17 Nov) -> Emily's Pond Levee -> Sun & Moon -> 3D draws, and the close-up
    box (10 m heights, water from the summer photo, no trees or buildings) comes in as the foreground."""
    if open_live() is None:
        return
    # 23 Nov 2026: the practice round rolls every week, so the day is looked up, not hard-coded ('Nov 17' was Day 2 of the
    # 16-22 Nov round)
    row = re.compile(r"^\d{1,2}:\d{2} [AP]M .*Emily.s Pond")
    stop = open_stop_on_days(row, 'em3d', name="Emily")
    V.check('em3d-day', stop is not None, 'a day holding Emily\'s Pond Levee')
    V.check('em3d-stop', stop is not None, (stop or "no Emily's Pond Levee row on Day 2")[:80])
    if stop is None:
        return
    time.sleep(4)
    st = scroll_find('SUN & MOON', 14)
    V.check('em3d-section', st is not None, 'Sun & Moon section')
    if st is None:
        return
    H = 2400
    def text_y(sc, needle):
        for nd in (sc.root.iter('node') if sc.root is not None else []):
            t = (nd.get('text') or nd.get('content-desc') or '')
            if nd.get('package') == V.PKG and needle.lower() in t.lower():
                x1, y1, x2, y2 = C.bounds(nd); return (y1 + y2) // 2
        return None
    for _ in range(5):
        y = text_y(st, 'SUN & MOON')
        if y is None or 0.22 * H <= y <= 0.45 * H:
            break
        dd = max(-600, min(600, int(y - 0.33 * H)))
        C.adb('shell', 'input', 'swipe', '540', str(int(0.6 * H)), '540', str(int(0.6 * H) - dd), '600')
        st = C.capture(1.2)
    V.tap_text(st, '3D', exact=True)   # 3D is the default tab; the tap does nothing then
    f0 = scroll_find('Open the 3D view full screen', 8)
    if f0 is not None:
        mid_screen(f0, 'Open the 3D view full screen')
    t0 = time.time(); ok = False; c = C.capture(2)
    for _ in range(40):
        if V.has(c, 'Looking '):
            ok = True; break
        c = C.capture(3)
    V.check('em3d-ready', ok, f'drawn {time.time() - t0:.0f} s after the tab tap' if ok else 'no caption')
    if not ok:
        print('INFO em3d on screen: ' + ' | '.join(x for x in c.all_texts if len(x.strip()) > 2)[:1500], flush=True); return
    fg_label = 'Foreground (trees and buildings near you)'
    lab = None; t1 = time.time()
    for _ in range(60):
        c = C.capture(2)
        lab = next((x['label'] for x in c.clickables if fg_label in x['label']), None)
        if lab is None or ', showing' in lab or V.has(c, "foreground didn't load") or V.has(c, 'foreground was too heavy'):
            break
        time.sleep(2)
    V.check('em3d-fg-in', lab is not None and ', showing' in lab, f'{(lab or "no Foreground button")[:80]} after {time.time() - t1:.0f} s')
    time.sleep(4)
    c = C.capture(1)
    alive = V.has(c, 'Looking ')
    V.check('em3d-view-alive', alive, 'view still drawn 4 s after the close-up came in')
    print('INFO em3d texts: ' + ' | '.join(x for x in c.all_texts if len(x.strip()) > 2)[:1200], flush=True)


def yose_3d():
    """Yosemite 3D look (14 Dec 2026, branch claude/yose3d-look): Yosemite Winter 2027 -> Tunnel View -> Sun & Moon -> 3D
    draws with the new valley range box, the snow look starts on 'Typical early March' (unless a choice is saved on the
    phone: a fresh emulator has none), the foreground comes in and the view stays alive."""
    s = V.home()
    if not V.has(s, 'Yosemite Winter 2027'):
        V.find_scroll('Yosemite Winter 2027', 10)
    s = C.capture(1)
    ok = V.tap_text(s, 'Yosemite Winter 2027')
    p = C.capture(6)
    V.check('yo3d-trip', bool(ok) and V.has(p, 'DAY '), 'Yosemite Winter 2027 open')
    if not ok:
        return
    stop = open_stop_card('Tunnel View', 'yo3d')
    V.check('yo3d-stop', stop is not None, (stop or 'no Tunnel View card')[:80])
    if stop is None:
        return
    time.sleep(4)
    st = scroll_find('SUN & MOON', 14)
    V.check('yo3d-section', st is not None, 'Sun & Moon section')
    if st is None:
        return
    H = 2400
    def text_y(sc, needle):
        for nd in (sc.root.iter('node') if sc.root is not None else []):
            t = (nd.get('text') or nd.get('content-desc') or '')
            if nd.get('package') == V.PKG and needle.lower() in t.lower():
                x1, y1, x2, y2 = C.bounds(nd); return (y1 + y2) // 2
        return None
    for _ in range(5):
        y = text_y(st, 'SUN & MOON')
        if y is None or 0.22 * H <= y <= 0.45 * H:
            break
        dd = max(-600, min(600, int(y - 0.33 * H)))
        C.adb('shell', 'input', 'swipe', '540', str(int(0.6 * H)), '540', str(int(0.6 * H) - dd), '600')
        st = C.capture(1.2)
    V.tap_text(st, '3D', exact=True)
    f0 = scroll_find('Open the 3D view full screen', 8)
    if f0 is not None:
        mid_screen(f0, 'Open the 3D view full screen')
    t0 = time.time(); ok = False; c = C.capture(2)
    for _ in range(40):
        if V.has(c, 'Looking '):
            ok = True; break
        c = C.capture(3)
    V.check('yo3d-ready', ok, f'drawn {time.time() - t0:.0f} s after the tab tap' if ok else 'no caption')
    if not ok:
        print('INFO yo3d on screen: ' + ' | '.join(x for x in c.all_texts if len(x.strip()) > 2)[:1500], flush=True); return
    look = next((x['label'] for x in c.clickables if x['label'].startswith('Snow look:')), None)
    V.check('yo3d-snow-typical', look is not None and 'Typical' in look, (look or 'no Snow look button')[:80])
    fg_label = 'Foreground (trees and buildings near you)'
    lab = None; t1 = time.time()
    for _ in range(60):
        c = C.capture(2)
        lab = next((x['label'] for x in c.clickables if fg_label in x['label']), None)
        if lab is None or ', showing' in lab or V.has(c, "foreground didn't load") or V.has(c, 'foreground was too heavy'):
            break
        time.sleep(2)
    V.check('yo3d-fg-in', lab is not None and ', showing' in lab, f'{(lab or "no Foreground button")[:80]} after {time.time() - t1:.0f} s')
    time.sleep(4)
    c = C.capture(1)
    V.check('yo3d-view-alive', V.has(c, 'Looking '), 'view still drawn 4 s after the foreground came in')
    print('INFO yo3d texts: ' + ' | '.join(x for x in c.all_texts if len(x.strip()) > 2)[:1200], flush=True)


TRIP_YOSEMITE = 'Yosemite Winter 2027'


def snow_look(tag='snow-look'):
    """Snow look (9 Dec 2026, branch claude/snow-looks): Yosemite Winter 2027 -> Tunnel View -> Sun & Moon -> 3D. Its boxes
    carry 2+ ground colours (color_alts): the "Snow look: <label> (<when>)" button is there; a tap changes its label and
    swaps the colour in the page that is up (no restart: the foreground stays 'showing', the view stays drawn); then it is
    tapped round to the look it started on, so the next run starts the same. Checks snow-look-* (offline-snow-look-*)."""
    s = V.home()
    if not (V.find_scroll(TRIP_YOSEMITE, exact=True) or V.find_scroll(TRIP_YOSEMITE)):
        V.check(f'{tag}-trip', False, 'no Yosemite Winter 2027 row: ' + ' | '.join(C.capture(0.5).all_texts)[:200]); return
    p = C.capture(5)
    V.check(f'{tag}-trip', V.has(p, 'DAY ') or any(c['label'].lower().startswith('stops: all') for c in p.clickables), 'Yosemite trip open')
    stop = open_stop_card('Tunnel View', tag)
    V.check(f'{tag}-stop', stop is not None, (stop or 'no Tunnel View card')[:80])
    if stop is None:
        return
    time.sleep(4)
    st = scroll_find('SUN & MOON', 14)
    V.check(f'{tag}-section', st is not None, 'Sun & Moon section')
    if st is None:
        return
    st = section_to(st, lo=0.22, hi=0.45)
    V.tap_text(st, '3D', exact=True)   # 3D is the default tab; the tap does nothing then
    f0 = scroll_find('Open the 3D view full screen', 8)
    if f0 is not None:
        mid_screen(f0, 'Open the 3D view full screen')
    t0 = time.time(); ok = False; c = C.capture(2)
    for _ in range(40):
        if V.has(c, 'Looking '):
            ok = True; break
        c = C.capture(3)
    V.check(f'{tag}-ready', ok, f'drawn {time.time() - t0:.0f} s after the tab tap' if ok else 'no caption')
    if not ok:
        print(f'INFO {tag} on screen: ' + ' | '.join(x for x in c.all_texts if len(x.strip()) > 2)[:1500], flush=True); return
    # the foreground first (the colour files are part of it): the swap is then made in the page that is up
    fg_label = 'Foreground (trees and buildings near you)'
    fg = None; t1 = time.time()
    for _ in range(60):
        c = C.capture(2)
        fg = next((x['label'] for x in c.clickables if fg_label in x['label']), None)
        if fg is None or ', showing' in fg or V.has(c, "foreground didn't load") or V.has(c, 'foreground was too heavy'):
            break
        time.sleep(2)
    print(f'INFO {tag} foreground: {(fg or "no Foreground button")[:90]} after {time.time() - t1:.0f} s', flush=True)
    def look_btn(st):
        return next((x for x in st.clickables if x['label'].startswith('Snow look:')), None)
    def say(b):
        return b['label'].split(' | ')[0] if b else None
    b0 = look_btn(c)
    V.check(f'{tag}-button', b0 is not None, say(b0) or ('buttons: ' + ' | '.join(x['label'][:24] for x in c.clickables)[:500]))
    if b0 is None:
        return
    first = say(b0)
    C.tap(b0['xy']); time.sleep(2.5)
    c = C.capture(1); b1 = look_btn(c)
    if b1 is not None and say(b1) == first:   # (the label follows the panel's state: give it a moment)
        time.sleep(3); c = C.capture(1); b1 = look_btn(c)
    V.check(f'{tag}-changed', b1 is not None and say(b1) != first, f'{first} -> {say(b1)}')
    note = next((t for t in c.all_texts if "isn't on this phone yet" in t), None)
    if note:
        print(f'INFO {tag}: {note}', flush=True)
    fg2 = next((x['label'] for x in c.clickables if fg_label in x['label']), None)
    if fg and ', showing' in fg:   # in place: the foreground was not thrown away and rebuilt
        V.check(f'{tag}-no-restart', fg2 is not None and ', showing' in fg2, (fg2 or 'no Foreground button')[:90])
    time.sleep(5)
    c = C.capture(1)
    V.check(f'{tag}-view-alive', V.has(c, 'Looking ') and C.app_alive(), 'view still drawn 5 s after the new look')
    V.show(f'{tag}-after', c)
    print(f'INFO {tag} texts: ' + ' | '.join(x for x in c.all_texts if len(x.strip()) > 2)[:1000], flush=True)
    # round to the look it started on (2 or 3 looks): at most 4 more taps
    for _ in range(4):
        b = look_btn(c)
        if b is None or say(b) == first:
            break
        C.tap(b['xy']); time.sleep(3); c = C.capture(1)
    V.check(f'{tag}-back', say(look_btn(c)) == first, f'back on {say(look_btn(c))}')
    V.check(f'{tag}-alive', C.app_alive())
    V.back(); time.sleep(2)


def offline_snow_look():
    """The snow look with no signal: every look's colour file was saved with the trip (saveTripTerrain), so the button
    still changes the look. Network off, fresh start; checks offline-snow-look-*."""
    global OFFLINE
    orig = V.check
    C.adb('shell', 'svc', 'wifi', 'disable'); C.adb('shell', 'svc', 'data', 'disable'); time.sleep(6)
    OFFLINE = True
    V.check = lambda name, ok=None, note='': orig('offline-' + name, ok, note)
    try:
        C.launch()
        snow_look()
    finally:
        V.check = orig; OFFLINE = False
        C.adb('shell', 'svc', 'wifi', 'enable'); C.adb('shell', 'svc', 'data', 'enable'); time.sleep(10)


# ---- Yosemite 3D tour (Y14, 17 Dec 2026: Phil asked for a full emulator pass of the Yosemite 3D, online and offline) ----
# On the real Yosemite trip and its practice copy: seven stops' Sun & Moon -> 3D (draw time, foreground or its fallback line,
# snow-look button round, first / last light chips, the saved-for-this-trip line, full screen open + close, cut-off check),
# then the same with the network off from a fresh start. Pictures go to e2e_shots under run '<run id>-yo' (offline ones are
# kept on the runner and sent once the network is back). Check names: yo3d-<trip>-<stop>-<what> (offline-yo3d-... offline).
YO_STOPS = (('Tunnel View', 'tunnel'), ('Valley View', 'valleyview'), ('Sentinel Bridge', 'sentinel'),
            ('Lower Yosemite Fall', 'loweryf'), ('Turtleback Dome', 'turtleback'), ('Half Dome Overlook', 'halfdome'),
            ('Bridalveil Fall', 'bridalveil'))
YO_PENDING = []   # (tag, png name) of pictures taken with no signal
YO_N = [0]


def yo_shot(tag, s=None):
    """Screen texts into the log and a small JPEG into e2e_shots ('<run id>-yo'); offline the picture waits for the network."""
    s = s if s is not None else C.capture(1)
    YO_N[0] += 1
    ts = [t for t in s.all_texts if t.strip()]
    print(f'TEXT [yo-{YO_N[0]:02d}-{tag}] ' + ' ¦ '.join(t.replace("\n", " ")[:100] for t in ts[:80]), flush=True)
    try:
        name = C.screenshot(f'yo-{YO_N[0]:02d}-{tag}')
    except Exception as e:
        print(f'INFO yo shot {tag}: no screenshot ({e!r})', flush=True); return s
    if OFFLINE:
        YO_PENDING.append((YO_N[0], tag, name))
    else:
        yo_send(YO_N[0], tag, name)
    return s


def yo_send(n, tag, name):
    import base64, io
    if os.environ.get('YO_SEND', '1') == '0':   # freeze matrix: 6 machines would collide on (run, seq) and eat the daily cap
        return
    try:
        from PIL import Image
        im = Image.open(os.path.join(os.environ.get('OUT', 'out'), 'shots', name + '.png')).convert('RGB')
        im.thumbnail((720, 1600))
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=62)
        R.rpc('e2e_shot', {'p_run': os.environ.get('GITHUB_RUN_ID', 'local') + '-yo', 'p_seq': n, 'p_tag': tag[:70],
                           'p_jpeg': base64.b64encode(buf.getvalue()).decode()})
    except Exception as e:
        print(f'INFO yo shot {tag}: not saved ({e!r})', flush=True)


def yo_mem():
    """The app's and the web view's memory (Total PSS lines of dumpsys meminfo), for the log."""
    try:
        out = C.adb('shell', 'dumpsys', 'meminfo', timeout=90) or ''
    except Exception as e:
        return f'no meminfo ({e!r})'
    seen, keep = set(), []
    for l in out.splitlines():
        l = l.strip()
        if 'K:' in l and ('philmframe' in l or 'sandboxed_process' in l or 'webview' in l.lower()):
            key = l.split('(')[0]
            if key not in seen:
                seen.add(key); keep.append(l[:110])
    return ' ; '.join(keep[:5]) or 'no app lines'


def yo_open_trip(which):
    """which 'real' = Yosemite Winter 2027 from the trips list; 'copy' = its practice copy under Training trips."""
    for attempt in range(2):
        s = V.home()
        if which == 'real':
            ok = V.find_scroll(TRIP_YOSEMITE, exact=True) or V.find_scroll(TRIP_YOSEMITE)
        else:
            ok = False
            if V.has(s, 'Training trips') or V.find_scroll('Training trips'):
                s = C.capture(1)
                if V.has(s, 'Training trips'):
                    V.tap_text(s, 'Training trips')
                t = C.capture(3)
                ok = V.tap_text(t, 'Yosemite') or V.find_scroll('Yosemite')
        if ok:
            p = C.capture(5)
            if V.has(p, 'DAY ') or any(c['label'].lower().startswith('stops: all') for c in p.clickables):
                return True
        if attempt == 0:
            print(f'INFO yo3d {which}: trip not open, fresh app, once more: ' + ' | '.join(C.capture(0.5).all_texts)[:300], flush=True)
            try:
                C.launch()
            except Exception as e:
                print(f'INFO yo3d relaunch failed: {e!r}', flush=True)
    return False


def yo_stop(which, name, slug):
    """One stop's 3D pass. Returns True when the 3D view drew."""
    tag = f'yo3d-{which}-{slug}'
    stop = open_stop_card(name, tag)
    if stop is None:   # the trip page was not ready (no Stops tab): fresh app, trip again, once
        print(f'INFO {tag}: no card, reopening the trip once', flush=True)
        try:
            C.launch()
        except Exception as e:
            print(f'INFO {tag} relaunch failed: {e!r}', flush=True)
        if yo_open_trip(which):
            time.sleep(3); stop = open_stop_card(name, tag)
    V.check(f'{tag}-stop', stop is not None, (stop or f'no {name} card')[:80])
    if stop is None:
        return False
    time.sleep(4)
    st = scroll_find('SUN & MOON', 14)
    V.check(f'{tag}-section', st is not None, 'Sun & Moon section')
    if st is None:
        yo_shot(f'{which}-{slug}-nosection'); return False
    st = section_to(st, lo=0.22, hi=0.45)
    V.tap_text(st, '3D', exact=True)   # 3D is the default tab: the tap does nothing then
    f0 = scroll_find('Open the 3D view full screen', 8)
    if f0 is not None:
        mid_screen(f0, 'Open the 3D view full screen')
    t0 = time.time(); ok = False; why = ''; c = C.capture(2)
    for _ in range(45):
        if V.has(c, 'Looking '):
            ok = True; break
        bad = [x for x in ("couldn't start", 'too old', "Couldn't get the terrain", 'No 3D terrain', 'outside the 3D terrain') if V.has(c, x)]
        if bad:
            why = bad[0]; break
        c = C.capture(3)
    took = time.time() - t0
    V.check(f'{tag}-ready', ok, f'drawn {took:.0f} s after the tab tap' if ok else (why or f'no caption after {took:.0f} s'))
    print(f'INFO yo3d time {which} {slug}: drawn={ok} {took:.0f} s; mem {yo_mem()}', flush=True)
    if not ok:
        yo_shot(f'{which}-{slug}-notdrawn', c)
        for line in [l for l in C.adb('logcat', '-d', '-t', '4000', timeout=90).splitlines() if 'chromium' in l and ('ERROR' in l or 'CONSOLE' in l or 'Renderer' in l)][-12:]:
            print(f'INFO yo3d web {slug} ' + line[:260], flush=True)
        return False
    # foreground: in, or the fallback line
    fg_label = 'Foreground (trees and buildings near you)'
    fg = None; t1 = time.time()
    while time.time() - t1 < 150:
        c = C.capture(2)
        fg = next((x['label'] for x in c.clickables if fg_label in x['label']), None)
        if fg is None or ', showing' in fg or V.has(c, "foreground didn't load") or V.has(c, 'foreground was too heavy'):
            break
        time.sleep(2)
    tfg = time.time() - t1
    if fg is None:
        V.check(f'{tag}-fg', None, 'no Foreground button (no close-up box here)')
    elif ', showing' in fg:
        V.check(f'{tag}-fg', True, f'foreground in {tfg:.0f} s after the plain view')
    elif V.has(c, "foreground didn't load") or V.has(c, 'foreground was too heavy'):
        V.check(f'{tag}-fg', None, f'fell back to the plain view after {tfg:.0f} s and said so')
    else:
        V.check(f'{tag}-fg', False, f'{fg[:80]} after {tfg:.0f} s, no fallback line')
    V.check(f'{tag}-alive-fg', V.has(c, 'Looking ') and C.app_alive(), 'view still drawn with the foreground')
    print(f'INFO yo3d fg {which} {slug}: {(fg or "-")[:90]} {tfg:.0f} s; mem {yo_mem()}', flush=True)
    yo_shot(f'{which}-{slug}-view', c)
    # snow look: every look once, back to the first
    def look_btn(st):
        return next((x for x in st.clickables if x['label'].startswith('Snow look:')), None)
    def say(b):
        return b['label'].split(' | ')[0] if b else None
    b0 = look_btn(c)
    V.check(f'{tag}-snow-button', b0 is not None, say(b0) or 'no Snow look button')
    if b0 is not None and os.environ.get('YO_SNOW', '1') == '0':   # freeze matrix (Y14): same taps as the old app
        print(f'INFO {tag}: snow taps skipped (YO_SNOW=0)', flush=True); b0 = None
    if b0 is not None:
        first = say(b0); looks = [first]; cur = c; lost = []
        def sun_y(st):
            return next((((C.bounds(nd)[1] + C.bounds(nd)[3]) // 2) for nd in (st.root.iter('node') if st.root is not None else [])
                         if nd.get('package') == V.PKG and (nd.get('text') or nd.get('content-desc') or '') == 'SUN & MOON'), None)
        for _ in range(4):
            b = look_btn(cur)
            if b is None:
                break
            y_before = sun_y(cur); b_y = b['xy'][1]
            C.tap(b['xy']); time.sleep(3); cur = C.capture(1)
            nb = look_btn(cur)
            if nb is not None and say(nb) == looks[-1]:
                time.sleep(3); cur = C.capture(1); nb = look_btn(cur)
            if nb is None:   # the button went: say how (a page restart, or the page moved) and wait for it in place
                t_l = time.time(); loading = any(k in t for t in cur.all_texts for k in ('Loading the terrain', 'Drawing the terrain', 'Finding the terrain'))
                print(f'INFO {tag} snow lost after {looks[-1]}: SUN & MOON y {y_before} -> {sun_y(cur)}, button was at y {b_y}, '
                      f'loading text {loading}, alive {C.app_alive()}; texts: ' + ' | '.join(x for x in cur.all_texts if len(x.strip()) > 2)[:700], flush=True)
                yo_shot(f'{which}-{slug}-snowlost', cur)
                while time.time() - t_l < 40 and nb is None:
                    time.sleep(3); cur = C.capture(1); nb = look_btn(cur)
                how = f'came back in place after {time.time() - t_l:.0f} s' if nb is not None else 'not back in place after 40 s'
                if nb is None:
                    cur = section_to(C.capture(1), lo=0.15, hi=0.35); nb = look_btn(cur)
                    if nb is None:
                        f_ = scroll_find('Snow look:', 4); cur = f_ or C.capture(1); nb = look_btn(cur)
                    how += '; ' + ('found again after scrolling' if nb is not None else 'not found by scrolling either')
                lost.append(f'{looks[-1].replace("Snow look: ", "")} tap: {how}')
                print(f'INFO {tag} snow lost: {how}; now {say(nb)}; Looking on screen {V.has(cur, "Looking ")}', flush=True)
            if nb is None or say(nb) == first:
                break
            looks.append(say(nb))
            if len(looks) == 2:
                yo_shot(f'{which}-{slug}-look2', cur)
        V.check(f'{tag}-snow-cycle', len(looks) >= 2, (' -> '.join(x.replace('Snow look: ', '') for x in looks) + (' | lost: ' + '; '.join(lost) if lost else ''))[:300])
        V.check(f'{tag}-snow-in-place', not lost, 'button and view stayed on every tap' if not lost else '; '.join(lost)[:200])
        V.check(f'{tag}-snow-back', say(look_btn(cur)) == first, f'back on {say(look_btn(cur))}')
        V.check(f'{tag}-snow-alive', V.has(cur, 'Looking ') and C.app_alive(), 'view still drawn after the looks')
        c = cur
    # full screen
    in_full = lambda s_: any('Close the 3D view' in x['label'] for x in s_.clickables)
    opened = False; g = c
    for k in range(3):
        f = C.capture(1)
        if not any('Open the 3D view full screen' in x['label'] for x in f.clickables):
            f = scroll_find('Open the 3D view full screen', 4) or f
            f = mid_screen(f, 'Open the 3D view full screen')
        if not V.tap_text(f, 'Open the 3D view full screen'):
            break
        for _ in range(8):
            g = C.capture(1.5)
            if in_full(g):
                opened = True; break
        if opened:
            break
    V.check(f'{tag}-full-open', opened, 'full screen with Close' if opened else 'full screen did not open')
    if opened:
        t2 = time.time(); drawn = False
        for _ in range(25):
            if V.has(g, 'Looking ') and not any(k in t for t in g.all_texts for k in ('Loading the terrain', 'Drawing the terrain', 'Finding the terrain')):
                drawn = True; break
            g = C.capture(3)
        V.check(f'{tag}-full-drawn', drawn, f'drawn (no loading line) within {time.time() - t2:.0f} s' if drawn else 'still loading / no caption after ~75 s')
        yo_shot(f'{which}-{slug}-full', g)
        cut_off(f'yo3d-{which}-{slug}-full', g)
        closed = V.tap_text(C.capture(1), 'Close the 3D view')
        time.sleep(2.5)
        back = C.capture(1)
        V.check(f'{tag}-full-close', closed and not in_full(back) and C.app_alive(), 'closed with Close' if closed else 'no Close button')
        if not closed:
            V.back(); time.sleep(2)
    # chips + saved line (the saved line sits behind About this view)
    after = list(C.capture(1).all_texts)
    sec = section_to(C.capture(1), lo=0.10, hi=0.30)
    if not any('About this view: sources' in x['label'] for x in sec.clickables):
        sec = scroll_find('About this view: sources', 6) or sec
    if V.tap_text(sec, 'About this view: sources'):
        time.sleep(1.5)
    else:
        print(f'INFO {tag}: no About link found', flush=True)
    seen, _ = V.texts_all(2)
    seen = list(seen) + after
    chips = [t for t in seen if t.startswith(('First sun on', 'Sun reaches you', 'You lose the sun', 'Last sun on'))]
    V.check(f'{tag}-moments', seen_has(seen, 'First sun on') and seen_has(seen, 'Last sun on'), ' | '.join(sorted(set(chips)))[:200] or 'no first / last light chips')
    line = next((x for x in seen if '3D terrain' in x), None)
    full = line is not None and 'saved for this trip' in line
    V.check(f'{tag}-saved-line', full if OFFLINE else line is not None, (line or 'no "3D terrain ... for this trip" line')[:120])
    V.check(f'{tag}-no-object-text', not seen_has(seen, '[object Object]') and not seen_has(seen, 'undefined'))
    V.check(f'{tag}-alive', C.app_alive())
    yo_shot(f'{which}-{slug}-end')
    return True


def yose3d_tour(which='real'):
    tag = f'yo3d-{which}'
    ok = yo_open_trip(which)
    V.check(f'{tag}-trip', ok, ('practice copy' if which == 'copy' else TRIP_YOSEMITE) + (' open' if ok else ' not open'))
    if not ok:
        return
    for name, slug in YO_STOPS:
        try:
            yo_stop(which, name, slug)
        except Exception as e:
            V.check(f'{tag}-{slug}-run', False, f'stopped: {e!r}'[:120])
        # back to the trip page (the Stops view); a fresh start + trip when the app is not on it
        V.back(); time.sleep(2)
        s = C.capture(1)
        if not (C.app_alive() and (V.has(s, 'DAY ') or any(c['label'].lower().startswith('stops: all') for c in s.clickables))):
            print(f'INFO {tag}: not on the trip page after {slug}: ' + ' | '.join(s.all_texts)[:200], flush=True)
            try:
                C.launch()
            except Exception as e:
                print(f'INFO {tag} relaunch failed: {e!r}', flush=True)
            if not yo_open_trip(which):
                V.check(f'{tag}-reopen', False, f'trip not open again after {slug}'); return


def yose3d_real():
    yose3d_tour('real')


def yose3d_copy():
    yose3d_tour('copy')


def _yo_offline(which):
    global OFFLINE
    orig = V.check
    V.net(False)
    ping = (C.adb('shell', 'ping', '-c', '1', '-W', '2', '8.8.8.8') or '').strip().splitlines()
    gone = not any(' 0% packet loss' in l for l in ping)
    orig(f'offline-yo3d-{which}-network-off', gone, 'no way out' if gone else 'network still up: the offline checks prove nothing')
    OFFLINE = True
    V.check = lambda name, ok=None, note='': orig('offline-' + name, ok, note)
    try:
        C.launch()
        yose3d_tour(which)
    finally:
        V.check = orig; OFFLINE = False
        V.net(True); time.sleep(6)
        for n, t, name in YO_PENDING:
            yo_send(n, 'offline-' + t, name)
        YO_PENDING.clear()


def offline_yose3d_real():
    _yo_offline('real')


def offline_yose3d_copy():
    _yo_offline('copy')


def faroes_3d():
    """Faroes foreground in the app (13 Nov 2026): on Faroes Live, today's first shot stop -> Sun & Moon -> 3D draws, the
    foreground (aerial photo colour, houses, water) comes in, and the Faroese agency's credit line shows."""
    s = V.home()
    if not V.has(s, 'Training trips') and not V.find_scroll('Training trips'):
        V.check('fo3d-trip', False, 'no Training trips row'); return
    s = C.capture(1)
    if V.has(s, 'Training trips'):
        V.tap_text(s, 'Training trips')
    t = C.capture(3)
    if not V.tap_text(t, 'Faroes Live'):
        V.check('fo3d-trip', False, 'no Faroes Live row'); return
    p = C.capture(6)
    V.check('fo3d-trip', V.has(p, 'DAY '), 'Faroes Live open')
    skip = ('Cottages', 'Sleep', 'Hotel', 'Depart', 'Check', 'Return', 'Airport', 'Ferry', 'Lunch', 'Dinner', 'Breakfast')
    row = re.compile(r'^\d{1,2}:\d{2} [AP]M (.+)')
    tried = set(); opened = None
    # today first, then the next days (14 Nov 2026: an arrival day has no shot stop, so the check never ran)
    for off in range(4):
      if opened is not None:
        break
      d = datetime.datetime.now(ZoneInfo('Atlantic/Faroe')) + datetime.timedelta(days=off)
      short = f"{d.strftime('%b')} {d.day}"
      p = C.capture(0.5)
      for _ in range(6):
        if R.tap_day(p, short):
            break
        C.adb('shell', 'input', 'swipe', '900', '700', '200', '700', '300'); p = C.capture(0.8)
      time.sleep(3)
      print(f'INFO fo3d day {short}', flush=True)
      for _ in range(3):
          s = C.capture(1.0); hit = None
          for _ in range(20):
              hit = next((c for c in s.clickables if row.match(c['label']) and not any(k in c['label'] for k in skip)
                          and row.match(c['label']).group(1)[:30] not in tried), None)
              if hit is not None and 0.30 * 2400 <= hit['xy'][1] <= 0.72 * 2400:
                  break
              C.adb('shell', 'input', 'swipe', '540', '1300', '540', '950', '500'); s = C.capture(1.2); hit = None
          if hit is None:
              break
          tried.add(row.match(hit['label']).group(1)[:30]); C.tap(hit['xy']); time.sleep(4)
          st = scroll_find('SUN & MOON', 14)
          if st is None:
              V.back(); time.sleep(2); continue
          # a stop with no shot (23 Nov 2026: 'Lunch — Sørvágur') has a Sun & Moon section but no 3D tab
          st2 = section_to(st, lo=0.18, hi=0.45)
          has3d = any(c['label'].split(' | ')[0].strip(', ') == '3D' for c in st2.clickables) or '3D' in st2.all_texts
          if not has3d and 'SUN & MOON' in st2.all_texts and any(t in st2.all_texts for t in ('Horizon', 'Overhead', 'Photo')):
              print(f"INFO fo3d {hit['label'][:40]!r}: no 3D tab (no shot), next stop", flush=True)
              V.back(); time.sleep(2); continue
          st = st2
          opened = hit['label'][:60]; break
    V.check('fo3d-stop', opened is not None, (opened or 'no shot stop with a Sun & Moon section today'))
    if opened is None:
        return
    H = 2400
    def text_y(st, needle):
        for nd in (st.root.iter('node') if st.root is not None else []):
            t = (nd.get('text') or nd.get('content-desc') or '')
            if nd.get('package') == V.PKG and needle.lower() in t.lower():
                x1, y1, x2, y2 = C.bounds(nd); return (y1 + y2) // 2
        return None
    for _ in range(5):
        y = text_y(st, 'SUN & MOON')
        if y is None or 0.22 * H <= y <= 0.45 * H:
            break
        dd = max(-600, min(600, int(y - 0.33 * H)))
        C.adb('shell', 'input', 'swipe', '540', str(int(0.6 * H)), '540', str(int(0.6 * H) - dd), '600')
        st = C.capture(1.2)
    V.check('fo3d-tab', V.tap_text(st, '3D', exact=True), 'tap the 3D tab')
    f0 = scroll_find('Open the 3D view full screen', 8)
    if f0 is not None:
        mid_screen(f0, 'Open the 3D view full screen')
    t0 = time.time(); ok = False; c = C.capture(2)
    for _ in range(40):
        if V.has(c, 'Looking '):
            ok = True; break
        c = C.capture(3)
    V.check('fo3d-ready', ok, f'drawn {time.time() - t0:.0f} s after the tab tap' if ok else 'no caption')
    if not ok:
        print('INFO fo3d on screen: ' + ' | '.join(x for x in c.all_texts if len(x.strip()) > 2)[:1500], flush=True); V.back(); return
    fg_label = 'Foreground (trees and buildings near you)'
    lab = None; t1 = time.time()
    for _ in range(60):
        c = C.capture(2)
        lab = next((x['label'] for x in c.clickables if fg_label in x['label']), None)
        if lab is None or ', showing' in lab or V.has(c, "foreground didn't load") or V.has(c, 'foreground was too heavy'):
            break
        time.sleep(2)
    V.check('fo3d-fg-in', lab is not None and ', showing' in lab, f'{(lab or "no Foreground button")[:80]} after {time.time() - t1:.0f} s')
    seen = []
    if V.find_scroll('About this view', 8):   # credits behind "About" since 13 Nov 2026
        time.sleep(1.5)
    else:
        print('INFO fo3d: no About this view link found after 8 scrolls', flush=True)
    for _ in range(3):
        seen += C.capture(1.2).all_texts
        C.adb('shell', 'input', 'swipe', '540', '1500', '540', '900', '500')
    V.check('fo3d-credit', seen_has(seen, 'Umhvørvisstovan'), 'Faroese agency credit line under the view')
    V.check('fo3d-alive', C.app_alive())
    print('INFO fo3d texts: ' + ' | '.join(x for x in seen if any(k in x for k in ('Looking', 'Foreground', 'Umhv', 'First sun', 'Smoothness', 'saved')))[:1200], flush=True)
    V.back(); time.sleep(2)


def move_photo_checks(d, tag):
    """"Move photo" on the see-through bar (Phil, 16 Nov 2026: zoom the photo to match the framing). On: the photo takes
    the touches (a drag over the picture must NOT turn the 3D view: same heading after), double tap = fit; off again.
    A real two-finger pinch can't be made with adb input, so only one-finger drag and the double tap are tried."""
    look = re.compile(r'Looking (\S+ \d+)°')
    def heading(st):
        return next((m.group(1) for t in st.all_texts for m in [look.search(t)] if m), None)
    def node(st):
        return next((n for n in (st.root.iter('node') if st.root is not None else [])
                     if n.get('package') == V.PKG and (n.get('content-desc') or '').startswith('Move photo')), None)
    n = node(d)
    V.check(f'{tag}-move-photo-btn', n is not None, 'Move photo toggle on the see-through bar')
    if n is None:
        print('INFO move photo: buttons ' + ' | '.join(c['label'][:30] for c in d.clickables)[:600], flush=True); return
    h0 = heading(d)
    x1, y1, x2, y2 = C.bounds(n); C.tap(((x1 + x2) // 2, (y1 + y2) // 2)); time.sleep(1.2)
    e = C.capture(1); n = node(e)
    on = n is not None and n.get('checked') == 'true'
    V.check(f'{tag}-move-photo-on', on, f'toggle on (checked {n.get("checked") if n is not None else None})')
    H = 2400
    # one finger over the picture (upper middle, clear of the buttons and the bar): moves the photo, not the view
    C.adb('shell', 'input', 'swipe', '300', str(int(0.30 * H)), '700', str(int(0.34 * H)), '400'); time.sleep(1.2)
    # double tap: back to fit
    C.adb('shell', 'input', 'tap', '540', str(int(0.30 * H))); time.sleep(0.12)
    C.adb('shell', 'input', 'tap', '540', str(int(0.30 * H))); time.sleep(1.2)
    f = C.capture(1); h1 = heading(f)
    V.show(f'{tag}-move-photo', f)
    V.check(f'{tag}-move-photo-drag', C.app_alive() and V.has(f, 'See-through amount') and h0 is not None and h1 == h0,
            f'after drag + double tap: bar still up, view heading {h0} -> {h1}')
    n = node(f)
    if n is not None:
        x1, y1, x2, y2 = C.bounds(n); C.tap(((x1 + x2) // 2, (y1 + y2) // 2)); time.sleep(1.2)
    g = C.capture(1); n = node(g)
    V.check(f'{tag}-move-photo-off', n is not None and n.get('checked') != 'true', 'toggle off again')
    cut_off(f'{tag}-move-photo', g)


def spot_open_3d_edit(final=True):
    """Your spot -> Open in 3D as an editing view (16 Nov 2026, branch claude/spot-open3d): the full screen has the stop's
    trip and stop, so walk mode, Save framing and the reference photo are there, and the photo card opens on the job's
    own photo. The job (T.A. Moulton Barn, 34a139a0) has no shot added: Save framing is tapped only to read its question
    ("added to this stop as a shot first") and CANCELLED; nothing is saved (fetchGuard would refuse it). Checks spot-3d-*."""
    def btn(st, label, exact=True):
        return next((c for c in st.clickables if ((c['label'].split(' | ')[0].strip().lower() == label.lower()) if exact else (label.lower() in c['label'].lower()))), None)
    t0 = time.time(); f = C.capture(1)
    while time.time() - t0 < 120 and btn(f, 'Walk mode: move your viewpoint') is None:
        time.sleep(4); f = C.capture(1)
    V.check('spot-3d-walk-btn', btn(f, 'Walk mode: move your viewpoint') is not None,
            f'walk button after {time.time() - t0:.0f} s' if btn(f, 'Walk mode: move your viewpoint') else 'no walk button in 120 s (view not drawn, or no trip / stop)')
    print('INFO spot-3d texts: ' + ' | '.join(t for t in f.all_texts if len(t.strip()) > 2)[:500], flush=True)
    H = 2400
    for _ in range(4):   # the framing row may sit below the fold of the short area under the picture
        if btn(f, 'Save framing for this shot', exact=False) is not None:
            break
        C.adb('shell', 'input', 'swipe', '540', str(int(0.80 * H)), '540', str(int(0.70 * H)), '500'); f = C.capture(1.2)
    # only enabled buttons are listed as clickables, so being there = enabled
    V.check('spot-3d-save-framing', btn(f, 'Save framing for this shot', exact=False) is not None, 'Save framing button enabled')
    line = next((t for t in f.all_texts if t.startswith(('Framing: ', 'Not a shot yet', 'Not framed yet', 'Framed '))), None)
    print(f'INFO spot-3d framing line: {line!r}', flush=True)
    V.check('spot-3d-aim', btn(f, 'Aim at subject') is not None, 'Aim at subject button')
    # the stop's other stand spots as pins (17 Nov 2026: the screen never loaded the stop's shots until 774fdfc)
    pb = next((c for c in f.clickables if c['label'].startswith('Other stand spots')), None)
    V.check('spot-3d-pins', pb is not None, (pb['label'].split(' | ')[0] if pb else 'no Other stand spots button: the stop\'s shots were not loaded')[:70])
    cut_off('spot-3d-edit', f)
    in_full = lambda st: any(c['label'].split(' | ')[0] == 'Close the 3D view' for c in st.clickables)
    # Runs 4, 7 and 8 (1 Dec 2026) lost this tap; runs 3, 5 and 6 passed on the same app code. Each time the tap came while
    # the close-up was still loading ('Foreground ...: on, loading'): the emulator's software graphics were busy, screens
    # took ~8 s to read (pass: ~1 s) and the rows under the picture move as each part comes in. Wait for the close-up
    # (60 s at most), tap from a fresh screen, and tap again (3 at most) while no question came and full screen is up.
    t1 = time.time()
    while time.time() - t1 < 60 and any(c['label'].startswith('Foreground') and ', loading' in c['label'] for c in f.clickables):
        time.sleep(4); f = C.capture(1)
    fg = next((c['label'].split('.')[0] for c in f.clickables if c['label'].startswith('Foreground')), None)
    print(f'INFO spot-3d: close-up after {time.time() - t1:.0f} s: {fg!r}', flush=True)
    q, asked, taps, tapped = None, False, 0, False
    for taps in range(1, 4):
        f = C.capture(1)
        if not in_full(f):
            print(f'INFO spot-3d: full screen gone before Save framing tap {taps}', flush=True); break
        b = btn(f, 'Save framing for this shot', exact=False)
        if b is None:
            C.adb('shell', 'input', 'swipe', '540', str(int(0.80 * H)), '540', str(int(0.70 * H)), '500'); continue
        C.tap(b['xy']); tapped = True
        for _ in range(5):
            q = C.capture(1.2)
            if V.has(q, 'Save this framing?'):
                break
        asked = q is not None and V.has(q, 'Save this framing?')
        if asked or C.app_hung():
            break
        print(f'INFO spot-3d: no framing question after tap {taps}: ' + ' | '.join(t for t in (q.all_texts if q else []) if len(t) > 3)[:200], flush=True)
    if tapped:
        if not asked and C.app_hung():
            print('INFO spot-3d: no framing question and the app is not answering (emulator graphics)', flush=True)
            if not final:
                SPOT_HUNG[0] = True; return False
        V.check('spot-3d-save-asks', asked and V.has(q, 'added to this stop as a shot first') and V.has(q, 'practice'),
                (f'question says the shot is added first, real trip and practice copy (tap {taps})') if asked else f'no "Save this framing?" question after {taps} taps')
        if asked:
            print('INFO spot-3d framing question: ' + ' | '.join(t for t in q.all_texts if len(t) > 3)[:400], flush=True)
            # The 3D view keeps software graphics busy, and a tap can be lost (run 4, 1 Dec 2026: the question was still up
            # 3 s after Cancel; runs 1-3 passed on the same app code): tap Cancel again, up to 3 times, and say how many.
            cancelled, a, tries = False, q, 0
            for tries in range(1, 4):
                cancelled = V.tap_text(a, 'Cancel', exact=True) or cancelled
                time.sleep(2.5); a = C.capture(1.5)
                if not V.has(a, 'Save this framing?'):
                    break
            V.check('spot-3d-save-cancel', cancelled and not V.has(a, 'Save this framing?'),
                    f'cancelled, nothing saved ({tries} tap{"s" if tries > 1 else ""})' if cancelled and not V.has(a, 'Save this framing?')
                    else f'question still up after {tries} Cancel taps')
        elif q is not None and q.dialog:
            V.back(); time.sleep(1)   # some other dialog: never Back out of the full screen itself (run 8 did, so the photo
                                      # button check that follows found the Your spot screen)
    else:
        V.check('spot-3d-save-asks', False, 'no Save framing button to tap')
    # Reference photo: the button, the card on the job's photo (1 of n), see-through, close
    f = C.capture(1)
    if not in_full(f) and not C.app_hung():
        print('INFO spot-3d: full screen closed before the photo check: Open in 3D again', flush=True)
        if V.tap_text(f, 'Open in 3D', exact=True):
            t2 = time.time(); f = C.capture(2)
            while time.time() - t2 < 90 and btn(f, 'Walk mode: move your viewpoint') is None:
                time.sleep(4); f = C.capture(1)
    b = btn(f, 'Reference photo')
    if b is None and C.app_hung():
        print('INFO spot-3d: no photo button and the app is not answering (emulator graphics)', flush=True)
        if not final:
            SPOT_HUNG[0] = True; return False
    V.check('spot-3d-refphoto-btn', b is not None, 'photo button in the full screen' + ('' if b is not None or not final else ' (second try)'))
    if b is None:
        print('INFO spot-3d buttons: ' + ' | '.join(c['label'][:30] for c in f.clickables)[:600], flush=True); return True
    C.tap(b['xy'])
    d = C.capture(1.5)
    for _ in range(5):
        if V.has(d, 'See-through amount'): break
        d = C.capture(1.2)
    V.check('spot-3d-refphoto-see', V.has(d, 'See-through amount') and V.has(d, 'Looking '), "one tap: the job's photo see-through over the view")
    V.show('spot-3d-refphoto-see', d)
    cut_off('spot-3d-refphoto-see', d)
    move_photo_checks(d, 'spot-3d')
    V.tap_text(C.capture(1), 'Close see-through'); time.sleep(1.2)
    e = C.capture(1)
    V.check('spot-3d-refphoto-closed', btn(e, 'Close see-through', exact=False) is None and V.has(e, 'Looking ') and C.app_alive(), 'see-through closed, view still up')
    return True


def find_spot_sheet(w):
    """The Find your spot sheet (17 Nov 2026): optional pins before the search. Checks spot-sheet-*; leaves the sheet
    open for the caller's Skip."""
    V.check('spot-sheet', V.has(w, 'Find your spot') and V.has(w, 'WHERE YOU STOOD'), 'sheet with Where you stood / What you were aiming at')
    V.show('spot-sheet', w); cut_off('spot-sheet', w)
    chip = next((c for c in w.clickables if c['label'].startswith('Near ')), None)
    V.check('spot-sheet-chips', chip is not None, (chip['label'] if chip else "no 'Near <shot>' chips")[:60])
    if chip is not None:
        C.tap(chip['xy']); time.sleep(1.2); x = C.capture(1)
        V.check('spot-sheet-pin', V.has(x, 'Pin set'), 'a chip sets the pin (search within 300 m of it)')
        V.check('spot-sheet-find-btn', any(c['label'].startswith('Find with my pins') for c in x.clickables), 'Find with my pins button')
    x = C.capture(1)
    V.check('spot-sheet-aim', any(c['label'].startswith('Aiming at ') for c in x.clickables) or V.has(x, 'WHAT YOU WERE AIMING AT'), 'aiming-at part')
    m = next((c for c in x.clickables if c['label'].startswith('Set where you stood on the map')), None)
    if m is not None:
        C.tap(m['xy']); time.sleep(3); y = C.capture(1)
        V.check('spot-sheet-map', C.app_alive() and not V.has(y, 'WHERE YOU STOOD'), 'map picker opens')
        V.show('spot-sheet-map', y); C.adb('shell', 'input', 'keyevent', 'KEYCODE_BACK'); time.sleep(1.5)
        if not V.has(C.capture(1), 'Find your spot'):
            V.tap_text(C.capture(1), 'Back'); time.sleep(1)
    V.check('spot-sheet-skip', any(c['label'].startswith('Skip, search the whole area') for c in C.capture(1).clickables), 'Skip button')


SPOT_HUNG = [False]


def find_spot():
    """find_spot_once, and once more from a fresh app when the 3D edit view hung the app (Android's "isn't responding":
    the web view's GL draw on the emulator's software graphics, runs 4 and 7 of 1 Dec 2026, on old and new app code).
    The checks the hang stopped are only reported after the second try."""
    SPOT_HUNG[0] = False
    find_spot_once(final=False)
    if SPOT_HUNG[0]:
        print('INFO spot: the app stopped answering in the 3D view (emulator graphics): fresh app and the whole path again', flush=True)
        try:
            C.launch()
        except Exception as e:
            print(f'INFO spot relaunch failed: {e!r}', flush=True)
        SPOT_HUNG[0] = False
        find_spot_once(final=True)


def find_spot_once(final=True):
    """Find my spot (16 Nov 2026): the Find spot pill in the photo viewer, its progress card, and the Your spot screen
    for a job already done on Teton Live's T.A. Moulton Barn (job 34a139a0, photo 9ae511b2). Read only: a new request is
    answered by e2e/fetchGuard.ts with a made-up open job; Add as a shot is never pressed."""
    import json, urllib.request
    stop_id = 'ea39ff42-3f27-4838-b085-c288e475407c'
    try:
        req = urllib.request.Request(f'https://ohshrzlvvxyovcjmdajc.supabase.co/rest/v1/stops?id=eq.{stop_id}&select=time_label,days(date)',
                                     headers={'apikey': 'sb_publishable_T0_nU1MSX1HaW3EOVZ4y_Q_07yC-Jb2'})
        row = json.load(urllib.request.urlopen(req, timeout=30))[0]
        d = datetime.date.fromisoformat(row['days']['date'])
    except Exception as e:
        V.check('spot-day', False, f'could not read the stop day: {e!r}'[:120]); return
    if open_live() is None:
        return
    tab = f"{d.strftime('%b')} {d.day}"
    s = C.capture(1); hit = False
    tile_rx = re.compile(r'^Day \d+, \w{3} ' + re.escape(tab) + r'(,|$)')
    for _ in range(6):
        if V.tap_text(s, tab, exact=True):
            hit = True; break
        tile = next((c for c in s.clickables if tile_rx.match(c['label'])), None)
        if tile is not None:
            C.tap(tile['xy']); hit = True; break
        C.adb('shell', 'input', 'swipe', '900', '560', '300', '560', '300'); s = C.capture(0.8)
    V.check('spot-day-tab', hit, tab)
    if not hit: return
    time.sleep(3)
    rowre = re.compile(r'^\d{1,2}:\d{2} [AP]M .*T\.A\. Moulton Barn')
    s = C.capture(1.0); opened = False
    for _ in range(20):
        c = next((c for c in s.clickables if rowre.match(c['label'])), None)
        if c is not None and 0.30 * 1920 <= c['xy'][1] <= 0.72 * 1920:
            C.tap(c['xy']); opened = True; break
        if c is not None and c['xy'][1] < 0.30 * 1920:
            C.adb('shell', 'input', 'swipe', '540', '900', '540', '1200', '500')
        else:
            C.adb('shell', 'input', 'swipe', '540', '1300', '540', '950', '500')
        s = C.capture(1.2)
    V.check('spot-stop-open', opened, 'T.A. Moulton Barn from the day list')
    if not opened: return
    t = C.capture(4)
    if not V.tap_text(t, 'Open reference photos'):
        V.check('spot-viewer', False, 'no reference photo thumbnail'); return
    v = C.capture(3)
    def pill(st):
        return next((c['label'] for c in st.clickables if c['label'].split(' | ')[0].startswith(('Find spot', 'Your spot', 'Finding where'))), None)
    V.check('spot-pill', pill(v) is not None, (pill(v) or 'no Find spot pill in the viewer')[:80])
    V.show('spot-viewer', v)
    cut_off('spot-viewer', v)
    # Each photo of the stop in turn: a photo with no job gets a tap (progress card); then back to the done one.
    # Round 13 (run 15): a fresh phone remembers no jobs, so every photo's pill reads "Find spot", but most of this stop's
    # photos already have a finished job on the server (Phil's own searches): a tap on one opens its Your spot result at
    # once. That IS the finished-job path (spot-done-photo); the progress card needs a photo with no job, so the loop goes
    # on through the photos (Back from a result) until one shows the card. Only when every photo tried had a finished job is
    # the progress card not judged.
    done_photo, progress, results = False, False, 0
    for i in range(11):
        lab = pill(v) or ''
        print(f'INFO spot photo {i + 1}: pill {lab[:60]!r}', flush=True)
        if lab.startswith('Your spot'):
            done_photo = True
        if lab.startswith('Find spot: where') and progress is False:
            V.tap_text(v, 'Find spot: where was this taken')
            w = C.capture(2.5)
            if V.has(w, 'Find your spot'):   # the pin sheet comes first (17 Nov 2026); its checks once
                if not results:
                    find_spot_sheet(w)
                w = C.capture(1)
                V.tap_text(w, 'Skip, search the whole area'); w = C.capture(2.5)
            if V.has(w, 'Your spot result') or V.has(w, 'Find this spot again') or V.has(w, 'WITH YOUR LENSES'):
                results += 1; done_photo = True
                print(f'INFO spot photo {i + 1}: a finished job on the server: its result opened at once; back to the photos', flush=True)
                V.show(f'spot-done-direct-{results}', w)
                V.back(); time.sleep(2); v = C.capture(1.5)
                if pill(v) is None:   # not back in the viewer: once more
                    V.back(); time.sleep(1.5); v = C.capture(1.5)
                if pill(v) is None:
                    break
            else:
                progress = V.has(w, 'Finding where you stood') and V.has(w, 'You can leave')
                V.check('spot-progress', progress, 'Finding where you stood card with its bar')
                V.show('spot-progress', w)
                cut_off('spot-progress', w)
                if not progress:
                    progress = None   # judged (failed): no second card
        if done_photo and progress is not False:
            break
        C.adb('shell', 'input', 'swipe', '950', '1150', '120', '1150', '250'); v = C.capture(2.5)
    if progress is False:
        V.check('spot-progress', None if results else False,
                f'every photo tried ({results}) already has a finished job on the server: no photo without a job' if results else 'no photo without a job to tap')
    for _ in range(4):   # back toward the first photos until the done one shows
        if (pill(v) or '').startswith('Your spot'):
            done_photo = True; break
        C.adb('shell', 'input', 'swipe', '120', '1150', '950', '1150', '250'); v = C.capture(2.5)
    V.check('spot-done-photo', (pill(v) or '').startswith('Your spot'), 'the photo with a finished job shows Your spot')
    if not (pill(v) or '').startswith('Your spot'): return
    V.tap_text(v, 'Your spot: see where you stood')
    r = None
    for _ in range(10):
        r = C.capture(2)
        if V.has(r, 'WITH YOUR LENSES'): break
    ok = r is not None and V.has(r, 'Your spot') and V.has(r, 'EQUIVALENT') and V.has(r, 'WITH YOUR LENSES')
    V.check('spot-result', ok, 'Your spot screen with the 4x5 equivalent and the lens rows')
    V.show('spot-result', r)
    if not ok: return
    V.check('spot-confidence', V.has(r, 'CONFIDENCE') and (V.has(r, 'High') or V.has(r, 'Medium') or V.has(r, 'Low')), 'confidence tile')
    V.check('spot-best-fit', V.has(r, 'BEST FIT'), 'a lens row marked best fit')
    # Camera height and Your pin tiles (17 Nov 2026; the newest job on this photo was made with a pin on the stop)
    def tile(st, start):
        return next(((nd.get('content-desc') or nd.get('text') or '') for nd in (st.root.iter('node') if st is not None and st.root is not None else [])
                     if (nd.get('content-desc') or nd.get('text') or '').startswith(start)), None)
    th = tile(r, 'Camera height'); tp = tile(r, 'Your pin')
    if th is None or tp is None:
        C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1000', '400'); r2 = C.capture(1.2)
        th = th or tile(r2, 'Camera height'); tp = tp or tile(r2, 'Your pin')
        if (th is None or tp is None) and V.has(r2, 'CAMERA HEIGHT'): th = th or 'CAMERA HEIGHT (text)'
        if tp is None and V.has(r2, 'YOUR PIN'): tp = 'YOUR PIN (text)'
        V.show('spot-tiles', r2); scroll_top(2); r = C.capture(1)
    V.check('spot-height-tile', th is not None, (th or 'no Camera height tile')[:80])
    V.check('spot-pin-tile', tp is not None, (tp or 'no Your pin tile')[:80])
    cut_off('spot-result', r)
    # The 3D picture of the chosen lens: its caption says it has drawn.
    t0 = time.time(); drawn = False
    while time.time() - t0 < 90:
        x = scroll_find('Looking ', 3)
        if x is not None: drawn = True; break
        time.sleep(5)
    V.check('spot-3d-preview', drawn, f'3D view drawn in {time.time() - t0:.0f} s' if drawn else 'no "Looking ..." caption in 90 s')
    V.show('spot-3d-preview', C.capture(1))
    scroll_top(3)
    r = C.capture(1)
    if V.tap_text(r, '135 millimetre'):
        time.sleep(4); V.show('spot-lens-135', C.capture(1))
    scroll_top(3)
    V.check('spot-add-btn', V.has(C.capture(1), 'Add as a shot'), 'Add as a shot button (not pressed)')
    if V.tap_text(C.capture(1), 'Open in 3D', exact=True):
        f = C.capture(4)
        has_close = any(c['label'].split(' | ')[0] == 'Close the 3D view' for c in f.clickables)
        V.check('spot-open-3d', has_close, 'full-screen 3D with its Close button')
        V.show('spot-open-3d', f)
        if has_close:
            if not spot_open_3d_edit(final) and not final:
                return   # the app hung: find_spot starts again from a fresh app
            f = C.capture(1)
        cut_off('spot-open-3d', f)
        V.tap_text(f, 'Close the 3D view', exact=True); time.sleep(2)
    else:
        V.check('spot-open-3d', False, 'no Open in 3D button')
    V.show('spot-after-close', C.capture(1.5))
    print('INFO spot before back: ' + ' | '.join(l.strip() for l in (C.adb('shell', 'dumpsys', 'activity', 'activities') or '').splitlines() if 'mResumedActivity' in l or 'topResumedActivity' in l)[:400], flush=True)
    V.back(); time.sleep(2.5)
    ab = C.capture(1.0)
    print('INFO spot after back: ' + ' | '.join(t for t in ab.all_texts if len(t.strip()) > 1)[:400], flush=True)
    alive, focus = C.app_alive(), C.focus_pkg()
    # the window focus can read the launcher while a stray launcher window (its own "isn't responding" box) holds it;
    # what counts is that our app's stop page is what the screen shows (25 Nov 2026)
    ours = any(nd.get('package') == V.PKG for nd in (ab.root.iter('node') if ab.root is not None else []))
    V.check('spot-back', alive and (focus == V.PKG or ours), f'back from Your spot keeps the app open (alive {alive}, focus {focus}, our screen {ours})')


# ---- 23 Nov 2026: trail line, Find me (real GPS through the emulator) and the 3D framer's camera row -------------------
def open_stop_card(name, tag):
    """Trip page -> Stops tab (every place once) -> the card named name, tapped mid-screen. Returns its label or None."""
    s = C.capture(1.5)
    tab = next((c for c in s.clickables if c['label'].lower().startswith('stops: all')), None)
    if tab is None:
        day = next((c for c in s.clickables if re.match(r'day \d', c['label'].lower())), None)
        ty = str(day['xy'][1]) if day else '384'
        for _ in range(3):
            C.adb('shell', 'input', 'swipe', '150', ty, '1000', ty, '300'); s = C.capture(0.8)
            tab = next((c for c in s.clickables if c['label'].lower().startswith('stops: all')), None)
            if tab is not None:
                break
    if tab is None:
        print(f'INFO {tag}: no Stops tab', flush=True); return None
    C.tap(tab['xy']); v = C.capture(2.5)
    want = 'stop card: ' + name.lower()
    for _ in range(14):
        card = next((c for c in v.clickables if c['label'].lower().startswith(want)), None)
        if card is not None and 0.25 * 2400 <= card['xy'][1] <= 0.9 * 2400:   # the last row can't scroll higher
            C.tap(card['xy']); print(f'INFO {tag}: opened "{card["label"][:70]}" from the Stops view', flush=True)
            return card['label']
        if card is not None and card['xy'][1] < 0.25 * 2400:
            C.adb('shell', 'input', 'swipe', '540', '1000', '540', '1400', '500')
        else:
            C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1000', '500')
        v = C.capture(1.2)
    print(f'INFO {tag}: no "{name}" card; cards seen last: ' + ' ; '.join(c['label'][:40] for c in v.clickables if 'stop card' in c['label'].lower())[:600], flush=True)
    return None


def open_stop_on_days(row, tag, days=7, name=None):
    """On the open trip page, open a stop: from the Stops view when name is given, else (or when that fails) step through
    the day tabs from today and open the first timeline row matching row. Returns the label or None.
    (The practice trip rolls every week, so dates are never hard-coded.)"""
    if name:
        got = open_stop_card(name, tag)
        if got is not None:
            return got
        V.back(); time.sleep(1); open_live()
    d0 = datetime.datetime.now(ZoneInfo('America/Denver'))
    s = C.capture(1.0)
    for k in range(days):
        want = d0 + datetime.timedelta(days=k); short = f"{want.strftime('%b')} {want.day}"
        scroll_top(6); t = C.capture(1.0); hit = False
        for sw in ('left', 'left', 'left', 'right', 'right', 'right', 'right', 'right', 'right'):
            if R.tap_day(t, short):
                hit = True; break
            if sw == 'left':
                C.adb('shell', 'input', 'swipe', '900', '384', '300', '384', '300')
            else:
                C.adb('shell', 'input', 'swipe', '300', '384', '900', '384', '300')
            t = C.capture(0.8)
        if not hit:
            continue
        s = C.capture(3.0)
        # a quick look first: skip the slow row search on a day that does not hold the stop at all
        seen, _ = V.texts_all(4)
        if name and not any(name.lower() in x.lower() for x in seen):
            continue
        scroll_top(6); s = C.capture(1.0)
        lab = sun3d_find_row(s, row)
        if lab is not None:
            print(f'INFO {tag}: opened "{lab[:60]}" on {short}', flush=True)
            return lab
        if name:   # say what the page holds for that name, so a miss can be read from the log
            st = C.capture(1)
            print(f'INFO {tag} {short}: texts with "{name}": ' + ' ; '.join(t[:60] for t in seen if name.lower() in t.lower())[:400]
                  + ' | clickables: ' + ' ; '.join(c['label'][:60] for c in st.clickables if name.lower() in c['label'].lower())[:400], flush=True)
    return None


def section_to(st, needle='SUN & MOON', lo=0.18, hi=0.40):
    """Bring the Sun & Moon heading to the upper part of the screen, scrolling either way (heading is plain text)."""
    H = 2400
    for _ in range(8):
        y = next((((C.bounds(nd)[1] + C.bounds(nd)[3]) // 2) for nd in (st.root.iter('node') if st.root is not None else [])
                  if nd.get('package') == V.PKG and (nd.get('text') or nd.get('content-desc') or '') == needle), None)
        if y is not None and lo * H <= y <= hi * H:
            return st
        if y is None:
            C.adb('shell', 'input', 'swipe', '540', '900', '540', '1500', '500')   # above us: move the content down
        else:
            d = max(-700, min(700, int(y - 0.28 * H)))
            C.adb('shell', 'input', 'swipe', '540', str(int(0.6 * H)), '540', str(int(0.6 * H) - d), '600')
        st = C.capture(1.2)
    return st


def screen_rgba():
    """The screen as (w, h, bytes RGBA) from a raw screencap (no PNG decoding needed on the runner)."""
    raw = C.adb('exec-out', 'screencap', binary=True, timeout=60)
    if len(raw) < 16:
        return None
    import struct
    w, h = struct.unpack('<II', raw[:8])
    hdr = len(raw) - w * h * 4
    if hdr < 12 or hdr > 32:
        return None
    return w, h, raw[hdr:]


def count_colour(img, box, rgb, tol, skip=()):
    """Pixels inside box (x1, y1, x2, y2) within tol of rgb on every channel; boxes in skip are left out."""
    if img is None:
        return -1
    w, h, px = img
    x1, y1, x2, y2 = max(0, box[0]), max(0, box[1]), min(w, box[2]), min(h, box[3])
    try:
        import numpy as np
        a = np.frombuffer(px, dtype=np.uint8)[: w * h * 4].reshape(h, w, 4)[:, :, :3].astype(np.int16)
        m = (np.abs(a - np.array(rgb, dtype=np.int16)) <= tol).all(axis=2)
        keep = np.zeros((h, w), dtype=bool); keep[y1:y2, x1:x2] = True
        for a1, b1, c1, d1 in skip:
            keep[max(0, b1):max(0, d1), max(0, a1):max(0, c1)] = False
        return int((m & keep).sum())
    except ImportError:
        pass
    r0, g0, b0 = rgb; n = 0
    for y in range(y1, y2, 1):
        row = y * w * 4
        for x in range(x1, x2, 1):
            if any(a <= x < c and b <= y < d for a, b, c, d in skip):
                continue
            i = row + x * 4
            if abs(px[i] - r0) <= tol and abs(px[i + 1] - g0) <= tol and abs(px[i + 2] - b0) <= tol:
                n += 1
    return n


def node_box(st, start):
    for nd in (st.root.iter('node') if st is not None and st.root is not None else []):
        t = nd.get('content-desc') or nd.get('text') or ''
        if nd.get('package') == V.PKG and t.startswith(start):
            return C.bounds(nd), t
    return None, None


def btn_boxes(st, starts):
    out = []
    for nd in (st.root.iter('node') if st is not None and st.root is not None else []):
        t = nd.get('content-desc') or nd.get('text') or ''
        if nd.get('package') == V.PKG and t.startswith(starts):
            out.append(tuple(C.bounds(nd)))
    return out


PINK = (0xFF, 0x5F, 0xA2)
YELLOW = (0xFF, 0xD6, 0x0A)
# every route of the area in its own colour (trailRoutes.ts COLORS, by route name order)
# trail colours since 25 Nov 2026 (kept apart from the lens colours): white, sky, indigo, sand; white is not counted (snow)
TRAIL_COLOURS = {'sky': (0x80, 0xD8, 0xFF), 'indigo': (0x3F, 0x51, 0xB5), 'sand': (0xD7, 0xB9, 0x8E)}
OH_COVER = ('Finding the terrain', 'Getting the terrain', 'Drawing the terrain', 'Getting the HD picture', 'No 3D terrain',
            "Couldn't get the terrain", 'The 3D view stopped')


def overhead_look(st):
    """('3d' | 'sat' | None, cover text or None): which Overhead look is on screen, told by its compass button
    (3D: 'Picture faces the shot' / 'Tap to face the shot'; satellite: 'Map faces the shot' / 'Map is north up'),
    and the 3D panel's loading cover text while it is still coming up."""
    if st is None or st.root is None:
        return None, None
    labs = [c['label'].split(' | ')[0] for c in st.clickables]
    look = ('3d' if any(l.startswith(('Picture faces the shot', 'Tap to face the shot')) for l in labs)
            else 'sat' if any(l.startswith(('Map faces the shot', 'Map is north up')) for l in labs) else None)
    cover = next((t for t in st.all_texts if t.startswith(OH_COVER)), None)
    return look, cover


def overhead_box(st):
    """The overhead picture's box on screen: the web view node holding the compass button, else the 208 dp panel
    right above the 3D / Satellite look tabs. Returns (box, how)."""
    if st is None or st.root is None:
        return None, None
    comp = next((c['xy'] for c in st.clickables if c['label'].split(' | ')[0].startswith(('Picture faces the shot', 'Tap to face the shot'))), None)
    for nd in st.root.iter('node'):
        if 'WebView' in (nd.get('class') or ''):
            b = C.bounds(nd)
            if b[3] - b[1] >= 300 and (comp is None or (b[0] <= comp[0] <= b[2] and b[1] <= comp[1] <= b[3])):
                return tuple(b), 'web view node'
    lk = node_box(st, 'Overhead look: 3D')[0]
    if lk is not None:
        bottom = lk[1] - 4
        return (lk[0], bottom - 546, 1080 - lk[0], bottom), 'above the look tabs'
    return None, None
BLUE = (0x42, 0x85, 0xF4)
JENNY_FIX = [(-110.73292, 43.7135), (-110.73292, 43.7162)]   # on the Jenny Lake ski route, then ~300 m north


def geo(lng, lat, n=3):
    for _ in range(n):
        C.adb('emu', 'geo', 'fix', str(lng), str(lat)); time.sleep(1)


def cam_row_checks():
    """3D framer camera row (23 Nov 2026): 4x5 / 6x17 back / Fuji 6x9, then the lens tabs (none for the Fuji)."""
    def lab0(c): return c['label'].split(' | ')[0]
    def cam(st, say): return next((c for c in st.clickables if lab0(c) == say), None)
    def lenses(st): return [lab0(c) for c in st.clickables if re.match(r'^\d+ millimetre lens', lab0(c))]
    def caption(st): return next((t for t in st.all_texts if t.startswith('Looking ')), '')
    st = C.capture(1)
    have = [x for x in ('4 by 5 film', '6 by 17 back on the 4 by 5', 'Fuji 6 by 9, fixed 90 millimetre lens') if cam(st, x)]
    V.check('cam617-row', len(have) == 3, f'camera tabs {have}')
    if len(have) < 3:
        print('INFO cam617 clickables: ' + ' ; '.join(c['label'][:40] for c in st.clickables)[:1500], flush=True); return
    print(f'INFO cam617 before: caption "{caption(st)[:70]}" lenses {lenses(st)}', flush=True)
    C.tap(cam(st, '6 by 17 back on the 4 by 5')['xy']); time.sleep(2.5); st = C.capture(1)
    cap, ls = caption(st), lenses(st)
    V.check('cam617-caption', 'on 6×17' in cap, cap[:80] or 'no caption')
    V.check('cam617-lenses', len(ls) == 4 and all(x.endswith(' on 6 by 17') for x in ls), '; '.join(ls)[:160] or 'no lens tabs')
    V.show('cam617-617', st)
    C.tap(cam(st, 'Fuji 6 by 9, fixed 90 millimetre lens')['xy']); time.sleep(2.5); st = C.capture(1)
    cap, ls = caption(st), lenses(st)
    V.check('cam617-fuji-no-lens', not ls, 'lens tabs hidden' if not ls else 'still shown: ' + '; '.join(ls)[:120])
    V.check('cam617-fuji-caption', '90 mm on 6×9' in cap, cap[:80] or 'no caption')
    # 5x7 and 8x10 backs (21 Dec 2026): same four lenses, caption says the format
    for say, fmt, tag in (('5 by 7 back', '5×7', '57'), ('8 by 10 film', '8×10', '810')):
        b = cam(st, say)
        V.check(f'cam{tag}-tab', b is not None, f'"{say}" tab' if b else 'no tab')
        if b is None:
            continue
        C.tap(b['xy']); time.sleep(2.5); st = C.capture(1)
        cap, ls = caption(st), lenses(st)
        V.check(f'cam{tag}-caption', f'on {fmt}' in cap, cap[:80] or 'no caption')
        V.check(f'cam{tag}-lenses', len(ls) == 4 and all(x.endswith(f' on {say.replace(" back", "").replace(" film", "")}') for x in ls), '; '.join(ls)[:160] or 'no lens tabs')
        V.show(f'cam{tag}', st)
        # lens coverage (Phil's Fujinon image circles): 75 dark corners on both; 300 covers both
        for n, want in (('75', "doesn't cover"), ('300', None)):
            lb = next((c for c in st.clickables if lab0(c).startswith(f'{n} millimetre lens')), None)
            if lb is None:
                V.check(f'cam{tag}-cover-{n}', False, f'no {n} lens tab'); continue
            C.tap(lb['xy']); time.sleep(2.0); st = C.capture(1); cap = caption(st)
            ok = (want in cap) if want else ("doesn't cover" not in cap and 'edge of the lens' not in cap)
            V.check(f'cam{tag}-cover-{n}', ok, cap[:100] or 'no caption')
    # 4x10 (24 Dec 2026): a switch shown only while the 8x10 is chosen; half the sheet as its own frame, same four lenses
    SW = '4 by 10: half of the 8 by 10 sheet'
    sw = cam(st, SW)
    V.check('cam410-switch', sw is not None, 'shown with the 8x10 chosen' if sw else 'no 4x10 switch on the 8x10')
    if sw is not None:
        C.tap(sw['xy']); time.sleep(2.5); st = C.capture(1)
        cap, ls = caption(st), lenses(st)
        V.check('cam410-caption', 'on 4×10' in cap, cap[:80] or 'no caption')
        V.check('cam410-lenses', len(ls) == 4 and all(x.endswith(' on 4 by 10') for x in ls), '; '.join(ls)[:160] or 'no lens tabs')
        V.check('cam410-tabs-stay', cam(st, '8 by 10 film') is not None and cam(st, SW) is not None, 'the 8x10 tab and the switch are still there')
        V.show('cam410', st)
        sw = cam(st, SW)
        if sw is not None:
            C.tap(sw['xy']); time.sleep(2.5); st = C.capture(1)
            V.check('cam410-off', 'on 8×10' in caption(st), caption(st)[:80] or 'no caption')
    C.tap(cam(st, '4 by 5 film')['xy']); time.sleep(2.5); st = C.capture(1)
    V.check('cam410-hidden-4x5', cam(st, SW) is None, 'no 4x10 switch on the 4x5' if cam(st, SW) is None else 'the switch shows on the 4x5')
    cap, ls = caption(st), lenses(st)
    V.check('cam617-back-4x5', 'on 4×5' in cap and len(ls) == 4 and not any('6 by 17' in x for x in ls), f'{cap[:60]} / {"; ".join(ls)[:100]}')
    V.check('cam617-alive', C.app_alive() and V.has(st, 'Looking '), 'view still drawn')


def jenny_3d(denied=True):
    """Jenny Lake on Teton Live: 3D tab camera row (cam617-*), Overhead -> 3D look: Phil's ski route as a pink line
    (trail-*), Find me with real emulator GPS fixes (gps-*). Offline (offline_jenny) the same with no signal."""
    C.adb('shell', 'cmd', 'location', 'set-location-enabled', 'true')
    C.adb('shell', 'pm', 'grant', V.PKG, 'android.permission.ACCESS_FINE_LOCATION')
    C.adb('shell', 'pm', 'grant', V.PKG, 'android.permission.ACCESS_COARSE_LOCATION')
    geo(*JENNY_FIX[0])
    if open_live() is None:
        return
    row = re.compile(r'^\d{1,2}:\d{2} [AP]M .*(Jenny Lake)')
    lab = open_stop_on_days(row, 'jenny', name='Jenny Lake')
    V.check('jenny-stop', lab is not None, (lab or 'no Jenny Lake row in the next 7 days')[:80])
    if lab is None:
        return
    if not OFFLINE: JENNY_SEEN[0] = True
    time.sleep(4)
    st = scroll_find('SUN & MOON', 14)
    if st is None:
        V.check('jenny-section', False, 'no Sun & Moon section'); return
    st = section_to(st)
    if OFFLINE:   # offline only the overhead matters here (offline 3D is shard b's): one web view less on the emulator
        return jenny_overhead()
    V.tap_text(st, '3D', exact=True)   # 3D is the default tab
    f0 = scroll_find('Open the 3D view full screen', 8)
    if f0 is not None:
        mid_screen(f0, 'Open the 3D view full screen')
    t0 = time.time(); ok = False; c = C.capture(2)
    for _ in range(40):
        if V.has(c, 'Looking '):
            ok = True; break
        c = C.capture(3)
    V.check('jenny-3d-ready', ok, f'drawn {time.time() - t0:.0f} s after the tab' if ok else 'no caption')
    if ok and not OFFLINE:
        try:
            cam_row_checks()
        except Exception as e:
            V.check('cam617-run', False, f'stopped: {e!r}'[:120])
    jenny_overhead(denied)


def jenny_overhead(denied=False):
    """Jenny Lake's stop page, Sun & Moon on screen: Overhead -> 3D look, the routes' colours (trail-*), Find me (gps-*),
    then (denied) Find me with the permission taken away."""
    row = re.compile(r'^\d{1,2}:\d{2} [AP]M .*(Jenny Lake)')
    # Overhead tab, 3D look. The panel's own "Overhead 3D ready" label never shows in uiautomator dumps (23 Nov 2026 runs:
    # 246 s with the view drawn), so ready = our 3D compass button is on screen and the loading cover text is gone.
    st = section_to(C.capture(1), lo=0.15, hi=0.35)
    V.check('trail-overhead-tab', V.tap_text(st, 'Overhead', exact=True), 'tap the Overhead tab')
    t0 = time.time(); o = None; look = None; switched = False
    for _ in range(60):
        o = C.capture(2); look, cover = overhead_look(o)
        if look == 'sat' and not switched:   # the look choice is kept on the phone: go to 3D
            t3 = next((c for c in o.clickables if c['label'].split(' | ')[0].startswith('Overhead look: 3D')), None)
            if t3: C.tap(t3['xy']); switched = True
            continue
        if look == '3d' and cover is None:
            break
    ready = look == '3d' and cover is None
    V.check('trail-3d-ready', ready, f'3D overhead drawn (compass up, no cover) {time.time() - t0:.0f} s after the tab'
            + (' (switched from satellite)' if switched else '') if ready else f'look {look}, cover {cover!r} after {time.time() - t0:.0f} s')
    if not ready:
        print('INFO trail on screen: ' + ' | '.join(x for x in o.all_texts if len(x.strip()) > 2)[:1500], flush=True)
        print('INFO trail clickables: ' + ' ; '.join(c['label'][:40] for c in o.clickables)[:1500], flush=True); return
    # the whole overhead panel on screen, between the bars
    top, nav, W, H = bars(o)
    for _ in range(4):
        box, how = overhead_box(o)
        if box is None or (box[1] >= top + 10 and box[3] <= nav - 10):
            break
        mid = (box[1] + box[3]) // 2; d = max(-700, min(700, mid - (top + nav) // 2))
        C.adb('shell', 'input', 'swipe', '540', '1500', '540', str(1500 - d), '600'); o = C.capture(1.5)
    box, how = overhead_box(o)
    clip = (box[0], max(box[1], top), box[2], min(box[3], nav)) if box else None
    print(f'INFO trail panel {box} ({how}) clip {clip} bars top {top} nav {nav}', flush=True)
    skip = btn_boxes(o, ('Find me', 'Sun o', 'Cone and', 'Picture faces', 'Tap to face', 'Zoom', 'Open the overhead', 'Close the overhead'))
    def counts():
        img = screen_rgba()
        return {k: (count_colour(img, clip, rgb, 40, skip) if clip else -1) for k, rgb in TRAIL_COLOURS.items()}
    n = {}; t1 = time.time()
    for _ in range(8):   # the routes come from the server (or the phone's cache) a moment after the page is ready
        n = counts()
        if sum(v > 300 for v in n.values()) >= 2: break
        time.sleep(3)
    zoomed = False
    if sum(v > 300 for v in n.values()) < 2:   # a route may sit just outside the first frame
        zo = next((c for c in C.capture(0.5).clickables if c['label'].split(' | ')[0] == 'Zoom out'), None)
        if zo is not None:
            C.tap(zo['xy']); zoomed = True; time.sleep(4); n = counts()
    C.screenshot('trail-jenny')
    print('INFO trail colours: ' + ', '.join(f'{k} {v}' for k, v in n.items()) + (' (after one Zoom out)' if zoomed else ''), flush=True)
    got = [k for k, v in n.items() if v > 300]
    V.check('trail-colours', len(got) >= 2, f"route colours over 300 px: {got or 'none'} ({n}) {time.time() - t1:.0f} s after ready" + (' after one Zoom out' if zoomed else ''))
    # ---- Find me with real GPS fixes
    blue0 = count_colour(screen_rgba(), clip, BLUE, 30, skip) if clip else -1
    o = C.capture(1)
    me = next((c for c in o.clickables if c['label'].split(' | ')[0] == 'Find me: show where you are'), None)
    V.check('gps-button', me is not None, 'Find me button (off)' if me else 'no "Find me: show where you are" button')
    if me is None:
        return
    geo(*JENNY_FIX[0], n=2)
    for k in range(3):   # a tap can be lost to a system dialog on the busy emulator (23 Nov run: 'Process system isn't responding')
        C.tap(me['xy']); time.sleep(3)
        on0 = next((c['label'].split(' | ')[0] for c in C.capture(0.5).clickables if c['label'].startswith('Find me')), None)
        print(f'INFO gps Find me tap {k + 1}: button now {on0!r}', flush=True)
        if on0 is None or on0.startswith('Find me is on'): break
    def pill(st): return next((t for t in st.all_texts if t.startswith(('You · ', 'Finding you', 'Location is off'))), None)
    p = None; t2 = time.time()
    for k in range(20):
        if k % 3 == 0: geo(*JENNY_FIX[0], n=1)
        st = C.capture(1.5); p = pill(st)
        if p and p.startswith('You · ±') and ' to ' in p: break
    V.check('gps-pill', bool(p and re.match(r'^You · ±\d+ m · [\d.]+ (m|km) to ', p)), f'"{p}" {time.time() - t2:.0f} s after the tap')
    st = C.capture(1)
    on = next((c['label'].split(' | ')[0] for c in st.clickables if c['label'].startswith('Find me')), None)
    V.check('gps-button-on', bool(on and on.startswith('Find me is on')), on or 'button gone')
    time.sleep(2)
    skip2 = btn_boxes(st, ('Find me', 'Sun o', 'Cone and', 'Picture faces', 'Tap to face', 'Zoom', 'Open the overhead', 'Close the overhead'))
    blue = count_colour(screen_rgba(), clip, BLUE, 30, skip2) if clip else -1
    C.screenshot('gps-dot')
    V.check('gps-dot', blue > 300 and blue > blue0 + 200, f'{blue} blue pixels (#4285F4 +-30) with Find me on, {blue0} before')
    d1 = re.search(r'· ([\d.]+ (?:m|km)) to ', p or '')
    geo(*JENNY_FIX[1], n=3)
    p2 = None
    for k in range(15):
        if k % 3 == 0: geo(*JENNY_FIX[1], n=1)
        st = C.capture(1.5); p2 = pill(st)
        d2 = re.search(r'· ([\d.]+ (?:m|km)) to ', p2 or '')
        if d1 and d2 and d2.group(1) != d1.group(1): break
    d2 = re.search(r'· ([\d.]+ (?:m|km)) to ', p2 or '')
    V.check('gps-moved', bool(d1 and d2 and d1.group(1) != d2.group(1)), f'"{p}" -> "{p2}" after moving the fix ~300 m north')
    C.screenshot('gps-moved')
    st = C.capture(1)
    on = next((c for c in st.clickables if c['label'].startswith('Find me is on')), None)
    if on is not None:
        C.tap(on['xy']); time.sleep(2)
    st = C.capture(1.5)
    offl = next((c['label'].split(' | ')[0] for c in st.clickables if c['label'].startswith('Find me')), None)
    V.check('gps-off', pill(st) is None and offl == 'Find me: show where you are', f'pill {pill(st)!r}, button {offl!r}')
    V.check('gps-alive', C.app_alive())
    if not denied or OFFLINE:
        return
    # ---- denied: take the permission away (Android stops the app), come back, tap Find me, answer Don't allow
    C.adb('shell', 'pm', 'revoke', V.PKG, 'android.permission.ACCESS_FINE_LOCATION')
    C.adb('shell', 'pm', 'revoke', V.PKG, 'android.permission.ACCESS_COARSE_LOCATION')
    time.sleep(2)
    try:
        C.launch()
        if open_live() is None or open_stop_on_days(row, 'jenny-denied', name='Jenny Lake') is None:
            V.check('gps-denied', None, 'could not get back to Jenny Lake'); return
        time.sleep(4)
        st = scroll_find('SUN & MOON', 14)
        st = section_to(st or C.capture(1), lo=0.15, hi=0.35)
        V.tap_text(st, 'Overhead', exact=True)
        me = None
        for _ in range(30):
            o = C.capture(2)
            me = next((c for c in o.clickables if c['label'].split(' | ')[0] == 'Find me: show where you are'), None)
            if me: break
        if me is None:
            V.check('gps-denied', False, 'no Find me button'); return
        C.tap(me['xy']); said = None; answered = None
        for _ in range(12):
            time.sleep(1.5); root = C.dump()
            no = next((n for n in (root.iter('node') if root is not None else [])
                       if (n.get('text') or '').strip().lower() in ("don't allow", 'don’t allow', 'deny')), None)
            if no is not None:
                x1, y1, x2, y2 = C.bounds(no); C.tap(((x1 + x2) // 2, (y1 + y2) // 2)); answered = no.get('text'); time.sleep(2)
            st = C.capture(0.5); said = pill(st)
            if said and said.startswith('Location is off'): break
        V.check('gps-denied', said == 'Location is off for this app', f'pill "{said}" (system question answered: {answered})')
        C.screenshot('gps-denied')
    finally:
        C.adb('shell', 'pm', 'grant', V.PKG, 'android.permission.ACCESS_FINE_LOCATION')
        C.adb('shell', 'pm', 'grant', V.PKG, 'android.permission.ACCESS_COARSE_LOCATION')


JENNY_SEEN = [False]


def jenny_prep():
    """Online: open Jenny Lake, Overhead -> 3D look until drawn and the routes are in (so the trip, its terrain and the
    routes are saved on the phone for offline_jenny). Checks prep-*."""
    C.adb('shell', 'pm', 'grant', V.PKG, 'android.permission.ACCESS_FINE_LOCATION')
    if open_live() is None:
        return
    lab = open_stop_on_days(re.compile(r'^\d{1,2}:\d{2} [AP]M .*(Jenny Lake)'), 'jenny-prep', name='Jenny Lake')
    if lab is None:
        V.check('prep-jenny-stop', False, 'no Jenny Lake'); return
    time.sleep(4)
    st = section_to(scroll_find('SUN & MOON', 14) or C.capture(1), lo=0.15, hi=0.35)
    V.tap_text(st, 'Overhead', exact=True)
    t0 = time.time(); look = cover = None
    for _ in range(60):
        o = C.capture(2); look, cover = overhead_look(o)
        if look == 'sat':
            t3 = next((c for c in o.clickables if c['label'].split(' | ')[0].startswith('Overhead look: 3D')), None)
            if t3: C.tap(t3['xy'])
            continue
        if look == '3d' and cover is None: break
    V.check('prep-overhead', look == '3d' and cover is None, f'online overhead drawn {time.time() - t0:.0f} s after the tab (saves terrain and routes)')
    time.sleep(20)
    JENNY_SEEN[0] = True


def offline_jenny():
    """Find me and the trail line with no signal (GPS needs none; the route and the terrain are saved on the phone).
    Runs after jenny_3d on the same emulator, so the trip, its terrain and the Jenny Lake route are already saved.
    On its own emulator (shard f) an online visit to Jenny Lake's overhead comes first (jenny_prep)."""
    global OFFLINE
    orig = V.check
    if not JENNY_SEEN[0]:
        jenny_prep()
    C.adb('shell', 'svc', 'wifi', 'disable'); C.adb('shell', 'svc', 'data', 'disable'); time.sleep(6)
    ping = (C.adb('shell', 'ping', '-c', '1', '-W', '2', '8.8.8.8') or '').strip().splitlines()
    gone = not any(' 0% packet loss' in l for l in ping)
    orig('gps-offline-network-off', gone, 'the emulator has no way out' if gone else 'the network is still up')
    OFFLINE = True
    V.check = lambda name, ok=None, note='': orig('gps-offline-' + name, ok, note)
    try:
        C.launch()
        jenny_3d(denied=False)
    finally:
        V.check = orig; OFFLINE = False
        C.adb('shell', 'svc', 'wifi', 'enable'); C.adb('shell', 'svc', 'data', 'enable'); time.sleep(10)


TRIP_TETON, TRIP_FAROES = 'Grand Teton Winter 2026', 'Faroe Islands 2027'


def trip_rows_y(st):
    """{title: top y} of the trips list's title texts (exact text), for the two real trips."""
    out = {}
    for nd in (st.root.iter('node') if st is not None and st.root is not None else []):
        t = (nd.get('text') or '').strip()
        if nd.get('package') == V.PKG and t in (TRIP_TETON, TRIP_FAROES) and t not in out:
            out[t] = C.bounds(nd)[1]
    return out


def cold_first_frame(tag):
    """Force-stop, start, and read the trips list as soon as it can be read (no waiting, no pull to refresh).
    Returns (seconds after start, {title: y}, all titles in screen order) of the first read showing both trips."""
    C.adb('shell', 'am', 'force-stop', V.PKG); time.sleep(1)
    t0 = time.time()
    C.adb('shell', 'am', 'start', '-n', f'{V.PKG}/.MainActivity')
    reads = 0
    while time.time() - t0 < 40:
        root = C.dump(); reads += 1
        st = C.State(root)
        ys = trip_rows_y(st)
        if len(ys) == 2:
            order = [t for t in st.all_texts if t in (TRIP_TETON, TRIP_FAROES, 'Bethlehem Steel Stacks')]
            print(f'INFO {tag}: read {reads} at {time.time() - t0:.1f} s: {ys}, titles in order {order}', flush=True)
            return time.time() - t0, ys, order
        if ys:
            print(f'INFO {tag}: read {reads} at {time.time() - t0:.1f} s shows only {ys}', flush=True)
    return None, {}, []


def trip_order():
    """Trips list order on a cold start (Phil, 23 Nov 2026: the Faroes showed above the Tetons after an update): the saved
    list used to get the last trip opened appended at its end, and on the next start that list showed until the server's
    date-sorted one came. Open the Faroes, then the Tetons (the old code put the Tetons last), then cold-start and read the
    list at once: online (first read) and with no signal (the saved list only)."""
    s = V.home()
    opened = []
    for title in (TRIP_FAROES, TRIP_TETON):
        s = C.capture(1)
        if not V.tap_text(s, title, exact=True):
            V.find_scroll(title); s = C.capture(1)
            if not V.tap_text(s, title, exact=True):
                print(f'INFO triporder: no row {title!r}', flush=True); continue
        p = None
        for _ in range(8):
            p = C.capture(2)
            if V.has(p, 'DAY ') or V.has(p, 'Open the Planner'): break
        ok = p is not None and (V.has(p, 'DAY ') or V.has(p, 'Open the Planner'))
        if ok: opened.append(title)
        time.sleep(6)   # the trip is saved for offline as it loads
        V.back(); time.sleep(2)
    V.check('triporder-opened', len(opened) == 2, 'opened ' + ', '.join(opened) + ' (the Tetons last)')
    if not opened:
        return
    secs, ys, order = cold_first_frame('triporder online')
    V.check('triporder-first-frame', len(ys) == 2 and ys[TRIP_TETON] < ys[TRIP_FAROES],
            f'first read {secs:.1f} s after start: Tetons y {ys.get(TRIP_TETON)}, Faroes y {ys.get(TRIP_FAROES)}' if secs is not None else 'both trips never on screen in 40 s')
    V.net(False)
    try:
        secs, ys, order = cold_first_frame('triporder offline')
        V.check('triporder-offline-first-frame', len(ys) == 2 and ys[TRIP_TETON] < ys[TRIP_FAROES],
                f'no signal (saved list only), first read {secs:.1f} s after start: Tetons y {ys.get(TRIP_TETON)}, Faroes y {ys.get(TRIP_FAROES)}' if secs is not None else 'both trips never on screen in 40 s')
    finally:
        V.net(True)
    V.check('triporder-alive', C.app_alive())


def option3_shots():
    """Planner redesign option 3 (28 Nov 2026): screenshots of Teton Live's trip page (top, tomorrow's day, its
    timeline), the ALL tile and a stop page, the same steps on the old and the new build (before / after for Phil).
    Read only: taps only open screens."""
    os.makedirs(os.path.join(os.environ.get('OUT', 'out'), 'shots'), exist_ok=True)
    p = open_live()
    if p is None:
        return
    C.screenshot('o3-01-trip-open')
    d = datetime.datetime.now(ZoneInfo('America/Denver')) + datetime.timedelta(days=1)
    tile = f"{d.strftime('%a')} {d.day}".upper()          # new week strip: 'SAT 28'
    tab = f"{d.strftime('%b')} {d.day}"                     # old day tabs: 'Nov 28'
    s = C.capture(1)
    hit = False
    for _ in range(5):
        if V.tap_text(s, tile, exact=True) or V.tap_text(s, tab, exact=True):
            hit = True; break
        C.adb('shell', 'input', 'swipe', '900', '520', '300', '520', '300'); s = C.capture(0.8)
    V.check('o3-tomorrow', hit, f'{tile} / {tab}')
    s = C.capture(4)
    V.show('o3-day', s)
    C.screenshot('o3-02-day-top')
    C.adb('shell', 'input', 'swipe', '540', '1500', '540', '800', '600'); s = C.capture(1.5)
    C.screenshot('o3-03-day-timeline')
    V.show('o3-day-timeline', s)
    C.adb('shell', 'input', 'swipe', '540', '1500', '540', '800', '600'); s = C.capture(1.5)
    C.screenshot('o3-04-day-timeline-2')
    scroll_top()
    s = C.capture(1)
    # Details / Use T's plan bar (new) or the card's Details (old)
    s = scroll_find('Details') or s
    if V.tap_text(s, 'Details'):
        time.sleep(1.5); C.screenshot('o3-05-details'); V.show('o3-details', C.capture(0.5))
        V.tap_text(C.capture(0.5), 'Less') or V.tap_text(C.capture(0.5), 'Details')
    scroll_top()
    # the stop page: Snake River Overlook on that day
    s = C.capture(1)
    opened = False
    for _ in range(10):
        hit = next((c for c in s.clickables if 'Snake River Overlook' in c['label'] and 0.25 * 1920 <= c['xy'][1] <= 0.8 * 1920), None)
        if hit:
            C.tap(hit['xy']); opened = True; break
        C.adb('shell', 'input', 'swipe', '540', '1300', '540', '900', '500'); s = C.capture(1.2)
    V.check('o3-stop-open', opened, 'Snake River Overlook')
    if opened:
        s = C.capture(5)
        C.screenshot('o3-06-stop-top'); V.show('o3-stop-top', s)
        for k in range(1, 4):
            C.adb('shell', 'input', 'swipe', '540', '1500', '540', '700', '600'); s = C.capture(2)
            C.screenshot(f'o3-0{6 + k}-stop-scroll{k}'); V.show(f'o3-stop-scroll{k}', s)
        V.back()
        time.sleep(2)
    # the ALL tile / Stops tab
    scroll_top()
    s = C.capture(1)
    for _ in range(4):
        if V.tap_text(s, 'ALL', exact=True) or V.tap_text(s, 'Stops', exact=True):
            break
        C.adb('shell', 'input', 'swipe', '300', '520', '900', '520', '300'); s = C.capture(0.8)
    s = C.capture(4)
    C.screenshot('o3-10-all'); V.show('o3-all', s)
    C.adb('shell', 'input', 'swipe', '540', '1500', '540', '800', '600'); s = C.capture(1.5)
    C.screenshot('o3-11-all-2')
    # the trip menu (new) / Planner (old)
    scroll_top()
    s = C.capture(1)
    menu = next((c for c in s.clickables if c['label'].startswith('Trip menu')), None)
    if menu:
        C.tap(menu['xy']); s = C.capture(2); C.screenshot('o3-12-menu'); V.show('o3-menu', s); V.back()
    V.check('o3-alive', C.app_alive())


def o3_find_label(st, start):
    return next((c for c in st.clickables if c['label'].startswith(start)), None)


def o3_mid_tap(start, tag, tries=10):
    """Bring a clickable whose label starts with `start` to the middle of the screen and tap it."""
    h = R.screen_h()
    s = C.capture(1)
    for _ in range(tries):
        b = o3_find_label(s, start)
        if b is not None and 0.25 * h <= b['xy'][1] <= 0.75 * h:
            C.tap(b['xy']); return True
        if b is not None and b['xy'][1] < 0.25 * h:
            C.adb('shell', 'input', 'swipe', '540', str(int(0.45 * h)), '540', str(int(0.65 * h)), '500')
        else:
            C.adb('shell', 'input', 'swipe', '540', str(int(0.65 * h)), '540', str(int(0.45 * h)), '500')
        s = C.capture(1.2)
    print(f'INFO {tag}: no {start!r} to tap; on screen: ' + ' | '.join(c['label'][:40] for c in s.clickables)[:900], flush=True)
    return False


# Labels that only sit below the stop page's settings (Sun & Moon and the actions): seeing one means the close row is above.
_BELOW_SETTINGS = ('Jump to sunrise', 'Jump to sunset', 'Walk to the shot', 'Walk to shot', 'Edit shots', 'Navigate here',
                   'Full day route', 'Change location', 'Open Street View', 'About this view')


def o3_settings_close(tries=16):
    """Find and tap the open settings' close row ("Close the stop settings"). Run 10 (1 Dec 2026, 2:07 PM) scrolled
    past it: o3_mid_tap only ever scrolls one way in 20 % flicks, and with the 3D view starting just below the settings the
    page ran on to the actions. Here: short slow steps down, back up once anything below the settings shows, and the
    settings opened again if the page folded them (a remount). Prints what it saw on each step when it gives up."""
    h = R.screen_h()
    trail, reopened, blanks = [], False, 0
    s = C.capture(1)
    for i in range(tries):
        # Round 12 (run 14): all 16 steps read an empty screen ("last screen:" blank) and the next line was our app's
        # "isn't responding" box (the 3D view just below the settings, on software graphics: NEW-7). Swiping a frozen app
        # finds nothing: wait for it (crawl presses Wait on our own box) and read again; a page that never comes back is
        # not judged (None), not a missing close row.
        if not s.clickables:
            blanks += 1
            trail.append(f'{i}:blank, wait')
            C.dismiss_system_dialogs(); time.sleep(5); s = C.capture(2)
            continue
        b = o3_find_label(s, 'Close the stop settings')
        if b is not None and 0.2 * h <= b['xy'][1] <= 0.8 * h:
            C.tap(b['xy']); return True
        labs = [c['label'] for c in s.clickables]
        below = any(l.startswith(_BELOW_SETTINGS) for l in labs)
        folded = o3_find_label(s, 'Stop settings:')
        if b is not None:
            step = 'to middle'
            d = int(max(-0.3 * h, min(0.3 * h, b['xy'][1] - 0.5 * h)))   # > 0: move the page up by d
            C.adb('shell', 'input', 'swipe', '20', str(int(0.5 * h + d / 2)), '20', str(int(0.5 * h - d / 2)), '900')
        elif folded is not None and not reopened and 0.15 * h <= folded['xy'][1] <= 0.85 * h:
            step = 'folded again: open'
            reopened = True
            C.tap(folded['xy'])
        elif below:
            step = 'past it: back up'
            C.adb('shell', 'input', 'swipe', '20', str(int(0.4 * h)), '20', str(int(0.6 * h)), '900')
        else:
            step = 'down'
            C.adb('shell', 'input', 'swipe', '20', str(int(0.62 * h)), '20', str(int(0.47 * h)), '900')
        trail.append(f'{i}:{step}')
        s = C.capture(1.5)
    print('INFO o3-settings-fold: no close row; steps ' + ' '.join(trail) + '; last screen: '
          + ' | '.join(c['label'][:40] for c in s.clickables)[:700], flush=True)
    return None if not s.clickables and blanks >= tries // 2 else False


def o3_tile_words(tiles):
    bad, ev = [], []
    for c in tiles:
        m = re.search(r', (\d+) changes?\b', c['label'])
        if m and int(m.group(1)) == 0:
            bad.append(f"{c['label'][:40]}: '0 changes'")
    # which day is open: its heading "Thursday 3 December"
    scroll_top()
    rows, last, head = set(), None, None
    cnt_line, chips = None, set()
    for _ in range(14):
        st = C.capture(1.2)
        for c in st.clickables:
            lab = c['label'].split(' | ')[0]  # uiautomator adds ' | <shown text>' to a button's label
            if re.match(r'^(\+ |← |− )', lab) and lab.endswith('. Why'):
                chips.add(lab)
        for t in st.all_texts:
            cm = re.match(r'^(\d+) changes?: (\d+) in, (\d+) out', t)
            if cm and cnt_line is None:
                cnt_line = (int(cm.group(1)), int(cm.group(2)), int(cm.group(3)), t)
            hm = re.match(r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) (\d{1,2}) (November|December|January)$', t)
            if hm and head is None:
                head = (hm.group(1)[:3], hm.group(3)[:3], int(hm.group(2)))
            if t.endswith(", new in T's plan") or t.endswith(", not in T's plan"):
                rows.add(t)
        if list(st.all_texts) == last:
            break
        last = list(st.all_texts)
        C.swipe_up()
    scroll_top()
    tile = next((c for c in tiles if head and c['label'].split(' | ')[0].split(', ')[1:2] == [f'{head[0]} {head[1]} {head[2]}']), None) if head else None
    if tile is None:
        ok = (not bad) if bad else None
        V.check('o3-tile-words', ok, '; '.join(bad) or f"open day {head}: no tile to compare; " + ' ; '.join(c['label'][-28:] for c in tiles[:6]))
        return
    first = tile['label'].split(' | ')[0]
    m = re.search(r', (\d+) changes?\b', first)
    n = int(m.group(1)) if m else 0
    adds = sum(1 for t in rows if t.endswith(", new in T's plan"))
    outs = len(rows) - adds
    # Round 12 (R4-7: Wed's tile said "7 changes" over a card of 2 chips): ONE count, places in or out (two left-out visits
    # of one place are one change). The tile's number must equal the card's own line "N changes: X in, Y out", and the
    # card shows one chip per change (+ / ← in, − out). The faded / dashed rows are only read for the evidence.
    if cnt_line is None:
        (bad if n else ev).append(f"{first}: no 'N changes: X in, Y out' line on the open day's card" if n else f"{first}: no changes, no count line")
    else:
        tot, cin, cout, txt = cnt_line
        if tot != n or cin + cout != tot:
            bad.append(f"{first}: tile {n} vs card {txt!r}")
        elif len(chips) != tot:
            bad.append(f"{first}: card {txt!r} but {len(chips)} chips: {sorted(chips)}"[:300])
        else:
            ev.append(f"{first}: tile {n} = card {txt!r} = {len(chips)} chips; rows read {adds} new in / {outs} not in T's plan")
    V.check('o3-tile-words', not bad, '; '.join(bad + ev)[:400])


def option3_checks():
    """Planner look round 2 (option 3, 28 Nov 2026) on Teton Live, read only (writes are blocked): the re-plan card, week
    tiles, the day card (bars, driving, change chips, Tell T | Use T's plan), the Accept bar, the merged timeline with
    chance numbers, the stop page's T card (best window, your time, chart, day cards, folded settings that open and
    close), a day card jumping back to the trip page, the ALL tile with best days, and the trip menu -> Planner."""
    os.makedirs(os.path.join(os.environ.get('OUT', 'out'), 'shots'), exist_ok=True)
    if open_live() is None:
        return
    s = C.capture(2)
    # sweep 2 (C-1): once the trip is over the card says 'The trip is over' / 'Nothing left to re-plan' and has no button
    V.check('o3-replan-card', V.has(s, 'Re-plan from now on') or V.has(s, 'Re-plan from tomorrow on') or V.has(s, 'The trip is over', 'Nothing left to re-plan'),
            'the re-plan card at the top: ' + ' | '.join(t for t in s.all_texts if 'Re-plan' in t or 'trip is over' in t)[:120])
    if V.has(s, 'The trip is over'):
        V.check('o3-planned-line', None, 'the trip is over: the card has no planned line')
    else:
        V.check('o3-planned-line', any(t.startswith('T planned') or t.startswith('Not planned') for t in s.all_texts), ' | '.join(t for t in s.all_texts if 'planned' in t)[:120])
    tiles = [c for c in s.clickables if re.match(r'Day \d+, ', c['label'])]
    V.check('o3-week-tiles', len(tiles) >= 3, f'{len(tiles)} day tiles: ' + ' ; '.join(c['label'][:50] for c in tiles[:4]))
    # 4 Dec 2026 (tiles 'no plan' after a roll): once the week is read no tile of a coming day says 'no plan', and the
    # top line never ends in a bare 'forecast'. Waits for the read (fresh install: the week arrives a few s after the trip).
    t0, nop, line = time.time(), None, ''
    while time.time() - t0 < 25:
        s2 = C.capture(1.5)
        nop = sum(1 for t in s2.all_texts if t == 'no plan')
        line = next((t for t in s2.all_texts if t.startswith('T planned')), '')
        if nop == 0 and line:
            break
        time.sleep(2)
    V.check('o3-tiles-planned', nop == 0, f"{nop} tile(s) read 'no plan' {time.time() - t0:.0f} s after open")
    V.check('o3-planned-line-ends', bool(line) and not line.endswith(' · forecast'), line[:140] or 'no T planned line')
    # today's tile, or tomorrow's once today is done (Snake River Overlook is on Teton Live's Saturday; Jenny Lake's 3D is a known emulator freeze)
    hit = _o3_today_tile(); s = C.capture(1)
    V.check('o3-tomorrow-tile', hit, 'today, or tomorrow once today is done')
    s = C.capture(4)
    C.screenshot('o3-trip-day')
    seen, _ = V.texts_all(3)
    V.show('o3-trip-day', s)
    # Walk-through fixes (T3 / T3b, 1 Dec 2026): "THIS DAY" when your day is T's plan (nothing compared with yours), else
    # "T'S PLAN" with "your own list N/10" beside it. A day that is over says "This day is over." instead.
    # Round 8 (NEWER-1): today, when the rest of the day matches T but its morning did not, the heading is "REST OF TODAY"
    # (run 10 at 2:05 PM failed for want of it; its "over" text was a drive line, "the stops overlap by 3h 40m", cut at
    # 100 characters by this message, not on screen).
    on_t, differs = any(t in ('THIS DAY', 'REST OF TODAY') for t in seen), any(t == "T'S PLAN" for t in seen)
    head = next((t for t in seen if t in ('THIS DAY', 'REST OF TODAY', "T'S PLAN")), None)
    V.check('o3-day-card', True if (on_t or differs) else (None if day_over_words(seen) else False),
            f"{head} on the day card" if head else ' | '.join(t[:60] for t in seen if 'day is over' in t.lower())[:160] or 'no day card heading')
    V.check('o3-day-yours', (not any('your own list' in t or 'your order' in t for t in seen)) if on_t else (seen_has(seen, 'your own list') if differs else None),
            ('your day is T\'s plan: no "your own list"' if on_t else '"your own list" beside T\'s plan') + ' | ' + ' | '.join(t for t in seen if 'your own list' in t or 'your order' in t)[:100])
    V.check('o3-drive-line', any(' driving' in t for t in seen), ' | '.join(t for t in seen if 'driving' in t)[:120] or 'no driving line')
    V.check('o3-tell', seen_has(seen, 'Tell T'), 'Tell T on the day card')
    V.check('o3-use', True if seen_has(seen, "Use T's plan") else None, "Use T's plan (only when T changes the day)")
    V.check('o3-chance-numbers', any(re.match(r'^\d+%$', t.strip()) for t in seen) and seen_has(seen, 'CHANCE'), 'a chance number on a stop card')
    wk = [t for t in seen if "Not in T's week" in t or 'Left out for bigger shots' in t or 'Needs the rental gear' in t]
    V.check('o3-week-audit-line', True if wk else None, (wk[0][:120] if wk else 'no place missing from T\'s week'))
    # Tile words (round 11): "N changes" counts the stops T's plan puts in or takes off the day (a stop only shifted in
    # time is not counted since 28 Nov, when Sat read "12 changes"). The old check failed any count over 9, but Thu 3 Dec
    # in run 12 really had 10 (T adds 4, takes 6 of your stops off). Now: the open day's tile number must equal its rows
    # "..., new in T's plan" + "..., not in T's plan" (read to the end of the page), and no tile says "N changes" when
    # N is 0. A day with fewer rows read than the count (page not read to the end) is not judged.
    o3_tile_words(tiles)
    V.check('o3-no-old-card', not seen_has(seen, "YOUR DAY VS T'S DAY") and not seen_has(seen, 'T · THIS DAY'), 'the old card is gone')
    V.check('o3-no-object-text', not seen_has(seen, '[object Object]') and not seen_has(seen, 'undefined') and not seen_has(seen, 'NaN'))
    # a change chip says why
    # The chips sit under the day bar, often below the first screen (run 3 of 1 Dec 2026: '+ Cunningham Cabin 7:15. Why' and
    # '← Teton Point Turnout from Thu. Why' were on the day, the check looked at the top screen only and skipped).
    scroll_top()
    s = C.capture(1)
    # A clickable's label is its own label then its children's texts ("+ Cunningham Cabin 7:15. Why | + Cunningham Cabin
    # 7:15"): read the first part (run 4, 1 Dec 2026: the whole label never ended in '. Why', so no chip was found).
    is_chip = lambda c: c['label'].split(' | ')[0].endswith('. Why') or c['label'].split(' | ')[0].endswith('time moves. Show them')
    chip = next((c for c in s.clickables if is_chip(c)), None)
    for _ in range(5):
        if chip is not None:
            break
        C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1000', '500'); s = C.capture(1.2)
        chip = next((c for c in s.clickables if is_chip(c)), None)
    if chip is not None:
        s = mid_screen(s, chip['label'].split(' | ')[0])
        chip = next((c for c in s.clickables if is_chip(c)), chip)
    if chip is None:
        V.check('o3-chip-reason', None if not any(t.endswith('. Why') for t in seen) else False,
                'no change chips on this day' if not any(t.endswith('. Why') for t in seen) else 'chips on the day but none found to tap')
    else:
        before = set(s.all_texts)
        C.tap(chip['xy']); s2 = C.capture(1.5)
        new = [t for t in s2.all_texts if t not in before]
        V.check('o3-chip-reason', len(new) > 0, (chip['label'][:50] + ' -> ' + ' | '.join(new))[:200])
    # Use T's plan -> the Accept bar
    scroll_top()
    if o3_mid_tap("Use T's plan", 'o3-use'):
        a = C.capture(5)
        seen_a, _ = V.texts_all(2)
        ok = seen_has(seen_a, "Accept T's plan from now on") or seen_has(seen_a, 'Preview only')
        V.check('o3-accept-bar', ok, 'Accept bar after Use T\'s plan')
        if ok:
            cut_off('o3-accept-bar', C.capture(1), within="Accept T's plan" if seen_has(seen_a, "Accept T's plan from now on") else 'Preview only')
        V.tap_text(C.capture(1), 'Not now')
    else:
        V.check('o3-accept-bar', None, 'no Use T\'s plan on this day (T matches your day)')
    # Tell T sheet
    scroll_top()
    if o3_mid_tap('Tell T about this day', 'o3-tell'):
        sh = C.capture(2.5)
        okt = V.has(sh, 'Send the note to T') or V.has(sh, 'Send to T')
        V.check('o3-tell-sheet', okt, 'Tell T sheet opens from the day card')
        if okt:
            cut_off('o3-tell-sheet', sh)
        close_tell_sheet()
    # the stop page: Snake River Overlook on that day
    def open_o3_stop():
        scroll_top()
        s = C.capture(1)
        for _ in range(12):
            hit = next((c for c in s.clickables if re.match(r'^\d{1,2}:\d\d [AP]M Snake River Overlook', c['label']) and 0.25 * R.screen_h() <= c['xy'][1] <= 0.8 * R.screen_h()), None)
            if hit is None and 'Jenny' not in ' '.join(c['label'] for c in s.clickables):
                hit = next((c for c in s.clickables if re.match(r'^\d{1,2}:\d\d [AP]M ', c['label']) and 'Wyoming' not in c['label'] and 'Skinny' not in c['label']
                            and 0.3 * R.screen_h() <= c['xy'][1] <= 0.8 * R.screen_h()), None) if _ > 8 else None
            if hit:
                print('INFO o3 stop: ' + hit['label'][:80], flush=True)
                C.tap(hit['xy']); return True
            C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1000', '500'); s = C.capture(1.2)
        return False
    opened = open_o3_stop()
    V.check('o3-stop-open', opened)
    if opened:
        s = C.capture(5)
        seen_s, _ = V.texts_all(1)   # stay above Sun & Moon (its 3D starts when it scrolls near)
        V.show('o3-stop', s)
        V.check('o3-tcard-head', any(t.startswith('T · ') for t in seen_s), ' | '.join(t for t in seen_s if t.startswith('T · '))[:80] or 'no T · header')
        # 1 Dec 2026 (walk-through S3 / X1): the best window is its own line ("10:45 AM – 11:30 AM · best of the day, peaks out
        # in 1 of 6 forecasts"); a day the forecast does not reach says "No forecast yet · typical light"; a visit whose time
        # has passed says "This visit is over" and has no "At your" line.
        over_s = seen_has(seen_s, 'This visit is over')
        V.check('o3-best-or-typical', any(re.match(r'^\d{1,2}:\d\d [AP]M – ', t) for t in seen_s) or seen_has(seen_s, 'No forecast yet') or seen_has(seen_s, 'No chance for this stop') or over_s,
                ' | '.join(t for t in seen_s if ' – ' in t or 'No forecast' in t or 'visit is over' in t)[:120])
        # (a stop under way today reads "Under way · At your ...", round 5)
        V.check('o3-your-time', any(re.sub(r'^Under way · ', '', t).startswith('At your ') for t in seen_s) if not over_s else None,
                ' | '.join(t for t in seen_s if 'At your' in t)[:120] or ('the visit is over: no "At your" line' if over_s else ''))
        tl = [t for t in seen_s if t.startswith('T goes ') or t.startswith('T does it ') or t.startswith("Not in T's plan") or t.startswith('Nailed: T leaves')]
        V.check('o3-t-time', True if tl else None, (' | '.join(tl)[:120]) or "no T line (T's time is your time)")
        V.check('o3-no-tabs', not (seen_has(seen_s, 'Today') and seen_has(seen_s, 'Trip') and seen_has(seen_s, 'Settings') and seen_has(seen_s, 'T · THIS STOP')), 'old tabs gone')
        V.check('o3-camera-band', any(re.search(r'\d+ cameras? · ', t) for t in seen_s) or not seen_has(seen_s, 'Tap for the full picture'), ' | '.join(t for t in seen_s if 'camera' in t)[:120])
        # Small weather card, always there (Phil, 29 Nov 2026): stars, numbers, updated time; More opens the full card.
        wst = C.capture(1)
        # the label is cut at 90 characters, so a long headline loses its "Show more" (round 11): match the start
        wx = next((c for c in wst.clickables if re.match(r'^Weather( at \d{1,2}:\d\d [AP]M)?:', c['label']) and 'Show less' not in c['label']), None)
        V.check('o3-wx-card', wx is not None, wx['label'][:120] if wx else 'no small weather card')
        if wx is not None:
            # The star row is gone on trips T plans (walk-through S1, 1 Dec 2026): T's sky words stand in its place.
            V.check('o3-wx-stars', False if re.search(r'(Poor|Fair|Good|Excellent)', wx['label']) else None, 'stars on a T trip: ' + wx['label'][:120]
                    if re.search(r'(Poor|Fair|Good|Excellent)', wx['label']) else 'no star row on a trip T plans (by design): ' + wx['label'][:100])
            # sweep 2 (#10): on a trip T plans the foot names both ages: "Peaks: T's forecast, 8 h old · numbers: 47 min old"
            ageln = lambda t: 'updated ' in t or 'stop weather ' in t or "Peaks: T's forecast" in t or re.search(r'\b[Nn]umbers: ', t) is not None
            V.check('o3-wx-updated', any(ageln(t) for t in wst.all_texts), ' | '.join(t for t in wst.all_texts if ageln(t))[:120])
            C.tap(wx['xy']); time.sleep(2)
            wo = C.capture(1)
            # 'N SOURCES' / VERIFIED / LIVE · became "Compare models" and "Check this forecast ›" (walk-through S14 / S21)
            # sweep 2 (#10): "Compare models" -> "Compare forecasts"
            V.check('o3-wx-more', any(re.search(r'Compare (the )?(models|forecasts)', t) or 'Check this forecast' in t for t in wo.all_texts),
                    ' | '.join(t for t in wo.all_texts if 'ompare' in t or 'Check this' in t)[:120])
            C.screenshot('o3-wx-open')
            # the label is cut at 90 characters, so a long sky line loses "Show less" too (parity run 3, 3 Dec 2026): the
            # same header (same start of label) is the fold button
            less = next((c for c in wo.clickables if c['label'].startswith('Weather') and ('Show less' in c['label'] or c['label'][:60] == wx['label'][:60])), None)
            if less is not None:
                C.tap(less['xy']); time.sleep(1.5)
            V.check('o3-wx-less', less is not None and not any(re.search(r'Compare (models|forecasts)', t) or 'Check this forecast' in t for t in C.capture(1).all_texts), 'folds back')
        st = C.capture(1)
        cards = [t for t in st.all_texts if t.endswith('. Show that day')]
        # The day strip starts at today (walk-through S15, 1 Dec 2026): on the trip's last day only that day is left.
        try:
            left = len([d for d in (R.rest(f'days?trip_id=eq.{TETON_LIVE}&select=date') or [])
                        if d['date'] >= datetime.datetime.now(ZoneInfo('America/Denver')).strftime('%Y-%m-%d')])
        except Exception:
            left = 2
        if left < 2:
            print(f'INFO o3-day-cards: {left} trip day(s) left from today, so one day card is right', flush=True)
        V.check('o3-day-cards', len(cards) >= 2 if left >= 2 else (len(cards) >= 1 or None), ' ; '.join(cards)[:160] or 'no day cards')
        # Phil, 5 Dec 2026 ("I would really just wanna see the odds in those days"): every day card still ahead shows that
        # day's odds (a number), never "Not planned"; T's own day keeps its own visit's chance
        bare = [c for c in cards if "not in T's plan" in c and 'percent chance' not in c]
        shown_np = [t for t in st.all_texts if t.strip() == 'Not planned']
        pctc = [c for c in cards if re.search(r': \d{1,3} percent chance', c)]
        V.check('o3-day-odds', (not bare and not shown_np and bool(pctc)) if cards else None,
                f"{len(pctc)} of {len(cards)} cards with a number; bare {bare[:1]}; 'Not planned' shown {len(shown_np)}; " + ' ; '.join(c[:48] for c in cards[:4]))
        # Phil, 7 Dec 2026 (option A): a day card T goes on carries T's own chance in its white tag ("T 8:30 · 42%"),
        # not only the time over the day's best number; a typical-light day may show the time alone
        tcards = [c for c in cards if ', T goes at ' in c]
        tpct = [c for c in tcards if re.search(r', T goes at \d{1,2}:\d\d [AP]M at \d{1,3} percent', c)]
        ttags = [t for t in st.all_texts if re.match(r'^T \d{1,2}:\d\d · \d{1,3}%$', t.strip())]
        V.check('o3-day-ttag', bool(tpct) if tcards else None,
                f"{len(tpct)} of {len(tcards)} T cards with T's %; tags {ttags[:3]}; " + ' ; '.join(c[:70] for c in tcards[:2]))
        if tcards:
            C.screenshot('ba-ttag')
        C.screenshot('o3-stop-closed')
        # mid_screen only moves a row that is already on screen: scroll down to it first (24 Dec 2026: a long card for a
        # stop T moves put the settings row below the screen)
        for _ in range(6):
            if any('Stop settings:' in c['label'] for c in st.clickables): break
            C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1000', '500'); st = C.capture(1.2)
        if V.tap_text(mid_screen(st, 'Stop settings:'), 'Stop settings:'):
            g = C.capture(2)
            seen_g, _ = V.texts_all(2)
            okg = o3_find_label(C.capture(1), 'Close the stop settings') is not None or seen_has(seen_g, 'T re-plans on its own')
            V.check('o3-settings-open', okg and (seen_has(seen_g, 'Not yet') and seen_has(seen_g, 'Nailed')), ' | '.join(t for t in seen_g if t in ('SHOT', 'TIER', 'LIGHT', 'Not yet', 'Nailed', 'GOD'))[:120])
            C.screenshot('o3-stop-settings')
            # no cut-off read here: the open settings sit mid-way down a scrolling page, so page text runs on under the buttons by design
            # The close row is the open settings' last line, often below the screen (run 4, 1 Dec 2026: Snake River's shot
            # list ran it off the bottom and mid_screen only moves a row that is already on screen): scroll to it.
            closed = o3_settings_close()
            if closed:
                time.sleep(1)
                V.check('o3-settings-fold', V.has(C.capture(1), 'Stop settings:'), 'folds back to one line')
            elif closed is None:
                V.check('o3-settings-fold', None, "the app stopped answering (blank screens, 'isn't responding'): not judged")
            else:
                V.check('o3-settings-fold', False, 'no close row')
        else:
            V.check('o3-settings-open', False, 'no settings summary row')
        # page-end cut-offs first (they press Back from sub-screens), then the day card jump, which leaves the stop page
        stop_page_cut_offs()
        # The page end is past Sun & Moon, whose 3D view can wedge the emulator (run 2 of 1 Dec 2026: o3-day-jump read an
        # app that had not answered since 11:26 UTC). A hung app: fresh start, the same day and stop page, then the jump.
        # Always start the jump from a fresh stop page: the cut-off pass can leave the app hung, at the page end, or even
        # on the launcher after its Back presses (run 5 of 1 Dec 2026: "day-jump from: com.google.android.apps.nexuslauncher").
        if True:
            print('INFO o3: fresh app and the same stop page before the day-card jump (hung: %s)' % C.app_hung(), flush=True)
            if open_live() is not None and _o3_today_tile():
                C.capture(3)
                open_o3_stop(); C.capture(5)
        print('INFO o3 day-jump from: ' + ('trip page' if o3_find_label(C.capture(1), 'Trip menu') is not None else C.focus_pkg() or '?'), flush=True)
        # The cut-off pass leaves the page at its very end (past Sun & Moon, the map and the note); ten swipes back up did
        # not always reach the day cards, and the search below only went further down (run 3 of 1 Dec 2026: "no day card
        # to tap" with only the page's fixed header, "Change time at this stop | 9:30 AM", in the first texts). Look on the
        # way up until the page stops moving, then on the way down.
        day, st = None, C.capture(1)
        for direction in (('540', '800', '540', '1500'), ('540', '1500', '540', '1100')):
            last = None
            for _ in range(30):
                day = next((t for t in st.all_texts if t.endswith('. Show that day') or t.endswith('. Open that day')), None)
                if day is not None:
                    break
                C.adb('shell', 'input', 'swipe', *direction, '500'); st = C.capture(1.2)
                now = tuple(st.all_texts)
                if now == last:
                    break
                last = now
            if day is not None:
                break
        if day is None:
            print('INFO o3 day-jump: no day card; screen ' + ' | '.join(st.all_texts[:30])[:600], flush=True)
        # 7 Dec 2026 (Phil: a day card threw him back to the trip page): a tap now shows that day on the stop page. Tap a
        # card other than the opened day; the page stays and the T card's title turns to that date.
        other = next((t for t in st.all_texts if (t.endswith('. Show that day') or t.endswith('. Open that day')) and ', the day you opened' not in t), None)
        day = other or day
        tour_shot('ba-daycards-before-tap', st, run='ba')
        if day is not None and V.tap_text(mid_screen(st, day), day):
            t = C.capture(4)
            tour_shot('ba-daycards-after-tap', t, run='ba')
            m = re.match(r'(\w{3})\w* (\d{1,2}) (\w{3})', day)
            want = f'T · {m.group(1).upper()} {m.group(2)} {m.group(3).upper()}' if m else None
            seen_t, _ = V.texts_all(2)
            stayed = o3_find_label(t, 'Trip menu') is None and not V.has(t, 'Trip menu')
            V.check('o3-day-jump', stayed and (want is None or other is None or seen_has(seen_t, want)), f'{day[:40]} -> want {want}; stayed {stayed}')
        else:
            V.check('o3-day-jump', False, 'no day card to tap: ' + ' | '.join(st.all_texts[:8])[:160])
            V.back()
    # 7 Dec 2026 (Phil: a dashed 'T adds this' card opened another day's visit of the place, 'This visit is over'): the
    # stop page opens on the day tapped from and says 'T adds it <day> <time>'.
    try:
        if open_live() is not None and _o3_today_tile():
            st, added = C.capture(3), None
            for _ in range(12):
                added = next((t for t in st.all_texts if 'T adds this' in t), None)
                if added is not None:
                    break
                C.adb('shell', 'input', 'swipe', '540', '1500', '540', '900', '500'); st = C.capture(1.2)
            if added is None:
                V.check('o3-added-opens-day', None, 'no T-added card today')
            elif V.tap_text(mid_screen(st, added), added):
                tour_shot('ba-added-card', st, run='ba')
                tour_shot('ba-added-opened', C.capture(4), run='ba')
                seen_a, _ = V.texts_all(2)
                V.check('o3-added-opens-day', any(t.startswith('T adds it ') or (t.startswith('T goes ') and re.search(r' · (your row is |no row of yours ahead|not on a day of yours)', t)) or t.startswith('Showing ') for t in seen_a) and not seen_has(seen_a, 'This visit is over'),
                        ' | '.join(t for t in seen_a if t.startswith('T ') or 'visit is over' in t)[:160])
                C.screenshot('o3-added-stop')
                V.back()
            else:
                V.check('o3-added-opens-day', False, 'tap failed: ' + added[:60])
    except Exception as e:
        V.check('o3-added-opens-day', None, f'error {e}'[:120])
    # ALL tile
    p = open_live() if o3_find_label(C.capture(1), 'Trip menu') is None else C.capture(1)
    if p is not None:
        s = C.capture(1)
        for _ in range(4):
            if o3_find_label(s, 'Stops: all'):
                break
            C.adb('shell', 'input', 'swipe', '200', '560', '1000', '560', '300'); s = C.capture(0.8)
        a = o3_find_label(s, 'Stops: all')
        if a:
            C.tap(a['xy']); s = C.capture(4)
            seen_all, _ = V.texts_all(2)
            V.check('o3-all-tile', V.has(s, 'Stops view') or seen_has(seen_all, 'TIER'), 'ALL tile opens the Stops view')
            # look-around #6 / #7 (5 Dec 2026): the line is "Best: Sat · 72%", or "No forecast yet" when every day ahead
            # of the place is on typical light (the real trip before the forecast reaches it claims no best day)
            bl = [t for t in seen_all if t.startswith('Best: ') or t == 'No forecast yet']
            V.check('o3-all-best', bool(bl), ' | '.join(bl)[:120] or 'no best-day line')
            badb = [t for t in seen_all if t.startswith('Best: ') and not re.match(r'^Best: (Mon|Tue|Wed|Thu|Fri|Sat|Sun) · \d{1,3}%$', t)]
            V.check('o3-all-best-pct', (not badb) if any(t.startswith('Best: ') for t in seen_all) else None,
                    ' | '.join(badb or [t for t in seen_all if t.startswith('Best: ')])[:160] or 'no "Best:" line (every place typical light or nailed)')
        else:
            V.check('o3-all-tile', False, 'no ALL tile')
        scroll_top()
        m = o3_find_label(C.capture(1), 'Trip menu')
        if m:
            C.tap(m['xy']); mm = C.capture(2)
            V.check('o3-menu', V.has(mm, 'Daily plan alert') and V.has(mm, 'Open the Planner'), 'menu: alert, spend, feeds, planner')
            cut_off('o3-menu', mm)
            if V.tap_text(mm, 'Open the Planner'):
                o = C.capture(5)
                V.check('o3-planner-open', V.has(o, 'Plans'), 'old Planner screens from the menu')
                V.back(); time.sleep(1.5)
        else:
            V.check('o3-menu', False, 'no Trip menu button')
    V.check('o3-alive', C.app_alive())


def _o3_open_shoot_stop():
    s = C.capture(1)
    for k in range(12):
        # round 12 (R4-4: run 13 opened "6:15 AM Mountain Modern Motel — Depart", a hotel row with no chance, and the review
        # read its "No chance for this stop" as the offline stop page losing Oxbow's number): photo stops only
        hit = next((c for c in s.clickables if re.match(r'^\d{1,2}:\d\d [AP]M ', c['label']) and not re.search(r'Wyoming|Skinny|Jenny|Sleep|Motel|Hotel|Inn\b|Lodge|Depart|Arrive|Return|Dinner|JAC|Check[ -]?(?:Out|In)\b|Townhouse', c['label'])
                    and 0.3 * R.screen_h() <= c['xy'][1] <= 0.8 * R.screen_h()), None)
        if hit:
            print('INFO o3 offline stop: ' + hit['label'][:80], flush=True)
            C.tap(hit['xy']); return hit['label']
        C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1000', '500'); s = C.capture(1.2)
    return None


def _o3_today_tile():
    # Today, unless today's stops are all over (29 Nov 2026: the app then treats today as done, with no Tell T / Use
    # T's plan / chances, like a past day): then tomorrow, so the evening runs still test a live day.
    d = datetime.datetime.now(ZoneInfo('America/Denver'))
    s = C.capture(1)
    if any(c['label'].startswith('Day ') and ', today' in c['label'] and 'done' in c['label'] for c in s.clickables):
        d = d + datetime.timedelta(days=1)
        print('INFO o3: today is done, using tomorrow', flush=True)
    tile = f"{d.strftime('%a')} {d.day}".upper()
    for _ in range(5):
        if V.tap_text(s, tile, exact=True): return True
        C.adb('shell', 'input', 'swipe', '900', '560', '300', '560', '300'); s = C.capture(0.8)
    return False


def offline_o3():
    """28 Nov 2026 audit (Phil: yes to the rest): the new planner look with no signal. Online first, so the phone has
    today's plan, the week and one stop's curve saved; then wifi and data off, a fresh start, and the same screens."""
    if open_live() is None:
        return
    _o3_today_tile(); C.capture(5)
    V.texts_all(2); scroll_top()
    name = _o3_open_shoot_stop()
    if name:
        C.capture(8); V.back(); time.sleep(2)
    scroll_top()
    if _wg_open() is not None:   # the weather grid once online, so the phone saves it
        C.capture(3); V.back(); time.sleep(2)
    orig = V.check
    C.adb('shell', 'svc', 'wifi', 'disable'); C.adb('shell', 'svc', 'data', 'disable'); time.sleep(6)
    ping = (C.adb('shell', 'ping', '-c', '1', '-W', '2', '8.8.8.8') or '').strip().splitlines()
    orig('offo3-network-off', not any(' 0% packet loss' in l for l in ping), (ping[-1] if ping else 'no answer')[:100])
    try:
        C.launch()
        if open_live() is None:
            orig('offo3-trip-opens', False, 'Teton Live did not open offline'); return
        # round 10 (R3-13: the offline start said "not planned · no plan" and "Not planned yet: tap Re-plan from now on" for a
        # few seconds before the saved plan showed): from the first read on, never "not planned" when a plan was saved
        early = [C.capture(0.5) for _ in range(3)]
        s = C.capture(3)
        early.append(s)
        np_ = sorted({t[:60] for e in early for t in e.all_texts + [c['label'] for c in e.clickables]
                      if 'Not planned yet' in t or re.search(r', not planned\b', t) or t.strip() in ('no plan', 'not planned')
                      or re.search(r'Re-plan: from now on, Tomorrow on', t)})
        orig('offo3-no-not-planned', not np_, f"first reads after the offline start: {np_ or 'no not-planned words'}")
        orig('proof-R3-13', not np_, f"(offline section) first reads after the offline start: {np_ or 'no not-planned words'}")
        orig('offo3-trip-opens', True)
        orig('offo3-replan-card', V.has(s, 'Re-plan from now on') or V.has(s, 'Re-plan from tomorrow on') or V.has(s, 'The trip is over', 'Nothing left to re-plan'))
        tiles = [c for c in s.clickables if re.match(r'Day \d+, ', c['label'])]
        orig('offo3-week-tiles', len(tiles) >= 3, ' ; '.join(c['label'][:46] for c in tiles[:4]))
        orig('offo3-today-tile', _o3_today_tile())
        C.capture(3)
        seen, _ = V.texts_all(3)
        head = next((t for t in seen if t in ('THIS DAY', 'REST OF TODAY', "T'S PLAN")), None)
        orig('offo3-day-card', head is not None or (None if day_over_words(seen) else False),
             f"{head} from the saved plan" if head else "no THIS DAY / REST OF TODAY / T'S PLAN from the saved plan")
        orig('offo3-chance-numbers', any(re.match(r'^\d+%$', t.strip()) for t in seen), 'a chance number on a stop card')
        orig('offo3-no-object-text', not seen_has(seen, '[object Object]') and not seen_has(seen, 'undefined') and not seen_has(seen, 'NaN'))
        scroll_top()
        if _o3_open_shoot_stop():
            C.capture(5)
            seen_s, _ = V.texts_all(1)
            orig('offo3-tcard', any(t.startswith('T · ') for t in seen_s), ' | '.join(t for t in seen_s if t.startswith('T · '))[:80])
            # look-around #8 (5 Dec 2026): the weather card's hour strip above T's card shows a small % per hour, so a bare
            # "NN%" anywhere on the page proves nothing: read T's card from its 'T · ' header on (pf_tcard's rule)
            # The page is read in two screens, so the header can be the first screen's last line and stand again on the
            # second with its card under it (24 Dec 2026): read under every header, not only the first.
            tcs = []
            for ti in [k for k, t in enumerate(seen_s) if t.startswith('T · ')]:
                for t in seen_s[ti + 1:]:
                    if t.startswith('T · ') or t.endswith('Show that day') or t.startswith('Stop settings:') or t.startswith('GOOD BET'):
                        break
                    tcs.append(t)
            print('INFO offline T card: ' + ' | '.join(t[:60] for t in tcs)[:700] + ' || page: ' + ' | '.join(t[:40] for t in seen_s)[:1500], flush=True)
            line = [t for t in tcs if re.match(r'^\d{1,2}:\d\d [AP]M – ', t) or re.match(r'^\d+%$', t) or 'No forecast yet' in t or 'This visit is over' in t
                    or 'No chance for this stop' in t or 'Not a photo stop' in t or 'No signal' in t or 'Loading' in t]
            orig('offo3-tcard-says-something', bool(line) and not any('Loading' in t for t in line), ' | '.join(line)[:140] or 'nothing under the T header')
            # round 12 (R4-4): a photo stop's page offline shows its number from the saved plan, as its trip card does
            # (or says why it has none: over, typical light, a day with no plan saved), never "No chance for this stop"
            num = any(re.match(r'^\d+%$', t.strip()) for t in tcs) or any(('This visit is over' in t or 'No forecast yet' in t
                      or 'No signal' in t or 'Fine in cloud' in t or 'Before sunrise' in t or 'After sunset' in t) for t in tcs)
            orig('offo3-tcard-number', num and not seen_has(seen_s, 'No chance for this stop'),
                 ' | '.join(t for t in tcs if re.match(r'^\d+%$', t.strip()) or 'chance' in t.lower())[:160])
            orig('offo3-stop-no-object-text', not seen_has(seen_s, '[object Object]') and not seen_has(seen_s, 'undefined'))
            V.back(); time.sleep(2)
        else:
            orig('offo3-tcard', False, 'no shoot stop row found offline')
        # the Re-plan card says why it can't
        scroll_top()
        s = C.capture(1)
        hit = next((c for c in s.clickables if c['label'].startswith('Re-plan: ')), None)
        if hit:
            C.tap(hit['xy'])
            txt = ''
            for _ in range(14):
                st = C.capture(2); txt = ' | '.join(st.all_texts)
                if re.search(r'signal|could not|not reach|blocked by emulator', txt, re.I): break
            orig('offo3-replan-says-why', bool(re.search(r'signal|could not|not reach|blocked by emulator', txt, re.I)), ' | '.join(t for t in txt.split(' | ') if re.search(r'signal|plan|blocked', t, re.I))[:200])
            # round 12 (R4-4: after the failed offline Re-plan the Wed card read "nothing to shoot on T's plan this day"):
            # a Re-plan that fails never clears the plan on show; the day card keeps its number out of 10
            time.sleep(3)
            seen_r, _ = V.texts_all(2)
            kept = any(re.search(r'\b\d+ out of 10\b', t) or t.strip() == '/10' for t in seen_r) or any(re.match(r'^\d+%$', t.strip()) for t in seen_r)
            orig('offo3-replan-keeps-plan', not seen_has(seen_r, "nothing to shoot on T's plan") and kept,
                 ' | '.join(t for t in seen_r if 'out of 10' in t or 'nothing to shoot' in t or t in ("T'S PLAN", 'THIS DAY'))[:200])
        elif V.has(s, 'The trip is over'):
            orig('offo3-replan-says-why', None, 'the trip is over: no Re-plan to try offline')
        else:
            orig('offo3-replan-says-why', False, 'no Re-plan card offline')
        # the weather grid from what the phone saved (opened online before the network went off)
        V.back(); time.sleep(2); C.launch()
        if open_live() is not None:
            scroll_top()
            wg = _wg_open()
            orig('offo3-wg', wg is not None and (bool(_wg_cells(wg)) or V.has(wg, 'No forecast yet')),
                 ' ; '.join(c['label'] for _, c in _wg_cells(wg)[:2])[:120] if wg else 'no Weather grid button offline')
            if wg is not None:
                orig('offo3-wg-says-saved', any(re.search(r'signal|saved', t, re.I) for t in wg.all_texts), ' | '.join(t for t in wg.all_texts if re.search(r'signal|saved', t, re.I))[:120])
                V.back(); time.sleep(1)
        orig('offo3-alive', C.app_alive())
    finally:
        C.adb('shell', 'svc', 'wifi', 'enable'); C.adb('shell', 'svc', 'data', 'enable'); time.sleep(10)


# ---- weather grid (open-list item 3, Phil 30 Nov / 2 Dec 2026) -------------------------------------------------------
# score check (7 Dec 2026): a third that is over and graded by the cameras ends '; checked: peaks out | peaks hidden | cameras split'
WG_LIVE = '7e57bed0-0000-4000-8000-000000000003'   # Teton Live
WG_CELL = re.compile(r'^(.+) (Mon|Tue|Wed|Thu|Fri|Sat|Sun) (morning|midday|afternoon): (\d{1,3})%(, best)?(?:; checked: [a-z ]+)?$')
WG_HOUR = re.compile(r'^(.+) (\d{1,2}) (AM|PM): (\d{1,3})%(, best)?$')


def _wg_cells(st):
    # a control's label is its accessibility text, then ' | ' and the text it shows ("... Wed morning: 20% | 20")
    return [(m.groups(), c) for c in st.clickables for m in [WG_CELL.match(c['label'].split(' | ')[0])] if m]


def _wg_open():
    """From Teton Live's trip page to the weather grid; the grid's capture or None."""
    s = C.capture(2)
    b = next((c for c in s.clickables if c['label'].startswith('Weather grid')), None)
    if b is None:
        return None
    C.tap(b['xy'])
    g = C.capture(5)
    for _ in range(4):
        if _wg_cells(g) or V.has(g, 'No forecast yet'):
            break
        g = C.capture(3)
    return g


def _wg_tz():
    return 'America/Denver'


def _wg_server():
    try:
        return R._req(f'{R.HOST}/rest/v1/rpc/t_weather_grid', {'p_trip': TETON_LIVE})
    except Exception as e:
        print(f'INFO wg server: {e!r}', flush=True)
        return None


def _wg_short_days(trip):
    """The grid's days on the server where a source seen on another day gives no number: ['2026-12-26'], [] or None."""
    try:
        g = R._req(f'{R.HOST}/rest/v1/rpc/t_weather_grid', {'p_trip': trip}) or {}
        have = {}
        for d in g.get('days') or []:
            sl = d.get('slots') or []
            if sl: have[d['date']] = {m for j, m in enumerate(d.get('models') or []) if any(j < len(x['m']) and x['m'][j] is not None for x in sl)}
        every = set().union(*have.values()) if have else set()
        return sorted(k for k, v in have.items() if v != every)
    except Exception as e:
        print(f'INFO wg short days: {e!r}', flush=True)
        return None


def _wg_score_server(trip=None):
    try:
        return R._req(f'{R.HOST}/rest/v1/rpc/t_score_check', {'p_trip': trip or TETON_LIVE})
    except Exception as e:
        print(f'INFO wg score server: {e!r}', flush=True)
        return None


def wg_score(g):
    """Score check (7 Dec 2026): T's record this round at the top, a mark on each third of today that is over and
    graded, and a tap on one opens its hours ('8 AM · T said 62% · ✕ hidden from the valley'). Read only."""
    sv = _wg_score_server()
    rec = (sv or {}).get('record') or {}
    now = datetime.datetime.now(ZoneInfo(_wg_tz()))
    today = now.date().isoformat()
    graded = [h for h in (sv or {}).get('hours') or [] if h.get('date') == today]
    print(f"INFO wg score server: record n {rec.get('n')}, bands {rec.get('bands')}; today's graded hours "
          + ', '.join(f"{h.get('hour')}h {h.get('said')}% {'out' if h.get('out') else 'hidden'}" for h in graded)[:300], flush=True)
    box = [t for t in g.all_texts if t.startswith("T's record this round") or t == "T'S RECORD · THIS ROUND"]
    if sv is None:
        V.check('wg-score-record', None, 'no t_score_check on the server (migration not applied?)')
    elif (rec.get('n') or 0) > 0:
        V.check('wg-score-record', bool(box) and any(re.match(r'^Said .+%', t) or 'Said 80% or more' in t for t in g.all_texts),
                (box[0] if box else 'no record box: ' + ' | '.join(g.all_texts[:6]))[:240])
    else:
        V.check('wg-score-record', not box, 'no graded hour this round: the box must not show' + (f' (shown: {box[0][:80]})' if box else ''))
    marked = [c for c in g.clickables if '; checked: ' in c['label'].split(' | ')[0]]
    print('INFO wg score marks: ' + ' ; '.join(c['label'].split(' | ')[0][-60:] for c in marked[:6])[:400], flush=True)
    # a third is over and graded by ~11 AM when the morning's hours are graded (the morning third ends ~10:30)
    expect = any(int(h.get('hour') or 99) <= 9 for h in graded) and now.hour >= 11
    V.check('wg-score-mark', bool(marked) if expect else (None if not marked else True),
            f'{len(marked)} marked cells' + ('' if expect else f' (not expected yet: {len(graded)} graded hours today, {now:%H:%M})'))
    if not marked:
        V.check('wg-score-sheet', None, 'no marked cell to tap'); return
    tour_shot('ba-wg-score-grid', g, run='ba')
    C.tap(marked[0]['xy']); sh = C.capture(2)
    tour_shot('ba-wg-score-sheet', sh, run='ba')
    tour_shot('wg-score-sheet', sh)
    lines = [t for t in sh.all_texts if re.match(r'^\d{1,2} (AM|PM): (T said \d{1,3}%|T had no number), ', t) or re.match(r'^T said \d{1,3}%$', t)]
    V.check('wg-score-sheet', bool(lines) and any(c['label'].startswith('Close') for c in sh.clickables)
            and any(re.match(r'^(MON|TUE|WED|THU|FRI|SAT|SUN) \d{1,2} · (MORNING|MIDDAY|AFTERNOON)$', t) for t in sh.all_texts),
            ' | '.join(sh.all_texts)[:300])
    cut_off('wg-score-sheet', sh)
    cl = next((c for c in sh.clickables if c['label'].startswith('Close')), None)
    if cl:
        C.tap(cl['xy']); C.capture(1)
    else:
        V.back(); time.sleep(1)


def weather_grid():
    """The weather grid page (read only): the 3-day grid of thirds, one sky for every row, a day by the hour that
    matches T's own numbers on the server, the hour sheet, the stories, cut-offs."""
    if open_live() is None:
        return
    scroll_top()
    g = _wg_open()
    V.check('wg-button', g is not None, 'Weather grid button in the trip header')
    if g is None:
        return
    tour_shot('wg-grid', g)
    cells = _wg_cells(g)
    V.check('wg-open', len(cells) >= 6 or V.has(g, 'No forecast yet'), ' ; '.join(c['label'] for _, c in cells[:4])[:200] or 'no grid cells')
    V.check('wg-all-pill', any(re.match(r'^All \d+ sources', c['label']) for c in g.clickables), ' ; '.join(c['label'][:40] for c in g.clickables if c['label'].startswith(('All ', 'Story:')))[:200])
    rows = {}
    for (place, day, third, n, best), _c in cells:
        rows.setdefault(place, []).append((day, third, int(n), bool(best)))
    by_slot = {}
    for place, v in rows.items():
        for day, third, n, _b in v:
            by_slot.setdefault((day, third), set()).add(n)
    # every place shares one sky: one number per day-third whatever the row
    split = {k: sorted(v) for k, v in by_slot.items() if len(v) > 1}
    V.check('wg-one-sky', not split, f'{len(by_slot)} day-thirds, all rows the same' if not split else f'rows differ: {split}')
    bests = {p: sum(1 for x in v if x[3]) for p, v in rows.items()}
    V.check('wg-best-per-row', bests and all(b <= 1 for b in bests.values()) and any(b == 1 for b in bests.values()),
            ' ; '.join(f'{p[:18]} {b}' for p, b in list(bests.items())[:6]))
    # R1-11: the dates shown, never 'Next N days'
    V.check('wg-range', not any(t.startswith('Next ') and 'day' in t for t in g.all_texts)
            and any(re.match(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{1,2} [A-Z][a-z]{2}', t) for t in g.all_texts),
            ' | '.join(g.all_texts[:4])[:160])
    seen, _ = V.texts_all(2)
    V.check('wg-no-object-text', not seen_has(seen, '[object Object]') and not seen_has(seen, 'undefined') and not seen_has(seen, 'NaN'))
    # review 2, N2-7: fine-in-cloud is a cloud mark by the tier letter (label 'Fine in cloud'), never a text line under
    # the name. Rows go by tier, so a C place is below the first screen (24 Dec 2026): read on the way down, below, and
    # judged against the places the server has as fine under cloud
    marked, named, lines = set(), set(), 0
    def read_marks(st):
        nonlocal lines
        for n in (st.root.iter('node') if st.root is not None else []):
            d = (n.get('content-desc') or '').strip()
            if (n.get('text') or '').strip() == 'Fine in cloud':
                lines += 1
            if d.endswith('. Open its stop page'):
                nm = d[:-len('. Open its stop page')]
                named.add(nm)
                if any((x.get('content-desc') or '').strip() == 'Fine in cloud' or (x.get('text') or '').strip() == '\uf25d' for x in n.iter('node')):
                    marked.add(nm)
    read_marks(g)
    # a scrolling page: rows pass under the buttons mid-way by design; the page's END must clear them
    prev = None
    for _ in range(12):
        e = C.capture(0.6)
        read_marks(e)
        if prev is not None and e.all_texts == prev:
            break
        prev = e.all_texts
        C.adb('shell', 'input', 'swipe', '540', '1700', '540', '700', '450')
    try:
        want = {(r.get('stops') or {}).get('name') for r in R.rest('solver_stop_settings?needs_peaks=is.false&tier=not.is.null'
                f"&select=stop_id,stops!inner(name,trip_id)&stops.trip_id=eq.{WG_LIVE}") or []}
    except Exception as ex:
        want = None
        print(f'INFO wg-cloud-mark: fine-under-cloud places not read ({ex!r})', flush=True)
    due = sorted(n for n in named if n in (want or set()))
    V.check('wg-cloud-mark', None if not want or not due else (set(due) == marked and not lines),
            f'marked {sorted(marked)}, fine under cloud on the server and in the grid {due}, {len(named)} rows read, {lines} "Fine in cloud" text lines')
    cut_off('wg-grid-end', C.capture(1))
    scroll_top()
    g = C.capture(1)
    # stories: a story pill shows that story's numbers; All brings the all-sources numbers back
    pills = [c for c in g.clickables if c['label'].startswith('Story: ')]
    print('INFO wg stories: ' + ' ; '.join(c['label'] for c in pills)[:300], flush=True)
    if pills:
        before = {(d, t): n for (p, d, t, n, b), _c in _wg_cells(g)}
        C.tap(pills[0]['xy']); st = C.capture(2)
        after = {(d, t): n for (p, d, t, n, b), _c in _wg_cells(st)}
        V.check('wg-story', bool(after), f"{pills[0]['label'][:60]}: {len(after)} cells, {sum(1 for k in after if before.get(k) != after[k])} differ from All")
        a = next((c for c in st.clickables if c['label'].startswith('All ')), None)
        if a:
            C.tap(a['xy']); C.capture(2)
    else:
        V.check('wg-story', None, 'no story pills (sources agree, or model names unknown)')
    wg_score(g)
    scroll_top()
    # a day by the hour
    g = C.capture(1)
    dh = next((c for c in g.clickables if re.match(r'^Open .+ by the hour$', c['label'].split(' | ')[0])), None)
    if dh is None:
        V.check('wg-day-open', False, 'no day header to open'); return
    C.tap(dh['xy']); h = C.capture(3)
    tour_shot('wg-day', h)
    hours = [(m.groups(), c) for c in h.clickables for m in [WG_HOUR.match(c['label'].split(' | ')[0])] if m]
    V.check('wg-day-open', len(hours) >= 4 or V.has(h, 'No forecast yet'), f"{dh['label']}: {len(hours)} hour cells")
    V.check('wg-back-button', any(c['label'].startswith('Back to 3 days') for c in h.clickables))
    # review 2, N2-5: the day view opens straight on its hours: no story rows above it, the hours in the top half
    srows = [c['label'][:40] for c in h.clickables if c['label'].startswith('Story: ') or re.match(r'^All \d+ sources', c['label'])]
    top_y = min((c['xy'][1] for _g, c in hours), default=9999)
    V.check('wg-day-no-stories', not srows and top_y < 1300, f'story rows {srows[:3]}, first hour row at y {top_y}')
    # R1-5: sunrise / sunset in words (the Sun & Moon maths), no hour count
    V.check('wg-sun-line', any(re.match(r'^Sunrise \d{1,2}:\d{2} [AP]M · sunset \d{1,2}:\d{2} [AP]M$', t) for t in h.all_texts),
            ' | '.join(t for t in h.all_texts if 'un' in t)[:160])
    # R1-1: on today, every row's best hour is still ahead (or there is none)
    now_d = datetime.datetime.now(ZoneInfo(_wg_tz()))
    mt = re.match(r'^Open \w{3} (\d{1,2}) ', dh['label'])
    if mt and int(mt.group(1)) == now_d.day:
        late = [f'{p[:14]} {hh} {ap}' for (p, hh, ap, n, b), _c in hours if b and (int(hh) % 12 + (12 if ap == 'PM' else 0)) < now_d.hour]
        V.check('wg-best-ahead', not late, f"now {now_d:%H:%M}, best hours: " + ('; '.join(late[:4]) or 'none over'))
    else:
        V.check('wg-best-ahead', None, 'the day opened is not today')
    # the day view scrolls too: its END must clear the buttons
    prev = None
    for _ in range(12):
        e = C.capture(0.6)
        if prev is not None and e.all_texts == prev:
            break
        prev = e.all_texts
        C.adb('shell', 'input', 'swipe', '540', '1700', '540', '700', '450')
    cut_off('wg-day-end', C.capture(1))
    scroll_top()
    h = C.capture(1)
    # the hour cells are T's own numbers: the max of the hour's quarter-hours of t_weather_grid (the all-sources 'out',
    # the stop cards' number)
    srv = _wg_server()
    md = re.match(r'^Open (\w{3}) (\d{1,2}) ', dh['label'])
    if srv and md and hours:
        try:
            tz = ZoneInfo(srv.get('tz') or 'UTC')
            day = next((d for d in srv.get('days') or [] if int(d['date'][8:10]) == int(md.group(2))), None)
            per = {}
            for sl in (day or {}).get('slots') or []:
                lt = datetime.datetime.fromisoformat(str(sl['t']).replace('Z', '+00:00')).astimezone(tz)
                per.setdefault(lt.hour, []).append(int(sl['out']))
            bad = []
            for (place, hh, ap, n, _b), _c in hours:
                hr = int(hh) % 12 + (12 if ap == 'PM' else 0)
                if hr in per and int(n) != max(per[hr]):
                    bad.append(f'{place[:14]} {hh} {ap} app {n} server {max(per[hr])} ({per[hr]})')
            V.check('wg-hour-matches-server', bool(day) and not bad, f"{len(hours)} hour cells vs server: " + ('; '.join(bad[:4]) or 'all equal'))
        except Exception as e:
            V.check('wg-hour-matches-server', None, f'could not compare: {e!r}')
    else:
        V.check('wg-hour-matches-server', None, 'no server reply or no hour cells')
    if hours:
        C.tap(hours[0][1]['xy']); sh = C.capture(2)
        tour_shot('wg-sheet', sh)
        V.check('wg-sheet', any(re.match(r'^\d{1,3}%$', t.strip()) for t in sh.all_texts) and any(c['label'].startswith('Close') for c in sh.clickables),
                ' | '.join(sh.all_texts)[:160])
        # R1-7: each story box names its story
        boxes = [t for t in sh.all_texts if re.match(r'^\d+ of \d+ say$', t.strip())]
        if boxes:
            V.check('wg-sheet-names', len([t for t in sh.all_texts if re.search(r'(Grey|Mixed|Clear|grey|mixed|clear)', t)]) >= len(boxes),
                    ' | '.join(sh.all_texts)[:200])
        else:
            V.check('wg-sheet-names', None, 'no story boxes (sources agree, or model names unknown)')
        cut_off('wg-sheet', sh)
        cl = next((c for c in sh.clickables if c['label'].startswith('Close')), None)
        if cl:
            C.tap(cl['xy']); C.capture(1)
    h = C.capture(1)
    bk = next((c for c in h.clickables if c['label'].startswith('Back to 3 days')), None)
    if bk:
        C.tap(bk['xy']); g2 = C.capture(2)
        V.check('wg-back', bool(_wg_cells(g2)) or V.has(g2, 'No forecast yet'))
    # 7 Dec 2026 (Phil: "click in and go to that stop on the left bar"): a stop's name opens its stop page; Back returns
    g3 = C.capture(1)
    nm = next((c for c in g3.clickables if c['label'].split(' | ')[0].endswith('. Open its stop page')), None)
    if nm is None:
        V.check('wg-name-opens-stop', False, 'no stop name to tap: ' + ' | '.join(c['label'][:30] for c in g3.clickables[:12]))
    else:
        place = nm['label'].split(' | ')[0][:-len('. Open its stop page')]
        C.tap(nm['xy']); p3 = C.capture(4)
        seen3, _ = V.texts_all(2)
        V.check('wg-name-opens-stop', any(t.startswith(place[:18]) for t in seen3) and o3_find_label(p3, 'Weather grid') is None,
                f'{place!r}: ' + ' | '.join(seen3[:8])[:200])
        tour_shot('ba-grid-name-opened', p3, run='ba')
        V.back(); g4 = C.capture(2)
        V.check('wg-name-back', bool(_wg_cells(g4)) or V.has(g4, 'No forecast yet') or V.has(g4, 'Weather'), ' | '.join(g4.all_texts[:6])[:120])
    V.back(); time.sleep(2)
    V.check('wg-alive', C.app_alive())
    # R1-9: the 3-day layout (Teton Live's last days show fewer): the real trip, whose first 3 days have no forecast yet
    s = V.home()
    if V.find_scroll(TRIP_TETON, exact=True) or V.find_scroll(TRIP_TETON):
        time.sleep(3)
        scroll_top()
        w = _wg_open()
        if w is not None:
            tour_shot('wg-real-trip', w)
            # three day columns, with a forecast ("Open Mon 28 Dec by the hour") or without one ("No forecast"): the forecast
            # reaches the trip in its last days before the start (24 Dec 2026)
            heads = {t for t in w.all_texts if re.match(r'^Open (Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{1,2} [A-Z][a-z]{2} by the hour', t)}
            offs = sum(1 for t in w.all_texts if t == 'No forecast')
            V.check('wg-real-3-days', len(heads) == 3 or offs == 3, f'day columns {sorted(heads)}, {offs} "No forecast"; ' + ' | '.join(w.all_texts[:6])[:160])
            V.check('wg-real-range', any(re.match(r'^\w{3} \d{1,2} \w{3} to \w{3} \d{1,2} \w{3}', t) for t in w.all_texts), ' | '.join(w.all_texts[:4])[:160])
            # review 2, N2-8: no forecast on any day = no 'best slot' key, and the days say only 'No forecast yet'
            if not _wg_cells(w):
                seen_w, _ = V.texts_all(2)
                V.check('wg-real-no-key', not seen_has(seen_w, 'best slot still ahead') and not seen_has(seen_w, 'typical light')
                        and seen_has(seen_w, 'No forecast yet'), ' | '.join(t for t in seen_w if 'forecast' in t or 'best' in t or 'typical' in t)[:200])
                scroll_top()
            else:
                V.check('wg-real-no-key', None, 'the real trip has a forecast day now')
            _wg_end_cut('wg-real-grid')
            V.back(); time.sleep(1)
        else:
            V.check('wg-real-3-days', False, 'no Weather grid button on the real trip')
    else:
        V.check('wg-real-3-days', None, 'real trip row not found')
    # Faroes Live: sources that differ by day (8 / 5) and stories, the parts Teton Live's last day cannot show
    s = V.home()
    if V.has(s, 'Training trips') or V.find_scroll('Training trips'):
        s = C.capture(1)
        if V.has(s, 'Training trips'):
            V.tap_text(s, 'Training trips')
        t = C.capture(3)
        if V.tap_text(t, 'Faroes Live'):
            time.sleep(5); scroll_top()
            f = _wg_open()
            if f is not None:
                tour_shot('wg-faroes', f)
                fewer = [x for x in f.all_texts if re.search(r'\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun): \d+ of \d+', x)]
                fdays = len({m.group(2) for _l, c in _wg_cells(f) for m in [WG_CELL.match(c['label'].split(' | ')[0])] if m})
                # a day is only named when a source is missing on it: ask the server (24 Dec 2026: 8 of 8 on all three days)
                short = _wg_short_days('7e57bed0-0000-4000-8000-000000000002')
                V.check('wg-fo-fewer', None if short is None else bool(fewer) == bool(short) or fdays < 2,
                        f"screen: {' | '.join(fewer)[:160] or 'no day named'}; server days short of a source: {short}; {fdays} forecast days")
                # review 2, N2-2: the line says what the numbers are ("Fri: 4 of 8 sources")
                V.check('wg-fo-fewer-words', all(re.search(r': \d+ of \d+ sources', x) for x in fewer) if fewer else None, ' | '.join(fewer)[:160])
                st = [c for c in f.clickables if c['label'].startswith('Story: ')]
                print('INFO wg faroes stories: ' + ' ; '.join(c['label'] for c in st)[:300], flush=True)
                V.check('wg-fo-stories', bool(st), ' ; '.join(c['label'][:70] for c in st)[:240] or 'no story rows')
                if st:
                    C.tap(st[0]['xy']); f2 = C.capture(2); tour_shot('wg-faroes-story', f2)
                    a = next((c for c in f2.clickables if c['label'].startswith('All ')), None)
                    if a:
                        C.tap(a['xy']); C.capture(1)
                dh = next((c for c in C.capture(1).clickables if re.match(r'^Open .+ by the hour$', c['label'].split(' | ')[0])), None)
                if dh:
                    C.tap(dh['xy']); fd = C.capture(3); tour_shot('wg-faroes-day', fd)
                    # review 2, N2-1: a story none of whose sources reaches this day is not offered ("Story: 0 of 4")
                    zero = [c['label'] for c in fd.clickables if re.match(r'^Story: 0 of', c['label'])]
                    V.check('wg-fo-no-zero-story', not zero, ' ; '.join(zero)[:200] or 'no 0-source story rows')
                    hrs = [c for c in fd.clickables if WG_HOUR.match(c['label'].split(' | ')[0])]
                    if hrs:
                        C.tap(hrs[len(hrs) // 2]['xy']); sh = C.capture(2); tour_shot('wg-faroes-sheet', sh)
                        boxes = [x for x in sh.all_texts if re.match(r'^\d+ of \d+ say$', x.strip())]
                        named = [x for x in sh.all_texts if re.search(r'(Grey|Mixed|Clear|grey|mixed|clear)', x)]
                        V.check('wg-sheet-names', bool(boxes) and len(named) >= len(boxes), ' | '.join(sh.all_texts)[:220])
                        cut_off('wg-faroes-sheet', sh)
                        cl = next((c for c in sh.clickables if c['label'].startswith('Close')), None)
                        if cl:
                            C.tap(cl['xy']); C.capture(1)
                    _wg_end_cut('wg-faroes-day')
                V.back(); time.sleep(1)
            else:
                V.check('wg-fo-stories', False, 'no Weather grid button on Faroes Live')
        else:
            V.check('wg-fo-stories', None, 'no Faroes Live row')
    V.check('wg-alive-end', C.app_alive())


def _wg_end_cut(tag):
    """Swipe to the page's end (rows pass under the buttons mid-way by design), then the cut-off check."""
    prev = None
    for _ in range(12):
        e = C.capture(0.6)
        if prev is not None and e.all_texts == prev:
            break
        prev = e.all_texts
        C.adb('shell', 'input', 'swipe', '540', '1700', '540', '700', '450')
    cut_off(tag, C.capture(1))
    scroll_top()


# ---- sense tour ------------------------------------------------------------------------------------------------
TOUR_N = [0]


def tour_shot(tag, state=None, run=None):
    """One screen of the tour: its texts into the log (TEXT [tour-...]) and a small JPEG into the database (e2e_shot),
    because the run's artifact zip cannot be downloaded where the review happens. run: a tag after the run id
    (sense_proof saves under '<run id>-proof')."""
    import base64, io
    TOUR_N[0] += 1
    s = state if state is not None else C.capture(1)
    TOUR_CAPS.append((tag, s, SW2_CTX.get('day')))   # the sweep 2 checks read the tour's screens afterwards
    ts = [t for t in s.all_texts if t.strip()]
    print(f'TEXT [tour-{TOUR_N[0]:02d}-{tag}] ' + ' ¦ '.join(t.replace("\n", " ")[:110] for t in ts[:90]), flush=True)
    # Round 10 (run 11: every proof picture after #429 was the same Wednesday trip page): a capture holds the screen's
    # texts, not its picture, so a check handed an earlier capture photographed whatever was on screen by then. A capture
    # keeps the picture taken with it (s._shot) and reuses it; a capture never photographed is photographed only while the
    # screen still shows it (texts mostly the same), else no picture is saved (the TEXT line above is the evidence).
    name = getattr(s, '_shot', None)
    if name is None:
        if state is not None and not tour_same_screen(state):
            print(f'INFO tour shot {tag}: the screen has moved on since this capture; no picture saved (the TEXT line is it)', flush=True)
            return s
        name = C.screenshot(f'tour-{TOUR_N[0]:02d}-{tag}')
        try:
            s._shot = name
        except Exception:
            pass
    try:
        from PIL import Image
        im = Image.open(os.path.join(os.environ.get('OUT', 'out'), 'shots', name + '.png')).convert('RGB')
        im.thumbnail((720, 1600))
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=60)
        R.rpc('e2e_shot', {'p_run': os.environ.get('GITHUB_RUN_ID', 'local') + (f'-{run}' if run else ''), 'p_seq': TOUR_N[0], 'p_tag': tag[:70],
                           'p_jpeg': base64.b64encode(buf.getvalue()).decode()})
    except Exception as e:
        print(f'INFO tour shot {tag}: not saved ({e!r})', flush=True)
    return s


def tour_same_screen(state, need=0.6):
    """The screen still shows this capture (its texts mostly the same as a fresh read)."""
    try:
        now = C.capture(0.3)
    except Exception:
        return False
    a, b = set(state.all_texts), set(now.all_texts)
    if not a and not b:
        return True
    return len(a & b) / max(1, len(a | b)) >= need


def pf_cap_with(pred, caps=None):
    """An earlier capture (with its own picture) whose texts satisfy pred: the evidence screen for a check made after the
    app has moved on (round 10). caps default: every stop page read, then the day pages."""
    pool = list(caps) if caps is not None else [c for _, _, cs in PF.get('stop_pages', []) for c in cs] + \
        [c for r in (PF.get('days') or {}).values() for c in r.get('caps', [])]
    return next((c for c in pool if c is not None and any(pred(t) for t in c.all_texts)), None)


def tour_page(tag, max_swipes=7):
    """Every screenful of the page on screen, top to bottom, until it stops changing."""
    s = C.capture(1.5)
    tour_shot(f'{tag}-1', s)
    for k in range(2, max_swipes + 2):
        before = set(s.all_texts)
        C.adb('shell', 'input', 'swipe', '540', '1650', '540', '650', '700')
        s = C.capture(1.5)
        if set(s.all_texts) == before:
            break
        tour_shot(f'{tag}-{k}', s)


def sense_tour():
    """Phil, 30 Nov 2026: "you never did app testing or even running through the app to see if it even makes sense".
    A read-only walk of every screen he uses on Teton Live (writes are blocked on it): the trip page for each day left,
    Details, T's plan preview, two stop pages, the Stops tile, the trip menu and the live feeds. No pass / fail: the
    pictures and texts are read afterwards, screen by screen, for things that do not add up."""
    import subprocess
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'pillow'], check=False)
    os.makedirs(os.path.join(os.environ.get('OUT', 'out'), 'shots'), exist_ok=True)
    s = V.home()
    tour_shot('home', s)
    p = open_live()
    if p is None:
        return
    tour_shot('trip-open', p)
    now = datetime.datetime.now(ZoneInfo('America/Denver'))
    opened_stop = 0
    for off in range(0, 4):
        d = now + datetime.timedelta(days=off)
        tile = f"{d.strftime('%a')} {d.day}".upper()
        scroll_top()
        s = C.capture(1)
        hit = False
        for _ in range(6):
            if V.tap_text(s, tile, exact=True):
                hit = True; break
            C.adb('shell', 'input', 'swipe', '900', '520', '300', '520', '300'); s = C.capture(0.8)
        if not hit:
            print(f'INFO tour: no tile {tile}', flush=True); continue
        C.capture(4)
        tour_page(f'day{off}-{tile.replace(" ", "")}')
        scroll_top()
        s = scroll_find('Details')
        if s is not None and V.tap_text(s, 'Details'):
            time.sleep(1.5); tour_shot(f'day{off}-details')
            C.adb('shell', 'input', 'swipe', '540', '1650', '540', '900', '600'); tour_shot(f'day{off}-details-2')
            st = C.capture(0.5)
            V.tap_text(st, 'Less') or V.tap_text(st, 'Details')
        if off in (1, 2) and opened_stop < 2:
            # a stop page from this day: the first shoot card in the middle of the screen
            scroll_top()
            st = C.capture(1)
            for _ in range(8):
                hit = next((c for c in st.clickables if ('percent chance' in c['label'] or 'CHANCE' in c['label'] or 'Overlook' in c['label'] or 'Cabin' in c['label'] or 'Lake' in c['label'])
                            and 0.3 * 1920 <= c['xy'][1] <= 0.8 * 1920), None)
                if hit:
                    C.tap(hit['xy']); break
                C.adb('shell', 'input', 'swipe', '540', '1300', '540', '900', '500'); st = C.capture(1.2)
            if hit:
                C.capture(6)
                tour_page(f'day{off}-stop', max_swipes=9)
                opened_stop += 1
                V.back(); time.sleep(2)
        if off == 1:
            # T's plan preview (the Accept bar): look only, never accept
            scroll_top()
            st = C.capture(1)
            b = next((c for c in st.clickables if c['label'].startswith("Use T's plan") or c['label'].startswith('Use T')), None)
            if b is None:
                st2 = scroll_find("Use T's plan")
                b = next((c for c in (st2.clickables if st2 is not None else []) if c['label'].startswith('Use T')), None)
            if b is not None:
                C.tap(b['xy']); C.capture(5)
                tour_page(f'day{off}-tplan', max_swipes=4)
                st = C.capture(0.5)
                if not (V.tap_text(st, 'Cancel') or V.tap_text(st, 'Keep mine') or V.tap_text(st, 'Close')):
                    V.back()
                time.sleep(1.5)
            else:
                print('INFO tour: no Use T button; clickables: ' + ' | '.join(c['label'][:40] for c in st.clickables)[:900], flush=True)
    # the Stops tile, the trip menu, the feeds
    scroll_top()
    s = C.capture(1)
    for _ in range(5):
        if V.tap_text(s, 'ALL', exact=True) or V.tap_text(s, 'Stops', exact=True):
            C.capture(4); tour_page('stops', max_swipes=3); break
        C.adb('shell', 'input', 'swipe', '300', '520', '900', '520', '300'); s = C.capture(0.8)
    scroll_top()
    s = C.capture(1)
    print('INFO tour header clickables: ' + ' | '.join(c['label'][:50] for c in s.clickables[:25]), flush=True)
    menu = next((c for c in s.clickables if c['label'].startswith('Trip menu')), None)
    if menu:
        C.tap(menu['xy']); tour_shot('menu', C.capture(2)); V.back(); time.sleep(1)
    s = C.capture(1)
    feeds = next((c for c in s.clickables if 'feed' in c['label'].lower() or 'camera' in c['label'].lower()), None)
    if feeds:
        C.tap(feeds['xy']); C.capture(8); tour_page('feeds', max_swipes=4); V.back()
    V.check('tour-alive', C.app_alive(), f'{TOUR_N[0]} screens saved')


TETON_LIVE = '7e57bed0-0000-4000-8000-000000000003'


def tour_tap_label(pred, tag, tries=10, settle=1.2):
    """Bring a clickable whose label satisfies pred to the middle of the screen and tap it."""
    h = R.screen_h()
    s = C.capture(1)
    up = False   # not found going down and the list stopped moving: look above instead (emulator run 7, 1 Dec 2026: Mon was
                 # left scrolled to its end, so Oxbow Bend, above, was never reached)
    for _ in range(tries):
        b = next((c for c in s.clickables if pred(c['label'])), None)
        if b is not None and 0.25 * h <= b['xy'][1] <= 0.78 * h:
            C.tap(b['xy']); return True
        before = list(s.all_texts)
        if (b is not None and b['xy'][1] < 0.25 * h) or (b is None and up):
            y0 = max(int(0.45 * h), R.list_start()) if up else int(0.45 * h)   # (below a tall day header)
            C.adb('shell', 'input', 'swipe', '540', str(y0), '540', str(y0 + int(0.2 * h)), '500')
        else:
            C.adb('shell', 'input', 'swipe', '540', str(int(0.65 * h)), '540', str(int(0.45 * h)), '500')
        s = C.capture(settle)
        if b is None and list(s.all_texts) == before:
            up = not up
    print(f'INFO tour {tag}: nothing to tap; on screen: ' + ' | '.join(c['label'][:36] for c in s.clickables)[:700], flush=True)
    return False


def tour_tile(n):
    """Tap the week tile of trip day n (its label starts 'Day n,'), swiping the strip either way to find it."""
    scroll_top()
    s = C.capture(1)
    for k in range(10):
        b = next((c for c in s.clickables if c['label'].startswith(f'Day {n},')), None)
        if b is not None:
            C.tap(b['xy']); C.capture(4); return True
        seen = [int(m.group(1)) for c in s.clickables for m in [re.match(r'Day (\d+),', c['label'])] if m]
        left = bool(seen) and n < min(seen)
        ty = next((c['xy'][1] for c in s.clickables if re.match(r'Day \d+,', c['label'])), 520)
        if left:
            C.adb('shell', 'input', 'swipe', '300', str(ty), '900', str(ty), '300')
        else:
            C.adb('shell', 'input', 'swipe', '900', str(ty), '300', str(ty), '300')
        s = C.capture(0.8)
    print(f'INFO tour: no tile for day {n}', flush=True)
    return False


def tour_like_phone():
    """Make the emulator read like Phil's phone before a tour (Phil, 30 Nov 2026: "make sure you're running a real
    instance and that the data isn't skewed"): his time zone (US Eastern; the CI machine is UTC, which made 'your time'
    lines, 'forecast today' and the month's spend read as another day). The app is started after the change."""
    for cmd in (('shell', 'cmd', 'alarm', 'set-timezone', 'America/New_York'),
                ('shell', 'service', 'call', 'alarm', '3', 's16', 'America/New_York'),
                ('shell', 'setprop', 'persist.sys.timezone', 'America/New_York')):
        try:
            C.adb(*cmd)
        except Exception as e:
            print(f'INFO tour tz: {cmd[1:4]} failed ({e!r})', flush=True)
    tz = C.adb('shell', 'getprop', 'persist.sys.timezone').strip()
    now = C.adb('shell', 'date').strip()
    print(f'INFO tour like-phone: emulator time zone {tz!r}, clock {now}', flush=True)
    V.check('tour-timezone-eastern', tz == 'America/New_York', f'{tz} · {now}')
    C.adb('logcat', '-c')


def tour_blocked_report():
    """Every request the read-only test build refused during the tour: a screen that lacked data because of the test
    build, not the app, must be known before its picture is judged."""
    lines = blocked_lines()
    kinds = {}
    for l in lines:
        m = re.search(r'E2E_BLOCKED (\S+) (\S+)\s*(.*)', l)
        if not m:
            continue
        url = re.sub(r'\?.*', '', m.group(2)); url = re.sub(r'https://[^/]+', '', url)
        k = f'{m.group(1)} {url} {m.group(3).strip()}'.strip()
        kinds[k] = kinds.get(k, 0) + 1
    print(f'INFO tour blocked requests: {len(lines)} in {len(kinds)} kinds', flush=True)
    for k, n in sorted(kinds.items(), key=lambda kv: -kv[1]):
        print(f'INFO tour blocked: {n} x {k[:220]}', flush=True)


def sense_tour_deep():
    """The fuller walk (Phil, 30 Nov 2026: "run another fuller / deeper / independent run"): every day of Teton Live with
    its details, Tell T, the hold-to-mark bubble, T's plan preview where offered, the page of every distinct photo stop
    still ahead (weather opened), the Stops page, the trip menu, every tab of the old Planner screen and the live feeds.
    Read only: nothing is saved, sent or accepted. Pictures and texts go to e2e_shots / the log for review."""
    import subprocess
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'pillow'], check=False)
    os.makedirs(os.path.join(os.environ.get('OUT', 'out'), 'shots'), exist_ok=True)
    try:
        days = R.rest(f'days?trip_id=eq.{TETON_LIVE}&select=date,day_number,title,stops(name,time_label,position,time_locked)&order=date') or []
    except Exception as e:
        print(f'INFO tour deep: days not read ({e!r})', flush=True); days = []
    today = datetime.datetime.now(ZoneInfo('America/Denver')).strftime('%Y-%m-%d')
    tour_like_phone()
    LOG = ('Motel', 'Dinner', 'JAC', 'Skinny', 'Sleep', 'Depart', 'Check Out', 'Check In', 'Arrive')
    TOUR_CAPS.clear(); SW2_CTX.clear()
    tour_shot('trips-home', V.home())
    if open_live() is None:
        return
    tour_shot('trip-open')
    seen_stops = set()
    for d in days:
        n, date = d.get('day_number'), d.get('date')
        if not tour_tile(n):
            continue
        tag = f'd{n}'
        tour_page(f'{tag}-page', max_swipes=8)
        scroll_top()
        if tour_tap_label(lambda l: l.startswith('Show the details'), f'{tag} details', tries=4):
            time.sleep(1.5); tour_shot(f'{tag}-details-1')
            C.adb('shell', 'input', 'swipe', '540', '1650', '540', '900', '600'); tour_shot(f'{tag}-details-2')
            scroll_top()
            tour_tap_label(lambda l: l.startswith('Hide the details'), f'{tag} details close', tries=4)
        if date < today:
            continue
        scroll_top()
        if tour_tap_label(lambda l: l.startswith('Tell T about this day'), f'{tag} tell', tries=4):
            tour_shot(f'{tag}-tell-t', C.capture(2.5)); V.back(); time.sleep(1.5)
            if not V.has(C.capture(0.5), 'Re-plan'):
                V.back(); time.sleep(1)
        scroll_top()
        st = C.capture(1)
        use = next((c for c in st.clickables if c['label'].startswith("Use T's plan")), None)
        if use is not None:
            C.tap(use['xy']); C.capture(5)
            tour_page(f'{tag}-tplan', max_swipes=4)
            st2 = C.capture(0.5)
            if not (V.tap_text(st2, 'Cancel') or V.tap_text(st2, 'Keep mine') or V.tap_text(st2, 'Close')):
                V.back()
            time.sleep(1.5)
        names = [x['name'] for x in sorted(d.get('stops') or [], key=lambda x: x.get('position') or 0)
                 if x.get('name') and not any(w in x['name'] for w in LOG)]
        held = False
        for name in names:
            key = name.lower()
            if key in seen_stops or len(seen_stops) >= 11:
                continue
            scroll_top()
            row = lambda l, nm=name: nm[:22] in l and bool(re.match(r'\d{1,2}:\d{2} [AP]M', l))
            if not held:
                # the hold-to-mark bubble on the first photo stop of the day (look only)
                h = R.screen_h(); s0 = C.capture(1)
                for _ in range(8):
                    b = next((c for c in s0.clickables if row(c['label'])), None)
                    if b is not None and 0.25 * h <= b['xy'][1] <= 0.78 * h:
                        x, y = b['xy']
                        C.adb('shell', 'input', 'swipe', str(x), str(y), str(x), str(y), '1100')
                        tour_shot(f'{tag}-hold-mark', C.capture(1.5)); V.back(); time.sleep(1); held = True
                        break
                    C.adb('shell', 'input', 'swipe', '540', str(int(0.65 * h)), '540', str(int(0.45 * h)), '500'); s0 = C.capture(1.2)
                scroll_top()
                if not V.has(C.capture(0.5), 'Re-plan'):
                    print('INFO tour: left the trip page after the hold; reopening', flush=True)
                    if open_live() is None or not tour_tile(n):
                        break
            if not tour_tap_label(row, f'{tag} stop {name[:20]}', tries=10):
                continue
            seen_stops.add(key)
            slug = re.sub(r'[^a-z0-9]+', '-', key)[:22]
            SW2_CTX['day'] = n
            s1 = C.capture(6)
            tour_shot(f'stop-{slug}-top', s1)
            wx = next((c for c in s1.clickables if c['label'].startswith('Weather')), None)
            if wx is not None:
                C.tap(wx['xy']); tour_shot(f'stop-{slug}-weather-more', C.capture(2))
                s2 = C.capture(0.5)
                wx2 = next((c for c in s2.clickables if c['label'].startswith('Weather')), None)
                if wx2 is not None:
                    C.tap(wx2['xy']); time.sleep(1)
            tour_page(f'stop-{slug}', max_swipes=10)
            # The page was read down through Sun & Moon, whose 3D view can wedge the emulator's software graphics (run 2
            # of 1 Dec 2026: 'isn't responding' from 11:44 UTC, every later screen lost, 43 pictures). A fresh app
            # (launch restarts Android's framework when even a fresh start hangs) and back to this day for the next stop.
            if not tour_back_on_trip(n):
                print(f'INFO tour deep: could not get back to day {n} after {name[:30]}', flush=True)
                break
    # the Stops page
    if not any(c['label'].startswith('Trip menu') for c in C.capture(0.5).clickables) and not tour_back_on_trip():
        print('INFO tour deep: trip page not open for the Stops page', flush=True)
    scroll_top()
    s = C.capture(1)
    for _ in range(6):
        b = next((c for c in s.clickables if c['label'].startswith('Stops:')), None)
        if b is not None:
            C.tap(b['xy']); C.capture(4); tour_page('stops', max_swipes=7); break
        C.adb('shell', 'input', 'swipe', '300', '520', '900', '520', '300'); s = C.capture(0.8)
    # the trip menu and every tab of the old Planner screen
    scroll_top()
    s = C.capture(1)
    menu = next((c for c in s.clickables if c['label'].startswith('Trip menu')), None)
    if menu:
        C.tap(menu['xy']); m = C.capture(2); tour_shot('menu', m)
        if V.tap_text(m, 'All planner views'):
            p = C.capture(6); tour_shot('planner-open', p)
            for tab in ('Overview', 'Plans', 'Subjects', 'Map', 'Setup'):
                if V.tap_text(C.capture(0.8), tab, exact=True):
                    C.capture(5); tour_page(f'planner-{tab.lower()}', max_swipes=4)
                    scroll_top()
                else:
                    print(f'INFO tour: no planner tab {tab}', flush=True)
            V.back(); time.sleep(2)
        else:
            V.back(); time.sleep(1)
    # the live feeds
    if open_live() is not None:
        s = C.capture(1)
        feeds = next((c for c in s.clickables if c['label'].startswith('Open the live feeds')), None)
        if feeds:
            C.tap(feeds['xy']); C.capture(9); tour_page('feeds', max_swipes=15); V.back()
    SW2_CTX.clear()
    tour_blocked_report()
    V.check('tour-deep-alive', C.app_alive(), f'{TOUR_N[0]} screens saved, {len(seen_stops)} stop pages')
    try:
        sw2_checks('deep')
    except Exception as e:
        V.check('sw2-error-deep', False, f'sweep 2 checks broke: {e!r}')


def tour_back_on_trip(n=None):
    """Start the app again and reopen Teton Live (and trip day n): the 3D view can hang the emulator, and a tour leg
    must not lose every screen after it."""
    if open_live() is None:
        return False
    return True if n is None else tour_tile(n)


def sense_tour_deep2():
    """Second leg of the deeper walk (the first froze in a stop page's 3D on software graphics and lost the rest):
    the last two trip days with details, Tell T and the hold bubble, the two stop pages the first leg missed, the Stops
    page, the trip menu, every tab of the old Planner screen and the live feeds. The app is started fresh before each
    part. Read only."""
    import subprocess
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'pillow'], check=False)
    os.makedirs(os.path.join(os.environ.get('OUT', 'out'), 'shots'), exist_ok=True)
    TOUR_N[0] = 100
    TOUR_CAPS.clear(); SW2_CTX.clear()
    tour_like_phone()
    row_of = lambda name: (lambda l: name[:22] in l and bool(re.match(r'\d{1,2}:\d{2} [AP]M', l)))
    for n in (6, 7):
        if not tour_back_on_trip(n):
            continue
        tag = f'd{n}'
        tour_page(f'{tag}-page', max_swipes=8)
        scroll_top()
        if tour_tap_label(lambda l: l.startswith('Show the details'), f'{tag} details', tries=4):
            time.sleep(1.5); tour_shot(f'{tag}-details-1')
            C.adb('shell', 'input', 'swipe', '540', '1650', '540', '900', '600'); tour_shot(f'{tag}-details-2')
            scroll_top()
            tour_tap_label(lambda l: l.startswith('Hide the details'), f'{tag} details close', tries=4)
        scroll_top()
        if tour_tap_label(lambda l: l.startswith('Tell T about this day'), f'{tag} tell', tries=4):
            tour_shot(f'{tag}-tell-t', C.capture(2.5)); V.back(); time.sleep(1.5)
            if not V.has(C.capture(0.5), 'Re-plan'):
                V.back(); time.sleep(1)
    # the two stop pages the first leg did not reach (top, weather opened, three screenfuls: stops short of the 3D view)
    for n, name in ((5, 'Snake River Overlook'), (5, 'Jenny Lake')):
        if not tour_back_on_trip(n):
            continue
        if not tour_tap_label(row_of(name), f'stop {name}', tries=10):
            continue
        SW2_CTX['day'] = n
        slug = re.sub(r'[^a-z0-9]+', '-', name.lower())[:22]
        s1 = C.capture(6)
        tour_shot(f'stop-{slug}-top', s1)
        wx = next((c for c in s1.clickables if c['label'].startswith('Weather')), None)
        if wx is not None:
            C.tap(wx['xy']); tour_shot(f'stop-{slug}-weather-more', C.capture(2))
            s2 = C.capture(0.5)
            wx2 = next((c for c in s2.clickables if c['label'].startswith('Weather')), None)
            if wx2 is not None:
                C.tap(wx2['xy']); time.sleep(1)
        tour_page(f'stop-{slug}', max_swipes=3)
    # the Stops page
    if tour_back_on_trip():
        s = C.capture(1)
        for _ in range(8):
            b = next((c for c in s.clickables if c['label'].startswith('Stops:')), None)
            if b is not None:
                C.tap(b['xy']); C.capture(4); tour_page('stops', max_swipes=8); break
            ty = next((c['xy'][1] for c in s.clickables if re.match(r'Day \d+,', c['label'])), 520)
            C.adb('shell', 'input', 'swipe', '300', str(ty), '900', str(ty), '300'); s = C.capture(0.8)
    # the trip menu and every tab of the old Planner screen
    if tour_back_on_trip():
        s = C.capture(1)
        menu = next((c for c in s.clickables if c['label'].startswith('Trip menu')), None)
        if menu:
            C.tap(menu['xy']); m = C.capture(2); tour_shot('menu', m)
            if V.tap_text(m, 'All planner views') or tour_tap_label(lambda l: 'planner views' in l, 'planner views', tries=2):
                p = C.capture(7); tour_shot('planner-open', p)
                print('INFO tour planner clickables: ' + ' | '.join(c['label'][:30] for c in p.clickables[:30]), flush=True)
                for tab in ('Overview', 'Plans', 'Subjects', 'Map', 'Setup'):
                    st = C.capture(0.8)
                    if V.tap_text(st, tab, exact=True) or V.tap_text(st, tab.upper(), exact=True):
                        C.capture(5); tour_page(f'planner-{tab.lower()}', max_swipes=4)
                        scroll_top()
                    else:
                        print(f'INFO tour: no planner tab {tab}', flush=True)
    # the live feeds
    if tour_back_on_trip():
        s = C.capture(1)
        feeds = next((c for c in s.clickables if c['label'].startswith('Open the live feeds')), None)
        if feeds:
            C.tap(feeds['xy']); C.capture(10); tour_page('feeds', max_swipes=15)
    SW2_CTX.clear()
    tour_blocked_report()
    V.check('tour-deep2-alive', C.app_alive(), f'{TOUR_N[0] - 100} screens saved')
    try:
        sw2_checks('deep2')
    except Exception as e:
        V.check('sw2-error-deep2', False, f'sweep 2 checks broke: {e!r}')


# ---- sweep 2 proof checks (3 Dec 2026) -----------------------------------------------------------------------------
# The second walk-through's fixes (app branch claude/sense-sweep2): each check reads the screens the deep tours already
# saved (TOUR_CAPS: tag, capture, trip day of a stop page) against Teton Live as the server has it now. A state that is
# not on screen is a SKIP with its reason, never a pass.
TOUR_CAPS = []        # (tag, capture, day number or None), filled by tour_shot
SW2_CTX = {}          # 'day': the trip day whose stop page the tour is reading
SW2_NAILED_DAY = r'^Nailed (Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b'
SW2_WD = r'(Today|Yesterday|Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b'
ROBOT_TRIP = '7e57bed0-0000-4000-8000-000000000004'


def sw2_slug(name):
    return re.sub(r'[^a-z0-9]+', '-', (name or '').lower())[:22]


def sw2_texts(c):
    """Every text and accessibility label of the app's nodes on a capture (labels hold words the plain texts may not)."""
    out = []
    for n in (c.root.iter('node') if c.root is not None else []):
        if n.get('package') != V.PKG:
            continue
        for k in ('text', 'content-desc'):
            v = (n.get(k) or '').strip()
            if v:
                out.append(v)
    return out


def sw2_caps(rx):
    return [(t, c, d) for t, c, d in TOUR_CAPS if re.match(rx, t)]


def sw2_check(name, ok, detail, cap=None):
    V.check(name, ok, re.sub(r'\s+', ' ', str(detail))[:600])
    if cap is not None and ok is not None:
        try:
            tour_shot(f'{name}', cap, run='sw2')
        except Exception as e:
            print(f'INFO sw2 shot {name}: {e!r}', flush=True)


def sw2_stop_pages(srv):
    """The stop pages the tour read: {(day, slug): {'stop': server stop or None, 'caps': [...]}}."""
    pages = {}
    for tag, c, day in sw2_caps(r'^stop-'):
        m = re.match(r'^stop-(.+?)-(top|weather-more|\d+)$', tag)
        if not m:
            continue
        slug = m.group(1)
        pg = pages.setdefault((day, slug), {'stop': None, 'caps': []})
        pg['caps'].append(c)
        if pg['stop'] is None:
            d = srv['by_n'].get(day) if day is not None else None
            pool = (d['stops'] if d else []) or [s for dd in srv['days'] for s in dd['stops']]
            pg['stop'] = next((s for s in pool if sw2_slug(s['name']) == slug), None)
    return pages


def sw2_checks(leg):
    """sw2-* checks on the screens this tour leg saved (leg 'deep' or 'deep2')."""
    try:
        srv = pf_server()
    except Exception as e:
        V.check(f'sw2-server-{leg}', False, f'Teton Live not read from the server: {e!r}'); return
    days = srv['days']
    trip_over = bool(days) and all(srv['finished'](d['date']) for d in days)
    fin_n = {d['day_number'] for d in days if srv['finished'](d['date'])}
    day_caps = [(t, c, int(re.match(r'^d(\d+)-', t).group(1))) for t, c, _ in sw2_caps(r'^d\d+-(page|details)-')]
    trip_caps = [c for t, c, _ in sw2_caps(r'^(trip-open|d\d+-page-\d+)$')]
    top_caps = [c for t, c, _ in sw2_caps(r'^(trip-open|d\d+-page-[12])$')]
    fin_caps = [(c, n) for t, c, n in day_caps if n in fin_n]
    pages = sw2_stop_pages(srv)
    print(f'INFO sw2 ({leg}): trip over {trip_over}, finished days {sorted(fin_n)}, {len(TOUR_CAPS)} screens, '
          f'{len(pages)} stop pages: ' + ', '.join(f"d{k[0]} {k[1]}" for k in pages), flush=True)

    # sw2-trip-over: the bar says 'The trip is over' and offers nothing (sweep 2, A-1 / C-1)
    if not top_caps:
        sw2_check('sw2-trip-over', None, 'trip page not read')
    else:
        said = [c for c in top_caps if any('The trip is over' in t for t in sw2_texts(c))]
        tom = [t for c in trip_caps for t in sw2_texts(c) if 'Re-plan from tomorrow on' in t or t.startswith('Re-plan: from tomorrow on')]
        every = [t[:80] for c in trip_caps for t in sw2_texts(c) if 'covers every day left' in t]
        if trip_over:
            sw2_check('sw2-trip-over', bool(said) and not tom and not every,
                      f"server: every day over; 'The trip is over' on {len(said)} of {len(top_caps)} top screens; "
                      f"'Re-plan from tomorrow on' {tom[:2]}; 'covers every day left' {every[:2]}", said[0] if said else top_caps[0])
        else:
            sw2_check('sw2-trip-over', False if said else None,
                      f"server: the trip is not over (today {srv['today']}); 'The trip is over' shown on {len(said)} screens",
                      said[0] if said else None)

    # sw2-not-marked: a past unmarked row reads 'Not marked', no history card 'Done' (sweep 2 #2)
    need = [s for d in days if d['day_number'] in fin_n for s in d['stops'] if s['shoot'] and s['tier'] and not s['status']]
    if not fin_caps:
        sw2_check('sw2-not-marked', None, f'no finished day read (finished days {sorted(fin_n)})')
    else:
        nm = [(c, n) for c, n in fin_caps if 'Not marked' in c.all_texts]
        done = [f'day {n}' for c, n in fin_caps if 'Done' in c.all_texts]
        if done:
            ok = False
        elif need:
            ok = bool(nm)
        else:
            ok = None
        sw2_check('sw2-not-marked', ok, f"server: {len(need)} unmarked rated rows on finished days ({', '.join(s['name'][:18] for s in need[:4])}); "
                  f"'Not marked' on {len(nm)} screens (days {sorted({n for _, n in nm})}); history 'Done' on {done[:4]}",
                  (nm[0][0] if nm else fin_caps[0][0]))

    # sw2-no-amber-past: drives into rows of a finished day give minutes only (sweep 2, A-3)
    drives, amber = [], []
    for c, n in fin_caps:
        for t in c.all_texts:
            m = PF_DRIVE.match(t.strip())
            if m:
                drives.append(t)
                if m.group(4):
                    amber.append(f'day {n}: {t[:70]}')
            elif re.search(r'drive, (arrives .* late|but the stops overlap)', t):
                amber.append(f'day {n}: {t[:70]}')
    sw2_check('sw2-no-amber-past', (not amber) if (drives or amber) else None,
              f"finished days: {len(drives)} drive lines ({', '.join(sorted(set(drives))[:4])}); late / overlap lines {amber[:4]}"
              if (drives or amber) else 'no drive line read on a finished day',
              next((c for c, n in fin_caps if any(PF_DRIVE.match(t.strip()) for t in c.all_texts)), None))

    # sw2-stop-not-marked: the page of an unmarked visit that is over says 'Not marked'; no tile 'Over' / 'Earlier' (#2)
    old_tile, ev, bad, evcap = [], [], [], None
    for (day, slug), pg in pages.items():
        tx = [t for c in pg['caps'] for t in sw2_texts(c)]
        old_tile += [f'{slug}: {t}' for t in tx if t in ('Over', 'Earlier')]
        s = pg['stop']
        if s and s['shoot'] and s['tier'] and not s['status'] and srv['over'](s):
            if 'Not marked' in tx and 'Not shot yet' not in tx:
                ev.append(f"{s['date']} {s['name'][:22]}"); evcap = evcap or next((c for c in pg['caps'] if 'Not marked' in sw2_texts(c)), None)
            else:
                bad.append(f"{s['date']} {s['name'][:22]}: Not marked {'Not marked' in tx}, Not shot yet {'Not shot yet' in tx}")
                evcap = evcap or pg['caps'][0]
    ok = False if (old_tile or bad) else (True if ev else None)
    sw2_check('sw2-stop-not-marked', ok, f"over + unmarked pages saying 'Not marked': {ev[:4]}; wrong {bad[:3]}; old tile words {old_tile[:4]}"
              if (ev or bad or old_tile) else f'no stop page of an unmarked visit that is over was read ({len(pages)} pages)', evcap)

    # sw2-nailed-day: a nailed place's page names the day ('Nailed Sat', 'Nailed Sat 28 Nov'), not 'Nailed it' (#8)
    good, bad, cap = [], [], None
    for (day, slug), pg in pages.items():
        s = pg['stop']
        if not s or s['status'] != 'nailed':
            continue
        tx = [t for c in pg['caps'] for t in sw2_texts(c)]
        named = sorted({t[:40] for t in tx if re.match(SW2_NAILED_DAY, t)})
        own = any(t.startswith('You marked this visit') for t in tx)
        old = sorted({t[:40] for t in tx if t in ('Nailed it', 'Nailed: done for this trip') or t.startswith('You marked it: ')})
        if named:
            good.append(f"{s['date']} {s['name'][:20]}: {named[:2]}"); cap = cap or next(c for c in pg['caps'] if any(re.match(SW2_NAILED_DAY, t) for t in sw2_texts(c)))
        elif old and not own:
            bad.append(f"{s['date']} {s['name'][:20]}: {old[:2]}"); cap = cap or pg['caps'][0]
    sw2_check('sw2-nailed-day', False if bad else (True if good else None),
              f'nailed pages naming the day: {good[:3]}; old words {bad[:3]}' if (good or bad) else 'no stop page of a nailed place was read (or only its own visit day)', cap)

    # sw2-no-model-talk: no 'hPa' / 'Open-Meteo' / 'models' on a stop page (#10)
    seen_wx, talk, cap = 0, [], None
    for (day, slug), pg in pages.items():
        for c in pg['caps']:
            tx = sw2_texts(c)
            if any(t.startswith('Weather') or 'Compare forecasts' in t or "Peaks: T's forecast" in t or 'Check this forecast' in t for t in tx):
                seen_wx += 1
            for t in tx:
                if re.search(r'\bhPa\b|open-meteo|\bmodels\b', t, re.I):
                    talk.append(f'{slug}: {t[:60]}'); cap = cap or c
    sw2_check('sw2-no-model-talk', (not talk) if seen_wx else (False if talk else None),
              f'{seen_wx} stop-page screens with weather; model / hPa / Open-Meteo words {talk[:4]}' if (seen_wx or talk) else 'no stop page weather read',
              cap or next((c for pg in pages.values() for c in pg['caps'] if any('Compare forecasts' in t for t in sw2_texts(c))), None))

    # sw2-chart-labels: 'BEST OF DAY', never 'BEST' alone; labels not drawn on each other (#9 / #11)
    good, bad, cap = [], [], None
    for (day, slug), pg in pages.items():
        labs, over = pf_chart_overlap(pg['caps'])
        alone = [t for c in pg['caps'] for t in c.all_texts if t == 'BEST']
        named = [t for c in pg['caps'] for t in c.all_texts if t == 'BEST OF DAY']
        if not labs and not alone:
            if named:   # the band's label read, but no GOOD BET line to measure the labels' places against
                good.append(f"{slug}: 'BEST OF DAY' (no GOOD BET line: overlap not measured)")
                cap = cap or next((c for c in pg['caps'] if 'BEST OF DAY' in c.all_texts), None)
            continue
        if over or alone:
            bad.append(f"{slug}: overlaps {over[:2]}, 'BEST' alone {len(alone)}")
            cap = cap or next((c for c in pg['caps'] if any(t.startswith('GOOD BET') for t in c.all_texts)), pg['caps'][0])
        else:
            good.append(f"{slug}: {[l[0] for l in labs][:4]}")
            cap = cap or next((c for c in pg['caps'] if any(t.startswith('GOOD BET') for t in c.all_texts)), None)
    sw2_check('sw2-chart-labels', False if bad else (True if good else None),
              f'charts: {good[:3]}; problems {bad[:3]}' if (good or bad) else 'no stop page chart read', cap)

    # sw2-past-camera-day: an over visit's picture chip names its day, never 'live' (#14)
    good, bad, cap = [], [], None
    for (day, slug), pg in pages.items():
        s = pg['stop']
        if not s or not srv['over'](s):
            continue
        for c in pg['caps']:
            tx = sw2_texts(c)
            for t in tx:
                m = re.match(r'^\d+ cameras? · (.+?)(?: ›)?$', t)
                if m:
                    rest = m.group(1)
                    if re.match(SW2_WD, rest) and not re.search(r'\blive\b', rest, re.I):
                        good.append(f'{slug}: {t[:44]}'); cap = cap or c
                    else:
                        bad.append(f'{slug}: {t[:44]}'); cap = c
                elif t.startswith('Picture taken '):
                    good.append(f'{slug}: {t[:44]}'); cap = cap or c
                elif re.match(r'^live\b', t, re.I) and len(t) < 25:
                    bad.append(f'{slug}: chip {t!r}'); cap = c
    sw2_check('sw2-past-camera-day', False if bad else (True if good else None),
              f'over visits: {sorted(set(good))[:3]}; wrong {bad[:3]}' if (good or bad) else 'no camera line on a stop page of a visit that is over', cap)

    # sw2-3d-if-clear: '· if clear' beside 'in the sun' in the 3D status line (#15)
    good, bad, cap = [], [], None
    for (day, slug), pg in pages.items():
        for c in pg['caps']:
            for t in sw2_texts(c):
                if 'You: ' in t and re.search(r'in the sun|in shad|no sun', t) and 'in the sun' in t:
                    if 'if clear' in t or 'if the sky is clear' in t:
                        good.append(f'{slug}: {t[:70]}'); cap = cap or c
                    else:
                        bad.append(f'{slug}: {t[:70]}'); cap = c
    if bad and good:
        # the plain text and its label are two nodes: a text without the tag is fine when its own label carries it
        bad = [b for b in bad if not any(g.split(': ', 1)[0] == b.split(': ', 1)[0] for g in good)]
    sw2_check('sw2-3d-if-clear', False if bad else (True if good else None),
              f'3D sun lines: {sorted(set(good))[:2]}; without "if clear" {bad[:2]}' if (good or bad) else 'no 3D line with something in the sun was read', cap)

    # sw2-tally-not-marked: the Stops page counts unmarked places that are over as 'N not marked' (C-3)
    places = {}
    for d in days:
        for s in d['stops']:
            if not (s['shoot'] and s['tier']):
                continue
            k = s.get('photo_group') or s['name'].strip().lower()
            p = places.setdefault(k, {'name': s['name'], 'status': None, 'over': True})
            p['status'] = p['status'] or s['status']
            p['over'] = p['over'] and srv['over'](s)
    unm = [p['name'] for p in places.values() if not p['status'] and p['over']]
    todo = [p['name'] for p in places.values() if not p['status'] and not p['over']]
    stops_caps = [c for t, c, _ in sw2_caps(r'^stops-\d+$')]
    tallies = [t for c in stops_caps for t in c.all_texts if re.match(r'^\d+ (to shoot|not marked|to redo|nailed)( · |$)', t)]
    order = ['to shoot', 'not marked', 'to redo', 'nailed']
    disorder = [t for t in tallies if [order.index(w) for w in re.findall(r'\d+ (to shoot|not marked|to redo|nailed)', t)]
                != sorted(order.index(w) for w in re.findall(r'\d+ (to shoot|not marked|to redo|nailed)', t))]
    nm_n = sum(int(x) for t in tallies for x in re.findall(r'(\d+) not marked', t))
    ts_n = sum(int(x) for t in tallies for x in re.findall(r'(\d+) to shoot', t))
    if not tallies:
        ok = None
    elif disorder or (not todo and ts_n):
        ok = False
    elif unm:
        ok = nm_n > 0
    else:
        ok = None
    sw2_check('sw2-tally-not-marked', ok, f"server: {len(unm)} unmarked places all over ({', '.join(x[:16] for x in unm[:4])}), {len(todo)} with a visit ahead; "
              f"tallies {tallies[:6]} (not marked {nm_n}, to shoot {ts_n}); out of order {disorder[:2]}" if tallies else 'Stops page tallies not read',
              next((c for c in stops_caps if any(re.match(r'^\d+ (to shoot|not marked|to redo|nailed)', t) for t in c.all_texts)), None))

    # sw2-trips-count: the Training trips row leaves the robot trip out of its counts (C-14)
    home = [c for t, c, _ in sw2_caps(r'^trips-home$')]
    shown = None
    for c in home:
        for t in c.all_texts:
            m = re.search(r'(\d+) running on live weather', t)
            if m:
                shown = (int(m.group(1)), t)
            elif t.startswith('None running'):
                shown = (0, t)
    try:
        tr = R.rest('trips?select=id,training_of,training_until,archived&training_of=not.is.null') or []
    except Exception as e:
        tr = None; print(f'INFO sw2 trips: {e!r}', flush=True)
    if not home or shown is None or tr is None:
        sw2_check('sw2-trips-count', None, 'trips list not read' if not home else ('no running count on it' if shown is None else 'training trips not read from the server'))
    else:
        dates = {datetime.datetime.now(ZoneInfo('America/Denver')).strftime('%Y-%m-%d'), datetime.datetime.utcnow().strftime('%Y-%m-%d')}
        run = lambda t, today: not t.get('archived') and bool(t.get('training_until')) and today <= t['training_until']
        new = {sum(1 for t in tr if t['id'] != ROBOT_TRIP and run(t, dt)) for dt in dates}
        old = {sum(1 for t in tr if run(t, dt)) for dt in dates}
        robot_runs = any(run(t, dt) for t in tr if t['id'] == ROBOT_TRIP for dt in dates)
        ok = None if not robot_runs else (shown[0] in new and shown[0] not in old)
        sw2_check('sw2-trips-count', ok, f"shown {shown[1]!r}; server running without the robot trip {sorted(new)}, with it {sorted(old)}"
                  + ('' if robot_runs else ' (robot trip not running: the two counts are the same, nothing to tell)'), home[0])

    # sw2-dark-camera: a picture labelled dark reads 'Too dark to read', never 'Peaks hidden' (C-9)
    cam_caps = [c for t, c, _ in sw2_caps(r'^(feeds-\d+|planner-overview-\d+|stop-.+)$')]
    try:
        since = (datetime.datetime.utcnow() - datetime.timedelta(hours=30)).strftime('%Y-%m-%dT%H:%M:%SZ')
        fr = R.rest(f'webcam_frames?select=camera_code,label,captured_at,stale&camera_code=like.GT-*&label=not.is.null&captured_at=gte.{since}'
                    f'&order=captured_at.desc&limit=600') or []
        cams = R.rest('webcam_cameras?select=code,name&code=like.GT-*') or []
    except Exception as e:
        fr, cams = None, []; print(f'INFO sw2 frames: {e!r}', flush=True)
    newest = {}
    for f in fr or []:
        if not f.get('stale'):
            newest.setdefault(f['camera_code'], f['label'])
    dark = [c for c in cams if newest.get(c['code']) == 'dark']
    too, hid, cap = [], [], None
    for c in cam_caps:
        tx = c.all_texts
        if any('Too dark to read' in t for t in tx):
            too.append(next(t[:50] for t in tx if 'Too dark to read' in t)); cap = cap or c
        if any(re.match(r'^Too dark\b(?! to read)', t) for t in tx):
            hid.append('old word: ' + next(t[:40] for t in tx if re.match(r'^Too dark\b(?! to read)', t))); cap = c
        for i, t in enumerate(tx):
            cam = next((k for k in dark if k['name'][:18] and k['name'][:18] in t), None)
            if cam:
                near = tx[i + 1:i + 6]
                if any(x.startswith('Peaks hidden') for x in near):
                    hid.append(f"{cam['code']}: {[x[:30] for x in near if x.startswith('Peaks hidden')][:1]}"); cap = c
                elif any('Too dark to read' in x for x in near):
                    too.append(f"{cam['code']} reads Too dark to read")
    sw2_check('sw2-dark-camera', False if hid else (True if too else None),
              f"server newest readings labelled dark: {[k['code'] for k in dark]}; 'Too dark to read' {sorted(set(too))[:3]}; wrong {hid[:3]}"
              if (too or hid) else f"no dark picture on the camera screens read (server: newest labelled dark {[k['code'] for k in dark]}, {len(cam_caps)} screens)", cap)

    # sw2-old-planner-words: T's guesses, not 'my guesses' / 'MY GUESS'; 'OUT OF 10' only over numbers (C-6 / C-7)
    pl = [(t, c) for t, c, _ in sw2_caps(r'^planner-')]
    if not pl:
        sw2_check('sw2-old-planner-words', None, 'old Planner screens not read')
    else:
        bad = sorted({t[:40] for _, c in pl for t in sw2_texts(c) if re.search(r'\bmy guess(es)?\b', t, re.I)})
        ov = [c for t, c in pl if t.startswith('planner-overview')]
        ovx = [t for c in ov for t in c.all_texts]
        head = next((t for t in ovx if t.startswith('ALL DAYS')), None)
        nums = [t for t in ovx if re.search(r'\b\d+/10\b', t)]
        if head and 'OUT OF 10' in head and not nums:
            bad.append(f'{head!r} with no N/10 on the Overview')
        if 'Day over' in ovx:
            bad.append("Overview still says 'Day over'")
        tg = sorted({t[:40] for _, c in pl for t in c.all_texts if "T's guess" in t or "T'S GUESS" in t})
        sw2_check('sw2-old-planner-words', not bad, f"Overview heading {head!r} ({len(nums)} N/10 numbers); T's guesses words {tg[:3]}; wrong {bad[:4]}",
                  next((c for _, c in pl if any(re.search(r'\bmy guess', t, re.I) for t in c.all_texts)), ov[0] if ov else pl[0][1]))

    # sweep 2 review leftovers (4 Dec 2026, df2c88f) ------------------------------------------------------------------
    # sw2-no-false-stuck (N1): a camera that saved pictures until near sunset never reads 'stopped at <earlier time>'
    try:
        since2 = (datetime.datetime.utcnow() - datetime.timedelta(hours=30)).strftime('%Y-%m-%dT%H:%M:%SZ')
        fr2 = R.rest(f'webcam_frames?select=camera_code,captured_at,stale&camera_code=like.GT-*&captured_at=gte.{since2}&order=captured_at.desc&limit=1000') or []
    except Exception as e:
        fr2 = None; print(f'INFO sw2 frames2: {e!r}', flush=True)
    den = ZoneInfo('America/Denver')
    late = {}  # camera code -> local dates with a picture at or after 4 PM
    for f in fr2 or []:
        if f.get('stale'):
            continue
        lt = datetime.datetime.fromisoformat(f['captured_at'].replace('Z', '+00:00')).astimezone(den)
        if lt.hour >= 16:
            late.setdefault(f['camera_code'], set()).add(lt.strftime('%Y-%m-%d'))
    false_stuck, stuck_ok, cap = [], [], None
    for c in cam_caps:
        tx = c.all_texts
        for i, t in enumerate(tx):
            m = re.search(r'stopped at (?:\w{3} )?(\d{1,2}):(\d\d) ([AP]M)', t)
            if not m:
                continue
            h = int(m.group(1)) % 12 + (12 if m.group(3) == 'PM' else 0)
            near = ' '.join(tx[max(0, i - 4):i + 1])
            cam = next((k for k in cams if k['name'][:18] and k['name'][:18] in near), None)
            if not cam:
                continue
            if h < 16 and late.get(cam['code']):
                false_stuck.append(f"{cam['code']}: {t[:50]}"); cap = cap or c
            else:
                stuck_ok.append(f"{cam['code']}: {t[:40]}")
    sw2_check('sw2-no-false-stuck', False if false_stuck else (True if cam_caps and fr2 is not None else None),
              f"'stopped at' on cameras that saved a picture after 4 PM: {false_stuck[:4]}; other stopped words {stuck_ok[:3]}; "
              f"{len(cam_caps)} camera screens, cameras with a picture after 4 PM {sorted(late)[:8]}", cap)

    # sw2-forecast-age (N2): the stop card says 'forecast T used', never "Peaks: T's forecast" (Feeds' word for the newest pull)
    used, old_w, cap = [], [], None
    for (day, slug), pg in pages.items():
        for c in pg['caps']:
            for t in sw2_texts(c):
                if 'Peaks: forecast T used' in t:
                    used.append(f'{slug}: {t[:50]}')
                if "Peaks: T's forecast" in t:
                    old_w.append(f'{slug}: {t[:50]}'); cap = cap or c
    sw2_check('sw2-forecast-age', False if old_w else (True if used else None),
              f"'forecast T used' {used[:2]}; old words {old_w[:2]}" if (used or old_w) else 'no stop-page weather foot read', cap)

    # sw2-after-sunset-past (N3): a finished row that started after sunset reads 'After sunset'
    dp = [(t, c) for t, c, _ in sw2_caps(r'^d\d+-page')]
    aft = sorted({t for t, c in dp if any(x == 'After sunset' for x in sw2_texts(c))})
    sw2_check('sw2-after-sunset-past', True if aft else None,
              f"day-page screens with 'After sunset': {aft[:4]}" if aft else f'no After sunset row on the {len(dp)} day-page screens read',
              next((c for t, c in dp if t in aft), None))

    # sw2-nailed-tile (N4): a nailed place's day tiles name the day it was nailed ('Thursday 3 Dec: nailed Friday')
    named_t, bare_t, cap = [], [], None
    for (day, slug), pg in pages.items():
        s = pg['stop']
        if not s or s['status'] != 'nailed':
            continue
        for c in pg['caps']:
            for t in sw2_texts(c):
                if re.match(r'^\w+day \d+ \w+: nailed \w+day\b', t):
                    named_t.append(t[:45]); cap = cap or c
                elif re.match(r'^\w+day \d+ \w+: nailed\.', t):
                    bare_t.append(t[:45])
    sw2_check('sw2-nailed-tile', True if named_t else None,
              f'tiles naming the nailed day {sorted(set(named_t))[:3]}; tiles of the nail day itself {sorted(set(bare_t))[:2]}', cap)

# ---- sense proof ---------------------------------------------------------------------------------------------------
# Phil, 30 Nov / 1 Dec 2026: the 50 walk-through findings are fixed on claude/sense-fixes; nothing reaches his phone until
# each is proven on the emulator. One CHECK proof-<id> per item of scratchpad/sense/PROOF.md, each with the text it read
# as evidence and a screenshot saved to e2e_shots (run '<run id>-proof', tag 'proof-<id>'). Teton Live, read only: the
# press-and-hold bubble is closed with Back, nothing is marked, sent or accepted. Every check holds at any hour of the
# trip's day (America/Denver): what a check expects branches on whether a stop's own time has passed.
PROOF_RUN = 'proof'
WD3 = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')
VERDICT_WORDS = ('Good bet', 'Toss-up', 'Long shot', 'Skip')
PF_TIME = re.compile(r'^~?\s*(\d{1,2}):(\d\d)\s*([AP]M)$', re.I)
# round 15 (N7-5): a row T only retimes reads ", new time in T's plan" (was ", new in T's plan", the added rows' words);
# pf_rows keeps flag ", new in T's plan" for both (every older check) and says which in 'retimed'
PF_ROW = re.compile(r"^(\d{1,2}:\d\d [AP]M) (.+?)(, new in T's plan|, new time in T's plan|, not in T's plan)?$")
PF_PCT = re.compile(r'^(\d{1,3})(?:%$| percent chance\b)')
PF_HEAD = re.compile(r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) \d{1,2} (January|February|March|April|May|June|July|August|'
                     r'September|October|November|December)$')
PF_DRIVE = re.compile(r'^(?:(\d+) min|(\d+)h(?: (\d+)m)?)( drive, arrives .+ late| drive, (-?\d+) min between stops| drive, but the stops overlap by .+)?$')
PF = {}          # what the proof run has read so far (shared between steps)
PROOF_IDS = ('LA1', 'LA2', 'LA4', 'LA6', 'LA7', 'LA8', 'LA9', 'LA10', 'LA-strip', 'NEW1', 'NEW2', 'NEW3', 'NEW4', 'NEW5', 'NEW6', 'T1', 'T2', 'T3', 'T3b', 'T4', 'T5', 'T5b', 'T6', 'T7', 'T8', 'T9', 'T10', 'T11', 'T12', 'T13', 'T15', 'T16', 'T17', 'T18', 'T19',
             'T20', 'T21', 'T22', 'X1', 'X2', 'X3', 'X4', 'X5', 'X6', 'X7', 'X8', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'S8', 'S9', 'S10',
             'S11', 'S12', 'S13', 'S14', 'S15', 'S16', 'S17', 'S18', 'S21',
             # round 8 (second independent review, 1 Dec 2026)
             'NEWER1', 'NEWER2', 'NEWER3', 'NEWER4', 'NEWER5', 'NEWER6', 'NEWER7', 'NEWER8', 'NEWER9', 'NEWER10',
             # round 10 (third independent review, run 11)
             'R3-1', 'R3-2', 'R3-3', 'R3-4', 'R3-5', 'R3-6', 'R3-7', 'R3-8', 'R3-9', 'R3-10', 'R3-11', 'R3-12', 'T10b', 'T11b',
             'S2b', 'NEW5b', 'NEWER8b',
             # round 12 (fourth review, run 13)
             'R4-1', 'R4-2', 'R4-3', 'R4-4', 'R4-5', 'R4-6', 'R4-7', 'R3-4b',
             # round 13 (fifth review, run 15)
             'N5-1', 'N5-2', 'N5-3', 'N5-4', 'N5-6', 'N5-7', 'N5-8', 'R3-4c',
             # round 14 (sixth review, run 17)
             'N6-1', 'N6-2', 'N6-3', 'N6-4', 'N6-4b', 'N6-6', 'N6-6b', 'N6-7', 'N6-8', 'N5-6b', 'TLEN',
             # round 15 (seventh review, run 18)
             'N7-4', 'N7-5', 'N7-5b', 'N7-5c', 'N6-1b', 'N7-9', 'R3-4d', 'N7-8', 'N7-2', 'N7-6', 'N7-7', 'N7-1', 'N5-6c')


def pf_min(label):
    m = PF_TIME.match((label or '').strip())
    if not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == 'PM' else 0)
    return h * 60 + int(m.group(2))


def pf_hm(minutes):
    return f'{minutes} min' if minutes < 60 else (f'{minutes // 60}h {minutes % 60}m' if minutes % 60 else f'{minutes // 60}h')


def pf_short(n):
    """The app's shortStop: 'Shane Cabins + Gros Ventre River' -> 'Shane Cabins'."""
    s = re.split(r'\s+[—–-]\s+|\s+\+\s+|,\s+|–', n or '')[0]
    return re.sub(r'\s*\(.*\)\s*$', '', s).strip()


def pf_clock_order(stops):
    """The app's clockOrder: by each row's own time; a row with no time keeps its place after the rows before it."""
    top, keyed = -1.0, []
    for i, s in enumerate(stops):
        m = pf_min(s.get('time_label'))
        k = m if m is not None else top + 0.01
        top = max(top, k)
        keyed.append((k, i, s))
    return [s for _, _, s in sorted(keyed, key=lambda x: (x[0], x[1]))]


def pf_sun(lat, lng, when):
    """Sun altitude and azimuth (degrees) at a place and an aware datetime (low-precision solar formulas, ~1 min)."""
    import math
    n = when.timestamp() / 86400 + 2440587.5 - 2451545.0
    L = (280.460 + 0.9856474 * n) % 360
    g = math.radians((357.528 + 0.9856003 * n) % 360)
    lam = math.radians(L + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    eps = math.radians(23.439 - 0.0000004 * n)
    ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))
    dec = math.asin(math.sin(eps) * math.sin(lam))
    gmst = (18.697374558 + 24.06570982441908 * n) % 24
    ha = math.radians((gmst * 15 + lng) % 360) - ra
    la = math.radians(lat)
    alt = math.asin(math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha))
    az = (math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(dec) * math.cos(la))) + 180) % 360
    return math.degrees(alt), az


def pf_sunset_min(lat, lng, date):
    """Minutes after local midnight (trip time) when the sun sets at the stop (altitude -0.833, the app's SUN_UP_GEO)."""
    tz = ZoneInfo('America/Denver')
    d = datetime.date.fromisoformat(date)
    for m in range(12 * 60, 21 * 60):
        t = datetime.datetime(d.year, d.month, d.day, m // 60, m % 60, tzinfo=tz)
        if pf_sun(lat, lng, t)[0] < -0.833:
            return m
    return None


def pf_server():
    """Teton Live as the server has it now: days, stops in stored order, ratings and marks; and what 'now' is there."""
    days = R.rest(f'days?trip_id=eq.{TETON_LIVE}&select=id,date,day_number,title,stops(id,name,time_label,duration_minutes,shot_type,'
                  f'position,time_locked,lat,lng,photo_group)&order=date') or []
    ids = [s['id'] for d in days for s in (d.get('stops') or [])]
    sets = {}
    for i in range(0, len(ids), 40):
        for r in R.rest(f"solver_stop_settings?stop_id=in.({','.join(ids[i:i + 40])})&select=stop_id,tier,shot_status,needs_peaks") or []:
            sets[r['stop_id']] = r
    now = datetime.datetime.now(ZoneInfo('America/Denver'))
    today, nowmin = now.strftime('%Y-%m-%d'), now.hour * 60 + now.minute
    for d in days:
        d['stops'] = sorted(d.get('stops') or [], key=lambda s: s.get('position') or 0)
        for s in d['stops']:
            st = sets.get(s['id'], {})
            s['tier'], s['status'], s['cloud_ok'] = st.get('tier'), st.get('shot_status'), st.get('needs_peaks') is False
            s['shoot'] = bool(s.get('shot_type')) and s.get('shot_type') != 'logistics'
            s['start'] = pf_min(s.get('time_label'))
            s['end'] = s['start'] + int(s.get('duration_minutes') or 0) if s['start'] is not None else None
            s['date'], s['day'] = d['date'], d['day_number']
    tday = next((d for d in days if d['date'] == today), None)
    shoots = [s for s in (tday['stops'] if tday else []) if s['shoot'] and s['start'] is not None]
    today_over = bool(shoots) and all(s['end'] <= nowmin for s in shoots)
    srv = {'days': days, 'today': today, 'nowmin': nowmin, 'now': now, 'today_over': today_over,
           'by_date': {d['date']: d for d in days}, 'by_n': {d['day_number']: d for d in days}}
    srv['finished'] = lambda date: date < today or (date == today and today_over)
    srv['over'] = lambda s: s['date'] < today or (s['date'] == today and s['end'] is not None and s['end'] <= nowmin)
    print(f"INFO proof: trip time {now.strftime('%a %d %b %I:%M %p')}, today {today}, today's stops over: {today_over}, "
          f"days {[(d['day_number'], d['date']) for d in days]}", flush=True)
    return srv


def pf_plan_stamp():
    """When Teton Live's newest T plan was made (any day). Run 2 of 1 Dec 2026: a week draft came at 11:34 UTC, between the
    Stops page / Subjects reading (11:30) and the stop page (11:42), so X2 compared two different plans."""
    try:
        # T's own day plans only: the nightly practice runs (kind calib_day, or no planner) land in the same table and are no
        # plan of T's (24 Dec 2026: "newest" was a 4:04 AM practice run, and NEW5b failed a right line)
        r = R.rest(f'solver_runs?trip_id=eq.{TETON_LIVE}&stats->>planner=eq.T&stats->>kind=eq.day&select=created_at&order=created_at.desc&limit=1') or []
        return r[0]['created_at'] if r else None
    except Exception:
        return None


def pf_check(pid, ok, detail, state=None):
    V.check(f'proof-{pid}', ok, re.sub(r'\s+', ' ', str(detail))[:600])
    try:
        # Round 10 (run 11: proof pictures #436-#440 were all the same Wednesday trip page): a check judged on screens read
        # earlier is pictured with the screen its words came from, never with whatever is on screen by then. A failed
        # check with no screen of its own shows the screen now (where the app stood); otherwise no picture (the TEXT and
        # CHECK lines say it).
        if state is None and ok is not False:
            state = pf_evidence(detail)
            if state is None:
                print(f'INFO proof shot {pid}: judged on screens read earlier, none named in its words; no picture of its own', flush=True)
                return
        tour_shot(f'proof-{pid}', state if state is not None else C.capture(0.6), run=PROOF_RUN)
    except Exception as e:
        print(f'INFO proof shot {pid}: {e!r}', flush=True)


def pf_pool():
    """Every screen the proof run kept (with its picture): (capture, date or None)."""
    out = []
    for date, r in sorted((PF.get('days') or {}).items()):
        out += [(c, date) for c in r.get('caps', []) if c is not None]
    for st, _, cs in PF.get('stop_pages', []):
        out += [(c, st.get('date')) for c in cs if c is not None]
    for cs in (PF.get('planner_tabs') or {}).values():
        out += [(c, None) for c in cs if c is not None]
    fd = PF.get('feeds')
    if fd:
        out += [(c, None) for c in fd[1] if c is not None]
    if PF.get('home') is not None:
        out.append((PF['home'], None))
    return out


def pf_evidence(detail):
    """The kept screen whose texts hold most of the quoted words in a check's detail, else the first screen of the one
    trip date it names, else None."""
    d = str(detail)
    frags = [a or b for a, b in re.findall(r"'([^']{6,80})'|\"([^\"]{6,80})\"", d)]
    frags = [f.rstrip('…').strip() for f in frags if f.strip()]
    best, bs = None, 0
    for c, _ in pf_pool():
        tx = c.all_texts
        sc = sum(1 for f in frags if any(f in t for t in tx))
        if sc > bs:
            best, bs = c, sc
    if best is not None:
        return best
    dates = sorted(set(re.findall(r'\b20\d\d-\d\d-\d\d\b', d)))
    if len(dates) == 1:
        return next((c for c, dt in pf_pool() if dt == dates[0]), None)
    return None


def pf_on_trip():
    """On Teton Live's trip page (the Trip menu button is there), reopening the trip if a step left it."""
    for k in range(2):
        s = C.capture(0.8)
        if any(c['label'].startswith('Trip menu') for c in s.clickables):
            return True
        if k == 0 and C.app_alive() and C.focus_pkg() == V.PKG:
            V.back(); time.sleep(1.5)
    return open_live() is not None


def pf_to_day(n):
    if not (pf_on_trip() and tour_tile(n)):
        return False
    scroll_top()   # a day opens where the last one was scrolled to
    return True


def pf_rows(cap):
    """The day's timeline rows on one screen: each row's own label ('7:15 AM Cunningham Cabin') and every text inside it."""
    out = []
    for n in (cap.root.iter('node') if cap is not None and cap.root is not None else []):
        if n.get('package') != V.PKG or n.get('clickable') != 'true':
            continue
        d = (n.get('content-desc') or '').strip()
        m = PF_ROW.match(d)
        if not m:
            continue
        x1, y1, x2, y2 = C.bounds(n)
        fl = m.group(3) or ''
        out.append({'desc': d, 'time': m.group(1), 'name': m.group(2), 'flag': ", new in T's plan" if fl == ", new time in T's plan" else fl,
                    'retimed': fl == ", new time in T's plan", 'texts': C.texts(n)[1:], 'y1': y1, 'y2': y2})
    return sorted(out, key=lambda r: r['y1'])


def pf_row_end(r):
    tx = r['texts']
    start = pf_min(r['time'])
    return pf_min(tx[1]) if len(tx) > 1 and pf_min(tx[1]) is not None else start


def pf_drives(cap, rows):
    """Drive lines between two rows on one screen: (row above, row below, text, minutes)."""
    out = []
    for n in (cap.root.iter('node') if cap is not None and cap.root is not None else []):
        if n.get('package') != V.PKG:
            continue
        t = (n.get('text') or '').strip()
        m = PF_DRIVE.match(t)
        if not m:
            continue
        x1, y1, x2, y2 = C.bounds(n)
        y = (y1 + y2) // 2
        if any(r['y1'] <= y <= r['y2'] for r in rows):
            continue   # a length inside a row, not a drive
        above = [r for r in rows if r['y2'] <= y and y - r['y2'] < 140]
        below = [r for r in rows if r['y1'] >= y and r['y1'] - y < 140]
        if not above or not below:
            continue
        mins = int(m.group(1)) if m.group(1) else int(m.group(2)) * 60 + int(m.group(3) or 0)
        out.append((above[-1], below[0], t, mins))
    return out


def pf_below(cap):
    """The texts under the fixed day header (date line): the day bar and the rows, not the Re-plan bar or tiles."""
    t = cap.all_texts
    i = next((k for k, x in enumerate(t) if PF_HEAD.match(x)), None)
    return t[i + 1:] if i is not None else []


def pf_list_overlaps(srv, date, rows):
    """The overlaps the merged timeline should mark (app dayOrder overlapsByList, round 8 NEW-1): every time is the time
    the card SHOWS. A green or plain row (not ', not in T's plan') is checked against the other green or plain rows; a faded
    row (', not in T's plan') against the plain and faded rows (Phil's list at his own times), and only the faded row is
    marked. So no mark ever names a faded row, and two rows 40 min apart on screen never "overlap". desc -> short names."""
    def span(x):
        a, e = pf_min(x['time']), pf_row_end(x)
        return (a, e) if a is not None and e is not None and e > a else None
    faded = lambda x: x['flag'] == ", not in T's plan"
    fresh = lambda x: x['flag'] == ", new in T's plan"
    # round 10 (R3-9): a row T moved stands on Phil's own list at his own time ("T moves it from 8:00 AM"), same length
    def was(x):
        m = next((re.search(r'T moves it from (\d{1,2}:\d\d [AP]M)', t) for t in x['texts'] if 'T moves it from' in t), None)
        sp = span(x)
        if not m or sp is None:
            return None
        a0 = pf_min(m.group(1))
        return (a0, a0 + (sp[1] - sp[0]))
    out = {}
    for lst_kind in ('shown', 'mine'):
        if lst_kind == 'shown':
            lst = [(x, span(x)) for x in rows if not faded(x)]
        else:
            lst = [(x, span(x)) for x in rows if not fresh(x)] + [(x, was(x)) for x in rows if fresh(x) and was(x)]
        lst = [(x, sp) for x, sp in lst if sp is not None]
        for i, (a, sa) in enumerate(lst):
            for b, sb in lst[i + 1:]:
                if a['name'].strip().lower() == b['name'].strip().lower():
                    continue                             # two rows of one place are one stay (run 7, Sat's Snake River)
                if sb[0] < sa[1] and sa[0] < sb[1]:
                    if lst_kind == 'shown' or faded(a):
                        out.setdefault(a['desc'], set()).add(pf_short(b['name']))
                    if lst_kind == 'shown' or faded(b):
                        out.setdefault(b['desc'], set()).add(pf_short(a['name']))
    return out


def pf_read_day(n, tag):
    """Open trip day n and read it top to bottom: every screen, its rows, its drive lines; the details opened on days
    that are not over."""
    if not pf_to_day(n):
        return None
    time.sleep(1)
    caps, s = [], C.capture(1.5)
    for k in range(10):
        caps.append(s)
        tour_shot(f'proof-day{n}-{k + 1}', s, run=PROOF_RUN)
        before = list(s.all_texts)
        C.adb('shell', 'input', 'swipe', '540', '1650', '540', '800', '700')
        s = C.capture(1.2)
        if list(s.all_texts) == before:
            break
    rows, order = {}, []
    for c in caps:
        for r in pf_rows(c):
            if r['desc'] not in rows:
                order.append(r['desc'])
            if r['desc'] not in rows or len(r['texts']) > len(rows[r['desc']]['texts']):
                rows[r['desc']] = r
    drives = [x for c in caps for x in pf_drives(c, pf_rows(c))]
    below = [t for c in caps for t in pf_below(c)]
    head = next(((c.all_texts[i], c.all_texts[i + 1] if i + 1 < len(c.all_texts) else '') for c in caps[:1]
                 for i, x in enumerate(c.all_texts) if PF_HEAD.match(x)), (None, None))
    tiles = [c['label'].split(' | ')[0] for c in caps[0].clickables if re.match(r'^Day \d+, ', c['label'])]
    out = {'n': n, 'caps': caps, 'rows': [rows[d] for d in order], 'drives': drives, 'below': below, 'head': head, 'tiles': tiles,
           'top': list(caps[0].all_texts), 'details': []}
    return out


def pf_mixed(r):
    """Why a day's read holds two renders of the timeline (a new plan came in between two screens), or None. Each screen
    is one render: its rows must be in clock order by themselves (else the app is wrong: not a reason to read again).
    Signs of two renders: the rows put together run out of clock order, or one row (same place, same list) shows at two
    times that never share a screen."""
    mins = [pf_min(x['time']) for x in r['rows']]
    if any(a is not None and b is not None and b < a for a, b in zip(mins, mins[1:])):
        return 'rows out of clock order across screens'
    seen = {}
    for ci, c in enumerate(r['caps']):
        for x in pf_rows(c):
            seen.setdefault((x['name'], x['flag']), {}).setdefault(x['time'], set()).add(ci)
    for (name, flag), tm in seen.items():
        ts = list(tm.items())
        for i, (t1, c1) in enumerate(ts):
            for t2, c2 in ts[i + 1:]:
                if not (c1 & c2) and pf_min(t1) is not None and pf_min(t2) is not None and abs(pf_min(t1) - pf_min(t2)) < 240:
                    return f'{name}{flag} at {t1} and {t2}'
    return None


def pf_read_details(n):
    """The day bar's Details (opened, two screens), closed again."""
    scroll_top()
    if not tour_tap_label(lambda l: l.startswith('Show the details'), f'proof day {n} details', tries=4):
        return []
    time.sleep(1.5)
    a = C.capture(1)
    tour_shot(f'proof-day{n}-details-1', a, run=PROOF_RUN)
    C.adb('shell', 'input', 'swipe', '540', '1650', '540', '900', '600')
    b = C.capture(1)
    tour_shot(f'proof-day{n}-details-2', b, run=PROOF_RUN)
    out = pf_below(a) + pf_below(b)
    scroll_top()
    tour_tap_label(lambda l: l.startswith('Hide the details'), f'proof day {n} details close', tries=4)
    return out


def pf_dark_min():
    """Minutes since sunset in Jackson now (0 by day), for the camera words (round 12, R4-6)."""
    try:
        now = datetime.datetime.now(ZoneInfo('America/Denver'))
        m = now.hour * 60 + now.minute
        ss = pf_sunset_min(43.48, -110.76, now.strftime('%Y-%m-%d'))
        if ss is not None and m < ss:
            # after midnight: the dark began at yesterday's sunset (run 16 ran at 1 AM and read 0 min of dark)
            yss = pf_sunset_min(43.48, -110.76, (now - datetime.timedelta(days=1)).strftime('%Y-%m-%d'))
            sunrise_guess = 7 * 60 + 40
            return None if yss is None else (0 if m >= sunrise_guess else m + 1440 - yss)
        return None if ss is None else max(0, m - ss)
    except Exception:
        return None


def pf_card_pct(r):
    for t in r['texts']:
        m = PF_PCT.match(t.strip())
        if m:
            return int(m.group(1))
    return None


def pf_history(r):
    # round 10 (T11): the place's other visits read "Nailed Sat" / "Go back for better (Sat)"
    # sweep 2 (#2): an unmarked visit that is over reads 'Not marked' (was 'Done', still the old Planner's word)
    return any(t in ('Not marked', 'Done', 'NAILED ✓', 'GO BACK FOR BETTER') or re.match(r'^(Nailed|Go back for better \() ?(Mon|Tue|Wed|Thu|Fri|Sat|Sun)', t) for t in r['texts'])


SPLIT_RE = r'sources (split on|unsure about) the peaks'   # round 12: the app says only "sources unsure about the peaks"
OV_WORDS = ('Overlaps ', 'On your list it overlaps ')


def pf_count_bad(t, pct):
    """The sources' count in t ('all 6 say peaks hidden', '5 of 6 say peaks out', 'peaks out in 2 of 6 forecasts') against
    the chance shown beside it (round 10, NEW-3: the app's rule): wrong when it points the other way (hidden beside 40%+,
    out below 40%) or, below 70%, when its share is more than 15 points from the chance. None = no count in t."""
    if pct is None:
        return None
    m = re.search(r'(?:[Aa]ll (\d+)|(\d+) of (\d+)) say peaks (hidden|out)', t)
    if m:
        of = int(m.group(1) or m.group(3))
        k = of if m.group(1) else int(m.group(2))
        n = k if m.group(4) == 'out' else of - k
    else:
        m = re.search(r'peaks out in (\d+) of (\d+)', t)
        if not m:
            return None
        n, of = int(m.group(1)), int(m.group(2))
    hid = of - n
    if (hid > n and pct >= 40) or (n > hid and pct < 40):
        return True
    # round 13 (NEW-3 again: Wed Moulton "5 of 7 say peaks hidden" beside 36%, Thu Shane beside 34%: 2 of 7 reads 29%): the
    # count's share, in whole percents, within 4 points of the chance (plannerWords COUNT_READ); "all N say peaks hidden"
    # beside a Skip (under 10%) and any count beside a Good bet (70%+) stand
    if pct >= 70 or (n == 0 and round(pct) < 10):
        return False
    return abs(round(100 * n / of) - round(pct)) > 4


def pf_stop_of(srv, date, name):
    d = srv['by_date'].get(date)
    return next((s for s in (d['stops'] if d else []) if s['name'] == name), None)


def pf_find_visit(srv, pred, prefer_date=None, ahead=None):
    """The visit to open: on prefer_date if there, else the first by date that matches (ahead True = not over yet,
    False = over, None = any)."""
    vs = [s for d in srv['days'] for s in d['stops'] if pred(s)]
    if ahead is not None:
        vs = [s for s in vs if srv['over'](s) != ahead]
    if prefer_date:
        p = [s for s in vs if s['date'] == prefer_date]
        if p:
            return p[0]
    if ahead is False:
        vs = sorted(vs, key=lambda s: s['date'], reverse=True)
    return vs[0] if vs else None


def pf_stop(s, tag, weather=True):
    """Open visit s (server stop) from its day's timeline and read its page down to the end of T's card (above Sun & Moon,
    so the 3D view does not start), the weather card opened. Returns {'caps', 'texts', 'tcard'} or None."""
    if s is None or not pf_to_day(s['day']):
        return None
    pred = lambda l, nm=s['name'], tl=s.get('time_label') or '': l.startswith(f'{tl} {nm}'[:60]) if tl else bool(re.match(r'^\d{1,2}:\d\d [AP]M ' + re.escape(nm[:40]), l))
    if not tour_tap_label(pred, f'proof stop {tag}', tries=12):
        # T may show the row at its own time: run 2 of 1 Dec 2026, a newer week draft moved the Moulton barns from 8:00 to
        # 7:00 AM and the row read "7:00 AM T.A. Moulton Barn, ..." (S9 'page did not open'). From the top again, any
        # time, only when the day holds that place once (a repeat needs its own time to pick the right visit).
        same = [x for x in srv_day_stops(s) if x['name'] == s['name']]
        # run 18 (X2): Thu held Snake River twice on the server (your 7:05 AM entry that T moves to Wed, and T's own
        # 7:30 AM entry), drawn as one row at T's time; only for a check that reads the place, not the visit (weather off)
        if len(same) != 1 and weather:
            return None
        scroll_top()
        loose = lambda l, nm=s['name']: bool(re.match(r'^\d{1,2}:\d\d [AP]M ' + re.escape(nm[:50]), l))
        if not tour_tap_label(loose, f'proof stop {tag} (any time)', tries=12):
            return None
    first = C.capture(6)
    caps = []
    if weather:
        for _ in range(4):
            st = C.capture(1)
            # Round 11 (run 12): labels are cut at 90 characters, and a long stay's headline ("Weather at 8:00 AM: 32°F, 5 of 6
            # say peaks hidden at 12:00 PM, your stay's highest chance. Show more") lost its "Show more", so the card was
            # never tapped (S1 'weather opened: False', S14 'Compare models False'). The card is the clickable whose label
            # starts "Weather at" / "Weather:"; a label that says "Show less" is already open.
            wx = next((c for c in st.clickables if re.match(r'^Weather( at \d{1,2}:\d\d [AP]M)?:', c['label'])), None)
            if wx is not None:
                if 'Show less' not in wx['label']:
                    C.tap(wx['xy']); time.sleep(2)
                break
            C.adb('shell', 'input', 'swipe', '540', '1500', '540', '900', '500')
        scroll_top(6)
    s1 = C.capture(1.5)
    for k in range(9):
        caps.append(s1)
        tour_shot(f'proof-stop-{tag}-{k + 1}', s1, run=PROOF_RUN)
        if any(c['label'].startswith('Stop settings:') for c in s1.clickables) or 'SUN & MOON' in s1.all_texts:
            break
        before = list(s1.all_texts)
        C.adb('shell', 'input', 'swipe', '540', '1650', '540', '800', '700')
        s1 = C.capture(1.2)
        if list(s1.all_texts) == before:
            break
    texts = [t for c in [first] + caps for t in c.all_texts]
    PF.setdefault('stop_texts', []).extend(texts)
    PF.setdefault('stop_pages', []).append((s, texts, caps))   # round 8: NEWER-2 reads every page's best window
    return {'caps': caps, 'texts': texts, 'tcard': pf_tcard(caps), 'first': first, 'stop': s}


def srv_day_stops(s):
    srv = PF.get('srv') or {}
    return (srv.get('by_date', {}).get(s.get('date')) or {}).get('stops') or []


def pf_fresh_app(why):
    """A fresh app on Teton Live's trip page. The stop page's Sun & Moon starts the 3D view when it scrolls near the
    screen; on the emulator's software graphics that can hang the app for good (run 2 of 1 Dec 2026: 'isn't responding'
    from 11:44 UTC after S12 scrolled through Shane Cabins' Sun & Moon, so S10 / S13 / S16 found no page)."""
    print(f'INFO proof: fresh app ({why})', flush=True)
    try:
        C.launch()
    except Exception as e:
        print(f'INFO relaunch failed: {e!r}', flush=True)
    return open_live() is not None


def pf_tcard(caps):
    """T's card on a stop page: its texts from 'T · <DAY>' to the chart / day strip, read from the screen that holds most of it."""
    best = []
    for c in caps:
        t = c.all_texts
        i = next((k for k, x in enumerate(t) if x.startswith('T · ')), None)
        if i is None:
            continue
        seg = []
        for x in t[i:]:
            if x.endswith('Show that day') or x.startswith('Stop settings:') or x.startswith('GOOD BET'):
                break
            seg.append(x)
        # the screen whose segment holds the card's number wins, then the longer one (emulator run 7, 1 Dec 2026: the
        # first screen showed only 'T · TUE 1 DEC | Good bet' at its bottom edge, as long as the next screen's
        # 'T · TUE 1 DEC | 76%', and the first was kept: "page None%" while the page said 76%)
        key = lambda sg: (pf_tcard_pct(sg) is not None, len(sg))
        if key(seg) >= key(best) and seg:
            best = seg
    return best


def pf_chart_overlap(caps):
    """T's day chart on a stop page: its labels (BEST, YOU 7:15, T, NOW 1:20, GOOD BET · 70%) and the pairs drawn on top of
    each other (walk-through S15: "BEST" sat on "YOU 7:15")."""
    for c in caps:
        nodes = [((n.get('text') or '').strip(), C.bounds(n)) for n in (c.root.iter('node') if c.root is not None else [])
                 if n.get('package') == V.PKG and (n.get('text') or '').strip()]
        gb = next((b for t, b in nodes if t.startswith('GOOD BET')), None)
        if gb is None:
            continue
        labs = [(t, b) for t, b in nodes if (t in ('BEST', 'BEST OF DAY', 'T') or re.match(r'^(YOU|NOW)( \d|$)', t) or t.startswith('GOOD BET')) and abs(b[1] - gb[1]) < 220]
        bad = [(a[0], z[0]) for i, a in enumerate(labs) for z in labs[i + 1:]
               if a[1][0] < z[1][2] and z[1][0] < a[1][2] and a[1][1] < z[1][3] and z[1][1] < a[1][3]]
        return labs, bad
    return [], []


def pf_tcard_pct(seg):
    for t in seg:
        m = PF_PCT.match(t.strip())
        if m:
            return int(m.group(1))
    return None


def pf_after(texts, label_re, k=1):
    """The text k places after the first text matching label_re (adjacent texts on one screen)."""
    for i, t in enumerate(texts):
        if re.match(label_re, t.strip(), re.I) and i + k < len(texts):
            return texts[i + k]
    return None


def pf_back_to_trip():
    V.back(); time.sleep(2)
    if not any(c['label'].startswith('Trip menu') for c in C.capture(0.8).clickables):
        V.back(); time.sleep(1.5)


def pf_step(name, fn):
    try:
        fn()
    except Exception as e:
        import traceback
        print(f'INFO proof step {name} failed: {e!r} ' + traceback.format_exc().replace('\n', ' | ')[-900:], flush=True)
        V.check(f'proof-step-{name}', False, f'error {e!r}')


def sense_proof():
    """One check per walk-through fix (scratchpad/sense/PROOF.md), read on Teton Live like Phil's phone (US Eastern)."""
    import subprocess
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'pillow'], check=False)
    os.makedirs(os.path.join(os.environ.get('OUT', 'out'), 'shots'), exist_ok=True)
    TOUR_N[0] = 300
    PF.clear()
    tour_like_phone()
    srv = pf_server()
    PF['srv'] = srv
    for name, fn in (('home', pf_home), ('days', pf_days), ('tell', pf_tell), ('hold', pf_hold), ('stops', pf_stops_page),
                     ('menu', pf_menu_planner), ('feeds', pf_feeds), ('stop-pages', pf_stop_pages), ('r14-stops', pf_round14_stops),
                     ('r15-stops', pf_round15_stops),
                     ('deep', pf_deep_pages), ('look-around', pf_look_around)):
        pf_step(name, fn)
        if C.check_crash(f'sense_proof {name}'):
            V.check(f'proof-step-{name}-crash', False, 'app died')
    pf_step('final', pf_final)
    # one check per item, always: an item a failed step never reached is a FAIL, not a missing line
    done = {n for n, _, _ in V.results if n.startswith('proof-')}
    for pid in PROOF_IDS:
        if f'proof-{pid}' not in done:
            V.check(f'proof-{pid}', False, 'not reached (a step before it failed: see proof-step-* and INFO lines)')
    V.check('proof-alive', C.app_alive(), f'{TOUR_N[0] - 300} screens saved')


# ---- trips list and trip page --------------------------------------------------------------------------------------
def pf_home():
    s = V.home()
    PF['home'] = s
    tx = s.all_texts
    both = any(re.search(r'2026 — JAN 4, 2027', t, re.I) for t in tx)
    q = any(re.search(r'app code: \?', t, re.I) for t in tx)
    PF['T19-home'] = (both and not q, ' | '.join(t for t in tx if re.search(r'20\d\d|app code', t, re.I))[:240])


def pf_days():
    srv = PF['srv']
    p = open_live()
    if p is None:
        for pid in ('T1', 'T2', 'T3', 'T3b', 'T4', 'T5', 'T5b', 'T6', 'T7', 'T11', 'T8', 'T9', 'T10', 'X7', 'T15', 'T16', 'T17', 'T19', 'X3'):
            pf_check(pid, False, 'Teton Live did not open')   # (T18 is checked in pf_final; NEW1-6 report "not reached")
        return
    first = C.capture(2)
    # T18: the trip's own time on its own line ("8:08 PM there"), never a bare "there". The line is not drawn while the bar
    # says "Getting the newest weather…" or a re-plan runs: wait for it (up to ~40 s).
    for _ in range(8):
        if any(re.match(r'^\d{1,2}:\d\d\s[AP]M\s+there$', t) for t in first.all_texts):
            break
        first = C.capture(5)
    there = [t for t in first.all_texts if re.search(r'\bthere\b', t)]
    # \s, not a space: Android's clock puts a narrow no-break space before AM / PM (run 1, 1 Dec 2026: "3:20 AM there"
    # was on screen and the check failed); the app now writes plain spaces, the check takes either.
    own = [t for t in first.all_texts if re.match(r'^\d{1,2}:\d\d\s[AP]M\s+there$', t)]
    PF['T18-there'] = (bool(own) and not any(t.strip() == 'there' for t in there), ' | '.join(there)[:200] or 'no "there" line (phone in the trip time zone?)')
    # T8 on the page as it opens (today, or the day it jumps to)
    days = {}
    for d in srv['days']:
        r = pf_read_day(d['day_number'], f"d{d['day_number']}")
        # T re-plans Teton Live while the test reads (other emulators tap Re-plan; T's own refreshes): a day read across a
        # new plan mixes two timelines (run 8, 1 Dec 2026: Thu's rows 9:45 / 10:45 / 11:30 / 2:05 PM from the old plan, then
        # 10:45 / 11:45 AM from the plan made at 10:31 AM: "out of order", and an "overlap" between rows of two plans).
        # Such a day is read again, twice at most.
        for k in range(2):
            why = pf_mixed(r) if r is not None else None
            if not why:
                break
            print(f"INFO proof: day {d['day_number']} read across two plans ({why}): again", flush=True)
            r = pf_read_day(d['day_number'], f"d{d['day_number']}r{k + 1}") or r
        if r is None:
            print(f"INFO proof: day {d['day_number']} not read", flush=True); continue
        r['date'] = d['date']; r['finished'] = srv['finished'](d['date'])
        if not r['finished']:
            r['details'] = pf_read_details(d['day_number'])
        days[d['date']] = r
    PF['days'] = days
    if not days:
        pf_check('T1', False, 'no day page read'); return
    last = days[max(days)]
    # ---- T1 clock order, overlaps (round 5, NEW-1: only within one list: your rows at your times, faded or not, or T's
    # kept / moved / added rows at T's times; never a T row against a row T moves away or leaves out)
    bad, ev, bad_n1, ev_n1 = [], [], [], []
    # History says nothing to act on (run 7, 1 Dec 2026, rule 6): no "Overlaps" on a finished day or on a row whose time is
    # over (its card reads Done / its mark); rows ending within 15 min of now are left out both ways (the clock moves).
    now_t = datetime.datetime.now(ZoneInfo('America/Denver'))
    now_min = now_t.hour * 60 + now_t.minute
    for date, r in sorted(days.items()):
        mins = [pf_min(x['time']) for x in r['rows']]
        if any(b < a for a, b in zip(mins, mins[1:])):
            bad.append(f"{date} out of order: {[x['time'] for x in r['rows']]}" + (' (read across two plans 3 times)' if pf_mixed(r) else ''))
        for ci, c in enumerate(r['caps']):   # one screen = one render: out of order there is the app's own
            m1 = [pf_min(x['time']) for x in pf_rows(c)]
            if any(a is not None and b is not None and b < a for a, b in zip(m1, m1[1:])):
                bad.append(f"{date} screen {ci + 1} out of order by itself: {[x['time'] for x in pf_rows(c)]}")
        want = pf_list_overlaps(srv, date, r['rows'])
        for x in r['rows']:
            # round 10 (R3-9): a faded row of your own list says "On your list it overlaps ..."
            says = next((t for t in x['texts'] if t.startswith(OV_WORDS)), None)
            named = [re.sub(r' at \d{1,2}:\d\d [AP]M$', '', n.strip()) for n in re.sub(r'^(Overlaps|On your list it overlaps) ', '', says).split(',')] if says else []
            end = pf_row_end(x)
            near = date == now_t.strftime('%Y-%m-%d') and end is not None and abs(end - now_min) <= 15
            hist = r['finished'] or pf_history(x) or (date == now_t.strftime('%Y-%m-%d') and end is not None and end <= now_min)
            if near:
                continue
            if hist:
                if says:
                    bad_n1.append(f"{date} {x['desc']} is over but says {says!r}")
                continue
            exp = want.get(x['desc'], set())
            if exp and not says:
                bad.append(f"{date} {x['desc']} overlaps {sorted(exp)} on its own list but says nothing")
            stray = [n for n in named if n and n not in exp]
            # round 8: the named row must be on screen at times that really overlap this card's shown times, and never faded
            # unless this card is faded too
            fadedn = [n for n in named if any(pf_short(y['name']) == n and y['flag'] == ", not in T's plan" for y in r['rows'])
                      and not any(pf_short(y['name']) == n and y['flag'] != ", not in T's plan" for y in r['rows'])]
            if fadedn and x['flag'] != ", not in T's plan":
                bad_n1.append(f"{date} {x['desc']} ({x['time']}-{pf_row_end(x)}) says {says!r}: names faded {fadedn}")
            elif stray:
                bad_n1.append(f"{date} {x['desc']} shown {x['time']} says {says!r}: {stray} do not overlap it at the times shown")
            elif says:
                ev_n1.append(f"{date} {x['name'][:20]}: {says[:50]}")
        if date[5:] in ('11-28', '11-30'):
            ev.append(f"{date}: {', '.join(x['time'] for x in r['rows'])}")
    pf_check('T1', not bad, ('; '.join(bad) if bad else 'clock order on every day; ' + ' / '.join(ev))[:600], days.get('2026-11-30', last)['caps'][-1])
    pf_check('NEW1', not bad_n1, '; '.join(bad_n1) or ('every "Overlaps" names a row it overlaps at the times shown, never a faded one: ' + '; '.join(ev_n1[:4]) if ev_n1 else 'no overlap marked on any day'),
             days.get('2026-12-02', last)['caps'][-1])
    # ---- T2 day header = date + its stops
    bad, ev = [], []
    for date, r in sorted(days.items()):
        d = srv['by_date'][date]
        want_t = datetime.date.fromisoformat(date).strftime('%A ') + str(int(date[8:])) + datetime.date.fromisoformat(date).strftime(' %B')
        names = []
        for s in pf_clock_order(d['stops']):
            if s['shoot'] and pf_short(s['name']) and pf_short(s['name']) not in names:
                names.append(pf_short(s['name']))
        want_s = ' · '.join(names)
        got_t, got_s = r['head']
        if got_t != want_t or (want_s and got_s != want_s):
            bad.append(f'{date}: header {got_t!r} / {got_s!r}, want {want_t!r} / {want_s!r}')
        stale = (d.get('title') or '').strip()
        if date == '2026-12-01' and any('Taggart Lake sunrise' in t for c in r['caps'] for t in c.all_texts):
            bad.append('Tue still shows "Taggart Lake sunrise"')
        ev.append(f'{date}: {got_t} / {got_s[:60]} (stored title {stale[:30]!r})')
    tue = days.get('2026-12-01', last)
    pf_check('T2', not bad, '; '.join(bad or ev)[:600], tue['caps'][0])
    # ---- T3 / T3b which list is on screen
    v3, v3b, ev3, ev3b = [], [], [], []
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        b = r['below']
        if any(t == 'THIS DAY' for t in b):
            hit = [t for t in b if re.search(r'than your|your order|your own list|Below: your list', t)]
            (v3 if hit else ev3).append(f'{date}: THIS DAY' + (f' but {hit[:2]}' if hit else ''))
        elif any(t == "T'S PLAN" for t in b):
            ok = any('your own list' in t for t in b) and any(t.startswith('Below: your list') for t in b)
            (ev3b if ok else v3b).append(f"{date}: T'S PLAN" + ('' if ok else ' without "your own list" / "Below: your list"'))
    pf_check('T3', (not v3) if (v3 or ev3) else None, '; '.join(v3 or ev3) or 'no day ahead matches T on Teton Live (proven on the robot trip after Accept: proof-T3-robot)', tue['caps'][0])
    pf_check('T3b', (not v3b) if (v3b or ev3b) else None, '; '.join(v3b or ev3b) or "no day ahead differs from T's plan", tue['caps'][0])
    pf_round8_days(srv, days, tue)
    # ---- T4 no old week line
    hit = [f'{date}: {t}' for date, r in days.items() for t in r['below'] + r['details'] if 'Week from today' in t or 'is lower than yours because' in t]
    pf_check('T4', not hit, '; '.join(hit) or f'no "Week from today" / "lower than yours" on {len(days)} days (details opened on days ahead)')
    # ---- T5 day number = average of the cards; T5b Jenny Lake's chance
    # The number is T's plan's, so its cards are the rows T keeps or adds ("new in T's plan"), not the ones it leaves
    # out. A day that differs from T counts too (run 2 of 1 Dec 2026: every day ahead differed, so T5 was always skipped).
    # A row T adds from another day is rated like that place's other visits.
    def rated_place(name):
        return next((x for d in srv['days'] for x in d['stops'] if x['name'] == name and x.get('tier') and x.get('shoot')), None)
    t5 = None
    for date, r in sorted(days.items(), key=lambda kv: (not any(t == 'THIS DAY' for t in kv[1]['below']), kv[0] != '2026-12-01', kv[0])):
        if r['finished'] or date < srv['today'] or not any(t in ('THIS DAY', "T'S PLAN") for t in r['below']):
            continue
        rated = [x for x in r['rows'] if rated_place(x['name']) and x['flag'] != ", not in T's plan"]
        if not rated or any(pf_history(x) or pf_card_pct(x) is None for x in rated):
            continue
        pcts = {}
        for x in rated:
            pcts[x['name']] = max(pcts.get(x['name'], 0), pf_card_pct(x))
        avg = sum(pcts.values()) / len(pcts) / 10
        num = next((int(m.group(1)) for t in r['below'] for m in [re.match(r'^(\d+)\s*/10$', t)] if m), None)
        word = next((t.split(' day')[0] for t in r['below'] if re.match(r'^(Good bet|Toss-up|Long shot|Skip) day', t)), None)
        band = None if num is None else 'Good bet' if num >= 7 else 'Toss-up' if num >= 4 else 'Long shot' if num >= 1 else 'Skip'
        head = 'THIS DAY' if any(t == 'THIS DAY' for t in r['below']) else "T'S PLAN"
        # round 12 (T5 / R3-10, fourth review: Thu "4/10 · Toss-up day" over four Long shot cards of 32-39%, average 36%):
        # the day reads like one stop at its average chance: the average percent rounded to a whole percent, its word that
        # percent's word (the stops' bands), the number its tens (36% -> 3, 39.7% -> 40% -> 4, 77% -> 7)
        apct = int(avg * 10 + 0.5 + 1e-9)
        want = apct // 10
        wword = 'Good bet' if apct >= 70 else 'Toss-up' if apct >= 40 else 'Long shot' if apct >= 10 else 'Skip'
        t5 = (num is not None and num == want and word == band == wword,
              f'{date} ({head}): T\'s cards {pcts} average {apct}%, day number {num} (want {want}), word {word!r} (want {wword!r}, band of {num}: {band})', r['caps'][0])
        break
    if t5:
        pf_check('T5', t5[0], t5[1], t5[2])
        pf_check('R3-10', t5[0], t5[1], t5[2])
    else:
        pf_check('T5', None, 'no day ahead where every rated card of T\'s plan shows a chance (stops over, or typical light); see proof-T5-robot')
        pf_check('R3-10', None, 'no day ahead to read (see proof-T5-robot)')
    j = pf_find_visit(srv, lambda s: s['name'].startswith('Jenny Lake'), '2026-12-01')
    if j and j['date'] in days:
        row = next((x for x in days[j['date']]['rows'] if x['name'] == j['name']), None)
        if row is None:
            pf_check('T5b', False, f"{j['date']}: no Jenny Lake row on screen")
        elif pf_history(row):
            pf_check('T5b', None, f"{j['date']} Jenny Lake's time has passed: card reads {row['texts'][:6]}")
        else:
            pct = pf_card_pct(row)
            pf_check('T5b', pct is not None and 'CHANCE' in row['texts'], f"{j['date']} Jenny Lake card: {row['texts'][:10]}", days[j['date']]['caps'][0])
        PF['jenny'] = j
    else:
        pf_check('T5b', None, 'Jenny Lake is on no day of the trip')
    # ---- T6 hints by weekday, never a past day
    bad, chips = [], []
    wd_date = {datetime.date.fromisoformat(d['date']).strftime('%a'): d['date'] for d in srv['days']}
    for date, r in days.items():
        for t in r['below']:
            if re.search(r'\bDay \d+:', t):
                bad.append(f'{date}: {t}')
            for m in re.finditer(r'\bBetter (Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b', t):
                chips.append(f'{date}: {t}')
                if wd_date.get(m.group(1), '9999') < srv['today']:
                    bad.append(f'{date}: {t} names a past day')
    pf_check('T6', not bad, '; '.join(bad) or (f'better-day chips: {chips[:4]}' if chips else 'no "Day n:" hint and no better-day chip on any day'))
    # ---- T7 / T11 finished days
    v7, v11, ev = [], [], []
    for date, r in sorted(days.items()):
        if not r['finished']:
            continue
        b = r['below']
        # End-of-day review (6 Dec 2026): today, once over, reads "Today is done" (or "<Weekday> reviewed" after its
        # review); an earlier day keeps "This day is over." until it is reviewed.
        if 'This day is over.' not in b and not (date == srv['today'] and 'Today is done' in b) and not any(re.match(r'^[A-Z][a-z]+day reviewed$', x) for x in b):
            v7.append(f'{date}: no "This day is over." / "Today is done"')
        adv = [t for t in b if re.match(r'^\d+%$', t) or 'CHANCE' in t or 'Re-plan' in t or re.search(r'\bWhy\b', t) or 'than your' in t or 'Tell T' in t]
        adv += [f"{x['desc']}: {t}" for x in r['rows'] for t in x['texts'] if t.startswith(OV_WORDS)]   # (run 7: Sat)
        if adv:
            v7.append(f'{date}: {adv[:3]}')
        for x in r['rows']:
            st = pf_stop_of(srv, date, x['name'])
            if st and st['shoot'] and not pf_history(x):
                v11.append(f"{date} {x['desc']}: {x['texts'][2:6]}")
        ev.append(f"{date} ({len(r['rows'])} rows)")
    fin = [r for r in days.values() if r['finished']]
    pf_check('T7', (not v7) if fin else None, '; '.join(v7) or ('finished days read: ' + ', '.join(ev)) if fin else 'no finished day', fin[-1]['caps'][0] if fin else None)
    pf_check('T11', (not v11) if fin else None, '; '.join(v11) or 'every stop of a finished day shows its mark or "Not marked"' if fin else 'no finished day',
             fin[-1]['caps'][-1] if fin else None)
    # ---- T8 one weather age on the trip page
    kinds = {}
    for date, r in days.items():
        for t in r['top'] + r['below'] + r['details']:
            for k, rx in (('weather', r'\bweather \d+ (min|h)\b[^·]*old'), ('forecast', r'\bForecast \d+ (min|h|day)\b[^·]*old'), ('updated', r'\bUpdated \S+ ago')):
                if re.search(rx, t, re.I):
                    kinds.setdefault(date, set()).add(k)
    worst = max(kinds.items(), key=lambda kv: len(kv[1]), default=(None, set()))
    pf_check('T8', len(worst[1]) <= 1, f'weather ages per day: {{{", ".join(f"{d}: {sorted(v)}" for d, v in sorted(kinds.items()))}}}', first)
    # ---- T9 plan check names the day
    pc = [t for r in days.values() for t in r['below'] + r['details'] if t.startswith('Plan check')]
    t9_state = first
    if not pc:
        # A check that found something sits behind the day bar's amber warning row ("Claude's plan check: ..."), not in
        # Details (run 1, 1 Dec 2026: skipped as "no plan check line" while Tue had one): open it on the first day
        # ahead that has the row.
        for date, r in sorted(days.items()):
            if r['finished'] or not any(c['label'].startswith("Claude's plan check") for cap in r['caps'] for c in cap.clickables):
                continue
            if pf_to_day(r['n']):
                st = scroll_find("Claude's plan check", 6)
                if st is not None:
                    st = mid_screen(st, "Claude's plan check")
                    if V.tap_text(st, "Claude's plan check"):
                        t9_state = C.capture(2)
                        pc = [x for x in t9_state.all_texts if x.startswith('Plan check')]
                        print(f"INFO proof T9: {date} warning row opened: {pc[:2] or 'no Plan check line'}", flush=True)
                scroll_top()
            break
    good = [t for t in pc if re.match(r'^Plan check · (Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{1,2}:\d\d\s[AP]M', t)]
    pf_check('T9', (len(good) == len(pc)) if pc else None, ' | '.join(pc[:3]) or 'no plan check line on any day ahead', t9_state)
    # ---- T10 / X7 details: T's sources, no codes
    forb = ('UNVERIFIED', 'VERIFIED', 'PREVIEW', 'LIVE ·', 'golden', 'fog stops', '★')
    v10, ev10, x7 = [], [], []
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        hits = [t for t in r['details'] for f in forb if f.lower() in t.lower()]
        if hits:
            v10.append(f'{date}: {hits[:3]}')
            x7.append(f'{date}: {hits[:3]}')
        if any(t == 'DAY WEATHER' for t in r['details']):
            sky = [t for t in r['details'] if 'say peaks' in t or re.search(SPLIT_RE, t)]
            (ev10 if sky else v10).append(f'{date}: ' + (sky[0][:80] if sky else 'DAY WEATHER without "say peaks"'))
    seen10 = bool(v10 or ev10)
    pf_check('T10', (not v10) if seen10 else None, '; '.join(v10 or ev10)[:600] or 'no Day weather in any day\'s details')
    pf_check('X7', (not x7) if seen10 else None, '; '.join(x7) or f'no stop counts or codes in the day weather ({len(ev10)} days)')
    # ---- T13 (card side): a fine-in-cloud stop ahead: % + badge, no verdict word
    t13 = None
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        for x in r['rows']:
            st = pf_stop_of(srv, date, x['name'])
            if st and st['cloud_ok'] and st['tier'] and not pf_history(x) and not x['flag']:
                t13 = (st, x, r); break
        if t13:
            break
    PF['t13'] = t13
    # ---- T15 drive vs gap
    bad, ev, bad6, ev6 = [], [], [], []
    # Round 9: a drive line measures only between rows on the same shown list. A faded row (", not in T's plan") has no
    # drive line, and the line under a faded row measures from the shown row before it (Wed 2 Dec, run 10: "22 min drive,
    # but the stops overlap by 3h 40m" from T's Moulton barns to the faded Cunningham Cabin).
    faded = lambda x: x['flag'] == ", not in T's plan"
    def drive_from(r, b):
        i = next((k for k, x in enumerate(r['rows']) if x['desc'] == b['desc']), None)
        if i is None:
            return None
        return next((x for x in reversed(r['rows'][:i]) if not faded(x)), None)
    def said_overlap(t):
        m = re.search(r'overlap by (?:(\d+)h ?(\d+)?m?|(\d+) min)', t)
        return None if not m else (int(m.group(3)) if m.group(3) else int(m.group(1)) * 60 + int(m.group(2) or 0))
    bad_f, ev_f = [], []
    for date, r in days.items():
        for a, b, t, mins in r['drives']:
            if faded(b):
                bad_f.append(f"{date}: {t!r} drawn above the faded {b['desc']}")
                continue
            src = drive_from(r, b) or a
            if faded(a):
                ov_faded, ov = said_overlap(t), pf_row_end(src) - pf_min(b['time'])
                if ov_faded is not None and pf_row_end(a) - pf_min(b['time']) == ov_faded and ov != ov_faded:
                    bad_f.append(f"{date}: {t!r} measures from the faded {a['desc']}, not {src['desc']}")
                else:
                    ev_f.append(f"{date}: {b['name'][:20]} from {src['name'][:20]} past the faded {a['name'][:20]}")
            a = src
            gap = pf_min(b['time']) - pf_row_end(a)
            if gap < 0 and (r['finished'] or pf_history(b)):
                # a drive into a row that is over is history: the minutes only, on purpose (sweep 2, A-3; 24 Dec 2026)
                if 'overlap' in t or re.search(r'arrives .* late', t):
                    bad6.append(f"{date}: {t!r} into {b['desc']}, which is over")
            elif gap < 0:
                # rows that overlap say so (round 8, NEWER-6: Sunday read "32 min drive, 0 min between stops" for rows
                # overlapping by almost six hours)
                # a row with no length that starts inside the row above says how late it gets there (sweep 2, N8-2):
                # "53 min drive, arrives 1h late" into the 5:08 PM motel row (run 47464313327)
                if 'overlap' not in t and not (re.search(r'arrives .* late', t) and pf_row_end(b) == pf_min(b['time'])):
                    bad6.append(f"{date}: {t!r} between {a['desc']} (to {pf_row_end(a)}) and {b['desc']}: overlap not said")
                # a second stop that ends before the first one does overlaps only for its own length (24 Dec: Cunningham
                # 12:30 - 1:15 PM inside Snake River's 12:00 - 1:25 PM is 45 min, not 55)
                elif said_overlap(t) is not None and abs(said_overlap(t) - max(0, min(-gap, (pf_row_end(b) or 0) - pf_min(b['time']) or -gap))) > 1:
                    bad6.append(f"{date}: {t!r} but {a['desc']} (to {pf_row_end(a)}) and {b['desc']} (to {pf_row_end(b)}) overlap by less or more")
                else:
                    ev6.append(f'{date}: {t}')
            elif 'between stops' in t:
                # round 10 (R3-4): never "N min between stops" beside a longer drive: it says how late it arrives
                bad.append(f"{date}: {t!r} (old words) between {a['desc']} and {b['desc']}")
            elif mins > gap + 2:
                late = re.search(r'arrives (?:(\d+)h ?(\d+)?m?|(\d+) min) late', t)
                lm = None if not late else (int(late.group(3)) if late.group(3) else int(late.group(1)) * 60 + int(late.group(2) or 0))
                if lm is None:
                    bad.append(f"{date}: {t} between {a['desc']} (to {pf_row_end(a)}) and {b['desc']}: lateness not said")
                elif abs(lm - (mins - gap)) > 1:
                    bad.append(f"{date}: {t!r} but {mins} min drive into a {gap} min gap is {mins - gap} min late")
                else:
                    ev.append(f'{date}: {t}')
            elif 'arrives' in t:
                bad.append(f"{date}: {t!r} though the {mins} min drive fits the {gap} min gap")
    pf_check('T15', not bad and not bad_f, '; '.join(bad + bad_f)[:600] or f"{sum(len(r['drives']) for r in days.values())} drive lines fit their gaps"
             + (f'; flagged: {ev[:3]}' if ev else '') + (f'; past faded rows: {ev_f[:3]}' if ev_f else '; no drive line next to a faded row'))
    # NEWER-6 (round 8): every day still ahead with two photo stops shows its drive lines (run 9 had them only on Fri and
    # Sun: the emulator's guard blocked RPC t_day_drives), and no '0 min between stops' between overlapping rows
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        photo = [x for x in r['rows'] if not x['flag'] or x['flag'] == ", new in T's plan"]
        if len(photo) >= 2 and not r['drives']:
            bad6.append(f'{date}: {len(photo)} rows, no drive line')
        else:
            ev6.append(f"{date}: {len(r['drives'])} drive lines")
    bad6 += [f'{date}: {t!r}' for date, r in days.items() for _, _, t, _ in r['drives'] if re.search(r'\b0 min between stops', t)]
    pf_check('NEWER6', not bad6, '; '.join(bad6 or ev6)[:600])
    # ---- T16 words a reader could not guess
    # round 12 (T16 again: "forecast to Thu" and two near-twin phrases "sources unsure" / "sources split")
    forb16 = ('your order', 'T (BL)', 'T covers', '1 golden', 'UNVERIFIED', 'PREVIEW', 'HIGH ·', 'Clear-day hold', 'forecast to ', 'sources split')
    # "same" is wrong only as the week tile's word (it meant "no change"); inside a sentence ("about the same chance") it
    # is plain English (run 3 of 1 Dec 2026 flagged three Details reasons for it). The reasons must speak the one CHANCE
    # number, never T's member counts ("24 of 51 forecasts", "about 5 in 10 forecasts").
    tile_same = lambda t: t.strip().lower() == 'same' or re.search(r', same\b', t) is not None
    hits = sorted({t for r in days.values() for t in r['top'] + r['below'] + r['details'] + r['tiles']
                   if any(f in t for f in forb16) or (t in r['tiles'] and tile_same(t)) or t.strip().lower() == 'same'
                   or re.search(r'\b\d+ of \d+ forecasts\b|\bin 10 forecasts\b', t)})
    pf_check('T16', not hits, ' | '.join(hits)[:600] or 'none of the old words on any day page, tile or details')
    # ---- T17b (24 Dec 2026): a morning row never reads 'After sunset' (Taggart Lake 6:30 AM on a finished day did), an
    # evening one never 'Before sunrise'; finished days included
    bad, n_dark = [], 0
    for date, r in sorted(days.items()):
        for x in r['rows']:
            at = pf_min(x['time'])
            w = next((t for t in x['texts'] if t in ('Before sunrise', 'After sunset')), None)
            if at is None or w is None:
                continue
            n_dark += 1
            if (w == 'After sunset') != (at >= 720):
                bad.append(f"{date} {x['desc']}: {w!r}")
    pf_check('T17b', not bad, '; '.join(bad)[:600] or f'{n_dark} rows say Before sunrise / After sunset, each on the right side of noon')
    # ---- T17 rows that end after sunset
    bad, ev = [], []
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        for x in r['rows']:
            st = pf_stop_of(srv, date, x['name'])
            # round 12 (T17 again: your faded Wed Cunningham 4:30-5:10 PM said nothing while T's Snake River said it): rows of
            # both lists, faded ones included, at the time each shows
            if not st or not st['shoot'] or st.get('lat') is None or pf_history(x):
                continue
            if any(t in ('Before sunrise', 'After sunset') for t in x['texts']):
                continue
            ss = pf_sunset_min(float(st['lat']), float(st['lng']), date)
            a, e = pf_min(x['time']), pf_row_end(x)
            says = 'Ends after sunset' in x['texts']
            if ss is None or e <= a:
                continue
            if a <= ss - 5 and e >= ss + 5 and not says:
                bad.append(f"{date} {x['desc']} ends {e // 60}:{e % 60:02d} after sunset {ss // 60}:{ss % 60:02d} but does not say so")
            elif e <= ss - 5 and says:
                bad.append(f"{date} {x['desc']} says it ends after sunset (sunset {ss // 60}:{ss % 60:02d})")
            elif says:
                ev.append(f"{date} {x['name']}")
    pf_check('T17', not bad if (bad or ev) else None, '; '.join(bad or ev) or 'no row ahead runs past sunset')
    # ---- Round 12 (fourth review, 2 Dec 2026)
    # R4-7: the tile's "N changes" = the day card's "N changes: X in, Y out" (one count: places in or out)
    bad, ev = [], []
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        dd = datetime.date.fromisoformat(date)
        tl = next((t for t in r['tiles'] if f", {dd.strftime('%a %b')} {dd.day}," in t + ','), None)
        tm = re.search(r', (\d+) changes?\b', tl or '')
        cl = next((t for t in r['below'] if re.match(r'^\d+ changes?: \d+ in, \d+ out', t)), None)
        if tm and not cl:
            bad.append(f"{date}: tile {tl[-30:]!r} but no count line on the card")
        elif cl and (not tm or int(tm.group(1)) != int(cl.split(' ')[0])):
            bad.append(f"{date}: tile {tl!r} vs card {cl!r}")
        elif cl:
            ev.append(f"{date}: tile {tm.group(1)} = {cl!r}")
    pf_check('R4-7', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no day ahead with changes')
    # R4-1: every stop T takes off a day ahead has its own Details line, no "frees this day for others", and a move to a
    # lower chance says "lower"
    bad, ev = [], []
    for date, r in sorted(days.items()):
        if r['finished'] or not r['details']:
            continue
        det = ' | '.join(r['details'])
        if 'frees this day' in det:
            bad.append(f"{date}: 'frees this day' in Details")
        for x in r['rows']:
            if x['flag'] != ", not in T's plan" or pf_history(x):
                continue
            key = re.split(r'\s+[—–+-]\s+|\s+\+\s+', x['name'])[0][:22]
            line = next((t for t in r['details'] if key in t), None)
            if line is None:
                bad.append(f"{date}: {x['name'][:28]} taken off, no Details line")
                continue
            mm = re.search(r'\((\d+)% (?:there )?vs (\d+)% (?:here|at your [^)]+)\)', line)
            if mm and int(mm.group(1)) < int(mm.group(2)) - 2 and 'lower chance' not in line:
                bad.append(f"{date}: {line[:90]!r}: a lower chance not said")
            else:
                ev.append(f"{date}: {line[:70]!r}")
    pf_check('R4-1', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no stop taken off a day ahead with Details read')
    # R3-4 (round 12): a T row of a day ahead that ends after sunset puts "T's plan ends after dark" on the day bar
    bad, ev = [], []
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        late = [x['name'][:24] for x in r['rows'] if x['flag'] != ", not in T's plan" and 'Ends after sunset' in x['texts']]
        bar = next((t for t in r['below'] if pf_dark_line(t)), None)
        if late and not bar:
            bad.append(f"{date}: {late} end after sunset on T's plan, no day-bar warning")
        elif bar and not late:
            ev.append(f"{date}: {bar[:80]!r} (rows read: none marked)")
        elif bar:
            ev.append(f"{date}: {bar[:80]!r}")
    pf_check('R4-5', None, "chart ends at sunset: visual (stop-page charts in the proof pictures)")
    pf_check('R3-4b', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or "no T row ahead ends after sunset")
    pf_round13_days(days)
    pf_round14_days(days)
    pf_round15_days(days)
    # ---- T18 the "there" line, nothing under the phone's buttons at the end of the list
    s_end = last['caps'][-1]
    top, nav, w, h = bars(s_end)
    under = [((n.get('text') or n.get('content-desc') or '')[:30], C.bounds(n)) for n in (s_end.root.iter('node') if s_end.root is not None else [])
             if n.get('package') == V.PKG and (n.get('text') or n.get('content-desc')) and C.bounds(n)[3] > nav + 6 and C.bounds(n)[1] < h
             and (C.bounds(n)[3] - C.bounds(n)[1]) < 0.45 * h]
    ok18 = PF['T18-there'][0] and not under
    # checked in pf_final with the hold bubble's words (round 5: "How did T.A. Moulton Barn, John Moulton …" was cut)
    PF['T18'] = (ok18, f"there-line: {PF['T18-there'][1]}; under the buttons (from y {nav}): {under[:4]}", s_end)
    # ---- T19 tiles of finished days, trips list
    bad = []
    tiles_all = sorted({t for r in days.values() for t in r['tiles']})   # the strip scrolls: each day shows the tiles near it
    for lab in tiles_all:
        m = re.match(r'^Day (\d+), ', lab)
        d = srv['by_n'].get(int(m.group(1))) if m else None
        if d and srv['finished'](d['date']) and (not lab.endswith(', done') or 'out of 10' in lab):
            bad.append(lab)
    ok19, ev19 = PF.get('T19-home', (False, 'trips list not read'))
    pf_check('T19', not bad and ok19, f'finished tiles not plain done: {bad}' if bad else f"tiles: {[t[-30:] for t in tiles_all]}; trips list: {ev19}", PF.get('home'))
    # ---- X3 why a place is out of T's week
    try:
        res = R.rpc('t_week_audit', {'p_trip': TETON_LIVE}) or {}
        audit = res.get('missing') or [] if isinstance(res, dict) else list(res)
    except Exception as e:
        audit = None
        print(f'INFO proof X3: t_week_audit not read ({e!r})', flush=True)
    if audit is None:
        pf_check('X3', None, 't_week_audit could not be read')
    elif not audit:
        pf_check('X3', None, "nothing is missing from T's week (server)")
    else:
        bad, ev = [], []
        clean = lambda p: re.sub(r'^[^\w]+', '', p or '')
        # A place under way or still ahead today is never "left out" of T's week on any day (round 8, NEWER-4: run 10 at
        # 2:05 PM wanted "Not in T's week: Jenny Lake" on Wed / Thu while Jenny Lake 10:45 AM - 5:15 PM was under way).
        t_today = srv['today']
        busy_x3 = set()
        if t_today in srv['by_date'] and not srv['finished'](t_today):
            busy_x3 = {clean(st['name']).strip().lower() for st in srv['by_date'][t_today]['stops']
                       if st['shoot'] and st['end'] is not None and st['end'] > srv['nowmin']}
        for date, r in sorted(days.items()):
            if r['finished']:
                continue
            b = r['below']
            on_day = {x['name'] for x in r['rows']}
            for x in audit:
                place = clean(x.get('place'))[:24]
                if clean(x.get('place')) in on_day:
                    continue   # a place on the shown day is never "left out" of it (NEW-4, round 5): proof-NEW4
                if x.get('your_days') and date not in x['your_days']:
                    continue   # round 15 (N7-9): a place on your list of another day goes on that day only: proof-N7-9
                if clean(x.get('place')).strip().lower() in busy_x3:
                    if not any(place in t for t in b):
                        ev.append(f'{date}: {place} under way / ahead today, no left-out line (NEWER-4)')
                    continue   # proof-NEWER4 fails a day that names it
                gear = x.get('why') == 'gear' or (x.get('gear_to') and date > str(x['gear_to'])[:10])
                big = x.get('tier') in ('GOD', 'S')
                want = 'Needs the rental gear' if gear else "Not in T's week" if big or not x.get('why') else 'Left out for bigger shots'
                lines = [t for t in b if place in t]
                if not any(t.startswith(want) or (want == "Not in T's week" and "Not in T's week" in t) for t in lines):
                    bad.append(f'{date} {place}: want "{want}", screen {lines[:2]}')
                if gear and any(t.startswith('Left out for bigger shots') for t in lines):
                    bad.append(f'{date} {place} needs the gear but is "left out for bigger shots"')
                if lines:
                    ev.append(f'{date}: {lines[0][:70]}')
        pf_check('X3', not bad, '; '.join(bad[:5]) or f'audit {[(clean(x.get("place"))[:20], x.get("why"), x.get("gear_to")) for x in audit]}; screen {ev[:3]}')
    # T13's card half is judged with its stop page (pf_stop_pages)
    pf_day_round5(srv, days, last)
    try:
        pf_round10_days(srv, days, last)
    except Exception as e:
        import traceback
        print(f'INFO proof round 10 days: {e!r} ' + traceback.format_exc().replace('\n', ' | ')[-700:], flush=True)


# Parity Q-11 (2 Dec 2026): the line names which cameras it counts ("T's cameras + airport now: ...", "Nearest 3 cameras now: ...").
PF_T_SOUTH = {'ecmwf_ifs025', 'gfs_seamless', 'icon_seamless', 'ukmo_seamless', 'meteofrance_seamless', 'gem_seamless', 'jma_seamless', 'ncep_hrrr_conus'}
PF_CAMNOW = re.compile(r"now: peaks (hidden|clear) \((\d+) of (\d+)\)$")


def pf_cams_now():
    """T's camera vote now as the trip page reads it (parity Q-11: RPC t_cameras_now, cameraAge tVoteNow): ('hidden' |
    'clear', count, of) or None."""
    try:
        r = R._req(f'{R.HOST}/rest/v1/rpc/t_cameras_now', {'p_trip': TETON_LIVE})
    except Exception as e:
        print(f'INFO proof cameras now: {e!r}', flush=True)
        return None
    if not r or r.get('cam_a') is None or int(r.get('cams') or 0) < 2:
        return None
    try:
        hr = datetime.datetime.fromisoformat(str(r['hr']).replace('Z', '+00:00'))
    except Exception:
        return None
    age = (datetime.datetime.now(datetime.timezone.utc) - hr).total_seconds() / 60
    if age > 37 + 75 or age < -60:
        return None
    air = 0 if r.get('airport') is None else 1
    of = int(r['cams']) + air
    hid = int(r.get('cams_hidden') or 0) + (1 if r.get('airport') == 1 else 0)
    return ('hidden', hid, of) if r['cam_a'] == 1 else ('clear', of - hid, of)


def pf_cams_now_old():
    """The trip's cameras' majority now, as the app reads it (cameraAge camerasNow): readings of the last 75 min, at least
    two, a tie says nothing. ('hidden' | 'clear', count, of) or None."""
    try:
        j = R._req(f'{R.HOST}/functions/v1/solver-actions', {'action': 'frames', 'trip_id': TETON_LIVE}) or {}
    except Exception as e:
        print(f'INFO proof cameras now: {e!r}', flush=True)
        return None
    now = datetime.datetime.now(datetime.timezone.utc)
    hid = clr = 0
    for c in j.get('cameras') or []:
        f = c.get('frame') or {}
        if f.get('hills_visible') is None:
            continue
        t = f.get('taken_at') or f.get('captured_at')
        try:
            age = (now - datetime.datetime.fromisoformat(str(t).replace('Z', '+00:00'))).total_seconds() / 60
        except Exception:
            continue
        if age > 75:
            continue
        if f['hills_visible']:
            clr += 1
        else:
            hid += 1
    if hid + clr < 2 or hid == clr:
        return None
    return ('hidden', hid, hid + clr) if hid > clr else ('clear', clr, hid + clr)


def pf_round10_days(srv, days, last):
    """Round 10 (third independent review, run 11) on the day pages: R3-1 a card's temperature is for the time it shows,
    R3-2 today's cards / day weather say what the cameras see when it reads against the chance, R3-4 drive words, R3-5 chips
    keep AM / PM, R3-9 your own list's clashes on the faded rows, T10b the day weather's parts read off the cards, T11b a
    mark's pill only on the visit that earned it, NEW5b today's plan time against T's newest plan."""
    ahead = {d: r for d, r in days.items() if not r['finished']}
    today = srv['today']
    tz = ZoneInfo('America/Denver')
    # ---- R3-1
    # every row of the day, the hotel's too: a card at a time of T's borrows the day's reading nearest in time from any stop
    # within 20 km (services/cardWeather; 24 Dec 2026: Glacier View 7:30 AM showed the hotel row's 7 AM 4°F)
    ids = [st['id'] for d in ahead for st in srv['by_date'][d]['stops']]
    rows = []
    for i in range(0, len(ids), 30):
        rows += R.rest(f"weather_forecasts?stop_id=in.({','.join(ids[i:i + 30])})&select=stop_id,forecast_valid_for,temperature_c,fetched_at,models:raw->models&order=fetched_at.desc") or []
    def km(a, b):
        try:
            la, lo, lb, lp = (math.radians(float(x)) for x in (a['lat'], a['lng'], b['lat'], b['lng']))
        except (TypeError, ValueError, KeyError):
            return None
        return 12742 * math.asin(math.sqrt(math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((lp - lo) / 2) ** 2))
    newest = {}
    for w in rows:
        newest.setdefault(w['stop_id'], w)
    by_day = {}
    for d in ahead:
        for st in srv['by_date'][d]['stops']:
            w = newest.get(st['id'])
            if w and w.get('temperature_c') is not None and w.get('forecast_valid_for'):
                # parity Q-01 (2 Dec 2026): the card shows the middle of T's own models (stopPagePure middleOfModels)
                tm = [m.get('temperature_c') for k, m in (w.get('models') or {}).items() if k in PF_T_SOUTH and isinstance(m, dict) and m.get('cloud_cover_pct') is not None]
                tm = sorted(x for x in tm if x is not None)
                if len(tm) >= 2:
                    h = len(tm) // 2
                    w = {**w, 'temperature_c': tm[h] if len(tm) % 2 else (tm[h - 1] + tm[h]) / 2}
                at = datetime.datetime.fromisoformat(str(w['forecast_valid_for']).replace(' ', 'T').replace('+00', '+00:00') if not str(w['forecast_valid_for']).endswith(('+00:00', 'Z')) else str(w['forecast_valid_for']).replace('Z', '+00:00'))
                loc = at.astimezone(tz)
                by_day.setdefault(d, []).append((loc.hour * 60 + loc.minute, round(float(w['temperature_c']) * 9 / 5 + 32), st['name'], st))
    bad1, ev1 = [], []
    for date, r in sorted(ahead.items()):
        for x in r['rows']:
            if x['flag'] == ", not in T's plan" or pf_history(x):
                continue
            m = next((re.match(r'^(-?\d+)°F', t) for t in x['texts'] if re.match(r'^-?\d+°F', t)), None)
            if not m:
                continue
            at = pf_min(x['time'])
            here = pf_stop_of(srv, date, x['name']) or next((s for d in srv['days'] for s in d['stops'] if s['name'] == x['name']), None)
            near = [(abs(a - at), f, nm) for a, f, nm, st in by_day.get(date, []) if at is not None and abs(a - at) <= 50
                    and (here is None or nm == x['name'] or (km(here, st) or 0) <= 20)]
            shown = int(m.group(1))
            if not near:
                bad1.append(f"{date} {x['name'][:20]} at {x['time']}: {shown}°F but no reading within 50 min of that time")
            elif shown not in {f for _, f, _ in near}:
                bad1.append(f"{date} {x['name'][:20]} at {x['time']}: {shown}°F, readings near that time {[(f, nm[:14]) for _, f, nm in near][:3]}")
            elif any('T moves it from' in t for t in x['texts']):
                ev1.append(f"{date} {x['name'][:16]} at T's {x['time']}: {shown}°F")
    pf_check('R3-1', not bad1, '; '.join(bad1 or ev1)[:600] or 'every card temperature is a reading within 50 min of its time',
             (ahead.get('2026-12-02') or last)['caps'][0])
    # ---- R3-2 (today)
    r = ahead.get(today)
    cam = pf_cams_now() if r else None
    if r is None:
        pf_check('R3-2', None, f'today {today} is over or not read')
    else:
        bad2, ev2 = [], []
        said = [t for x in r['rows'] for t in x['texts'] if PF_CAMNOW.search(t)] + [t for t in r['details'] if PF_CAMNOW.search(t)]
        for x in r['rows']:
            a0, e0 = pf_min(x['time']), pf_row_end(x)
            if x['flag'] == ", not in T's plan" or pf_history(x) or a0 is None or e0 is None or e0 <= srv['nowmin'] or a0 > srv['nowmin'] + 60:
                continue
            pct = pf_card_pct(x)
            line = next((t for t in x['texts'] if PF_CAMNOW.search(t)), None)
            if line:
                mm = PF_CAMNOW.search(line)
                if not mm or pct is None or not ((mm.group(1) == 'hidden' and pct >= 40) or (mm.group(1) == 'clear' and pct < 40)):
                    bad2.append(f"{x['name'][:20]}: {line!r} beside {pct}% (said where it does not read against the chance)")
                else:
                    ev2.append(f"{x['name'][:20]}: {line} beside {pct}%")
            elif cam and pct is not None and ((cam[0] == 'hidden' and pct >= 40) or (cam[0] == 'clear' and pct < 40)):
                bad2.append(f"{x['name'][:20]} ({x['time']}, {pct}%): cameras now {cam} and the card does not say so")
        pf_check('R3-2', not bad2 if (bad2 or ev2 or cam) else None,
                 '; '.join(bad2 or ev2)[:600] or (f'cameras now {cam}: no card under way or within the hour reads against them' if cam else 'no camera majority now (night, too few readings, or a tie)')
                 + f'; lines on screen {said[:2]}', r['caps'][0])
    # ---- R3-4
    bad4, ev4 = [], []
    for date, x in days.items():
        for a_, b_, t, mins in x['drives']:
            if 'between stops' in t:
                bad4.append(f'{date}: {t!r}')
            elif 'arrives' in t:
                ev4.append(f'{date}: {t}')
    pf_check('R3-4', not bad4, '; '.join(bad4 or ev4)[:600] or 'no drive longer than its gap on any day (no "between stops" either)')
    # ---- R3-5
    bad5, ev5 = [], []
    for date, x in sorted(ahead.items()):
        for t in x['below']:
            if not t.startswith('+ ') or 'time move' in t:
                continue
            (bad5 if re.search(r' \d{1,2}(:\d\d)?$', t) else ev5).append(f'{date}: {t!r}')
    pf_check('R3-5', not bad5, '; '.join(bad5 or ev5)[:600] or 'no change chip with a time on the days ahead')
    # ---- R3-9: a faded row of your list that overlaps your own (T-moved) row at your time says so
    bad9, ev9 = [], []
    for date, x in sorted(ahead.items()):
        want = pf_list_overlaps(srv, date, x['rows'])
        for y in x['rows']:
            if y['flag'] != ", not in T's plan" or pf_history(y):
                continue
            exp = want.get(y['desc'], set())
            says = next((t for t in y['texts'] if t.startswith(OV_WORDS)), None)
            if exp and not says:
                bad9.append(f"{date} faded {y['desc']}: overlaps {sorted(exp)} on your list, says nothing")
            elif says and not says.startswith('On your list it overlaps '):
                bad9.append(f"{date} faded {y['name'][:20]}: {says[:60]!r} does not say it is your list")
            elif says:
                ev9.append(f"{date} faded {y['name'][:20]}: {says[:60]}")
    pf_check('R3-9', not bad9, '; '.join(bad9 or ev9)[:600] or 'no faded row overlaps your own list',
             (ahead.get('2026-12-02') or last)['caps'][0])
    # ---- T10b: Morning / Afternoon words never read against the cards of that part of the day
    bad10, ev10 = [], []
    for date, x in sorted(ahead.items()):
        for part in ('Morning', 'Afternoon'):
            pt = next((seg.strip() for t in x['details'] for seg in re.split(r' · |\. ', t) if seg.strip().startswith(f'{part}: ')), None)
            if not pt:
                continue
            cards = [pf_card_pct(y) for y in x['rows'] if y['flag'] != ", not in T's plan" and not pf_history(y) and pf_card_pct(y) is not None
                     and (pf_min(y['time']) is not None and ((pf_min(y['time']) < 720) == (part == 'Morning')))
                     and 'Fine in cloud' not in y['texts']]
            if not cards:
                continue
            avg = round(sum(cards) / len(cards))
            wrong = pf_count_bad(pt, avg)
            (bad10 if wrong else ev10).append(f'{date} {pt!r} over cards {cards} (avg {avg}%)')
    pf_check('T10b', not bad10 if (bad10 or ev10) else None, '; '.join(bad10 or ev10)[:600] or 'no part of a day with cards and words')
    # ---- T11b: a place's mark pill on one visit only; the others name the day
    bad11, ev11 = [], []
    pills = {}
    for date, x in sorted(days.items()):
        for y in x['rows']:
            if any(t in ('NAILED ✓', 'GO BACK FOR BETTER') for t in y['texts']):
                pills.setdefault(y['name'], []).append(date)
            o = next((t for t in y['texts'] if re.match(r'^(Nailed|Go back for better \() ?(Mon|Tue|Wed|Thu|Fri|Sat|Sun)', t)), None)
            if o:
                ev11.append(f"{date} {y['name'][:20]}: {o}")
    for nm, ds in pills.items():
        (bad11 if len(ds) > 1 else ev11).append(f'{nm[:24]}: pill on {ds}')
    pf_check('T11b', not bad11 if (bad11 or ev11) else None, '; '.join(bad11 or ev11)[:600] or 'no marked place on the trip',
             days.get('2026-11-28', last)['caps'][-1])
    # ---- NEW5b: today's Details plan time; when T's newest plan is newer, the line says it changed only later days
    r = ahead.get(today)
    tp = pf_t_plan(srv, today) if r else None
    line = next((t for t in (r['details'] if r else []) if t.startswith("This day's plan:")), None)
    stamp = pf_plan_stamp()
    if not r or not line or not tp or not stamp:
        pf_check('NEW5b', None, f"today's Details line {line!r}; T plan for today {'found' if tp else 'none'}")
    else:
        newer = (datetime.datetime.fromisoformat(stamp.replace('Z', '+00:00')) - datetime.datetime.fromisoformat(tp['run']['created_at'].replace('Z', '+00:00'))).total_seconds() > 300
        ok = ('changed only later days' in line) == newer
        pf_check('NEW5b', ok, f"{line!r}; T's newest plan {stamp} vs today's {tp['run']['created_at']} (newer: {newer})", r['caps'][0])


def pf_t_plan(srv, date):
    """The server's newest T plan for a trip date (what every screen reads): its rank-1 visits, or None."""
    try:
        runs = R.rest(f'solver_runs?trip_id=eq.{TETON_LIVE}&select=id,created_at,stats&order=created_at.desc&limit=80') or []
        run = next((r for r in runs if (r.get('stats') or {}).get('kind') == 'day' and (r.get('stats') or {}).get('planner') == 'T'
                    and (((r.get('stats') or {}).get('days') or [{}])[0] or {}).get('trip_date') == date), None)
        if not run:
            return None
        p = R.rest(f"solver_plans?run_id=eq.{run['id']}&rank=eq.1&select=visits") or []
        return {'run': run, 'visits': [v for v in ((p[0].get('visits') if p else None) or []) if not v.get('booked')]}
    except Exception as e:
        print(f'INFO proof t plan {date}: {e!r}', flush=True)
        return None


def pf_round8_days(srv, days, tue):
    """Round 8 (second independent review): NEWER-1, -3, -4, -5, -7 on the day pages and their Details."""
    key = lambda n: (n or '').strip().lower()
    # ---- NEWER-1: "matches T" / THIS DAY only when your day really is T's plan, its morning included (run 9: Tue read
    # "matches T" while T's plan had Cunningham 7:15 AM and your list Taggart & Bradley from 6:30)
    today = srv['today']
    r = days.get(today)
    if r is None or r['finished']:
        pf_check('NEWER1', None, f'today {today} is over or not read')
    else:
        tp = pf_t_plan(srv, today)
        mine = {key(st['name']) for st in srv['by_date'][today]['stops'] if st['shoot'] and st['tier'] and not st.get('time_locked')}
        tset = {key(v.get('name')) for v in (tp or {}).get('visits', [])}
        tile = next((t for t in r['tiles'] if t.startswith(f"Day {srv['by_date'][today]['day_number']},")), '')
        says_match = tile.endswith('matches T') or 'THIS DAY' in r['below']
        rest = 'REST OF TODAY' in r['below']
        earlier = next((t for t in r['below'] if 'Earlier today' in t), None)
        same = tp is not None and mine == tset
        ev = f"tile {tile[-30:]!r}; bar {'THIS DAY' if 'THIS DAY' in r['below'] else 'REST OF TODAY' if rest else 'T’S PLAN'}; T's plan {sorted(tset)}; your day {sorted(mine)}; {earlier!r}"
        if tp is None:
            pf_check('NEWER1', None, f'no T plan for {today} on the server; {ev}')
        elif says_match and not same:
            pf_check('NEWER1', False, f'"matches T" / THIS DAY while the places differ: {ev}', r['caps'][0])
        elif rest and not earlier:
            pf_check('NEWER1', False, f'REST OF TODAY without the "Earlier today" line: {ev}', r['caps'][0])
        else:
            pf_check('NEWER1', True, ev, r['caps'][0])
    ahead = {d: x for d, x in days.items() if not x['finished']}
    # ---- NEWER-3: a Details line that calls a place "left out ... no better day" while the same day keeps a row of it
    bad3, ev3 = [], []
    for date, x in sorted(ahead.items()):
        kept = {key(y['name']) for y in x['rows'] if y['flag'] != ", not in T's plan"}
        for t in dict.fromkeys(t for t in x['details'] if t.startswith('·')):
            m = re.match(r"^·\s*(.+?)(?: \(both visits\)| \(all \d+ visits\))?: left out", t)
            if m and key(m.group(1)) in kept:
                bad3.append(f'{date}: {t[:90]!r} while the day keeps a row of {m.group(1)}')
            elif 'keeps the' in t:
                ev3.append(f'{date}: {t[:80]}')
    pf_check('NEWER3', not bad3, '; '.join(bad3 or ev3)[:600] or 'no place left out while kept on its day')
    # ---- NEWER-7: one Details line per place and day
    bad7, ev7 = [], []
    for date, x in sorted(ahead.items()):
        # the reasons that send a place elsewhere or leave it out (a moved visit and a dropped visit of one place are two
        # different lines); one text once (the two Details screens overlap)
        lines = list(dict.fromkeys(t for t in x['details'] if t.startswith('·') and re.search(r'→ \w{3} instead|: left out', t)))
        heads = [re.match(r'^·\s*([^→:]+?)(?: \(both visits\)| \(all \d+ visits\))?(?: \d{1,2}:\d\d [AP]M)?(?: (?:from|added at) .*)? (→|:)', t) for t in lines]
        names = [key(h.group(1)) for h in heads if h]
        dup = sorted({n for n in names if names.count(n) > 1})
        (bad7 if dup else ev7).append(f'{date}: {dup}' if dup else f'{date}: {len(names)} lines')
    pf_check('NEWER7', not bad7, '; '.join(bad7 or ev7)[:600])
    # ---- NEWER-4: no day's bar calls a place left out of T's week while it is under way or still ahead today
    busy = set()
    if today in srv['by_date'] and not srv['finished'](today):
        busy = {key(st['name']) for st in srv['by_date'][today]['stops'] if st['shoot'] and st['end'] is not None and st['end'] > srv['nowmin']}
    bad4, ev4 = [], []
    for date, x in sorted(ahead.items()):
        for t in x['below']:
            m = re.match(r"^(?:⚠ )?(Not in T's week|Left out for bigger shots|Needs the rental gear[^:]*): (.+?)( ›| ⌃)?$", t)
            if not m:
                continue
            names = [key(re.sub(r' \((GOD|S|A|B|C)\)$', '', n.strip())) for n in re.split(r',\s*', m.group(2)) if n.strip()]
            hit = [n for n in names if n in busy]
            (bad4 if hit else ev4).append(f'{date}: {t[:70]!r}' + (f' names {hit} under way / ahead today' if hit else ''))
    pf_check('NEWER4', not bad4, '; '.join(bad4 or ev4)[:600] or f'no left-out line on the days ahead (busy today: {sorted(busy)})')
    # ---- NEWER-5: the gear return time is the itinerary's Return row
    bad5, ev5 = [], []
    for date, x in sorted(ahead.items()):
        for t in x['below']:
            m = re.search(r'back (Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}:\d\d [AP]M)', t)
            if not m:
                continue
            ret = next((st for d in srv['days'] for st in d['stops'] if re.search(r'\bReturn\b', st['name'])
                        and datetime.date.fromisoformat(d['date']).strftime('%a') == m.group(1)), None)
            if ret and ret.get('time_label') != m.group(2):
                bad5.append(f"{date}: {t[:70]!r} but the list says {ret['name']} {ret.get('time_label')}")
            else:
                ev5.append(f"{date}: back {m.group(1)} {m.group(2)} = {ret['name'] if ret else 'no Return row'}")
    pf_check('NEWER5', not bad5, '; '.join(bad5 or ev5)[:600] or 'no gear return line on the days ahead')


def pf_day_round5(srv, days, last):
    """Round 5 (1 Dec 2026) on the day pages: NEW-2 one 'moved to' day, NEW-3 sky words vs the card's chance, NEW-4 the
    left-out lines skip places on the day and a stop under way shows its number, NEW-5 the Details plan time is said as
    this day's plan, NEW-6 a T day below your own list says why, T18 nothing cut in overlaps / subtitles."""
    ahead = {d: r for d, r in days.items() if not r['finished']}
    # NEW-2: the faded card's "T moved it to Wed" and Details' "<name> → Wed instead" name the same day
    bad, ev = [], []
    for date, r in sorted(ahead.items()):
        for x in r['rows']:
            m = next((re.search(r'T moved it to (Mon|Tue|Wed|Thu|Fri|Sat|Sun)', t) for t in x['texts'] if 'T moved it to' in t), None)
            if not m:
                continue
            det = [t for t in r['details'] if t.lstrip('· ').startswith(x['name'][:30]) and ' instead' in t]
            dm = next((re.search(r'→ (Mon|Tue|Wed|Thu|Fri|Sat|Sun) instead', t) for t in det), None)
            if dm and dm.group(1) != m.group(1):
                bad.append(f"{date} {x['name'][:24]}: card says {m.group(1)}, Details {det[0][:60]!r}")
            elif dm:
                ev.append(f"{date} {x['name'][:20]} -> {m.group(1)} on both")
    pf_check('NEW2', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no stop moved to another day with a Details reason on any day ahead',
             ahead[max(ahead)]['caps'][0] if ahead else None)
    # NEW-3: a card's "N of 6 say peaks hidden / out" never points the other way from its own number
    bad, ev = [], []
    for date, r in sorted(ahead.items()):
        for x in r['rows']:
            pct = pf_card_pct(x)
            for t in x['texts']:
                wrong = pf_count_bad(t, pct)
                if wrong is None:
                    continue
                if wrong:
                    bad.append(f"{date} {x['name'][:20]}: {t!r} beside {pct}%")
                else:
                    ev.append(f"{date} {x['name'][:16]}: {t[-24:]} / {pct}%")
            if any(re.search(SPLIT_RE, t) for t in x['texts']):
                ev.append(f"{date} {x['name'][:16]}: split / unsure / {pct}%")
    PF['NEW3-day'] = (bad, ev)
    # NEW-4: no left-out / not-in-week / gear line names a place on that day; a stop under way today shows its number
    bad, ev = [], []
    for date, r in sorted(ahead.items()):
        names = {pf_short(x['name']) for x in r['rows']} | {x['name'] for x in r['rows']}
        for t in r['below']:
            if re.match(r"^(Left out for bigger shots|Not in T's week|Needs the rental gear)", t):
                hit = [n for n in names if n and len(n) > 3 and n in t]
                (bad if hit else ev).append(f"{date}: {t[:70]!r}" + (f' but {hit[:2]} is on the day' if hit else ''))
    today = srv['today']
    if today in ahead:
        for x in ahead[today]['rows']:
            a, e = pf_min(x['time']), pf_row_end(x)
            if a is not None and e is not None and a <= srv['nowmin'] < e and not x['flag']:
                st = pf_stop_of(srv, today, x['name'])
                if st and st['shoot'] and st.get('tier'):
                    uw = 'Under way' in x['texts']
                    pct = pf_card_pct(x)
                    if not uw:
                        bad.append(f"{today} {x['name'][:24]} is under way ({x['time']}) and its card does not say so")
                    else:
                        ev.append(f"{today} {x['name'][:20]} Under way, {pct if pct is not None else 'no'}%")
                        PF['NEW4-underway'] = (st, pct)
    pf_check('NEW4', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no left-out line and no stop under way on the days ahead',
             ahead.get(today, last)['caps'][0] if ahead else None)
    # NEW-5: Details names its plan time as this day's plan
    bad, ev = [], []
    for date, r in sorted(ahead.items()):
        if not r['details']:
            continue
        line = next((t for t in r['details'] if 'made ' in t), None)
        if line is None:
            continue
        (ev if line.startswith("This day's plan:") else bad).append(f'{date}: {line[:60]!r}')
    pf_check('NEW5', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no Details opened on a day ahead')
    # NEW-6: T's day below your own list says why in one line
    bad, ev = [], []
    for date, r in sorted(ahead.items()):
        b = r['below']
        if "T'S PLAN" not in b:
            continue
        tn = next((int(m.group(1)) for t in b for m in [re.match(r'^(\d+)\s*/10$', t)] if m), None)
        yn = next((int(m.group(1)) for t in b for m in [re.search(r'your own list (\d+)/10', t)] if m), None)
        if tn is None or yn is None or tn >= yn:
            continue
        why = next((t for t in b if t.startswith('T moves ') or t.startswith('T saves big subjects')), None)
        (ev if why else bad).append(f"{date}: T {tn}/10 vs yours {yn}/10: {why!r}")
    pf_check('NEW6', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or "no day ahead where T's plan scores below your own list")
    # T18 (round 5): overlap lines and the day's stop list are no longer cut to one / two lines: read from the screen's
    # own line counts is not possible, so the app's whole text must be on the node (uiautomator gives the full string
    # either way): the screenshot shows it; here only that no overlap line names a place by more than its short name.
    long_ov = [t for r in ahead.values() for x in r['rows'] for t in x['texts'] if t.startswith(OV_WORDS) and (' + ' in t or ' — ' in t)]
    PF['T18-r5'] = long_ov


# ---- Tell T sheet --------------------------------------------------------------------------------------------------
def pf_tell():
    srv = PF['srv']
    d = next((d for d in srv['days'] if not srv['finished'](d['date'])), None)
    if d is None:
        pf_check('T20', None, 'every day is over'); return
    if not pf_to_day(d['day_number']):
        pf_check('T20', False, f"day {d['day_number']} did not open"); return
    scroll_top()
    if not tour_tap_label(lambda l: l.startswith('Tell T about this day'), 'proof tell', tries=5):
        pf_check('T20', False, 'no Tell T button on the day'); return
    sh = C.capture(2.5)
    hints = [(n.get('text') or '') + ' ' + (n.get('hint') or '') for n in (sh.root.iter('node') if sh.root is not None else [])
             if n.get('package') == V.PKG and 'EditText' in (n.get('class') or '')]
    hint = ' '.join(hints)
    names = {pf_short(s['name']) for s in d['stops'] if s['shoot']}
    skip = re.search(r'skip (.+?) (?:today|on (?:Mon|Tue|Wed|Thu|Fri|Sat|Sun))\b', hint)
    nailed = re.search(r'nailed (.+?)(?: ·|$)', hint)
    named = [m.group(1).strip() for m in (skip, nailed) if m]
    ok = all(n in names for n in named) and (bool(named) or not names)
    # round 8 (T20): a day ahead gets no "running an hour late" / "peaks are out" / "nailed"; no example names a nailed place
    later = d['date'] != srv['today']
    today_only = [w for w in ('running an hour late', 'peaks are out', 'nailed ') if w in hint] if later else []
    nailed_named = [n for n in named if any(pf_short(x['name']) == n and x.get('status') == 'nailed' for x in d['stops'])]
    ok = ok and not today_only and not nailed_named
    pf_check('T20', ok, f"{d['date']} examples {hint.strip()[:200]!r}; the day's stops {sorted(names)}; today-only words on a later day {today_only}; nailed named {nailed_named}", sh)
    # round 10 (R3-8: "skip Taggart & Bradley Lakes today" at 3:21 PM with Taggart's 6:30 AM-1:10 PM stay over): today's
    # examples name only stops still ahead or under way (a stop ending within 5 min either way is left out of the judging)
    if later:
        pf_check('R3-8', None, f"{d['date']} is a day ahead: every stop is ahead ({hint.strip()[:120]!r})", sh)
    else:
        # round 15 (R3-8 again): "skip X today" names a stop not begun yet, "nailed Y" a stop already begun (under way or
        # over); 5 min either way of a stop's start is not judged
        nm = srv['nowmin']
        bad = []
        if skip and not any(pf_short(x['name']) == skip.group(1).strip() and x['shoot'] and x['start'] is not None and x['start'] > nm - 5 for x in d['stops']):
            bad.append(f"skip names {skip.group(1)!r}: begun")
        if nailed and not any(pf_short(x['name']) == nailed.group(1).strip() and x['shoot'] and x['start'] is not None and x['start'] <= nm + 5 for x in d['stops']):
            bad.append(f"nailed names {nailed.group(1)!r}: not begun")
        pf_check('R3-8', not bad, f"today {srv['now'].strftime('%I:%M %p')}: examples {hint.strip()[:160]!r}; {bad or 'skip = not begun, nailed = begun'}", sh)
    close_tell_sheet()


# ---- press and hold ------------------------------------------------------------------------------------------------
def pf_hold_row(s):
    """Long-press visit s's row on its day (Back closes the bubble afterwards). Returns the bubble screen or None."""
    if not pf_to_day(s['day']):
        return None
    h = R.screen_h()
    # a row T moves shows T's time, "12:30 PM Shane Cabins ..., new time in T's plan", not the stored 9:45 AM (24 Dec 2026)
    pred = lambda l: l.startswith(f"{s.get('time_label')} {s['name']}"[:60]) or (
        "new time in T's plan" in l and re.sub(r'^\d{1,2}:\d\d [AP]M ', '', l).startswith(s['name'][:50]))
    st = C.capture(1)
    for _ in range(12):
        b = next((c for c in st.clickables if pred(c['label'])), None)
        if b is not None and 0.25 * h <= b['xy'][1] <= 0.75 * h:
            x, y = b['xy']
            C.adb('shell', 'input', 'swipe', str(x), str(y), str(x), str(y), '1200')
            return C.capture(1.5)
        C.adb('shell', 'input', 'swipe', '540', str(int(0.65 * h)), '540', str(int(0.45 * h)), '500')
        st = C.capture(1.2)
    return None


def pf_hold():
    srv = PF['srv']
    marks = ('Nailed it', 'Got it, go back for better', 'Missed it')
    lab = lambda c: c['label'].split(' | ')[0]
    rated = lambda s: s['shoot'] and s['tier'] and s['start'] is not None
    later = next((s for s in (srv['by_date'].get(srv['today'], {}) or {}).get('stops', []) if rated(s) and s['start'] > srv['nowmin'] + 15), None) \
        if not srv['today_over'] else None
    if later is None:
        later = next((s for d in srv['days'] if d['date'] > srv['today'] for s in pf_clock_order(d['stops']) if rated(s)), None)
    past = next((s for d in sorted(srv['days'], key=lambda d: d['date'], reverse=True) if srv['finished'](d['date'])
                 for s in pf_clock_order(d['stops']) if rated(s)), None)
    ev, ok = [], True
    if later:
        b = pf_hold_row(later)
        if b is None:
            ok = False; ev.append(f"later: {later['name']} not held")
        else:
            ny = [t for t in b.all_texts if 'has not happened yet' in t or t.startswith('Not happened yet:')]
            opts = [lab(c) for c in b.clickables if lab(c).removesuffix(', now') in marks]
            ok = ok and bool(ny) and not opts
            ev.append(f"later {later['date']} {later['time_label']} {later['name']}: {ny[:2]} marks offered {opts}")
            tour_shot('proof-T12-later', b, run=PROOF_RUN)
            V.back(); time.sleep(1.5)
    if past:
        b = pf_hold_row(past)
        if b is None:
            ok = False; ev.append(f"past: {past['name']} not held")
        else:
            ask = [t for t in b.all_texts if t.startswith('How did ') and t.endswith(' go?')]
            # T18 (round 5): the bubble asks with the place's short name, so it fits on its lines (not cut with '…')
            PF['T18-bubble'] = (any(t == f"How did {pf_short(past['name'])} go?" for t in b.all_texts), f"bubble {[t for t in b.all_texts if t.startswith('How did ')][:2]}, want 'How did {pf_short(past['name'])} go?'")
            opts = [lab(c) for c in b.clickables if lab(c).removesuffix(', now') in marks]
            lit = [o for o in opts if o.endswith(', now')]
            want = {'nailed': ['Nailed it, now'], 'got': ['Got it, go back for better, now']}.get(past['status'], [])
            ok = ok and bool(ask) and len(opts) == 3 and lit == want
            ev.append(f"past {past['date']} {past['name']} (server mark {past['status']}): {ask[:1]} options {opts}")
            if later is None:
                ev.append('no stop later today or on a later day to hold')
            pf_check('T12', ok, '; '.join(ev), b)
            V.back(); time.sleep(1.5)
            after = (R.rest(f"solver_stop_settings?stop_id=eq.{past['id']}&select=shot_status") or [{}])[0].get('shot_status')
            if after != past['status']:
                V.check('proof-T12-nothing-marked', False, f'mark changed {past["status"]} -> {after}')
            return
    pf_check('T12', ok if (later or past) else None, '; '.join(ev) or 'no stop to hold')


# ---- Stops page ----------------------------------------------------------------------------------------------------
def pf_place_len(srv, name):
    """The Stops page's length for the place holding visit `name` (placeLength: the visits still ahead, one length or a range)."""
    vis = [s for d in srv['days'] for s in d['stops'] if s['shoot'] and s['tier']]
    parent = list(range(len(vis)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    first = {}
    for i, s in enumerate(vis):
        for k in ([f"g:{s['photo_group']}"] if s.get('photo_group') else []) + [f"n:{s['name'].strip().lower()}"]:
            if k in first:
                parent[find(i)] = find(first[k])
            else:
                first[k] = i
    i0 = next((i for i, s in enumerate(vis) if s['name'] == name), None)
    if i0 is None:
        return None
    g = sorted([s for i, s in enumerate(vis) if find(i) == find(i0)], key=lambda s: (s['date'], s['start'] or 0))
    ahead = [s for s in g if not srv['over'](s)]
    pool = ahead or g[-1:]
    lens = [int(s.get('duration_minutes') or 0) for s in pool if int(s.get('duration_minutes') or 0) > 0]
    if not lens:
        return None
    lo, hi = min(lens), max(lens)
    if lo == hi:
        return pf_hm(lo)
    return f"{len(pool)} visits: " + (f'{lo}-{hi} min' if hi < 60 else f'{pf_hm(lo)} to {pf_hm(hi)}')


def pf_stops_page(read_only=False):
    srv = PF['srv']
    if not pf_on_trip():
        return
    scroll_top()
    s = C.capture(1)
    opened = False
    for _ in range(8):
        b = next((c for c in s.clickables if c['label'].startswith('Stops:')), None)
        if b is not None:
            C.tap(b['xy']); opened = True; break
        ty = next((c['xy'][1] for c in s.clickables if re.match(r'Day \d+,', c['label'])), 520)
        C.adb('shell', 'input', 'swipe', '300', str(ty), '900', str(ty), '300'); s = C.capture(0.8)
    if not opened:
        if read_only:
            PF['stops_cards'] = {}; return
        for pid in ('X8',):
            pf_check(pid, False, 'Stops page did not open')
        return
    caps, s = [], C.capture(4)
    for k in range(10):
        caps.append(s)
        tour_shot(f'proof-stops-{k + 1}', s, run=PROOF_RUN)
        before = list(s.all_texts)
        C.adb('shell', 'input', 'swipe', '540', '1650', '540', '800', '700')
        s = C.capture(1.2)
        if list(s.all_texts) == before:
            break
    cards, tallies = {}, {}
    for c in caps:
        for n in (c.root.iter('node') if c.root is not None else []):
            d = (n.get('content-desc') or '')
            if n.get('package') == V.PKG and d.startswith('Stop card: '):
                nm = re.sub(r', (reviewed|working on it)$', '', d[len('Stop card: '):])
                tx = C.texts(n)[1:]
                if len(tx) >= len(cards.get(nm, [])):
                    cards[nm] = tx
        t = c.all_texts
        for i, x in enumerate(t):
            m = re.match(r'^(GOD|S|A|B|C|D) TIER$', x)
            if m:
                nxt = t[i + 1] if i + 1 < len(t) else ''
                tallies[m.group(1)] = nxt if re.match(r'^\d+ (to shoot|not marked|to redo|nailed)', nxt) else ''
    PF['stops_cards'], PF['stops_tallies'] = cards, tallies
    PF['stops_stamp'] = pf_plan_stamp()
    if read_only:   # X2's second reading: the cards only, no second X8
        return
    # X8 lengths of Oxbow Bend and Cunningham Cabin = the visits ahead
    bad, ev = [], []
    for want_name in ('Oxbow Bend', 'Cunningham Cabin'):
        nm = next((k for k in cards if k.startswith(want_name)), None)
        if nm is None:
            ev.append(f'{want_name}: no card'); continue
        got = next((m.group(1) for t in cards[nm] for m in [re.search(r'(\d+ visits: .+|\d+h(?: \d+m)?|\d+ min)$', t)] if m), None)
        want = pf_place_len(srv, nm)
        (bad if got != want else ev).append(f'{nm}: card {got!r}, visits ahead {want!r}')
    pf_check('X8', not bad and len(ev) == 2 and not any('no card' in e for e in ev), '; '.join(bad + ev), caps[0])
    # never "Best:" on a nailed card (PROOF: Stops page)
    nb = [n for n, tx in cards.items() if 'NAILED' in tx and any(t.startswith('Best:') for t in tx)]
    if nb:
        V.check('proof-stops-nailed-best', False, f'nailed cards with a best day: {nb}')
    # the Stops view is a tab of the trip page: a day tile (pf_to_day) leaves it, Back would leave the trip


# ---- menu and the old Planner screens ------------------------------------------------------------------------------
def pf_menu_planner():
    srv = PF['srv']
    if not pf_on_trip():
        pf_check('T21', False, 'trip page not open'); return
    scroll_top()
    s = C.capture(1)
    menu = next((c for c in s.clickables if c['label'].startswith('Trip menu')), None)
    if menu is None:
        pf_check('T21', False, 'no Trip menu button'); return
    C.tap(menu['xy'])
    m = C.capture(2)
    alert = next((t for t in m.all_texts if t.startswith('Every day at')), None)
    h24 = [t for t in m.all_texts if re.search(r'\b\d{1,2}:\d\d\b(?!\s?[AP]M)', t)]
    ok = bool(alert) and ('9:15 PM there' in alert or '9:15 PM your time' in alert) and not h24
    pf_check('T21', ok, f'alert line {alert!r}; 24-hour times {h24}', m)
    spend = next((t for t in m.all_texts if t.startswith('Claude')), None)
    pf_check('T22', None, f'menu spend line {spend!r} (the month in Eastern time is checked in SQL, not on screen)', m)
    if not V.tap_text(m, 'Open the Planner'):
        for pid in ('X4', 'X5'):
            pf_check(pid, False, 'no Open the Planner in the menu')
        return
    o = C.capture(6)
    tabs = {}
    for tab in ('Overview', 'Plans', 'Subjects', 'Map', 'Setup'):
        st = C.capture(0.8)
        if not (V.tap_text(st, tab, exact=True) or V.tap_text(st, tab.upper(), exact=True)):
            print(f'INFO proof: no planner tab {tab}', flush=True); continue
        if tab == 'Overview':
            # Overview draws its brief and day list only once the week of plans has loaded; run 3 of 1 Dec 2026 captured
            # it still loading (no brief, no days), swiped, and the brief then landed above the screen ('no brief header').
            # Wait for the day list (or "The trip is over."), then start from the top.
            day_row = re.compile(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{1,2} (Nov|Dec|Jan)$')
            for _ in range(12):
                w = C.capture(1.5)
                if any(day_row.match(t) or t == 'The trip is over.' for t in w.all_texts):
                    break
            scroll_top(4)
        caps, s = [], C.capture(4)
        for k in range(6):
            caps.append(s)
            tour_shot(f'proof-planner-{tab.lower()}-{k + 1}', s, run=PROOF_RUN)
            before = list(s.all_texts)
            C.swipe_up(); s = C.capture(1.2)
            if list(s.all_texts) == before:
                break
        tabs[tab] = caps
        if tab == 'Overview':
            # the camera tiles: name, then "0.9 km · <status>" (round 13, N5-4)
            ot, rd = {}, {}
            for c in caps:
                t = c.all_texts
                for i, x in enumerate(t[:-1]):
                    if re.match(r'^[\d.]+ km · ', t[i + 1]):
                        ot[x] = t[i + 1].split(' · ', 1)[1]
                        # round 14 (N6-7): the line under it, when it is a reading (not the next tile's name)
                        nx = t[i + 2] if i + 2 < len(t) else None
                        if nx and (nx.startswith('Read on the ') or re.match(r'^(Peaks (clear|hidden)|Clear|Hazy|Cloud on the hills|Fog|Too dark|Camera problem|Not labelled yet|Read tonight|No frame yet)\b', nx)):
                            rd[x] = nx
            PF['overview_tiles'] = ot
            PF['overview_reads'] = rd
            PF['overview_caps'] = caps
        if tab == 'Plans':
            # an OVER day's plan: history, no "Use this plan…"
            scroll_top()
            st = C.capture(1)
            over = [c for c in st.clickables if c['label'].split(' | ')[0].endswith(', over')]
            if over:
                C.tap(over[-1]['xy']); oc = [C.capture(4)]
                C.swipe_up(); oc.append(C.capture(1.2))
                tour_shot('proof-planner-plans-over', oc[0], run=PROOF_RUN)
                tx = [t for c in oc for t in c.all_texts]
                # the day chips of OTHER days ("Wed 2 Dec, forecast | Wed | 2 Dec | 4/10 | FORECAST") stay on screen above
                # the over day's plan: run 12 read Wednesday's chip number as the over day's (proof-R3-7). Judge the
                # numbers on the plan body only: every text minus the texts of the day chips.
                chip = re.compile(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{1,2} (Nov|Dec|Jan), ')
                # by the texts themselves, not by the tappable chips: after a swipe the strip is scrolled away, its chips are
                # no longer tappable but their texts are still read (24 Dec 2026: Thursday's 4/10). A chip = its label,
                # weekday, date, number if it has one, tag.
                body = []
                for c in oc:
                    ts, i = list(c.all_texts), 0
                    while i < len(ts):
                        if chip.match(ts[i]):
                            i += 1
                            for part in (r'(Mon|Tue|Wed|Thu|Fri|Sat|Sun)$', r'\d{1,2} (Nov|Dec|Jan)$', r'\d{1,2}/10$', r'[A-Z][A-Z ]+$'):
                                if i < len(ts) and re.match(part, ts[i]):
                                    i += 1
                            continue
                        body.append(ts[i]); i += 1
                PF['plans_over'] = (over[-1]['label'].split(' | ')[0], tx, oc[0], body)
            else:
                PF['plans_over'] = None
        scroll_top()
    PF['planner_tabs'] = tabs
    # X4: no old words, brief is a day still ahead, nothing to apply on an OVER day
    all_tx = [t for caps in tabs.values() for c in caps for t in c.all_texts]
    bad = sorted({t for t in all_tx if not re.match(r'^Day \d+, ', t)
                  and ('OUTLOOK' in t or re.search(r'\bD(AY|ay) \d+\b', t) or 'good shots' in t or re.search(r'\bD\d\b', t))})
    # round 5: no planner version ("T (BM)"), "Week plan" not "Week draft", "your own list" not "your order", T's reasons
    # never name a finished day ("moved here from your Fri, Nov 27") nor count forecasts beside the chance
    srv_ = PF['srv']
    wd_past = {datetime.date.fromisoformat(d['date']).strftime('%a') for d in srv_['days'] if d['date'] < srv_['today']}
    bad += sorted({t[:80] for t in all_tx if re.search(r'T \([A-Z]{1,3}\)|Week draft|[Yy]our order|\b\d+ of \d+ forecasts\b', t)
                   or any(re.search(rf'from (your )?{w}\b', t) for w in wd_past)})
    brief = next((t for c in tabs.get('Overview', []) for t in c.all_texts if re.match(r'^(LATEST BRIEF|NEXT TRIP DAY) · ', t)), None)
    mb = re.search(r'(MON|TUE|WED|THU|FRI|SAT|SUN) (\d{1,2}) (NOV|DEC|JAN)', brief or '')
    bdate = None
    if mb:
        mon = {'NOV': 11, 'DEC': 12, 'JAN': 1}[mb.group(3)]
        bdate = next((d['date'] for d in srv['days'] if int(d['date'][5:7]) == mon and int(d['date'][8:]) == int(mb.group(2))), None)
    if brief is None:
        # once more from the top of Overview before calling it missing
        st = C.capture(0.8)
        if V.tap_text(st, 'Overview', exact=True) or V.tap_text(st, 'OVERVIEW', exact=True):
            time.sleep(3); scroll_top(4)
            again = C.capture(2)
            brief = next((t for t in again.all_texts if re.match(r'^(LATEST BRIEF|NEXT TRIP DAY) · ', t)), None)
            print(f'INFO proof X4: second look at Overview: {brief!r}; top {again.all_texts[:12]}', flush=True)
            mb = re.search(r'(MON|TUE|WED|THU|FRI|SAT|SUN) (\d{1,2}) (NOV|DEC|JAN)', brief or '')
            if mb:
                mon = {'NOV': 11, 'DEC': 12, 'JAN': 1}[mb.group(3)]
                bdate = next((d['date'] for d in srv['days'] if int(d['date'][5:7]) == mon and int(d['date'][8:]) == int(mb.group(2))), None)
    if brief is None:
        bad.append('no brief header on Overview')
    elif bdate is None or srv['finished'](bdate):
        bad.append(f'brief {brief!r} is a finished day')
    po = PF.get('plans_over')
    if po:
        if any(t.startswith('Use this plan') for t in po[1]) or not any(t in ('This day is over.', 'Day over') for t in po[1]):
            bad.append(f"OVER day {po[0]!r}: {[t for t in po[1] if 'Use this' in t or 'over' in t.lower()][:4]}")
    pf_check('X4', not bad, '; '.join(bad[:6]) or f"brief {brief!r}; over day {po[0] if po else 'none listed'}: no Use this plan; no OUTLOOK / DAY n / good shots",
             tabs.get('Overview', [None])[0])
    # R3-7 (round 10): an over day has no number ("Your day 0/10 · Day: 0/10"), a plan part over offers no "Use this plan…",
    # and "Moved here from another day" is never said of a place already on your list that day
    bad7, ev7 = [], []
    if po:
        nums = [t for t in (po[3] if len(po) > 3 else po[1]) if re.search(r'\b\d+/10\b', t)]
        dover = any(t.startswith('Day over') for t in po[1])
        (bad7 if nums else ev7).append(f"over day {po[0]!r}: numbers {nums[:3]}" if nums else f"over day {po[0]!r}: no number, {'Day over' if dover else 'no Day over line'}")
        if not dover:
            bad7.append(f"over day {po[0]!r}: no 'Day over'")
    ptx = [t for c in tabs.get('Plans', []) for t in c.all_texts]
    if ptx:
        if any(t == 'Done' for t in ptx) and any(t.startswith('Use this plan') for t in ptx):
            bad7.append('"Use this plan…" under a plan whose stop is Done')
        elif any(t == 'Done' for t in ptx):
            ev7.append('part over: ' + next((t for t in ptx if t.startswith('Part of this plan is over')), 'no Use this plan'))
        pdate = srv['today'] if not srv['finished'](srv['today']) else next((d['date'] for d in srv['days'] if not srv['finished'](d['date'])), srv['today'])
        mine = {x['name'].strip().lower() for x in (srv['by_date'].get(pdate) or {}).get('stops', [])}
        for i, t in enumerate(ptx):
            if t.startswith('Moved here from another day'):
                nm = next((ptx[k] for k in range(i - 1, max(-1, i - 6), -1) if ptx[k].strip().lower() in mine), None)
                (bad7 if nm else ev7).append(f"{pdate}: 'Moved here from another day' on {nm!r} (already on your list)" if nm else f'{t[:40]} on a place not on your {pdate}')
    pf_check('R3-7', not bad7 if (bad7 or ev7 or ptx) else None, '; '.join(bad7 or ev7)[:600] or 'Plans tab read: nothing to judge',
             (po[2] if po and bad7 else next(iter(tabs.get('Plans', [])), None)))
    # X5: Overview GOD / S counts = the Stops page's tallies
    bad, ev = [], []
    ov = [t for c in tabs.get('Overview', []) for t in c.all_texts]
    st_t = PF.get('stops_tallies', {})
    for tier in ('GOD', 'S'):
        i = next((k for k, t in enumerate(ov) if re.match(rf'^{tier} (\d+) places?$', t)), None)
        if i is None:
            bad.append(f'no {tier} line on Overview'); continue
        n = int(re.match(rf'^{tier} (\d+)', ov[i]).group(1))
        tally = ov[i + 1] if i + 1 < len(ov) and re.match(r'^\d+ (to shoot|not marked|to redo|nailed)', ov[i + 1]) else ''
        total = sum(int(x) for x in re.findall(r'(\d+) (?:to shoot|not marked|to redo|nailed)', st_t.get(tier, '')))
        if tally != st_t.get(tier) or n != total or n >= 13:
            bad.append(f'{tier}: Overview {ov[i]!r} {tally!r} vs Stops page {st_t.get(tier)!r}')
        else:
            ev.append(f'{tier}: {ov[i]} · {tally}')
    pf_check('X5', not bad, '; '.join(bad + ev), tabs.get('Overview', [None])[-1])
    # X2 (Subjects part): Snake River Overlook's best day
    subj = None
    st = None
    if V.tap_text(C.capture(0.8), 'Subjects', exact=True) or V.tap_text(C.capture(0.8), 'SUBJECTS', exact=True):
        time.sleep(3)
        for _ in range(8):
            st = C.capture(1)
            hit = next((c for c in st.clickables if c['label'].startswith('Snake River Overlook.')), None)
            if hit:
                subj = hit['label'].split(' | ')[0]; break
            C.swipe_up()
    PF['x2_subjects'] = (subj, st)
    PF['subj_stamp'] = pf_plan_stamp()
    V.back(); time.sleep(2)


def pf_menu_planner_subjects():
    """X2 again: the old Planner's Subjects line for Snake River Overlook (menu > Open the Planner > Subjects), from the
    trip page; back on the trip page after."""
    PF['x2_subjects'] = (None, None)
    if not pf_on_trip():
        return
    scroll_top()
    s = C.capture(1)
    menu = next((c for c in s.clickables if c['label'].startswith('Trip menu')), None)
    if menu is None:
        return
    C.tap(menu['xy'])
    if not V.tap_text(C.capture(2), 'Open the Planner'):
        V.back(); return
    C.capture(6)
    subj, st = None, None
    if V.tap_text(C.capture(0.8), 'Subjects', exact=True) or V.tap_text(C.capture(0.8), 'SUBJECTS', exact=True):
        time.sleep(3)
        for _ in range(8):
            st = C.capture(1)
            hit = next((c for c in st.clickables if c['label'].startswith('Snake River Overlook.')), None)
            if hit:
                subj = hit['label'].split(' | ')[0]; break
            C.swipe_up()
    PF['x2_subjects'] = (subj, st)
    PF['subj_stamp'] = pf_plan_stamp()
    V.back(); time.sleep(2)


# ---- live feeds ----------------------------------------------------------------------------------------------------
WD = {'Mon': 0, 'Tue': 1, 'Wed': 2, 'Thu': 3, 'Fri': 4, 'Sat': 5, 'Sun': 6}
VERDICT_WORDS = ('Good bet', 'Toss-up', 'Long shot', 'Skip')


def pf_wk_min(day, hm):
    """'Tue', '9:13 PM' -> minutes in the week (Mon 0:00 = 0), for comparing two stamps of the same week."""
    m = pf_min(hm)
    return None if m is None or day not in WD else WD[day] * 1440 + m


def pf_round13_days(days):
    """Round 13 (fifth review, run 15) on the day pages read by pf_days: N5-8 / S6 a Details reason never argues against
    the move (no "waits at", "is free on T's plan", "is driving to"), N5-1 the plan check says when it checked an earlier
    plan, N5-6 a nailed row T leaves out has no chance word, N5-7 Details' day weather says why the number of sources can
    differ, R3-4c the Accept bar carries the day bar's "T's plan ends after dark"."""
    # ---- N5-8
    bad, ev = [], []
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        for t in r['details']:
            if re.search(r' waits at | is free on T.s plan| is driving to ', t):
                bad.append(f'{date}: {t[:110]!r}')
            elif 'lower chance' in t or ' goes to ' in t:
                ev.append(f'{date}: {t[:80]!r}')
    pf_check('N5-8', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no move reason in Details on the days ahead')
    # ---- N5-1
    bad, ev = [], []
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        made = next((re.search(r'made (Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}:\d\d\s[AP]M)', t) for t in r['details'] if t.startswith("This day's plan")), None)
        chk = next((t for t in r['details'] + r['below'] if t.startswith('Plan check · ')), None)
        if not made or not chk:
            continue
        mc = re.match(r'^Plan check · (Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}:\d\d\s[AP]M)', chk)
        if not mc:
            continue
        a, b = pf_wk_min(mc.group(1), mc.group(2)), pf_wk_min(made.group(1), made.group(2))
        if a is not None and b is not None and a < b and ', of the ' not in chk:
            bad.append(f'{date}: {chk[:90]!r} under a plan made {made.group(1)} {made.group(2)}')
        else:
            ev.append(f'{date}: {chk[:90]!r} (plan made {made.group(1)} {made.group(2)})')
    pf_check('N5-1', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no plan check under a day plan ahead')
    # ---- N5-6
    bad, ev = [], []
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        for x in r['rows']:
            nailed = any('T leaves it out: nailed' in t or t == 'Already nailed' or re.match(r'^Nailed (Mon|Tue|Wed|Thu|Fri|Sat|Sun)$', t) for t in x['texts'])
            if not nailed:
                continue
            vw = [t for t in x['texts'] if t in VERDICT_WORDS]
            (bad if vw else ev).append(f"{date} {x['name'][:24]}: {vw or 'no chance word'}")
    pf_check('N5-6', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no nailed row on the days ahead')
    # ---- N5-7
    bad, ev = [], []
    for date, r in sorted(days.items()):
        if r['finished'] or not any(t == 'DAY WEATHER' for t in r['details']):
            continue
        counted = any(re.search(r'say peaks (hidden|out)', t) for t in r['details'])
        src = next((t for t in r['details'] if re.match(r'^\d+ weather sources this day \(', t)), None)
        if counted and not src:
            bad.append(f'{date}: day weather counts sources but does not say why the number can differ')
        elif src:
            ev.append(f'{date}: {src[:60]!r}')
    pf_check('N5-7', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no day weather read on the days ahead')
    # ---- R3-4c
    pf_accept_dark(days)


WD_FULL = {'Mon': 0, 'Tue': 1, 'Wed': 2, 'Thu': 3, 'Fri': 4, 'Sat': 5, 'Sun': 6}


def pf_wd_date(days, wd):
    """The trip date (YYYY-MM-DD) of a weekday name among the days read, the nearest one not finished first."""
    ds = sorted(days.items(), key=lambda kv: (kv[1]['finished'], kv[0]))
    return next((d for d, _ in ds if datetime.date.fromisoformat(d).strftime('%a') == wd), None)


def pf_den_min(iso):
    t = datetime.datetime.fromisoformat(str(iso).replace('Z', '+00:00')).astimezone(ZoneInfo('America/Denver'))
    return t.hour * 60 + t.minute


def pf_round14_days(days):
    """Round 14 (sixth review, run 17) on the day pages read by pf_days: N6-2 a stop T takes from a day ahead never reads as
    added there, N6-3 a time move in Details says the chance at your time, N6-1 one number for your side of a move on every
    screen, N6-8 a faded row names a row the page draws at T's time with your time, TLEN T's rows at T's own lengths,
    N6-4 / N6-6 the Re-plan bar's words."""
    srv = PF['srv']
    ahead = {d: r for d, r in sorted(days.items()) if not r['finished']}
    # ---- N6-2
    bad, ev = [], []
    for date, r in ahead.items():
        wd = datetime.date.fromisoformat(date).strftime('%a')
        for t in r['below']:
            m = re.match(r'^\+ (.+?) at \d', t)
            if m:
                x = m.group(1).strip()
                src = [d2 for d2, r2 in ahead.items() if d2 != date and any(re.match(rf'^− {re.escape(x)} → {wd}\b', u) for u in r2['below'])]
                (bad if src else ev).append(f"{date}: {t[:50]!r}" + (f" while {src[0]} says '− {x} → {wd}'" if src else ' (on no other day ahead)'))
            elif t.startswith('← ') and ' from ' in t:
                ev.append(f'{date}: {t[:50]!r}')
    pf_check('N6-2', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no stop brought in on the days ahead')
    # ---- N6-3
    bad, ev = [], []
    for date, r in ahead.items():
        for t in r['details']:
            m = re.match(r'^·\s*(.+?) (\d{1,2}:\d\d [AP]M) → (\d{1,2}:\d\d [AP]M): (.*)$', t)
            if not m or 'typical' in t or 'not scored' in t:
                continue
            (ev if ' vs ' in m.group(4) else bad).append(f'{date}: {t[:90]!r}')
    pf_check('N6-3', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no time move in Details on the days ahead')
    # ---- N6-1 (Details here; stop pages join in pf_round14_late)
    yours = {}
    cmp_re = r'\((\d+)%(?: there)?(?: vs|,) (\d+)% (here|at your [^)]+)\)'
    for date, r in ahead.items():
        for t in r['details']:
            m = re.match(r'^·\s*(.+?)(?: \(both visits\)| \(all \d+ visits\))?(?: \d{1,2}:\d\d [AP]M)? → (Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{1,2}:\d\d [AP]M instead: .*?' + cmp_re, t)
            if m:
                yours.setdefault((pf_short(m.group(1)), date), []).append((int(m.group(4)), f'{date} Details: {t[:90]!r}'))
                continue
            m = re.match(r'^·\s*(.+?) from (Mon|Tue|Wed|Thu|Fri|Sat|Sun) at \d{1,2}:\d\d [AP]M: \d+% here, vs (\d+)%', t)
            if m:
                d2 = pf_wd_date(days, m.group(2))
                if d2:
                    yours.setdefault((pf_short(m.group(1)), d2), []).append((int(m.group(3)), f'{date} Details: {t[:90]!r}'))
    PF['r14_yours'] = yours
    # ---- N6-8
    bad, ev = [], []
    for date, r in ahead.items():
        rows = r['rows']
        moved = {pf_short(y['name']): next((re.search(r'T moves it from (\d{1,2}:\d\d [AP]M)', u).group(1) for u in y['texts'] if 'T moves it from' in u), None)
                 for y in rows if y['flag'] == ", new in T's plan"}
        plain = {pf_short(y['name']) for y in rows if y['flag'] == ''}
        for y in rows:
            if y['flag'] != ", not in T's plan" or pf_history(y):
                continue
            says = next((u for u in y['texts'] if u.startswith('On your list it overlaps ')), None)
            if not says:
                continue
            for tok in [u.strip() for u in says[len('On your list it overlaps '):].split(',')]:
                m = re.match(r'^(.+?) at (\d{1,2}:\d\d [AP]M)$', tok)
                base = m.group(1) if m else tok
                # run 19: a place on the day twice is named with the time of the row it overlaps, which may be the other entry
                mine_t = {y2.get('time') for y2 in rows if pf_short(y2['name']) == base and y2.get('time')}
                if m and moved.get(base) and moved[base] != m.group(2) and m.group(2) not in mine_t:
                    bad.append(f"{date} faded {y['name'][:20]}: {tok!r}, but the page says T moves it from {moved[base]}")
                elif not m and moved.get(base) and base not in plain:
                    bad.append(f"{date} faded {y['name'][:20]}: names {base!r}, drawn at T's time (from {moved[base]}) with no time")
                else:
                    ev.append(f"{date} faded {y['name'][:20]}: {tok!r}")
    pf_check('N6-8', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no faded row overlaps your own list on the days ahead')
    # ---- TLEN (round 15, N7-1): one end per visit. A row of your list ends at YOUR end (the stop page's and the Stops
    # page's), and says "T stays to <T's end>" when T's visit at that time runs 5+ min longer; a row only T has (added)
    # ends when T's visit ends.
    hm = lambda m: f"{(m // 60) % 12 or 12}:{m % 60:02d} {'PM' if (m // 60) % 24 >= 12 else 'AM'}"
    bad, ev = [], []
    for date, r in ahead.items():
        tp = pf_t_plan(srv, date)
        if not tp:
            continue
        mine = (srv['by_date'].get(date) or {}).get('stops', [])
        for y in r['rows']:
            if y['flag'] == ", not in T's plan" or pf_history(y):
                continue
            a, e = pf_min(y['time']), pf_row_end(y)
            v = next((v for v in tp['visits'] if v.get('start') and v.get('end') and (v.get('name') or '').startswith(y['name'][:30])
                      and pf_den_min(v['start']) == a), None)
            if v is None or e is None or e == a:
                continue
            te = pf_den_min(v['end'])
            own = next((x for x in mine if x['name'] == y['name'] and x['start'] == a and x.get('duration_minutes')), None) if y['flag'] == '' else None
            says = next((t for t in y['texts'] if t.startswith('T stays to ')), None)
            if own is not None:
                ye = own['end']
                if e != ye:
                    bad.append(f"{date} {y['name'][:22]} {y['time']}: ends {hm(e)} on screen, your {hm(ye)}")
                elif te >= ye + 5 and says != f'T stays to {hm(te)}':
                    bad.append(f"{date} {y['name'][:22]}: T stays to {hm(te)}, screen says {says!r}")
                else:
                    ev.append(f"{date} {y['name'][:22]} {y['time']}: ends {hm(e)} (yours){f', {says!r}' if says else ''}")
            elif y['flag'] == ", new in T's plan" and not y.get('retimed'):
                (bad if te != e else ev).append(f"{date} {y['name'][:22]} {y['time']} (T's own): ends {hm(e)} on screen, T {hm(te)}")
    pf_check('TLEN', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or "no row of T's plan read with an end time")
    # ---- N6-4 (trip page) / N6-6 (bar words)
    r0 = next(iter(ahead.values()), None) or next(iter(days.values()), None)
    top = r0['caps'][0] if r0 and r0.get('caps') else None
    PF['r14_top'] = top
    if top is not None:
        bar = next((t for t in top.all_texts if t.startswith('T planned ')), None)
        PF['r14_bar'] = bar   # judged with the stop pages' words in pf_round14_late (N6-6)


def pf_round14_stops():
    """N5-6b: a nailed place's own page says Nailed, with no chance word, number or best day (Glacier View, run 17)."""
    srv = PF['srv']
    s = next((x for d in srv['days'] for x in pf_clock_order(d['stops']) if x['shoot'] and x['tier'] and x['status'] == 'nailed' and not srv['over'](x)), None)
    if s is None:
        pf_check('N5-6b', None, 'no nailed place on a day ahead'); pf_check('N5-6c', None, 'no nailed place on a day ahead'); return
    p = pf_stop(s, 'nailed', weather=False)
    if p is None:
        pf_check('N5-6b', False, f"{s['date']} {s['name']}: page did not open"); pf_check('N5-6c', None, 'page did not open (see N5-6b)'); return
    labels = [c['label'] for cp in p['caps'] for c in cp.clickables]
    tc = p['tcard'] or []
    vw = [t for t in tc if t in VERDICT_WORDS] + [l[:50] for l in labels if l.endswith('Show that day') and any(f': {w}' in l for w in VERDICT_WORDS)]
    pct = [t for t in tc if PF_PCT.match(t.strip())]
    # look-around (5 Dec 2026): the strip's green box is the day you opened, no tile claims a best day any more; keep the
    # intent (a nailed page offers no day as worth going back for): no tile says best day or carries a chance number
    best = [l[:60] for l in labels if l.endswith('Show that day') and (', best day' in l or re.search(r'\d+ percent chance', l))]
    nailed = any(t in ('Nailed it', 'Nailed: done for this trip') or re.match(SW2_NAILED_DAY, t) for t in p['texts'])
    ok = nailed and not vw and not pct and not best
    pf_check('N5-6b', ok, f"{s['date']} {s['name'][:26]}: Nailed shown {nailed}; chance words {vw}; numbers {pct[:2]}; best day {best[:2]}", p['caps'][0] if p['caps'] else None)
    # round 15 (N5-6 leftover): its chart draws the sky only, no BEST band and no GOOD BET line
    chart = [t for t in p['texts'] if t in ('BEST', 'BEST OF DAY') or t.startswith('GOOD BET')]
    seen = any(re.match(r'^(YOU|NOW)( \d|$)', t) for t in p['texts']) or any('How good each 15 minutes is' in c['label'] for cp in p['caps'] for c in cp.clickables)
    pf_check('N5-6c', None if not (chart or seen) else not chart, f"{s['date']} {s['name'][:26]}: chart labels {sorted(set(chart)) or 'none of BEST / GOOD BET'}",
             pf_cap_with(lambda t: t in ('BEST', 'BEST OF DAY') or t.startswith('GOOD BET') or re.match(r'^YOU( \d|$)', t) is not None, p['caps']))
    pf_back_to_trip()


def pf_round14_late():
    """Round 14 checks read across pages: N6-1 (Details + stop pages), N6-7 (Planner overview tiles), N6-4 / N6-4b (Re-plan
    words vs the server's mode), N6-6 / N6-6b (stop pages name their weather; the stop weather is not hours old)."""
    srv = PF['srv']
    # ---- N6-1
    yours = dict(PF.get('r14_yours') or {})
    for st, ptx, _ in PF.get('stop_pages', []):
        for t in dict.fromkeys(ptx):
            m = re.search(r'T does it .*instead.*?\((\d+)%(?: there)?(?: vs|,) (\d+)% (here|at your [^)]+)\)', t)
            if m:
                yours.setdefault((pf_short(st['name']), st['date']), []).append((int(m.group(2)), f"{st['date']} {st['name'][:20]} page: {t[:80]!r}"))
    bad, ev = [], []
    for k, xs in yours.items():
        nums = sorted({n for n, _ in xs})
        (bad if len(nums) > 1 else ev).append(f"{k[0]} {k[1]}: your side {nums} in " + ' / '.join(w for _, w in xs)[:260])
    pf_check('N6-1', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no move of a place read on two screens')
    # ---- N6-7
    ot, rd = PF.get('overview_tiles') or {}, PF.get('overview_reads') or {}
    bad, ev = [], []
    for name, meta in ot.items():
        read = rd.get(name)
        live = re.search(r'\blive\b', meta) is not None
        if live and read and not read.startswith('Read on the '):
            bad.append(f'{name[:26]}: {meta!r} with {read!r} under it (no picture time)')
        else:
            ev.append(f'{name[:26]}: {meta!r} / {read!r}')
    oc = PF.get('overview_caps') or []
    pf_check('N6-7', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no camera tile on the Planner overview', oc[0] if oc else None)
    # ---- N6-4 / N6-4b
    mode = None
    try:
        mode = (R.rpc('planner_t_replan_mode', {'p_trip': TETON_LIVE}) or {}).get('mode')
    except Exception as e:
        print(f'INFO proof N6-4 server mode: {e!r}', flush=True)
    top = PF.get('r14_top')
    want_sub = {'today': 'Today + rest of trip', 'rest': 'Tomorrow on'}.get(mode)
    bad, ev = [], []
    if top is not None:
        lab = next((c['label'] for c in top.clickables if c['label'].startswith('Re-plan: from')), None)
        title = next((t for t in top.all_texts if t in ('Re-plan from now on', 'Re-plan from tomorrow on')), None)
        if lab and title:
            says_rest = 'Tomorrow on' in lab or lab.startswith('Re-plan: from tomorrow on')
            if says_rest != (title == 'Re-plan from tomorrow on'):
                bad.append(f'trip page shows {title!r} while its label says {lab[:60]!r}')
            elif want_sub and want_sub not in lab and ', ' in lab.split('.')[0]:
                bad.append(f'trip page {lab[:60]!r}, server mode {mode}')
            else:
                ev.append(f'trip page {title!r} / {lab[:50]!r}')
    plans = [c for cp in (PF.get('planner_tabs') or {}).get('Plans', []) for c in cp.clickables if c['label'].startswith('Re-plan: ')]
    for c in plans[:1]:
        sub = c['label'][len('Re-plan: '):].split('.')[0]
        if want_sub and sub != want_sub:
            bad.append(f'Plans tab {sub!r}, server mode {mode}')
        else:
            ev.append(f'Plans tab {sub!r}')
    pf_check('N6-4', not bad if (bad or ev) else None, ('; '.join(bad or ev) + f'; server mode {mode}')[:600], top)
    today = srv['by_date'].get(srv['today'])
    ahead = [x for x in (today['stops'] if today else []) if x['shoot'] and x['tier'] and not srv['over'](x) and x['status'] != 'nailed']
    if not ahead:
        pf_check('N6-4b', None, f"no rated stop of today ({srv['today']}) still ahead; server mode {mode}")
    else:
        pf_check('N6-4b', mode == 'today', f"today has {len(ahead)} rated stops ahead ({ahead[0]['time_label']} {ahead[0]['name'][:24]}...), "
                 f"server Re-plan mode {mode!r} (needs migration 20261202140000 before dawn)")
    # ---- N6-6 (stop pages) / N6-6b (server)
    tx = PF.get('stop_texts', [])
    # the Re-plan bar names T's forecast, the stop pages name their own stop weather: never two unnamed "weather" ages
    bar = PF.get('r14_bar')
    old_bar = bar is not None and re.search(r'· weather \d', bar) is not None
    old = sorted({t[:50] for t in tx if re.search(r'\b[Uu]pdated (just now|\d+[mhd] ago)', t)})
    # sweep 2 (#10): the foot now names both sources and ages ("Peaks: T's forecast, 8 h old · numbers: 47 min old")
    new = sorted({t[:50] for t in tx if 'stop weather ' in t or "Peaks: T's forecast" in t or re.search(r'\b[Nn]umbers: \d', t)})
    seen6 = bar is not None or old or new
    pf_check('N6-6', None if not seen6 else not old and not old_bar,
             f"Re-plan bar {bar!r}; stop pages: old 'updated' words {old[:3]}; 'stop weather' words {new[:3]}",
             pf_cap_with(lambda t: 'stop weather ' in t or "Peaks: T's forecast" in t or re.search(r'\b[Uu]pdated \d', t) is not None))
    try:
        dd = [d for d in srv['days'] if d['date'] >= srv['today']][:2]
        ids = [x['id'] for d in dd for x in d['stops'] if x.get('lat') is not None]
        rows = R.rest(f"weather_forecasts?stop_id=in.({','.join(ids)})&select=fetched_at&order=fetched_at.desc&limit=1") if ids else []
        at = rows[0]['fetched_at'] if rows else None
        age = (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(at.replace('Z', '+00:00'))).total_seconds() / 3600 if at else None
        pf_check('N6-6b', None if age is None else age <= 3.5,
                 f"newest stop weather for {[d['date'] for d in dd]}: {at} ({age:.1f} h old; every 3 h is the plan, migration 20261202141000)" if age is not None else 'no stop weather read')
    except Exception as e:
        pf_check('N6-6b', None, f'stop weather not read: {e!r}')



# ---- round 15 (seventh review, run 18) -----------------------------------------------------------------------------
def pf_r15_names(line):
    """'Left out for bigger shots: Willow Flats Overlook (A), Oxbow Bend (A)' / '⚠ Not in T's week: Jenny Lake, X +2 ›' -> short names."""
    body = re.sub(r'^.*?: ', '', line.lstrip('⚠ ').strip(), count=1)
    body = re.sub(r'\s*[›⌃]\s*$', '', body)
    out = []
    for p in body.split(', '):
        p = re.sub(r'\s*\((GOD|S|A|B|C)\)\s*$', '', re.sub(r'\s*\+\d+\s*$', '', p)).strip()
        if p:
            out.append(pf_short(p).lower())
    return out


def pf_r15_pair(stops_of_place, t_visits):
    """The app's pairing (planner dayChanges): T's visits of a place, in time order, each take the nearest row of yours of
    that place (the same stop entry on a tie). The rows left = the ones T leaves out. Rows: server stops; visits: plan."""
    free = list(stops_of_place)
    for v in sorted(t_visits, key=lambda v: v.get('start') or ''):
        if not free:
            break
        tm = pf_den_min(v['start']) if v.get('start') else None
        dist = lambda x: (0 if x['id'] == v.get('stop_id') else 1e6) if tm is None or x['start'] is None else abs(x['start'] - tm)
        best = min(free, key=lambda x: (dist(x), 0 if x['id'] == v.get('stop_id') else 1))
        free.remove(best)
    return free


def pf_nums(tx):
    """The stop page's small weather card numbers: {'Cloud': '90%', 'Low cloud': ..., 'Rain chance': ..., 'Wind': ..., 'Sun': ...,
    'high': bool}. The screen reads the labels then the values; since round 15 (N7-7) a high-cloud sky is a small line
    'high cloud' under the Cloud value (was '90% high'), wherever the reader puts it."""
    labs = ('Cloud', 'Low cloud', 'Rain chance', 'Wind', 'Sun')
    ci = next((k for k in range(len(tx) - 1) if tx[k] == 'Cloud' and tx[k + 1] == 'Low cloud'), None)
    if ci is None:
        return None
    k = ci
    while k < len(tx) and tx[k] in labs:
        k += 1
    vals, j, high = [], k, False
    while j < len(tx) and len(vals) < 5:
        if tx[j] == 'high cloud':
            high = True
        else:
            vals.append(tx[j])
        j += 1
    if j < len(tx) and tx[j] == 'high cloud':
        high = True
    out = dict(zip(labs, vals))
    m = re.match(r'^(\d+)% high$', out.get('Cloud', ''))
    if m:
        out['Cloud'], high = f'{m.group(1)}%', True
    out['high'] = high
    return out


def pf_round15_days(days):
    """Round 15 (seventh review, run 18) on the day pages read by pf_days: N7-4 an under-way row T leaves out is faded,
    counted and explained; N7-5 the chip, the faded row and Details give one reason, and a retimed row is not "new";
    N6-1b a "from Wed" line names the Wed visit T leaves out; N7-9 the week audit's lines only on a day your list has the
    place; R3-4d the after-sunset line says sunset, T's dark and "on your list too"; N7-8 a card with no temperature says
    so; N7-2 Details' rain chance kept for the stop pages (pf_round15_late)."""
    srv = PF['srv']
    ahead = {d: r for d, r in sorted(days.items()) if not r['finished']}
    key = lambda n: (n or '').strip().lower()
    # ---- N7-4
    today, nm = srv['today'], srv['nowmin']
    r = ahead.get(today)
    bad, ev = [], []
    if r is None:
        pf_check('N7-4', None, f'today {today} is over or not read')
    else:
        tp = pf_t_plan(srv, today) or {'visits': []}
        mine = [s for s in (srv['by_date'].get(today) or {}).get('stops', []) if s['shoot'] and s['tier'] and s['start'] is not None]
        left = set()
        for place in {key(s['name']) for s in mine}:
            rows = [s for s in mine if key(s['name']) == place]
            left |= {s['id'] for s in pf_r15_pair(rows, [v for v in tp['visits'] if key(v.get('name')) == place])}
        under = [s for s in mine if s['start'] <= nm - 3 and s['end'] is not None and s['end'] > nm + 3]
        chips = [t for t in r['below'] if t.startswith('− ')]
        for s in under:
            row = next((y for y in r['rows'] if y['name'] == s['name'] and pf_min(y['time']) == s['start']), None)
            if s['id'] in left:
                if row is None:
                    bad.append(f"{s['time_label']} {s['name'][:24]}: under way, T leaves it out, no row at its time"); continue
                faded = row['flag'] == ", not in T's plan"
                uw = 'Under way' in row['texts']
                chip = any(pf_short(c[2:]).lower().startswith(pf_short(s['name']).lower()[:16]) for c in chips)
                det = any(t.lstrip('· ').startswith(s['name'][:20]) for t in r['details'])
                (ev if faded and not uw and chip and det else bad).append(
                    f"{s['time_label']} {s['name'][:24]} (under way, T leaves it out): faded {faded}, 'Under way' {uw}, chip {chip}, Details {det}")
            else:
                ev.append(f"{s['time_label']} {s['name'][:24]}: under way, on T's plan" + (f", row {row['flag'] or 'plain'}" if row else ''))
        both = [y['name'][:22] for y in r['rows'] if y['flag'] != ", not in T's plan" and 'Under way' in y['texts']]
        if len(both) > 1:
            bad.append(f"two rows read 'Under way' at once: {both}")
        cnt = next((t for t in r['below'] if re.match(r'^\d+ changes?: ', t)), None)
        pf_check('N7-4', not bad if (bad or ev) else None, ('; '.join(bad or ev) + (f'; {cnt!r}' if cnt else ''))[:600]
                 or f"no rated stop under way at {srv['now'].strftime('%I:%M %p')}", r['caps'][0] if r['caps'] else None)
    # ---- N7-5 / N7-5b
    bad, ev, bad_b, ev_b = [], [], [], []
    for date, r in ahead.items():
        for c in [t for t in r['below'] if t.startswith('− ')]:
            m = re.match(r'^− (.+?)(?: → (Mon|Tue|Wed|Thu|Fri|Sat|Sun)| \d{1,2}:\d\d [AP]M)?$', c)
            if not m:
                continue
            nm_, to = m.group(1).strip(), m.group(2)
            rows = [y for y in r['rows'] if y['flag'] == ", not in T's plan" and pf_short(y['name']).lower() == pf_short(nm_).lower()]
            says = [t for y in rows for t in y['texts'] if t.startswith(('T moved it to ', 'T keeps the ', 'T skips this', 'T leaves it out'))]
            # run 19: the day's own list of places ("Snake River Overlook · Oxbow Bend · ...") is not a Details line
            det = next((t for t in r['details'] if t.lstrip('· ').startswith(nm_) and not re.match(r'^·?\s*' + re.escape(nm_) + r' from ', t)
                        and not (t.count(' · ') >= 2 and '→' not in t and 'T ' not in t)), None)
            want = f'T moved it to {to}' if to else None
            if to and (any(t != want for t in says) or (det and (f'→ {to} ' not in det or 'T keeps the' in det))):
                bad.append(f"{date} chip {c!r}, row {says[:2]}, Details {(det or '')[:70]!r}")
            elif not to and any(t.startswith('T moved it to') for t in says):
                bad.append(f"{date} chip {c!r} (no day), row {says[:2]}")
            else:
                ev.append(f"{date} {c!r} / {says[:1]}")
        for y in r['rows']:
            if any(t.startswith('T moves it from') for t in y['texts']):
                (ev_b if y.get('retimed') else bad_b).append(f"{date} {y['desc'][:60]!r}")
    pf_check('N7-5', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no stop left out on the days ahead')
    pf_check('N7-5b', not bad_b if (bad_b or ev_b) else None, '; '.join(bad_b or ev_b)[:600] or 'no row T only retimes on the days ahead')
    # ---- N6-1b: "<place> from Wed at 9:30 AM: 31% here, vs 20% at your Wed 8:40 AM": the Wed row at 8:40 AM is left out there
    bad, ev = [], []
    for date, r in ahead.items():
        for t in r['details']:
            m = re.match(r'^·\s*(.+?) from (Mon|Tue|Wed|Thu|Fri|Sat|Sun) at \d{1,2}:\d\d [AP]M: \d+% here, vs \d+% at your \w{3} (\d{1,2}:\d\d [AP]M)', t)
            if not m:
                continue
            d2 = pf_wd_date(days, m.group(2))
            r2 = days.get(d2) if d2 else None
            if not r2 or r2['finished']:
                continue
            # which of your visits there T leaves out: the server's plan of that day, paired as the app pairs them
            tp2 = pf_t_plan(srv, d2) or {'visits': []}
            mine2 = [x for x in (srv['by_date'].get(d2) or {}).get('stops', []) if pf_short(x['name']) == pf_short(m.group(1)) and x['start'] is not None]
            left = pf_r15_pair(mine2, [v for v in tp2['visits'] if pf_short(v.get('name')) == pf_short(m.group(1))])
            named = pf_min(m.group(3))
            if not left or any(x['start'] == named for x in left):
                ev.append(f"{date}: {t[:80]!r}; {d2} left out: {[x['time_label'] for x in left] or 'none (T keeps every visit)'}")
            else:
                bad.append(f"{date}: {t[:80]!r}, but T keeps {d2} {m.group(3)}; it leaves out {[x['time_label'] for x in left]}")
    pf_check('N6-1b', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no stop moved from a day ahead read in Details')
    # ---- N7-9
    on_list = {d: {pf_short(s['name']).lower() for s in (srv['by_date'].get(d) or {}).get('stops', [])} for d in ahead}
    bad, ev = [], []
    for date, r in ahead.items():
        for t in r['below']:
            if not re.match(r"^(⚠ )?(Left out for bigger shots|Not in T's week|Needs the rental gear)", t):
                continue
            for n in pf_r15_names(t):
                elsewhere = [d for d, ns in on_list.items() if d != date and n in ns]
                if elsewhere and n not in on_list[date]:
                    bad.append(f"{date} {t[:60]!r}: {n} is on your list on {elsewhere[0]}, not this day")
                else:
                    ev.append(f"{date} {t[:60]!r}")
    pf_check('N7-9', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no left-out line on the days ahead')
    # ---- R3-4d
    bad, ev = [], []
    for date, r in ahead.items():
        line = next((t for t in r['below'] if pf_dark_line(t)), None)
        if not line:
            continue
        if not re.search(r'ends after sunset', line) or not re.search(r', dark \d{1,2}:\d\d\s[AP]M', line):
            bad.append(f'{date}: {line[:110]!r} (not "after sunset ... dark")'); continue
        for part in re.split(r';\s*', re.sub(r"^(⚠ )?T's plan ends after sunset: ", '', line.strip())):
            m = re.match(r'^(.+?) to (\d{1,2}:\d\d\s[AP]M) \(sunset (\d{1,2}:\d\d\s[AP]M)', part)
            if not m:
                continue
            ss = pf_min(m.group(3).replace(' ', ' '))
            mine = [s for s in (srv['by_date'].get(date) or {}).get('stops', [])
                    if pf_short(s['name']) == pf_short(m.group(1)) and s['start'] is not None and s['end'] is not None and s['start'] < ss < s['end']]
            too = part.rstrip().endswith('on your list too')
            (bad if bool(mine) != too else ev).append(f"{date}: {part[:90]!r}; your rows ending after sunset there: {[s['time_label'] for s in mine]}")
    pf_check('R3-4d', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or "no day ahead's plan ends after sunset")
    # ---- N7-8
    bad, ev = [], []
    for date, r in ahead.items():
        for y in r['rows']:
            if y['flag'] == ", not in T's plan" or pf_history(y) or pf_card_pct(y) is None or any('No forecast yet' in t for t in y['texts']):
                continue
            if any('°F' in t for t in y['texts']):
                continue
            nt = next((t for t in y['texts'] if 'no temperature for ' in t), None)
            (ev if nt else bad).append(f"{date} {y['time']} {y['name'][:22]}: {nt or 'no temperature and no words: ' + ' | '.join(y['texts'])[:80]}")
    pf_check('N7-8', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'every card ahead has a temperature')
    # ---- N7-2 (judged with the stop pages in pf_round15_late)
    wet = {}
    for date, r in ahead.items():
        for t in r['details']:
            m = re.search(r'(?:rain or snow|snow) chance up to (\d+)%', t)
            if m:
                wet[date] = (int(m.group(1)), t)
    PF['r15_daywet'] = wet


def pf_round15_stops():
    """Round 15 on stop pages: N7-1 your end on the stop page and "T stays to" T's end; N7-5c the page of a row T leaves out
    gives its faded row's reason; N5-6c a nailed place's chart has no BEST band and no GOOD BET line."""
    srv = PF['srv']
    days = PF.get('days') or {}
    # ---- N7-1
    hm = lambda m: f"{(m // 60) % 12 or 12}:{m % 60:02d} {'PM' if (m // 60) % 24 >= 12 else 'AM'}"
    pick = None
    for d in srv['days']:
        if srv['finished'](d['date']):
            continue
        tp = pf_t_plan(srv, d['date'])
        for s in d['stops'] if tp else []:
            if not (s['shoot'] and s['tier'] and s['start'] is not None and s['end'] is not None) or srv['over'](s):
                continue
            v = next((v for v in tp['visits'] if v.get('start') and v.get('end') and (v.get('name') or '').startswith(s['name'][:30]) and pf_den_min(v['start']) == s['start']), None)
            if v and pf_den_min(v['end']) >= s['end'] + 5:
                pick = (s, pf_den_min(v['end'])); break
        if pick:
            break
    if pick is None:
        pf_check('N7-1', None, "no visit ahead where T stays 5+ min longer than your list")
    else:
        s, te = pick
        p = pf_stop(s, 'r15-stays', weather=False)
        if p is None:
            pf_check('N7-1', False, f"{s['date']} {s['name'][:24]}: page did not open")
        else:
            tx = p['texts']
            stays = f'T stays to {hm(te)}'
            yours = any(hm(s['end']) in t for t in tx)   # the header reads '8:00 AM' | '— 12:05 PM' (two texts)
            wrong = [t for t in tx if hm(te) in t and not t.startswith('T stays to')]
            ok = stays in tx and yours and not wrong
            pf_check('N7-1', ok, f"{s['date']} {s['name'][:24]} {s['time_label']}: your end {hm(s['end'])} shown {yours}; {stays!r} shown {stays in tx}; T's end elsewhere {wrong[:2]}",
                     p['caps'][0] if p['caps'] else None)
            pf_back_to_trip()
    # ---- N7-5c
    tgt = None
    for date, r in sorted(days.items()):
        if r['finished']:
            continue
        for y in r['rows']:
            if y['flag'] != ", not in T's plan" or pf_history(y):
                continue
            w = next((t for t in y['texts'] if t.startswith(('T moved it to ', 'T keeps the '))), None)
            st = next((s for s in (srv['by_date'].get(date) or {}).get('stops', []) if s['name'] == y['name'] and s['start'] == pf_min(y['time'])), None)
            if w and st and not srv['over'](st):
                tgt = (st, w); break
        if tgt:
            break
    if tgt is None:
        pf_check('N7-5c', None, 'no faded row ahead with a reason')
    else:
        st, w = tgt
        p = pf_stop(st, 'r15-out', weather=False)
        if p is None:
            pf_check('N7-5c', None, f"{st['date']} {st['name'][:24]}: page did not open (a place drawn once at T's time)")
        else:
            tx = p['texts']
            m = re.match(r'^T moved it to (\w{3})', w)
            if m:
                ok = any(t.startswith(f'T does it {m.group(1)}') for t in tx) and not any(t.startswith(('T goes ', 'T keeps the ')) for t in tx)
            else:
                ok = any(t.startswith('T keeps the ') for t in tx)
            said = [t for t in tx if t.startswith(('T does it', 'T goes ', 'T keeps the', 'Not in T', 'Nailed: T'))]
            pf_check('N7-5c', ok, f"{st['date']} {st['time_label']} {st['name'][:24]}: row {w!r}; page {said[:2]}", p['caps'][0] if p['caps'] else None)
            pf_back_to_trip()


def pf_round15_late():
    """Round 15 across pages: N7-2 the day's rain chance is the stop cards' (never below a stop's own), N7-6 a stuck camera's
    reading names its picture, N7-7 a high-cloud number is never "NN% high" squeezed in the row, N5-6c (with N5-6b's page)."""
    # ---- N7-2
    wet = PF.get('r15_daywet') or {}
    bad, ev = [], []
    for st, ptx, _ in PF.get('stop_pages', []):
        if st.get('date') not in wet:
            continue
        rc = (pf_nums(ptx) or {}).get('Rain chance')
        m = re.match(r'^(\d+)%$', (rc or '').strip())
        if not m:
            continue
        day_n, line = wet[st['date']]
        (bad if int(m.group(1)) > day_n else ev).append(f"{st['date']} {st['name'][:20]}: stop 'Rain chance {m.group(1)}%' vs day {line[:60]!r}")
    pf_check('N7-2', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no stop page with a rain chance on a day whose Details were read')
    # ---- N7-6
    fd = PF.get('feeds')
    bad, ev = [], []
    for c in (fd[1] if fd else []):
        t = c.all_texts
        for i, x in enumerate(t):
            if not re.match(r'^Camera (looks stuck|stopped)', x):
                continue
            nxt = t[i + 1] if i + 1 < len(t) else ''
            if re.match(r'^Peaks (clear|hidden)', nxt):
                bad.append(f'{x[:50]!r} then {nxt[:40]!r} (no picture time)')
            else:
                ev.append(f'{x[:50]!r} / {nxt[:50]!r}')
    pf_check('N7-6', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or 'no stuck camera on Feeds', fd[1][0] if fd and fd[1] else None)
    # ---- N7-7
    tx = PF.get('stop_texts', [])
    old = sorted({t for t in tx if re.match(r'^\d+% high$', t)})
    new = sorted({t for t in tx if t == 'high cloud'})
    pf_check('N7-7', None if not (old or new) else not old, f"old squeezed values {old[:3]}; 'high cloud' lines {len(new)}" if (old or new) else 'no high-cloud stop page read',
             pf_cap_with(lambda t: t == 'high cloud' or re.match(r'^\d+% high$', t) is not None))


def pf_dark_line(t):
    """The day bar's / Accept bar's after-sunset line: "T's plan ends after sunset: ..." since round 15 (R3-4), "... after
    dark" before."""
    return re.match(r"^(⚠ )?T's plan ends after (dark|sunset)\b", (t or '').strip()) is not None


def pf_accept_dark(days):
    """R3-4 (round 13): when a day ahead's bar says "T's plan ends after dark", Use T's plan's Accept bar says it too.
    Reads the bar only (Not now closes it; nothing is accepted)."""
    dark = [(date, r) for date, r in sorted(days.items()) if not r['finished']
            and any(pf_dark_line(t) for t in r['below'])]
    # N5-3 needs the Accept bar too: a day ahead with "Use T's plan" when none ends after dark
    use = dark or [(date, r) for date, r in sorted(days.items()) if not r['finished']
                   and any(c['label'].startswith("Use T's plan") for cp in r['caps'] for c in cp.clickables)]
    if not use:
        pf_check('R3-4c', None, "no day ahead whose bar says T's plan ends after dark")
        pf_check('N5-3', None, "no day ahead with Use T's plan"); return
    date, r = use[0]
    if not pf_to_day(r['n']):
        pf_check('R3-4c', False, f'day {r["n"]} did not open'); return
    s = None
    for _ in range(6):
        s = C.capture(1)
        b = next((c for c in s.clickables if c['label'].startswith("Use T's plan")), None)
        if b:
            C.tap(b['xy']); break
        C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1000', '400')
    else:
        pf_check('R3-4c', None, f"{date}: no Use T's plan button found"); return
    bar = None
    for _ in range(12):
        s = C.capture(2)
        if any(re.match(r'^\d+ stops? change', t) or t.startswith('Could not load what changes') for t in s.all_texts):
            bar = s; break
    tx = s.all_texts if s else []
    says = next((t for t in tx if pf_dark_line(t)), None)
    line = next((t for t in tx if re.match(r'^\d+ stops? change', t)), None)
    PF['accept_line'] = line
    if dark:
        pf_check('R3-4c', says is not None, f"{date}: Accept bar {says!r}; its line {line!r}", s)
    else:
        pf_check('R3-4c', None if says is None else False, f"no day ahead ends after dark; Accept bar {says!r}", s)
    # N5-3: the line leads with Accept's own total and its parts add up to it ("14 stops change: 4 moved or added · 4 new
    # times · 6 only reordered or new drive time"); the robot run checks the total against the server
    if line:
        m = re.match(r'^(\d+) stops? change: (.*)$', line)
        parts = sum(int(x) for x in re.findall(r'(\d+) (?:moved or added|new times?|set aside|only reordered)', m.group(2))) if m else -1
        pf_check('N5-3', bool(m) and parts == int(m.group(1)), f'{line!r} (parts {parts})', s)
    elif any('blocked by emulator test' in t or 'blocked by the emulator test' in t for t in tx):
        # round 14: Teton Live is read only here: the test build blocks the preview, so there is no line to count (the
        # robot trip's robot-accept-server checks the count against the server)
        pf_check('N5-3', None, f"the preview is blocked by the test harness on Teton Live: {' | '.join(t for t in tx if 'blocked' in t)[:200]!r}", s)
    else:
        pf_check('N5-3', False, f"no Accept line in the bar: {' | '.join(tx)[-300:]!r}", s)
    nn = next((c for c in (s.clickables if s else []) if c['label'].split(' | ')[0] == 'Not now'), None)
    if nn:
        C.tap(nn['xy']); time.sleep(1.5)
    else:
        V.back(); time.sleep(1.5)


def pf_feeds():
    if not pf_on_trip():
        pf_check('X6', False, 'trip page not open'); return
    scroll_top()
    s = C.capture(1)
    f = next((c for c in s.clickables if c['label'].startswith('Open the live feeds')), None)
    if f is None:
        pf_check('X6', False, 'no live feeds button'); return
    C.tap(f['xy'])
    caps, s = [], C.capture(10)
    for k in range(8):
        caps.append(s)
        tour_shot(f'proof-feeds-{k + 1}', s, run=PROOF_RUN)
        before = list(s.all_texts)
        C.adb('shell', 'input', 'swipe', '540', '1650', '540', '800', '700')
        s = C.capture(1.5)
        if list(s.all_texts) == before:
            break
    tx = [t for c in caps for t in c.all_texts]
    PF['feeds'] = (tx, caps)
    # #62 (24 Dec 2026): three cameras answer 'tips_in_cloud' in this build (fetchGuard TIPS_CAMS); the others stay hidden / clear
    tips = [t for t in tx if re.search(r'tips in cloud, the rest of the peaks showing', t, re.I)]
    other = [t for t in tx if re.search(r'peaks (hidden|clear)', t, re.I)]
    raw = [t for t in tx if 'tips_in_cloud' in t]
    pf_check('tips-in-cloud', bool(tips) and bool(other) and not raw, f'{len(tips)} lines like {tips[:1]}; {len(other)} hidden / clear lines like {other[:1]}; raw codes {raw[:1]}', caps[0])
    cards = {}
    for c in caps:
        t = c.all_texts
        for i, x in enumerate(t):
            m = re.match(r'^([\d.]+) km from your nearest stop', x)
            if m and i > 0:
                cards[t[i - 1]] = {'km': float(m.group(1)), 'badge': t[i + 1] if i + 1 < len(t) else ''}
    alt = pf_sun(43.84, -110.51, datetime.datetime.now(datetime.timezone.utc))[0]
    bad = sorted({t for t in tx if re.search(r'no clock|pulled (just now|\d+ (min|h) ago)|covering_hills|touching_tops|km from a stop', t, re.I)})
    moran = next((v for k, v in cards.items() if 'Moran' in k), None)
    if moran and alt < -3 and moran['badge'] == 'Live':
        bad.append(f'Moran badged Live at night (sun {alt:.0f}°)')
    # round 8 (X6 / S11): one age per picture: the reading names its own picture in words ("Read on the 11:33 AM picture:
    # ..."), never "(11:33 AM picture)" after a live picture stamped 11:48; a camera that prints its clock is "Time on
    # picture", never "Picture time unknown" (needs solver-actions with has_clock; an older server keeps "Time unknown")
    bad += sorted({t[:70] for t in tx if re.search(r'\(\d{1,2}:\d\d [AP]M picture\)', t)})
    teton = next((v for k, v in cards.items() if 'TetonCam' in k), None)
    if teton and (teton['km'] == 2.5 or teton['km'] < 10):
        bad.append(f"TetonCam {teton['km']} km from a stop")
    PF['feed_cards'] = cards
    # round 13 (N5-2: Rendezvous "Camera stopped at 3:30 PM" at 10:00 PM, "Night there: last daylight picture" at 10:17 PM;
    # its 3:30 PM picture was its last with the sun over 3 deg, saved hourly): "stopped at" only for a picture more than an
    # hourly save before the sun went under 3 deg (about 25 min before sunset in December)
    bad2, ev2 = [], []
    today = datetime.datetime.now(ZoneInfo('America/Denver')).strftime('%Y-%m-%d')
    ss = pf_sunset_min(43.6, -110.75, today)
    for t in tx:
        m = re.search(r'[Ss]topped at (\d{1,2}:\d\d\s[AP]M)', t)
        if not m or ss is None:
            continue
        st_ = pf_min(m.group(1))
        (bad2 if st_ is not None and st_ > ss - 25 - 65 + 5 else ev2).append(f'{t[:60]!r} (sunset {ss // 60}:{ss % 60:02d})')
    for t in tx:
        if re.match(r'^Night there: last daylight picture', t):
            ev2.append(t[:50])
    pf_check('N5-2', not bad2 if (bad2 or ev2) else None, '; '.join(bad2 or ev2)[:600] or 'no stopped or night camera on Feeds', caps[0])
    # round 13 (N5-4): the Planner overview's camera tiles say what Feeds says (live when Feeds has a live picture)
    lines = {}
    for c in caps:
        t = c.all_texts
        for i, x in enumerate(t):
            if x in cards:
                ln = next((y for y in t[i + 1:i + 6] if re.match(r'^(Live|Night there|Picture|Camera|Saved|Loading|Paused)', y)), None)
                if ln:
                    lines[x] = ln
    ov = PF.get('overview_tiles') or {}
    bad4, ev4 = [], []
    for name, meta in ov.items():
        fl = lines.get(name)
        if not fl:
            continue
        if 'prints its time' in fl:
            # run 18: Feeds badge "Time on picture" (line "Live picture: the camera prints its time on it") and the
            # overview's "time on the picture" are the same status in both places
            same = 'time on the picture' in meta.lower()
        else:
            live_f = 'live picture' in fl or fl.startswith('Live')
            live_o = re.search(r'\blive\b', meta) is not None
            same = live_f == live_o
        (bad4 if not same else ev4).append(f'{name[:26]}: overview {meta!r} / Feeds {fl!r}')
    pf_check('N5-4', not bad4 if (bad4 or ev4) else None, '; '.join(bad4 or ev4)[:600] or 'no camera read on both the overview and Feeds')
    PF['X6'] = (not bad and bool(cards), f"{'; '.join(bad)} " + f"cards {[(k[:28], v['km'], v['badge']) for k, v in list(cards.items())[:8]]}; sun at Moran {alt:.0f}°")
    pf_check('X6', PF['X6'][0], PF['X6'][1], caps[0])
    V.back(); time.sleep(2)


# ---- stop pages (above Sun & Moon) ---------------------------------------------------------------------------------
def pf_shown_best(place):
    """(weekday, {date: pct}) of the day ahead with the place's highest chance as the screens show it: T's cards (not over,
    not faded) on each day page, and your own rows' numbers in that day's Details ("47% there vs 49% here", "vs 49% at
    your time"). None when no day ahead shows a number for it."""
    srv, days = PF['srv'], PF.get('days', {})
    by = {}
    for date, r in days.items():
        if r['finished'] or date < srv['today']:
            continue
        for x in r['rows']:
            if x['name'].startswith(place) and x['flag'] != ", not in T's plan" and not pf_history(x) and pf_card_pct(x) is not None:
                by[date] = max(by.get(date, 0), pf_card_pct(x))
        for t in r.get('details') or []:
            if not t.lstrip('· ').startswith(place):
                continue
            # round 14 (N6-1): two visits of a place name the visit's time ("56% at your 4:30 PM"); "at your Wed 2:45 PM" is
            # another day's number and is not counted here
            for m in re.finditer(r'(\d+)% (?:here|at your time|at your \d{1,2}:\d\d [AP]M)', t):
                by[date] = max(by.get(date, 0), int(m.group(1)))
    if not by:
        return None
    top = sorted(by.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return datetime.date.fromisoformat(top).strftime('%a'), by


def pf_stop_pages():
    srv = PF['srv']
    days = PF.get('days', {})
    rated = lambda s: s['shoot'] and s['tier']
    # S3 / S4: Cunningham Cabin on Tue if its time is still ahead, else the first rated stop ahead whose card has a chance
    target, card = None, None
    cun = pf_find_visit(srv, lambda s: s['name'].startswith('Cunningham Cabin') and rated(s), '2026-12-01', ahead=True)
    cands = ([cun] if cun else []) + [s for d in srv['days'] for s in pf_clock_order(d['stops']) if rated(s) and not srv['over'](s)]
    # The card to compare is the row the test taps: the visit's OWN time (run 3 of 1 Dec 2026 opened Phil's 8:40 AM
    # Cunningham row on Wed, which T leaves out, and compared its page (27% at your 8:40 AM) with T's own row of the place
    # at 4:30 PM (47%): two times, two numbers, both right). T's row at another time is checked against the page's
    # "T goes <time> · N%" line instead (S4b below).
    for s in cands:
        r = days.get(s['date'])
        rows_ = r['rows'] if r else []
        row = next((x for x in rows_ if x['name'] == s['name'] and x['time'] == (s.get('time_label') or '')
                    and not pf_history(x) and pf_card_pct(x) is not None), None)
        if row:
            target, card = s, row; break
    ahead_pages = []
    if target is None:
        for pid in ('S3', 'S4', 'S1', 'S14', 'S18'):
            pf_check(pid, None, 'no stop ahead with a chance on its card (every stop over, or typical light)')
        PF['S15'] = (None, 'no stop ahead with a chance on its card (every stop over, or typical light)', None)
    else:
        pg = pf_stop(target, 's3')
        if pg is None:
            for pid in ('S3', 'S4', 'S1', 'S14', 'S18'):
                pf_check(pid, False, f"{target['name']} page did not open")
            PF['S15'] = (False, f"{target['name']} page did not open", None)
        else:
            ahead_pages.append(pg)
            tx, seg = pg['texts'], pg['tcard']
            pct = pf_tcard_pct(seg)
            old = [t for t in tx if 'best light, 0 of' in t or 'best light,' in t]
            line = [t for t in tx if 'best of the day, peaks out in' in t]
            pf_check('S3', pct is not None and not old, f"{target['date']} {target['name']}: T card {seg[:8]}; best line {line[:1]}; old {old[:1]}", pg['caps'][-1])
            # T's own row of the place at another time that day (not the row tapped): the page's T line carries its number
            trow = next((x for x in (days.get(target['date']) or {}).get('rows', []) if x['name'] == target['name'] and not x['flag']
                         and x['time'] != card['time'] and pf_card_pct(x) is not None and not pf_history(x)), None)
            # the T line sits above the card's number on screen but can come before 'T · <DAY>' in the screen's node order
            tgoes = next((t for t in seg if t.startswith('T goes ')), None) or next((t for t in tx if t.startswith('T goes ')), None)
            t_ok = trow is None or (tgoes is not None and tgoes.startswith(f"T goes {trow['time']} · {pf_card_pct(trow)}%"))
            pf_check('S4', pct == pf_card_pct(card) and t_ok and not any('not scored yet' in t for t in tx),
                     f"page {pct}% vs trip card {pf_card_pct(card)}% ({card['desc']}); T's row {trow['desc'] + ' ' + str(pf_card_pct(trow)) + '%' if trow else 'none other'} vs page line {tgoes!r}", pg['caps'][-1])
            wx = [t for t in tx]
            # '★ cabin' in the stop's settings line is the starred SHOT, not a star rating (run 1, 1 Dec 2026): a star
            # followed by a word is a shot name; rating stars come as a row of symbols.
            s1 = sorted({t for t in wx if 'EXCELLENT' in t or 'shootable' in t or ('★' in t and not re.search(r'★ ?[A-Za-z]', t))})
            opened = any(re.search(r'Compare (the )?(models|forecasts)', t) or 'Check this forecast' in t for t in wx)
            pf_check('S1', opened and not s1, f"weather opened: {opened}; old verdict words {s1}", pg['caps'][0])
            head = [t for t in wx if re.search(r'\bsay peaks\b', t) and ' at ' in t]
            src = sorted({t for t in wx if re.search(r'\d+ SOURCES', t)})
            one = all(len(re.findall(r'\d+ of \d+', h)) <= 1 and 'models' not in h for h in head)
            cmpm = any(re.search(r'Compare (the )?(models|forecasts)', t) for t in wx)   # sweep 2: 'Compare forecasts'
            # round 5: the card's face carries ONE count, T's sources: no "middle of N models" (it lives inside Compare models)
            face_models = sorted({t[:60] for t in wx if 'middle of' in t and ('models' in t or 'forecasts' in t) and not t.startswith("The card's numbers")})
            pf_check('S14', one and not src and cmpm and not face_models,
                     f'headline {head[:1]}; SOURCES {src}; Compare models {cmpm}; "middle of N models" on the face {face_models}', pg['caps'][0])
            caps0 = pg['caps']
            # The compact card is read as a row of labels then a row of values ("Cloud | Low cloud | Rain chance | Wind | Sun |
            # 83% | 34% | 0% | 0 mph NW | 7:36–4:46"): the wind value is the first mph text after the label, not the next text
            # (run 1, 1 Dec 2026 read 'Sun').
            def wind_of(tx):
                i = next((k for k, t in enumerate(tx) if re.match(r'^wind$', t.strip(), re.I)), None)
                if i is None:
                    return None
                return next((t for t in tx[i + 1:i + 9] if re.match(r'^(\d+(/\d+)? mph|—)', t.strip())), tx[i + 1] if i + 1 < len(tx) else None)
            wind = next((wind_of(c.all_texts) for c in caps0 if wind_of(c.all_texts)), None)
            vis = next((pf_after(c.all_texts, r'^visibility$') for c in caps0 if pf_after(c.all_texts, r'^visibility$')), None)
            pf_check('S18', bool(wind) and (wind == '—' or re.match(r'^\d+(/\d+)? mph', wind) is not None) and vis != '—', f'wind {wind!r}; visibility {vis!r}', caps0[0])
            # the whole label: 'label' is cut at 90 characters and lost "Show that day" on a day T goes (24 Dec 2026)
            whole = lambda c: (c.get('full') or c['label']).split(' | ')[0]
            cards = [whole(c) for c in caps0[-1].clickables if whole(c).endswith('Show that day')]
            cards = cards or [whole(c) for cc in caps0 for c in cc.clickables if whole(c).endswith('Show that day')]
            past_tiles = []
            for lab in cards:
                m = re.match(r'^\w+ (\d{1,2}) (Nov|Dec|Jan)', lab)
                if m:
                    mon = {'Nov': 11, 'Dec': 12, 'Jan': 1}[m.group(2)]
                    dt = next((d['date'] for d in srv['days'] if int(d['date'][5:7]) == mon and int(d['date'][8:]) == int(m.group(1))), None)
                    if dt and dt < srv['today'] and dt != target['date']:
                        past_tiles.append(lab[:40])
            cut = [t for t in tx if t.strip() in ('Long sh', 'Toss-', 'Good b')]
            labs, stacked = pf_chart_overlap(caps0)
            PF['S15'] = (bool(cards) and not past_tiles and not cut and not stacked,
                         f"day strip {[c.split(':')[0] for c in cards][:7]}; past days {past_tiles}; cut words {cut}; chart labels {[x[0] for x in labs]} "
                         f"overlapping {stacked}", caps0[-1])
            pf_back_to_trip()
    # X1: Jenny Lake on Tue: a chart, no typical-light / not-scored words
    j = PF.get('jenny') or pf_find_visit(srv, lambda s: s['name'].startswith('Jenny Lake'), '2026-12-01')
    pg = pf_stop(j, 'jenny', weather=False) if j else None
    if pg is None:
        pf_check('X1', None if j is None else False, 'Jenny Lake is on no day' if j is None else 'Jenny Lake page did not open')
    else:
        tx = pg['texts']
        bad = [t for t in tx if 'Typical light only' in t or 'not scored yet' in t]
        chart = any(t.startswith('GOOD BET') for t in tx) and any(t in ('BEST', 'BEST OF DAY') or re.match(r'^YOU( \d|$)', t) for t in tx)
        pf_check('X1', chart and not bad, f"{j['date']} Jenny Lake: chart {chart}; T card {pg['tcard'][:6]}; old words {bad}", pg['caps'][-1])
        if not srv['over'](j):
            ahead_pages.append(pg)
            PF['jenny_pg'] = (j, pg)
        pf_back_to_trip()
    # T13: a fine-in-cloud stop ahead: the same % on card and page, the badge, no verdict word
    t13 = PF.get('t13')
    if t13 is None:
        pf_check('T13', None, 'no fine-in-cloud stop ahead whose time has not passed')
    else:
        st, row, r = t13
        cpct = pf_card_pct(row)
        cverd = [t for t in row['texts'] if t in VERDICT_WORDS]
        pg = pf_stop(st, 't13', weather=False)
        if pg is None:
            pf_check('T13', False, f"{st['name']} page did not open")
        else:
            seg = pg['tcard']
            ppct, pverd = pf_tcard_pct(seg), [t for t in seg if t in VERDICT_WORDS]
            ok = cpct is not None and 'Fine in cloud' in row['texts'] and not cverd and ppct == cpct and 'Fine in cloud' in seg and not pverd
            pf_check('T13', ok, f"{st['date']} {st['name']}: card {cpct}% {[t for t in row['texts'] if t in VERDICT_WORDS + ('Fine in cloud',)]}; "
                     f"page {ppct}% {[t for t in seg if t in VERDICT_WORDS + ('Fine in cloud',)]}", pg['caps'][-1])
            ahead_pages.append(pg)
            pf_back_to_trip()
    # S17: Swan Lake's climb from Phil's route file
    sw = pf_find_visit(srv, lambda s: s['name'].startswith('Swan Lake') and rated(s), None)
    pg = pf_stop(sw, 'swan', weather=False) if sw else None
    if pg is None:
        pf_check('S17', None if sw is None else False, 'Swan Lake is on no day' if sw is None else 'Swan Lake page did not open')
    else:
        ft = [int(m.group(1)) for t in pg['texts'] for m in [re.search(r'(\d+) ft up', t)] if m]
        pf_check('S17', bool(ft) and all(200 <= x <= 215 for x in ft), f"climb {ft}: " + ' | '.join(t for t in pg['texts'] if 'ft up' in t)[:160], pg['caps'][0])
        pf_back_to_trip()
    # S2: Willow Flats on Mon: the weather card's numbers agree
    wf = pf_find_visit(srv, lambda s: s['name'].startswith('Willow Flats'), '2026-11-30')
    pg = pf_stop(wf, 'willow') if wf else None
    if pg is None:
        pf_check('S2', None if wf is None else False, 'Willow Flats is on no day' if wf is None else 'Willow Flats page did not open')
    else:
        bad = []
        for c in pg['caps']:
            t = c.all_texts
            if any(x.strip().lower() == 'low' for x in t):
                bad.append('a bare "Low" number')
            for i, x in enumerate(t):
                if re.match(r'^rain( chance)?$', x.strip(), re.I) and i + 2 < len(t):
                    v = re.match(r'^(\d+)%$', t[i + 1].strip())
                    if v and int(v.group(1)) >= 50 and 'none expected' in t[i + 2]:
                        bad.append(f'{x} {t[i + 1]} with "{t[i + 2]}"')
        labs = sorted({x for c in pg['caps'] for x in c.all_texts if x.strip().lower() in ('low cloud', 'rain chance', 'cloud')})
        pf_check('S2', not bad and bool(labs), f"{wf['date']} Willow Flats: {sorted(set(bad))}; labels {labs}", pg['caps'][0])
        pf_back_to_trip()
    # S7: North of Kelly on Mon: labelled as its own day, no PREVIEW / LIVE codes
    nk = pf_find_visit(srv, lambda s: s['name'].startswith('North of Kelly'), '2026-11-30')
    pg = pf_stop(nk, 'kelly') if nk else None
    if pg is None:
        pf_check('S7', None if nk is None else False, 'North of Kelly is on no day' if nk is None else 'North of Kelly page did not open')
    else:
        nxt = (datetime.date.fromisoformat(nk['date']) + datetime.timedelta(days=1))
        other = f"{nxt.strftime('%b')} {nxt.day}"
        bad = sorted({t for t in pg['texts'] if not re.match(r'^Day \d+, ', t) and ('PREVIEW' in t or 'LIVE ·' in t or re.search(rf'\b{other}\b', t))})
        pf_check('S7', not bad, f"{nk['date']} North of Kelly: {bad or 'no PREVIEW / LIVE / ' + other}", pg['caps'][0])
        pf_back_to_trip()
    # S8 + S5: Oxbow Bend on Mon (a visit that is over): "From" by the clock, the visit is over, no past "best day"
    ox = pf_find_visit(srv, lambda s: s['name'].startswith('Oxbow Bend'), '2026-11-30', ahead=False)
    pg = pf_stop(ox, 'oxbow', weather=False) if ox else None
    if pg is None:
        for pid in ('S8', 'S5'):
            pf_check(pid, None if ox is None else False, 'no Oxbow Bend visit that is over' if ox is None else 'Oxbow Bend page did not open')
    else:
        order = pf_clock_order(srv['by_date'][ox['date']]['stops'])
        i = next((k for k, s in enumerate(order) if s['id'] == ox['id']), 0)
        want = f"From {order[i - 1]['name']}" if i > 0 else None
        got = next((t for t in pg['first'].all_texts if t.startswith('From ')), None)
        pf_check('S8', got == want, f"{ox['date']} {ox['time_label']} Oxbow Bend: screen {got!r}, by the clock {want!r}", pg['first'])
        labs = [c['label'].split(' | ')[0] for cc in pg['caps'] for c in cc.clickables if c['label'].split(' | ')[0].endswith('Show that day')]
        past_best = []
        for lab in labs:
            m = re.match(r'^\w+ (\d{1,2}) (Nov|Dec|Jan)', lab)
            if m and ('best day' in lab or 'percent chance' in lab):   # look-around: no best-day tile exists; no number either
                mon = {'Nov': 11, 'Dec': 12, 'Jan': 1}[m.group(2)]
                dt = next((d['date'] for d in srv['days'] if int(d['date'][5:7]) == mon and int(d['date'][8:]) == int(m.group(1))), None)
                if dt and dt < srv['today']:
                    past_best.append(lab)
        over = any(t == 'This visit is over' for t in pg['texts'])
        marked = [t for t in pg['texts'] if t.startswith('You marked it:') or t == 'Not marked']
        pf_check('S5', over and bool(marked) and not past_best, f"over {over}; {marked[:1]}; past best-day tiles {past_best}", pg['caps'][-1])
        pf_back_to_trip()
    # S9: a long stay ahead (the Moulton barns first) is judged over the stay
    # (srv['over'] is as of the run's start: a stay that ended since is over on its page, and the next one is read, 24 Dec)
    gone, ls, pg = [], None, None
    for _ in range(3):
        long_stay = lambda s: rated(s) and int(s.get('duration_minutes') or 0) >= 45 and not any(s is g for g in gone)
        ls = pf_find_visit(srv, lambda s: long_stay(s) and 'Moulton' in s['name'], None, ahead=True) or pf_find_visit(srv, long_stay, None, ahead=True)
        pg = pf_stop(ls, 'stay', weather=False) if ls else None
        if pg is None or 'This visit is over' not in pg['texts']:
            break
        print(f"INFO proof S9: {ls['date']} {ls['name'][:30]} ended since the run began, next stay", flush=True)
        gone.append(ls)
        pf_back_to_trip()
        ls = pg = None
    if pg is None:
        pf_check('S9', None if ls is None else False, 'no long stay ahead' if ls is None else f"{ls['name']} page did not open")
    else:
        bad, ev = [], []
        stays = [(ls, pg)] + ([PF['jenny_pg']] if PF.get('jenny_pg') and int(PF['jenny_pg'][0].get('duration_minutes') or 0) >= 45 else [])
        for st, pp in stays:
            at = next((re.sub(r'^Under way · ', '', t) for t in pp['texts'] if re.sub(r'^Under way · ', '', t).startswith('At your ')), None)
            # round 5: a stay of 45 min or more always reads as a range and is judged over it, wherever its best moment is
            ok_at = at is not None and ' – ' in at and re.search(r'(inside your stay|judged over the whole stay|before sunrise|after sunset)$', at)
            head = next((t for t in pp['texts'] if re.search(r'say peaks (hidden|out)|' + SPLIT_RE, t) and ' at ' in t), None)
            # the weather headline reads the same stay: its sources' words at the stay's best moment (round 10, R3-11: a
            # moment that is still a long shot is "your stay's highest chance", not "best of your stay")
            # round 11: that moment's line is "Even at 12:00 PM, your stay's best moment: 5 of 6 say peaks hidden"
            ok_head = head is None or 'best of your stay' in head or "your stay's best moment" in head
            (ev if ok_at and ok_head else bad).append(f"{st['date']} {st['name'][:24]} {st['time_label']} for {st.get('duration_minutes')} min: {at!r}; headline {head!r}")
        pf_check('S9', not bad, '; '.join(bad or ev)[:600], pg['caps'][-1])
        ahead_pages.append(pg)
        pf_back_to_trip()
    # X2: Snake River Overlook's best day: Stops page = Subjects tab = its page's "· best" tile, never a past day
    sr = pf_find_visit(srv, lambda s: s['name'].startswith('Snake River Overlook') and rated(s), None, ahead=True) \
        or pf_find_visit(srv, lambda s: s['name'].startswith('Snake River Overlook') and rated(s), None)
    pg = pf_stop(sr, 'snake', weather=False) if sr else None
    stamp = pf_plan_stamp()
    # look-around (5 Dec 2026, Phil): the stop page's day strip marks the day you opened (green box, ', the day you
    # opened'), not a best day, so the best day is compared Stops page = Subjects, and the strip is checked for its own rule
    c = None
    if stamp and (stamp != PF.get('stops_stamp', stamp) or stamp != PF.get('subj_stamp', stamp)):
        # T made a newer plan after the Stops page / Subjects were read: read both again on this plan, right now.
        print(f"INFO X2: T plan {PF.get('stops_stamp')} / {PF.get('subj_stamp')} -> {stamp}: reading the Stops page and Subjects again", flush=True)
        pf_back_to_trip(); pg_back = True
        pf_stops_page(read_only=True)
        pf_menu_planner_subjects()
        if pf_plan_stamp() != stamp:
            print('INFO X2: T planned again while reading; comparing what was read', flush=True)
    else:
        pg_back = False
    card = next((tx for n, tx in PF.get('stops_cards', {}).items() if n.startswith('Snake River Overlook')), None)
    a = next((m.group(1) for t in (card or []) for m in [re.match(r'^Best: (\w{3})', t)] if m), None)
    subj, sst = PF.get('x2_subjects', (None, None))
    b = (re.search(r'Best: (\w{3})', subj).group(1) if subj and re.search(r'Best: (\w{3})', subj) else None)
    wd_date = {datetime.date.fromisoformat(d['date']).strftime('%a'): d['date'] for d in srv['days']}
    past = [x for x in (a, b, c) if x and wd_date.get(x, '9999') < srv['today']]
    if pg is None and card is None and subj is None:
        pf_check('X2', None, 'Snake River Overlook not found on any screen')
    else:
        # round 5: "Best" is the day ahead with the HIGHEST shown chance, T's rows and your own (faded) rows both counted:
        # T's cards on each day page, your rows' "N% here" / "N% at your time" in that day's Details
        hi = pf_shown_best('Snake River Overlook')
        hi_ok = hi is None or a is None or hi[0] == a
        # round 8: the WORD for the best day is the same visit's number everywhere (run 9: Cunningham "Best: Wed · Toss-up" on
        # the Stops page, "Wed 2 · best / Long shot" on its page): the word under the page's "· best" tile = the Stops page's
        # look-around #6: the Stops page shows the number, "Best: Wed · 61%": the same as the day's highest shown chance
        a_pct = next((int(m.group(1)) for t in (card or []) for m in [re.match(r'^Best: \w{3} · (\d{1,3})%$', t)] if m), None)
        hp = hi[1].get(wd_date.get(a)) if hi and a else None
        # T's visit under way counts for "Best" but is no card ahead: its page says it, "T goes 7:15 AM · 52%" (24 Dec 2026)
        tg = [int(m.group(1)) for cp in (pg['caps'] if pg else []) for t in cp.all_texts for m in [re.match(r'^T goes (?:\w{3} )?\d{1,2}:\d\d [AP]M · (\d{1,3})%', t)] if m]
        pct_ok = a_pct is None or hp is None or abs(a_pct - hp) <= 1 or (a_pct > hp and a_pct in tg)
        pf_check('X2', a == b and not past and hi_ok and pct_ok, f'Stops page {a!r} {a_pct!r}%, Subjects {b!r} ({subj!r}); past {past}; '
                 f'highest shown chance by day {hi[1] if hi else "not read"} -> {hi[0] if hi else None!r}', pg['caps'][-1] if pg else None)
    if pg is not None:
        # look-around (5 Dec 2026): the green box = the day of the page you opened, and no tile claims a best day
        # the short 'label' is cut at 90 characters (crawl.py), so the opened day's long label loses its end (run
        # 47464313327): the uncut one, taken by its "Saturday 5 Dec: " start
        labs_ = list(dict.fromkeys(cc['full'].split(' | ')[0] for cp in pg['caps'] for cc in cp.clickables
                                   if re.match(r'^[A-Z][a-z]+day \d{1,2} [A-Z][a-z]{2}: ', cc['label'].split(' | ')[0])))
        if labs_:
            d0 = datetime.date.fromisoformat(sr['date'])
            opened = [l for l in labs_ if ', the day you opened' in l]
            okd = len(opened) == 1 and opened[0].startswith(f"{d0.strftime('%A')} {d0.day} ") and not any(', best day' in l for l in labs_)
            pf_check('LA-strip', okd, f"{sr['date']} Snake River Overlook: opened-day tiles {[l[:40] for l in opened]}; best-day tiles {[l[:40] for l in labs_ if ', best day' in l]}",
                     pg['caps'][-1])
        else:
            pf_check('LA-strip', None, 'no day strip read on the Snake River Overlook page')
        if not srv['over'](sr):
            ahead_pages.append(pg)
        if not pg_back:
            pf_back_to_trip()
    # S6: when T's time is outside the best window, the T line says why (every page ahead read above)
    bad, ev = [], []
    for pg in ahead_pages:
        tx = pg['texts']
        # 7 Dec 2026: a page opened for a T visit also has a header line 'T goes 11:30 AM · your row is 8:30 AM'; read the T card's own line
        tl = next((t for t in tx if t.startswith('T goes ') and ' · your row is ' not in t), None)
        win = next((m for t in tx for m in [re.match(r'^(\d{1,2}:\d\d [AP]M) – (\d{1,2}:\d\d [AP]M) · best of the day', t)] if m), None)
        if not tl or not win:
            continue
        tm = pf_min(re.match(r'^T goes (\d{1,2}:\d\d [AP]M)', tl).group(1)) if re.match(r'^T goes (\d{1,2}:\d\d [AP]M)', tl) else None
        a0, a1 = pf_min(win.group(1)), pf_min(win.group(2))
        outside = tm is not None and (tm < a0 - 10 or tm > a1 + 10)
        why = any(k in tl for k in ("fits T's route that day", 'fine in cloud', 'its best hour goes to')) or re.search(r'· your \d{1,2}:\d\d [AP]M goes to ', tl) is not None
        # round 10 (R3-3): a move to a lower chance than your time gives no best-hour reason (it may give none at all)
        tp_ = re.search(r'^T goes \d{1,2}:\d\d [AP]M · (\d+)%', tl)
        lower = tp_ is not None and pf_tcard_pct(pg['tcard']) is not None and int(tp_.group(1)) < pf_tcard_pct(pg['tcard']) - 2
        if lower and 'its best hour goes to' in tl:
            bad.append(f"{pg['stop']['name']}: {tl!r}: a move to a lower chance than your time ({pf_tcard_pct(pg['tcard'])}%) with a best-hour reason")
            continue
        why = why or lower
        (bad if outside and not why else ev).append(f"{pg['stop']['name']}: {tl!r} (best {win.group(1)}–{win.group(2)})")
    pf_check('S6', (not bad) if (bad or ev) else None, '; '.join(bad or ev) or 'no "T goes" line on the pages ahead (T keeps your times)')
    # NEW-3 (round 5): the sources' count never points the other way from the chance beside it: on the day pages' cards
    # (pf_day_round5), the stop pages' weather headline (vs the page's CHANCE, unless it is a long stay's best moment) and
    # best-window line ("peaks out in N of M forecasts" with fewer than half while the page reads 40%+: the window is the
    # day's best, so it is at least that). Otherwise "sources split on the peaks".
    bad, ev = list(PF.get('NEW3-day', ([], []))[0]), list(PF.get('NEW3-day', ([], []))[1])
    for pg in ahead_pages:
        tx, pct = pg['texts'], pf_tcard_pct(pg['tcard'])
        nm = pg['stop']['name'][:20]
        for t in tx:
            if ' at ' in t and 'best of your stay' not in t and "your stay's best moment" not in t and "your stay's highest chance" not in t:
                wrong = pf_count_bad(t, pct) if re.search(r'say peaks (hidden|out)', t) else None
                if wrong is not None:
                    (bad if wrong else ev).append(f'{nm} headline {t[:44]!r} / page {pct}%')
            mw = re.search(r'best of the day, peaks out in (\d+) of (\d+)', t)
            if mw and pct is not None:
                n_, of_ = int(mw.group(1)), int(mw.group(2))
                (bad if (of_ - n_ > n_ and pct >= 42) else ev).append(f'{nm} best window {t[-34:]!r} / page {pct}%')
            if re.search(SPLIT_RE, t):
                ev.append(f'{nm}: split / unsure ({pct}%)')
    pf_check('NEW3', not bad if (bad or ev) else None, '; '.join(bad or ev[:6])[:600] or 'no sources count on any card or stop page ahead')


def pf_round10_stops():
    """Round 10 on the stop pages read so far: R3-3 the move reason names the stop T's plan really gives the best window,
    R3-6 / NEWER8b the camera on the picture says what Feeds says and carries no code, R3-11 a hidden best moment is not
    'best of your stay', R3-12 today's tile of a visit that is over gives no verdict, S2b high cloud is said, R3-2 the
    stop page's camera line reads against its number."""
    srv = PF['srv']
    tz = ZoneInfo('America/Denver')
    pages = PF.get('stop_pages', [])
    loc = lambda iso: (lambda d: d.hour * 60 + d.minute)(datetime.datetime.fromisoformat(str(iso).replace('Z', '+00:00')).astimezone(tz))
    # ---- R3-3
    bad3, ev3 = [], []
    for st, tx, caps in pages:
        # 7 Dec 2026: a page opened for a T visit also has a header line 'T goes 11:30 AM · your row is 8:30 AM'; read the T card's own line
        tl = next((t for t in tx if t.startswith('T goes ') and ' · your row is ' not in t), None)
        win = next((m for t in tx for m in [re.match(r'^(\d{1,2}:\d\d [AP]M) – (\d{1,2}:\d\d [AP]M) · best of the day', t)] if m), None)
        m = re.search(r'its best hour goes to (.+)$', tl or '')
        if not tl or not win or not m:
            continue
        tp = pf_t_plan(srv, st['date'])
        a0, a1 = pf_min(win.group(1)), pf_min(win.group(2))
        best, bo = None, 0
        for v in (tp or {}).get('visits', []):
            if not v.get('start') or not v.get('end') or (v.get('name') or '').strip().lower() == st['name'].strip().lower():
                continue
            o = max(0, min(loc(v['end']), a1) - max(loc(v['start']), a0))
            if o > bo:
                best, bo = v.get('name'), o
        said = m.group(1).strip()
        if tp and best and said != best:
            bad3.append(f"{st['date']} {st['name'][:20]}: {tl!r} but T's plan gives {win.group(1)}-{win.group(2)} mostly to {best}")
        else:
            ev3.append(f"{st['date']} {st['name'][:20]}: best hour -> {said}" + (f' (T plan: {best})' if best else ''))
    pf_check('R3-3', not bad3 if (bad3 or ev3) else None, '; '.join(bad3 or ev3)[:600] or 'no best-hour reason on the pages read (S6 has the T lines)',
             pf_cap_with(lambda t: t.startswith('T goes ')))
    # ---- R3-6 / NEWER8b
    feeds = PF.get('feed_cards') or {}
    bad6, ev6, bad8 = [], [], []
    for st, tx, caps in pages:
        # the page's pictures in order with their Feeds badges: a stuck / not answering camera never leads while another
        # one on the page is Live on Feeds (round 10, R3-6: Swan Lake / Oxbow opened on Moran's dark stuck picture)
        order = [(m.group(1), (feeds.get(m.group(1)) or {}).get('badge')) for t in tx for m in [re.match(r'^(.+?) · ([\d.]+) km$', t)] if m]
        if order and order[0][1] in ('Stuck', 'Not answering') and any(b == 'Live' for _, b in order[1:]):
            bad6.append(f"{st['name'][:18]}: leads with {order[0][0][:30]} ({order[0][1]} on Feeds) though {[n[:24] for n, b in order[1:] if b == 'Live'][:2]} is Live")
        for i, t in enumerate(tx):
            mm = re.match(r'^(.+?) · ([\d.]+) km$', t)
            if not mm or i + 1 >= len(tx):
                continue
            if t.startswith('GT-') or re.match(r'^[A-Z]{2}-[A-Z]', t):
                bad8.append(f"{st['name'][:18]}: {t[:50]!r}")
            chip = tx[i + 1]
            fb = feeds.get(mm.group(1), {}).get('badge')
            if fb == 'Stuck' and (chip.startswith('● live') or chip == 'time unknown'):
                bad6.append(f"{st['name'][:18]}: {mm.group(1)[:30]} chip {chip!r}, Feeds Stuck")
            elif fb == 'Night' and chip.startswith('● live'):
                # round 12 (R3-6: Kelly "● live · 9 min old" over a night picture, Feeds "Night · live picture")
                bad6.append(f"{st['name'][:18]}: {mm.group(1)[:30]} chip {chip!r}, Feeds Night")
            elif re.search(r'night there · (\d+) h(?: (\d+) min)?', chip) and pf_dark_min() is not None:
                # round 12 (R4-6: Moran stopped near noon, called "night there · 7 h old"): a saved picture well older than the
                # time since sunset is a camera that stopped in daylight ("stopped at ..."), not night
                ag = re.search(r'night there · (\d+) h(?: (\d+) min)?', chip)
                age = int(ag.group(1)) * 60 + int(ag.group(2) or 0)
                # round 13 (N5-2): the app's rule is the end of daylight pictures (sun under 3 deg, ~23 min before sunset in
                # December) plus one hourly save (65 min): a little slack either side of it
                if age > pf_dark_min() + 23 + 65 + 8:
                    bad6.append(f"{st['name'][:18]}: {mm.group(1)[:30]} chip {chip!r}: dark only {pf_dark_min()} min, should say when it stopped")
                else:
                    ev6.append(f"{st['name'][:14]}: {mm.group(1)[:24]} {chip!r} / dark {pf_dark_min()} min")
            elif fb == 'Live' and chip == 'time unknown':
                bad6.append(f"{st['name'][:18]}: {mm.group(1)[:30]} chip {chip!r}, Feeds Live")
            elif fb:
                ev6.append(f"{st['name'][:14]}: {mm.group(1)[:24]} {chip!r} / Feeds {fb}")
            break   # the first picture on the page
    pf_check('R3-6', not bad6 if (bad6 or ev6) else None, '; '.join(bad6 or ev6)[:600] or 'no stop-page camera matched a Feeds card',
             pf_cap_with(lambda t: re.match(r'^.+ · [\d.]+ km$', t) is not None))
    pf_check('NEWER8b', not bad8, '; '.join(bad8) or 'no camera code on a stop-page picture',
             pf_cap_with(lambda t: re.match(r'^.+ · [\d.]+ km$', t) is not None))
    # ---- Round 12: R4-6 is R3-6's camera words (a camera that stopped in daylight says when); R4-3 shot names told apart;
    # R4-2 / R4-4 are judged elsewhere
    pf_check('R4-6', not bad6 if (bad6 or ev6) else None, '; '.join(bad6 or ev6)[:600] or 'no stop-page camera matched a Feeds card',
             pf_cap_with(lambda t: re.match(r'^.+ · [\d.]+ km$', t) is not None))
    bad3s, ev3s = [], []
    for st, tx, caps in pages:
        chips = [t.lstrip('★ ').strip() for t in tx if '(your photo)' in t or '(your idea)' in t]
        rep_ = sorted({c for c in chips if chips.count(c) > 1})
        if rep_:
            bad3s.append(f"{st['name'][:18]}: {rep_[:3]} listed twice")
        elif any(re.search(r'\(\d\)$', c) for c in chips):
            ev3s.append(f"{st['name'][:18]}: {[c for c in chips if re.search(r'\(\d\)$', c)][:3]}")
    pf_check('R4-3', not bad3s if (bad3s or ev3s) else None, '; '.join(bad3s or ev3s)[:600] or 'no shot list with repeated names on the pages read (open settings)')
    pf_check('R4-2', None, "Tell T's best-day answer: the fix is server side (t-notes ask.ts), waiting for deploy")
    pf_check('R4-4', None, 'offline section: offo3-tcard-number and offo3-replan-keeps-plan')
    # ---- R3-11
    bad11, ev11 = [], []
    for st, tx, caps in pages:
        for t in tx:
            # round 11 (run 12): "5 of 6 say peaks hidden at 12:00 PM, your stay's highest chance" also read as a
            # contradiction; a moment that is still a long shot now reads "Even at 12:00 PM, your stay's best moment: ..."
            if ('best of your stay' in t or "highest chance" in t) and re.search(r'say peaks hidden', t):
                bad11.append(f"{st['name'][:20]}: {t[:90]!r}")
            elif "your stay's best moment" in t or 'best of your stay' in t:
                ev11.append(f"{st['name'][:20]}: {t[:70]!r}")
    pf_check('R3-11', not bad11 if (bad11 or ev11) else None, '; '.join(bad11 or ev11)[:600] or 'no long stay read', pf_cap_with(lambda t: 'of your stay' in t or "stay's best moment" in t or "stay's highest" in t))
    # ---- R3-12: today's tile of a visit that is over
    bad12, ev12 = [], []
    tday = srv['today']
    wd = datetime.date.fromisoformat(tday).strftime('%A') + ' ' + str(int(tday[8:])) + ' ' + datetime.date.fromisoformat(tday).strftime('%b')
    for st, tx, caps in pages:
        if st['date'] != tday or not srv['over'](st):
            continue
        later = [x for x in srv['by_date'][tday]['stops'] if x['name'] == st['name'] and not srv['over'](x)]
        lab = next((k['label'] for cp in caps for k in cp.clickables if k['label'].startswith(f'{wd}:')), None)
        if lab is None or later:
            continue
        word = lab.split(': ', 1)[1]
        (bad12 if re.match(r'^(Good bet|Toss-up|Long shot|Skip)', word) else ev12).append(f"{st['name'][:20]} ({st['time_label']}, over): {lab[:80]!r}")
    pf_check('R3-12', not bad12 if (bad12 or ev12) else None, '; '.join(bad12 or ev12)[:600] or 'no page of a visit over today read',
             pf_cap_with(lambda t: True, [c for st, _, cs in pages if st['date'] == tday for c in cs]))
    # ---- S2b
    bad2, ev2 = [], []
    for st, tx, caps in pages:
        head = next((t for t in tx if re.search(r'say peaks out', t)), None)
        # the small card reads as a row of labels then a row of values ("Cloud ¦ Low cloud ¦ Rain chance ¦ Wind ¦ Sun ¦ 96%
        # high ¦ 39% ¦ ..."): the first two values after the labels
        nums = pf_nums(tx)
        if head is None or not nums:
            continue
        # round 15 (N7-7): "high" is its own small line 'high cloud' now (pf_nums)
        cv, lv = re.match(r'^(\d+)%$', nums.get('Cloud', '')), re.match(r'^(\d+)%$', nums.get('Low cloud', ''))
        if not cv or not lv:
            continue
        hiw = nums['high']
        txk = f"{nums['Cloud']}{' high' if hiw else ''}" 
        # the full card's sub-line says the same (round 10)
        full = next((t for t in tx if t.startswith('low cloud ')), None)
        if full and hiw != ('mostly high cloud' in full):
            bad2.append(f"{st['name'][:18]}: small card Cloud {txk!r}, full card {full!r}")
        w = (R.rest(f"weather_forecasts?stop_id=eq.{st['id']}&select=cloud_cover_high_pct&order=fetched_at.desc&limit=1") or [{}])[0]
        hi = w.get('cloud_cover_high_pct')
        c_, l_ = int(cv.group(1)), int(lv.group(1))
        want = hi is not None and c_ >= 60 and l_ < 60 and hi >= 50 and hi > l_
        (bad2 if hiw != want else ev2).append(f"{st['name'][:18]}: {head[:30]!r} Cloud {txk!r} Low {nums['Low cloud']!r} high layer {hi}")
    pf_check('S2b', not bad2 if (bad2 or ev2) else None, '; '.join(bad2 or ev2)[:600] or 'no peaks-out headline with cloud numbers read',
             pf_cap_with(lambda t: t == 'Low cloud'))
    # ---- R3-2 on the stop page: a "Cameras now" line only where it reads against the page's number
    bad, ev = [], []
    for st, tx, caps in pages:
        line = next((t for t in tx if PF_CAMNOW.search(t)), None)
        if not line:
            continue
        pct = pf_tcard_pct(pf_tcard(caps))   # look-around #8: the hour strip's numbers come first on the page
        mm = PF_CAMNOW.search(line)
        ok = mm and pct is not None and ((mm.group(1) == 'hidden' and pct >= 40) or (mm.group(1) == 'clear' and pct < 40))
        (ev if ok else bad).append(f"{st['name'][:20]}: {line!r} / {pct}%")
    if bad or ev:
        V.check('proof-R3-2-stop', not bad, '; '.join(bad or ev)[:600])


# ---- deep pages (below Sun & Moon: the 3D view starts here, so these come last) ---------------------------------------
def pf_deep_pages():
    srv = PF['srv']
    # S12: Shane Cabins' note without the old tags
    sh = pf_find_visit(srv, lambda s: s['name'].startswith('Shane Cabins'), None)
    if sh is None:
        pf_check('S12', None, 'Shane Cabins is on no day')
    elif not pf_to_day(sh['day']) or not tour_tap_label(lambda l: l.startswith(f"{sh.get('time_label')} {sh['name']}"[:60]), 'proof shane', tries=12):
        pf_check('S12', False, 'Shane Cabins page did not open')
    else:
        C.capture(5)
        seen, last, k, opened, caps12, blanks12 = [], None, 0, False, [], 0
        for k in range(30):
            s = C.capture(0.8)
            # Round 12 (run 14): the swipes past Shane's Sun & Moon (its 3D view, software graphics) froze the app and every
            # read after was empty ("tour-428-proof-S12-note" blank): an empty screen is waited out (our own "isn't
            # responding" box: Wait), never read as the page's end.
            if not s.all_texts and not s.clickables:
                blanks12 += 1
                if blanks12 > 6:
                    break
                C.dismiss_system_dialogs(); time.sleep(5)
                continue
            # round 10 (run 11, S12 "can't tell": the note was folded and its tags would sit in the folded part): open the
            # whole note once when its button shows, then read on
            more = next((c for c in s.clickables if c['label'].startswith('Show the whole note')), None)
            if more is not None and not opened:
                C.tap(more['xy']); opened = True
                s = C.capture(1.2)
                tour_shot('proof-S12-note', s, run=PROOF_RUN)   # photographed now, reused by the S12 check
            caps12.append(s)
            seen += s.all_texts
            if tuple(s.all_texts) == last:
                break
            last = tuple(s.all_texts)
            # Swipe at the left edge, outside the cards: run 10 swiped on the map card at the page's end, the map took
            # the drag, the screen did not move and the loop stopped one screen above the note (proof-S12).
            C.adb('shell', 'input', 'swipe', '20', '1800', '20', '500', '300')
        PF.setdefault('stop_texts', []).extend(seen)
        bad = sorted({t[:60] for t in seen if '[B]' in t or 'MOVABLE' in t or 'OVERCAST-PROOF' in t or re.search(r'min from (the )?inn', t)})
        # Round 8: read the NOTE itself, not any long text (run 9 read the camera caption "Camera Teton Range from Kelly ...").
        # The server's note: its second line (after the old tag line) holds words the app keeps; find the screen text that
        # holds them, that is the note on screen, and it must not start with the old tag line.
        info = ''
        try:
            info = ((R.rest(f"stops?id=eq.{sh['id']}&select=info") or [{}])[0].get('info') or '')
        except Exception as e:
            print(f'INFO proof S12 server note: {e!r}', flush=True)
        body = [ln for ln in info.split('\n')[1:] if ln.strip()]
        anchor = re.split(r'\s+[—–-]\s+', body[0])[-1][:25].strip() if body else ''
        note = next((t for t in seen if anchor and anchor in t), None)
        s = next((c for c in caps12 if note and note in c.all_texts), s)   # the picture: the screen with the note
        if note is None and anchor and blanks12 > 6:
            pf_check('S12', None, f"the app stopped answering while scrolling to the note (blank screens, 'isn't responding'): not judged", s)
        elif note is None and anchor:
            pf_check('S12', False, f'the note is not on screen (looked for {anchor!r} from the server note; tags seen {bad})', s)
        else:
            nb = [w for w in ('[B]', '[S]', 'MOVABLE', 'OVERCAST-PROOF', 'VANTAGE A') if w in (note or '')] + (['min from inn'] if re.search(r'min from (the )?inn', note or '') else [])
            pf_check('S12', not bad and not nb and C.app_alive(), f'note on screen starts {(note or "")[:110]!r}; whole note opened {opened}; old tags in it {nb}; anywhere {bad}', s)
        pf_back_to_trip()
    # S12 scrolled through Shane Cabins' Sun & Moon (its 3D view): start the 3D checks below on a fresh app.
    pf_fresh_app('after S12, before the Sun & Moon checks')
    # S10 / S13 / S16 / S21: Cunningham Cabin's Sun & Moon
    cu = pf_find_visit(srv, lambda s: s['name'].startswith('Cunningham Cabin'), '2026-12-01')
    sun_tx = []

    def read_sun():
        """Open the visit, bring Sun & Moon up and read three screens: (caps, page date) or a failure word."""
        # the card reads T's time when T moved the visit within the day ("12:30 PM Cunningham Cabin, new time in T's plan"
        # for a 7:30 AM row, run 47464313327): match the name after any time
        if not pf_to_day(cu['day']) or not tour_tap_label(lambda l: l.startswith(f"{cu.get('time_label')} {cu['name']}"[:60])
                                                          or bool(re.match(r'^\d{1,2}:\d{2} [AP]M ' + re.escape(cu['name']) + r'(,|$)', l)),
                                                          'proof cunningham', tries=12):
            return 'Cunningham Cabin page did not open'
        C.capture(5)
        st = scroll_find('SUN & MOON', 14)
        if st is None:
            return 'no Sun & Moon section'
        section_to(st)
        caps = [C.capture(1.5)]
        for _ in range(2):
            C.adb('shell', 'input', 'swipe', '540', '1650', '540', '1150', '700')
            caps.append(C.capture(1.5))
        tx = [t for c in caps for t in c.all_texts]
        k0 = next((k for k, t in enumerate(tx) if t == 'SUN & MOON'), None)
        return caps, (tx[k0 + 1] if k0 is not None and k0 + 1 < len(tx) else None)

    if cu is None:
        for pid in ('S10', 'S16', 'NEWER10'):
            pf_check(pid, None, 'Cunningham Cabin is on no day')
    else:
        # Which visit is open: the section's date ("Dec 1") must be the visit's (run 1, 1 Dec 2026: the 3:37 PM visit of
        # 27 Nov was read, most likely a swipe taken as a tap on the day strip's "Friday 27 Nov: Open that day"). A wrong
        # page is reopened once.
        dd = datetime.date.fromisoformat(cu['date'])
        want_d = f"{dd.strftime('%b')} {dd.day}"
        got = read_sun()
        if isinstance(got, str) or C.app_hung():
            # the page did not open, or the 3D view hung the app (emulator software graphics): a fresh app, once
            print(f'INFO proof S10: {got if isinstance(got, str) else "app not answering"}: fresh app and again', flush=True)
            pf_fresh_app('S10 retry')
            got = read_sun()
        if not isinstance(got, str) and got[1] != want_d:
            print(f"INFO proof S10: opened the {got[1]!r} page, not {want_d!r}: again", flush=True)
            pf_back_to_trip()
            got = read_sun()
        if isinstance(got, str):
            for pid in ('S10', 'S16', 'NEWER10'):
                pf_check(pid, False, got)
        else:
            caps, page_d = got
            sun_tx = [t for c in caps for t in c.all_texts]
            PF.setdefault('stop_texts', []).extend(sun_tx)
            # The time row sits under the 3D view: look on every screen read; the time is the text just before its words.
            i = next(((c, k) for c in caps for k, t in enumerate(c.all_texts) if t in ('your stop time', 'Back to stop time')), None)
            shown = i[0].all_texts[i[1] - 1] if i and i[1] > 0 else None
            said = i[0].all_texts[i[1]] if i else None
            ok10 = page_d == want_d and said == 'your stop time' and shown == cu.get('time_label')
            pf_check('S10', ok10, f"visit {cu['date']} {cu.get('time_label')}; page date {page_d!r}; Sun & Moon time row {shown!r} {said!r}",
                     i[0] if i else caps[0])
            facing = [t for t in sun_tx if re.search(r' · [\d.]+ km away$', t)]
            pf_check('S16', bool(facing) and not any(t.startswith('facing ') for t in sun_tx), f'{facing[:2]}; facing-words {[t for t in sun_tx if t.startswith("facing ")][:2]}', caps[0])
            subj = [t for t in sun_tx if re.search(r'(First sun on|Last sun on|: in the sun|: in shadow|: no sun)', t)] + facing
            PF['S13'] = (subj, caps[-1])
            # NEWER-10 (round 8): the ideal-light jump says what it is and every jump time has AM / PM ("☀ 1:43 ↗ 7:38 ...")
            bare = [t for t in sun_tx if re.match(r'^(☀|↗|↘|●) \d{1,2}:\d\d$', t.strip())]
            good10 = [t for t in sun_tx if re.match(r'^(Ideal light|↗|↘|●) \d{1,2}:\d\d [AP]M$', t.strip())]
            pf_check('NEWER10', not bare and bool(good10), f'jumps {good10[:4]}; bare {bare[:3]}', caps[0])
        if got != 'Cunningham Cabin page did not open':
            pf_back_to_trip()
    PF['sun_tx'] = sun_tx
    # S15 / S21 (round 5): the 3D view's stand-spot markers say each shot's NAME and do not pile up. The words are drawn on
    # the canvas; the app repeats them at the end of the 3D view's screen-reader label (' · other spots: <name · 8 m>; ...
    # (+N without words)'). The Moulton barns have four shots (the reviewer saw 'T4 · 8 m', 'T12 · 94 m', 'T11 · 96 m').
    pf_fresh_app('before the 3D markers')
    try:
        pf_markers(srv)
    except Exception as e:
        print(f'INFO proof markers: {e!r}', flush=True)
    # S13 (round 5): never "the subject" (nor "main:"): a subject saved as 'main' or under its shot's name is called after
    # the stop's place ("the Shane Cabins view"); read on every stop page read (Shane Cabins' whole page from S12, the
    # Moulton barns' Sun & Moon, Cunningham Cabin's).
    subj, cap13 = PF.get('S13', ([], None))
    tx = PF.get('stop_texts', [])
    generic = sorted({t[:60] for t in tx if re.search(r'(^|[^\w])[Tt]he subject(:| [NSEW]{1,3} · | · |$)|(First|Last) sun on the subject', t)})
    mains = sorted({t[:60] for t in tx if re.search(r'(^|\s)main:|\bon main\b', t)})
    # round 8: "the Teton Point Turnout view" could not be placed: a subject with no name is named after what it is near
    # ("the slopes below the Grand", "the foreground", "the view toward Mount Moran", "the view from <place>")
    old = sorted({t[:60] for t in tx if re.search(r'\bthe [A-Z][^:]{2,40} view\b', t)})
    views = sorted({t[:60] for t in tx if re.search(r'the slopes below |the foreground|the view toward |the view from ', t, re.I)})
    pf_check('S13', not generic and not mains and not old and bool(subj or views), f'subject lines {subj[:3]}; near-named {views[:3]}; old place view {old[:3]}; "the subject" {generic[:3]}; "main" {mains[:3]}', cap13)


def pf_markers(srv, again=True):
    """The Moulton barns' 3D view: its stand-spot markers' words (S15 / S21). When the emulator's software graphics hang
    the app (Android's "isn't responding": the web view's GL draw, seen in runs 4 and 7 of 1 Dec 2026 on old and new app
    code alike), a fresh app and one more try before it counts (run 7 gave up after the first hang)."""
    mo = pf_find_visit(srv, lambda s: 'Moulton' in s['name'] and s['shoot'], None, ahead=True) or pf_find_visit(srv, lambda s: 'Moulton' in s['name'] and s['shoot'], None)
    if mo is None:
        PF['markers'] = (None, 'the Moulton barns are on no day', None); return
    if not pf_to_day(mo['day']) or not tour_tap_label(lambda l: l.startswith(f"{mo.get('time_label')} {mo['name']}"[:60]) or (l[:1].isdigit() and mo['name'][:30] in l), 'proof moulton 3d', tries=12):
        PF['markers'] = (False, 'Moulton page did not open', None); return
    C.capture(5)
    st = scroll_find('SUN & MOON', 14)
    if st is None:
        PF['markers'] = (False, 'no Sun & Moon section on the Moulton page', None); return
    section_to(st)
    # The words live in the 3D view's own label (a real view since app 94fc858: before it React Native flattened the
    # labelled view away, so runs 7-8 never saw it). The view must stay on screen: run 8 ended on the top of the stop
    # page after 120 s; whenever neither the Sun & Moon heading nor the 3D caption is on screen, bring them back.
    lab, cap, t0, moved, seen = None, None, time.time(), 0, ''
    while time.time() - t0 < 120:
        cap = C.capture(4)
        PF.setdefault('stop_texts', []).extend(cap.all_texts)
        descs = [(n.get('content-desc') or '') for n in (cap.root.iter('node') if cap.root is not None else []) if n.get('package') == V.PKG]
        seen = next((d for d in descs if d.startswith('3D view ')), seen)
        lab = next((d for d in descs if d.startswith('3D view ready') and ' · other spots: ' in d), None)
        if lab or C.app_hung():
            break
        if not V.has(cap, 'SUN & MOON') and not any(t.startswith('Looking ') for t in cap.all_texts) and moved < 3:
            moved += 1
            print(f'INFO proof markers: the 3D view went off the screen ({moved}): back to Sun & Moon', flush=True)
            st = scroll_find('SUN & MOON', 14)
            if st is not None:
                section_to(st)
    if not lab:
        print(f'INFO proof markers: the 3D view\'s label said {seen[:160]!r}', flush=True)
    tour_shot('proof-markers', cap, run=PROOF_RUN)
    if not lab:
        hung = C.app_hung()
        if hung and again:
            print('INFO proof markers: app not answering (emulator graphics): fresh app and again', flush=True)
            pf_fresh_app('3D markers retry')
            return pf_markers(srv, again=False)
        PF['markers'] = (False, 'the 3D view gave no marker words in 120 s' + (' (app not answering: emulator graphics, twice)' if hung else ''), cap); return
    said = lab.split(' · other spots: ', 1)[1]
    words = [w.strip() for w in re.sub(r' \(\+\d+ without words\)$', '', said).split(';') if w.strip()]
    codes = [w for w in words if re.match(r'^[A-Z]\d{1,2} · ', w)]
    PF['markers'] = (not codes and bool(words), f"Moulton {mo['date']} 3D markers: {said[:220]!r}; codes {codes}", cap)
    pf_back_to_trip()


def pf_look_around():
    """Look-around fixes (5 Dec 2026, docs/tests/look_around_2026-12-05.md): wherever a word or a count stood where T's
    chance was loaded, the number shows. Read from what the earlier steps saved (day pages, Stops page, stop pages)."""
    srv, days = PF['srv'], PF.get('days', {})
    WD = r'(Mon|Tue|Wed|Thu|Fri|Sat|Sun)'
    wd_date = {datetime.date.fromisoformat(d['date']).strftime('%a'): d['date'] for d in srv['days']}
    # a day T planned on typical light: its cards say "No forecast yet · typical light"
    typical = {d for d, r in days.items() if any('No forecast yet' in t for x in r['rows'] for t in x['texts'])}
    ahead = {d: r for d, r in days.items() if not r['finished'] and d >= srv['today']}
    # LA1 (#1): your row T leaves out shows its numbers in their own line ("23% here · Wed 61%"), never a bare "NN%",
    # and the day it names is the day the row's words name
    bad, ev = [], []
    for date, r in sorted(ahead.items()):
        if date in typical:
            continue
        for x in r['rows']:
            if x['flag'] != ", not in T's plan" or pf_history(x):
                continue
            tx = x['texts']
            nums = [t for t in tx if re.match(rf'^\d{{1,3}}% here( · {WD} \d{{1,3}}%)?$', t) or re.match(rf'^{WD} \d{{1,3}}%$', t)]
            bare = [t for t in tx if re.match(r'^\d{1,3}%$', t.strip())]
            other = ' | '.join(t for t in tx if t not in nums)
            named = [m.group(1) for t in nums for m in [re.search(rf'{WD} \d{{1,3}}%$', t)] if m]
            wrong_day = [d for d in named if d not in other]
            if bare or wrong_day:
                bad.append(f"{date} {x['desc'][:40]}: numbers {nums} bare {bare} day not in its words {wrong_day} | {other[:80]}")
            elif nums:
                ev.append(f"{date} {x['name'][:24]}: {nums[0]}")
            else:
                # a row with no chance of its own and no forecast day to go to says nothing: not a fail, but shown
                ev.append(f"{date} {x['name'][:24]}: no numbers ({other[:60]})")
    pf_check('LA1', not bad if (bad or ev) else None, '; '.join(bad or ev)[:600] or "no row left out of T's plan on a forecast day ahead")
    # LA2 (#2): a better-day chip names the day and its number, on a real gain (the other day at 40% or more)
    bad, ev = [], []
    for date, r in sorted(ahead.items()):
        for t in r['below'] + [t for x in r['rows'] for t in x['texts']]:
            if not re.search(r'\bBetter ' + WD + r'\b', t):
                continue
            m = re.search(rf'\bBetter {WD} · (\d{{1,3}})%', t)
            if not m or int(m.group(2)) < 40 or wd_date.get(m.group(1), '9999') < srv['today'] or wd_date.get(m.group(1)) in typical:
                bad.append(f'{date}: {t}')
            else:
                ev.append(f'{date}: {t}')
    pf_check('LA2', not bad if (bad or ev) else None, '; '.join(bad or ev)[:400] or 'no better-day chip on a day ahead')
    # LA6 / LA7 (#6 / #7): the Stops page's best line is "Best: Sat · 72%" on a forecast day, else "No forecast yet"
    cards = PF.get('stops_cards') or {}
    bad, ev = [], []
    for nm, tx in cards.items():
        for t in tx:
            if t.startswith('Best:'):
                m = re.match(rf'^Best: {WD} · \d{{1,3}}%$', t)
                (ev if m else bad).append(f'{nm[:24]}: {t}')
    pf_check('LA6', not bad if (bad or ev) else None, '; '.join(bad or ev)[:400] or 'no "Best:" line on the Stops page')
    bad, ev = [], []
    for nm, tx in cards.items():
        for t in tx:
            m = re.match(rf'^Best: {WD} ', t)
            if m and wd_date.get(m.group(1)) in typical:
                bad.append(f'{nm[:24]}: {t} names a typical-light day')
            elif t == 'No forecast yet' or m:
                ev.append(f'{nm[:24]}: {t}')
    if cards and ahead and typical >= set(ahead):
        nb = [n for n, tx in cards.items() if any(t.startswith('Best:') for t in tx)]
        if nb:
            bad.append(f'every day ahead is typical light, yet best days on {nb[:4]}')
    pf_check('LA7', not bad if (bad or ev) else None, '; '.join(bad or ev)[:400] or 'no Stops page read')
    # LA4 / LA8 / LA10 on the stop pages ahead
    pages = [(s, tx, caps) for s, tx, caps in PF.get('stop_pages', []) if s.get('shoot') and s.get('tier') and not srv['over'](s)
             and s['date'] >= srv['today'] and s['date'] not in typical]
    b4, e4, b8, e8, b10, e10 = [], [], [], [], [], []
    for s, tx, caps in pages:
        tc = pf_tcard(caps)
        nm = f"{s['date']} {s['name'][:22]} {s.get('time_label') or ''}"
        chart = any(t.startswith('GOOD BET') or t in ('BEST', 'BEST OF DAY') for t in tx)
        # (#4 / #5) a photo stop ahead whose day curve is drawn always has a number at its own time
        if chart and s.get('status') != 'nailed':
            (b4 if any('No chance for this stop' in t for t in tc) else e4).append(f'{nm}: {[t for t in tc if PF_PCT.match(t.strip())][:1] or tc[1:3]}')
        # (#8) the hour strip shows a number over each daylight bar
        if 'Chance the peaks are out, by hour' in tx:
            i = tx.index('Chance the peaks are out, by hour')
            hrs = [t for t in tx[i + 1:i + 30] if re.match(r'^\d{1,3}%$', t.strip())]
            (e8 if hrs else b8).append(f'{nm}: {hrs[:7]}')
        # (#10) the best window keeps its words and adds the number
        win = next((t for t in tc if 'best of the day' in t), None)
        if win:
            ok = re.search(r'best of the day, .+ · \d{1,3}%$', win) is not None
            (e10 if ok else b10).append(f'{nm}: {win[:90]}')
    pf_check('LA4', not b4 if (b4 or e4) else None, '; '.join(b4 or e4)[:500] or 'no photo stop page ahead with a chart')
    pf_check('LA8', not b8 if (b8 or e8) else None, '; '.join(b8 or e8)[:500] or 'no stop page with the hour strip open')
    pf_check('LA10', not b10 if (b10 or e10) else None, '; '.join(b10 or e10)[:500] or 'no best-window line read')
    # LA9 (#9): Details' Morning / Afternoon keep the sources' words and add the %
    bad, ev = [], []
    for date, r in sorted(ahead.items()):
        for t in r.get('details') or []:
            u = t.lstrip('· ').strip()
            if not re.match(r'^(Morning|Afternoon): ', u):
                continue
            ok = re.search(r' · \d{1,3}%$', u) is not None
            (ev if ok else bad).append(f'{date}: {u[:80]}')
    pf_check('LA9', not bad if (bad or ev) else None, '; '.join(bad or ev)[:500] or 'no Morning / Afternoon line in Details')


def pf_final():
    """The checks read across every stop page (S11, S21) and the feeds page (X6, done)."""
    try:
        pf_round14_late()
    except Exception as e:
        import traceback
        print(f'INFO proof round 14 late: {e!r} ' + traceback.format_exc().replace('\n', ' | ')[-700:], flush=True)
    try:
        pf_round15_late()
    except Exception as e:
        import traceback
        print(f'INFO proof round 15 late: {e!r} ' + traceback.format_exc().replace('\n', ' | ')[-700:], flush=True)
    try:
        pf_round10_stops()
    except Exception as e:
        import traceback
        print(f'INFO proof round 10 stops: {e!r} ' + traceback.format_exc().replace('\n', ' | ')[-700:], flush=True)
    tx = PF.get('stop_texts', [])
    if not tx:
        for pid in ('S11', 'S21', 'S15'):
            pf_check(pid, False, 'no stop page read')
        t18 = PF.get('T18', (False, 'the day pages were not read', None))
        pf_check('T18', t18[0], t18[1], t18[2])
        return
    bad11 = sorted({t[:60] for t in tx if re.search(r'no clock|pulled (just now|\d+ (min|h) ago)|covering_hills|touching_tops', t, re.I)})
    band = sorted({t for t in tx if re.search(r'\d+ cameras? · ', t)})
    pf_check('S11', not bad11 and PF.get('X6', (False, ''))[0], f'stop pages: {bad11 or "no clock / pulled / raw codes"}; camera bands {band[:3]}; feeds: {PF.get("X6", (None, "not read"))[1][:200]}',
             pf_cap_with(lambda t: re.search(r'\d+ cameras? · ', t) is not None))
    forb = ('SIGNAL OK', 'WEAK SIGNAL', 'NO SIGNAL', 'MOVABLE', 'GAP:', 'VANTAGE A', 'min from inn')
    bad = sorted({t[:60] for t in tx if any(f in t for f in forb) or t.strip() == 'STOP' or re.search(r'\bWalk to T\d', t)})
    sm = [t for t in tx if t.startswith('Smoothness:')]
    if sm and 'Less' not in tx:
        bad.append('Smoothness line without About opened')
    t18 = PF.get('T18', (False, 'the day pages were not read', None))
    bub = PF.get('T18-bubble', (None, 'no finished stop held'))
    long_ov = PF.get('T18-r5', [])
    pf_check('T18', t18[0] and bub[0] is not False and not long_ov,
             f"{t18[1]}; {bub[1]}; overlap lines with long names {long_ov[:2]}. Wrapped lines (overlaps, the day's stop list) are read whole by the test: see the screenshots", t18[2])
    mk = PF.get('markers', (None, 'markers not read (an earlier step failed)', None))
    pf_check('S21', not bad and mk[0] is not False, f'{bad or "none of the codes"}; signal pill {[t for t in tx if "phone signal" in t.lower()][:1]}; 3D markers: {mk[1]}',
             pf_cap_with(lambda t: 'phone signal' in t.lower()) or mk[2] or pf_cap_with(lambda t: True))
    # NEWER-2 (round 8): the day's best window and a long stay's best moment are in daylight at the stop (run 9: every Wed
    # page said "5:00 PM – 5:30 PM · best of the day" with sunset at 4:46 PM on the same page)
    bad2, ev2 = [], []
    for st, ptx, pcaps in PF.get('stop_pages', []):
        if st.get('lat') is None or st.get('lng') is None:
            continue
        sun_m = pf_sunset_min(float(st['lat']), float(st['lng']), st['date'])
        for t in dict.fromkeys(ptx):
            m = re.search(r'(\d{1,2}:\d\d [AP]M) – (\d{1,2}:\d\d [AP]M) · best of the day', t)
            if m and sun_m is not None:
                a, b = pf_min(m.group(1)), pf_min(m.group(2))
                (bad2 if a >= sun_m or b > sun_m + 15 else ev2).append(f"{st['date']} {st['name'][:24]}: {m.group(1)}-{m.group(2)}, sunset {sun_m // 60 % 12 or 12}:{sun_m % 60:02d}")
            m = re.search(r'best around (\d{1,2}:\d\d [AP]M), inside your stay', t)
            if m and sun_m is not None and pf_min(m.group(1)) >= sun_m:
                bad2.append(f"{st['date']} {st['name'][:24]}: best around {m.group(1)} after sunset")
    pf_check('NEWER2', not bad2 if (bad2 or ev2) else None, '; '.join(bad2 or ev2)[:600] or 'no best window read on a stop page',
             pf_cap_with(lambda t: '· best of the day' in t))
    # NEWER-8 (round 8): the subject line keeps its distance ("The Teton Point Turnout view WNW · 1…"); weather sub-lines and
    # Feeds names wrap. uiautomator gives a node's whole text even when the screen cuts it, so the cut itself is read in the
    # screenshots; here: every subject line is whole and none is the old "the <place> view" form.
    comp = r'(N|NNE|NE|ENE|E|ESE|SE|SSE|S|SSW|SW|WSW|W|WNW|NW|NNW)'
    # (the folded settings row's label "Stop settings: S · Front, Side · ★ cabin ..." is a tier, not a compass point:
    # run 10 counted three of them as cut subject lines)
    facing = sorted({t for t in tx + PF.get('sun_tx', []) if re.search(rf' {comp} · ', t)
                     and not re.search(r'^(Looking|You|Stop settings)', t) and '★' not in t})
    bad8 = [t for t in facing if not re.search(r'· [\d.]+ km away$', t) or re.search(r'\bthe [A-Z][^:]{2,40} view\b', t)]
    pf_check('NEWER8', not bad8 if facing else None, f"subject lines {facing[:4]}; cut / old {bad8[:3]} (the visual cut: screenshots proof-stop-*, proof-feeds-*)",
             pf_cap_with(lambda t: re.search(r' · [\d.]+ km away$', t) is not None) or pf_cap_with(lambda t: re.search(r'\d+ cameras? · ', t) is not None))
    # NEWER-9 / X4 (round 8): the old Planner's "best at" for a long stay = the stop page's "best around" (one rule, in
    # daylight, from the sky: run 9 had Jenny Lake "best at 4:15 PM" vs "best around 10:45 AM"), and "Done", not "Done ·
    # this time has passed"
    ptx = [t for c in (PF.get('planner_tabs') or {}).get('Plans', []) for t in c.all_texts]
    bad9, ev9 = [], []
    if any('this time has passed' in t for t in ptx):
        bad9.append('old Planner still says "this time has passed"')
    for i, t in enumerate(ptx):
        m = re.search(r'best at (\d{1,2}:\d\d [AP]M)', t)
        if not m:
            continue
        name = next((ptx[k] for k in range(i - 1, max(-1, i - 4), -1) if not re.search(r'%|chance|^\d', ptx[k])), '')
        page = next((x for st, x, _ in PF.get('stop_pages', []) if name and st['name'].startswith(name[:20])), None)
        said = next((re.search(r'best around (\d{1,2}:\d\d [AP]M)', y).group(1) for y in (page or []) if re.search(r'best around \d', y)), None)
        if said and said != m.group(1):
            bad9.append(f'{name[:24]}: old Planner best at {m.group(1)}, stop page best around {said}')
        else:
            ev9.append(f"{name[:24]}: best at {m.group(1)}{f' = stop page {said}' if said else ''}")
    pf_check('NEWER9', not bad9 if (bad9 or ev9 or ptx) else None, '; '.join(bad9 or ev9)[:600] or ('no "best at" on the Plans tab' if ptx else 'Plans tab not read'),
             next(iter((PF.get('planner_tabs') or {}).get('Plans', [])), None))
    s15 = PF.get('S15', (False, 'the stop page with the chart was not read', None))
    ok15 = s15[0] if mk[0] is None else (s15[0] is not False and mk[0])
    pf_check('S15', ok15, f'{s15[1]}; 3D markers: {mk[1]}', s15[2] or mk[2])


def day_review():
    """End-of-day review on the robot trip (e2e/day_review.py), checks dr-*."""
    DR.run(cut_off)


def bug_hunt2():
    """Bug hunt 2 fixes on the robot trip (e2e/bug_hunt2.py), checks bh2-*; before / after pictures ba-bh2-* (run '<id>-ba')."""
    BH2.run(tour_shot)


def day_ttag():
    """Phil, 7 Dec 2026 (option A): on a stop page, a day card T goes on carries T's own chance in its white tag
    ("T 8:30 · 42%"), the big number staying the day's best. Opens places T plans on days ahead (Teton Live) until one
    shows a T card; checks day-ttag-*; pictures ba-ttag-* (run '<id>-ba')."""
    if open_live() is None:
        return
    found = False
    for name in ('Teton Point', 'Glacier View', 'Shane', 'North of Kelly', 'Cunningham', 'Snake River'):
        got = open_stop_card(name, 'day-ttag')
        if got is None:
            V.back(); time.sleep(1); open_live(); continue
        cards = []
        for _ in range(10):
            st = C.capture(1)
            cards = [t for t in st.all_texts if t.endswith('. Show that day')]
            if cards and any(re.search(r'Show that day', c['label']) and 0.2 * 2400 <= c['xy'][1] <= 0.85 * 2400 for c in st.clickables):
                break
            C.adb('shell', 'input', 'swipe', '540', '1600', '540', '1000', '500')
        tcards = [c for c in cards if ', T goes at ' in c]
        print(f'INFO day-ttag {name}: ' + ' ; '.join(c[:110] for c in cards), flush=True)
        if not tcards:
            V.back(); time.sleep(1.5); open_live(); continue
        found = True
        tpct = [c for c in tcards if re.search(r', T goes at \d{1,2}:\d\d [AP]M at \d{1,3} percent', c)]
        V.check('day-ttag-pct', bool(tpct), f"{name}: {len(tpct)} of {len(tcards)} T cards with T's %: " + ' ; '.join(c[:110] for c in tcards[:3]))
        # the line above the chart names T's time and chance for the day shown; the card of that day carries the same number
        line = next((t for t in st.all_texts if t.startswith('T goes ')), None)
        sel = next((c for c in cards if 'the day you opened' in c or 'shown above' in c), None)
        lm = re.search(r'· (\d{1,3})%', line or '')
        cm = re.search(r'T goes at \d{1,2}:\d\d [AP]M at (\d{1,3}) percent', sel or '')
        V.check('day-ttag-same', (lm.group(1) == cm.group(1)) if (lm and cm) else None, f'line {line!r} ; card {(sel or "")[:110]!r}')
        tour_shot('ba-ttag-' + name.lower().replace(' ', '-'), st, run=os.environ.get('GITHUB_RUN_ID', 'local') + '-ba')
        break
    if not found:
        V.check('day-ttag-pct', None, 'no stop with a T card on a day ahead')


def day_fold():
    """Phil, 8 Dec 2026 (#43): the trip page's day card folds to one line (T's number, the change count, Tell T / Use
    T's plan) and opens again; checks fold-*; pictures ba-fold-* (run '<id>-ba'). Leaves the card open."""
    if open_live() is None:
        return
    _o3_today_tile(); time.sleep(2)
    run = os.environ.get('GITHUB_RUN_ID', 'local') + '-ba'
    al = lambda c: c['label'].split(' | ')[0]   # a control's label is '<accessibility label> | <shown text>'
    def find(prefix):
        ok = (lambda l: l.split(' | ')[0].endswith('Open the day card')) if prefix == 'OPEN' else (lambda l: l.startswith(prefix))
        for _ in range(8):
            st = C.capture(1)
            hit = next((c for c in st.clickables if ok(c['label'])), None)
            if hit is not None and 0.15 * R.screen_h() <= hit['xy'][1] <= 0.85 * R.screen_h():
                return st, hit
            C.adb('shell', 'input', 'swipe', '540', '1500', '540', '1100', '400')
        return C.capture(1), None
    st, fold = find('Fold the day card')
    if fold is None:
        # already folded on this phone: open it first
        st, opn = find('OPEN')
        if opn is not None:
            C.tap(opn['xy']); time.sleep(1.5); st, fold = find('Fold the day card')
    V.check('fold-button', fold is not None, 'no Fold button' if fold is None else fold['label'])
    if fold is None:
        return
    tour_shot('ba-fold-open', st, run=run)
    chips_before = len([c for c in st.clickables if al(c).endswith('. Why')])
    C.tap(fold['xy']); time.sleep(1.5)
    f = C.capture(1)
    opn = next((c for c in f.clickables if al(c).endswith('Open the day card')), None)
    chips_after = len([c for c in f.clickables if al(c).endswith('. Why')])
    tell = any(al(c) == 'Tell T about this day' for c in f.clickables)
    V.check('fold-folded', opn is not None and chips_after == 0 and chips_before > 0, f'open row {opn["label"][:120] if opn else None}; chips {chips_before} -> {chips_after}')
    V.check('fold-buttons-kept', tell, 'Tell T kept' if tell else 'no Tell T when folded')
    if opn is not None:
        tour_shot('ba-fold-folded', f, run=run)
    # the choice is kept: a fresh app start opens the day folded
    C.launch(); open_live(); _o3_today_tile(); time.sleep(2)
    k, opn2 = find('OPEN')
    V.check('fold-kept', opn2 is not None, opn2['label'][:120] if opn2 else 'not folded after a restart')
    if opn2 is not None:
        C.tap(opn2['xy']); time.sleep(1.5)
        g, fold2 = find('Fold the day card')
        V.check('fold-opens', fold2 is not None, 'Fold button back' if fold2 else 'did not open')



# ---- streak on the range (Phil, 17 Dec 2026, #49) ------------------------------------------------------------------
# The TEST app warns on today's day card and today's stop cards when the cameras see the peaks out over a band of cloud
# below the tops (RPC t_streak_now). Display only. The state is forced for the robot trip through RPC e2e_streak (table
# e2e_streak_force, robot trip only), so no weather is needed. Checks streak-*; pictures '<run id>-sk' (sk-*).
SK_LINE = "Streak on the range · T's number may be high"
SK_SHEET = 'Most streaks clear within about an hour'
SK_ROW = re.compile(r'^\d{1,2}:\d\d [AP]M ')


def _sk_set(v, secs=900):
    try:
        j = R.rpc('e2e_streak', {'p_streak': v, 'p_secs': secs})
        print(f'INFO streak forced {v}: {json.dumps(j)[:200]}', flush=True)
    except Exception as e:
        print(f'INFO e2e_streak {v} failed: {e!r}', flush=True)


def _sk_lines(st):
    """The streak lines on this screen: [(where, clickable)], where = 'bar' before the first stop row, else 'card'."""
    out, row_seen = [], False
    for c in st.clickables:
        lab = c['label'].split(' | ')[0]
        if SK_ROW.match(lab):
            row_seen = True
        if lab.startswith('Streak on the range'):
            out.append(('card' if row_seen else 'bar', c))
    return out


def _sk_scan(max_steps=8):
    """Scroll the day from the top; every streak line seen ({'bar': [labels], 'card': [labels]}) and the first capture
    holding a card line (with that line)."""
    R.scroll_top()
    seen = {'bar': [], 'card': []}
    first_card = None
    sigs = set()
    for k in range(max_steps):
        st = C.capture(1)
        if st.sig in sigs and k:
            break
        sigs.add(st.sig)
        for where, c in _sk_lines(st):
            seen[where].append(c['label'].split(' | ')[0])
            if where == 'card' and first_card is None and 0.15 * R.screen_h() < c['xy'][1] < 0.8 * R.screen_h():
                first_card = (st, c)
        if first_card is not None and seen['bar']:
            break
        C.swipe_up()
    return seen, first_card


def _sk_open_sheet(st, c, tag, run):
    C.tap(c['xy']); time.sleep(1.5)
    sh = C.capture(1)
    ok = V.has(sh, SK_SHEET) and V.has(sh, 'Streak on the range')
    seen = next((t for t in sh.all_texts if 'cameras show a band below the tops' in t), '')
    V.check(f'streak-{tag}-sheet', ok, (seen or ' ¦ '.join(sh.all_texts[:8]))[:200])
    if ok:
        tour_shot(f'sk-{tag}-sheet', sh, run=run)
        close = next((x for x in sh.clickables if x['label'].split(' | ')[0] == 'Close'), None)
        if close is not None:
            C.tap(close['xy']); time.sleep(1.2)
        else:
            V.back(); time.sleep(1.2)
        V.check(f'streak-{tag}-sheet-closes', not V.has(C.capture(1), SK_SHEET))


def streak_warn():
    """Phil, 17 Dec 2026 (#49): 'Streak on the range · T's number may be high' on today's day card and stop cards, a tap
    opens one short sheet; absent when there is no streak; offline the saved answer shows with its time."""
    run = 'sk'
    j = R.prepare('streak')
    today = (j or {}).get('today')
    days = R.robot_days()
    now = datetime.datetime.now(ZoneInfo((j or {}).get('tz') or 'America/Denver'))
    over = R.robot_today_over(days, today, now.hour * 60 + now.minute) if today else True
    if not today or today not in [d['date'] for d in days] or over:
        V.check('streak-today', None, f'robot trip today {today}: not a trip day or its stops are over (the warning is today only)')
    _sk_set(False)
    try:
        C.launch()
        if R.open_robot() is None:
            return
        if today:
            R.open_day(today, 'streak')
        time.sleep(3)
        seen, _ = _sk_scan()
        V.check('streak-absent-when-false', not seen['bar'] and not seen['card'], json.dumps(seen)[:200])
        R.scroll_top(); tour_shot('sk-today-off', run=run)
        _sk_set(True)
        # the app reads it with the planning poll (every minute); a fresh start reads it at once
        C.launch(); R.open_robot()
        if today:
            R.open_day(today, 'streak-on')
        seen, card = {'bar': [], 'card': []}, None
        for _ in range(4):
            time.sleep(4)
            seen, card = _sk_scan()
            if seen['bar']:
                break
        if over:
            V.check('streak-absent-day-over', not seen['bar'] and not seen['card'], json.dumps(seen)[:200])
            return
        V.check('streak-daybar-line', any(l == SK_LINE for l in seen['bar']), json.dumps(seen['bar'])[:200])
        V.check('streak-card-line', any(l == SK_LINE for l in seen['card']), f"{len(seen['card'])} card lines")
        R.scroll_top()
        st = C.capture(1)
        tour_shot('sk-today-on', st, run=run)
        bar = next((c for w, c in _sk_lines(st) if w == 'bar'), None)
        if bar is not None:
            _sk_open_sheet(st, bar, 'daybar', run)
        seen2, card = _sk_scan()
        if card is not None:
            tour_shot('sk-card-on', card[0], run=run)
            _sk_open_sheet(card[0], card[1], 'card', run)
        else:
            V.check('streak-card-sheet', False, 'no card line on screen to tap')
        # other days carry no warning (today only)
        days_sorted = sorted(d['date'] for d in days)
        later = next((d for d in days_sorted if d > today), None)
        if later and R.open_day(later, 'streak-later') is not None:
            time.sleep(2)
            s3, _ = _sk_scan(6)
            V.check('streak-absent-other-day', not s3['bar'] and not s3['card'], f'{later}: {json.dumps(s3)[:160]}')
        # offline: a fresh start with no signal shows the saved answer with its picture time
        C.adb('shell', 'svc', 'wifi', 'disable'); C.adb('shell', 'svc', 'data', 'disable'); time.sleep(6)
        try:
            C.launch(); R.open_robot()
            R.open_day(today, 'streak-off')
            time.sleep(3)
            s4, _ = _sk_scan(4)
            saved = [l for l in s4['bar'] if l.startswith('Streak on the range (')]
            V.check('streak-offline-saved', bool(saved), json.dumps(s4)[:200])
            R.scroll_top(); tour_shot('sk-offline', run=run)
        finally:
            C.adb('shell', 'svc', 'wifi', 'enable'); C.adb('shell', 'svc', 'data', 'enable'); time.sleep(8)
        # back to no streak: the line goes on the next read
        _sk_set(False)
        C.launch(); R.open_robot(); R.open_day(today, 'streak-gone')
        time.sleep(4)
        s5, _ = _sk_scan()
        V.check('streak-gone-after', not s5['bar'] and not s5['card'], json.dumps(s5)[:200])
    finally:
        _sk_set(None)


# ---- offline sweep (15 Dec 2026, Phil: the Stops page shows no stops with no signal; find what else breaks) ----------
# Find and report only. Every screen Phil uses is read online first (so the phone saves what it saves), then with wifi,
# data and airplane mode off from a fresh start, and compared. CHECK offsw-<phase>-<trip>-<screen>; pictures in e2e_shots
# under '<run id>-offsw'. A FAIL here is a label of what the screen shows offline, not a verdict on the app's design.
SW = {}          # (trip, screen) -> online record
SW_WORDS_LOAD = re.compile(r'loading|getting the|fetching|please wait|downloading', re.I)
SW_WORDS_ERR = re.compile(r'error|failed|could not|couldn.t|can.t load|not loaded|try again|no signal|needs a signal|offline|no connection|network|not available', re.I)
SW_ROW = re.compile(r'^\d{1,2}:\d\d [AP]M ')


def _sw_meaning(texts):
    return {t.strip() for t in texts if len(t.strip()) > 3 and not re.fullmatch(r'[\d:%°\s.,·APM-]+', t.strip())}


def _sw_rec(trip, screen, phase, s, texts=None, items=None, extra=''):
    """Record one screen; offline: compare with the online record and print a CHECK."""
    texts = list(texts if texts is not None else (s.all_texts if s is not None else []))
    labs = [c['label'] for c in (s.clickables if s is not None else [])]
    blob = texts + labs
    load = sorted({t[:50] for t in blob if SW_WORDS_LOAD.search(t)})[:4]
    err = sorted({t[:70] for t in blob if SW_WORDS_ERR.search(t)})[:5]
    bad = [w for w in ('[object Object]', 'undefined', 'NaN') if any(w in t for t in blob)]
    rec = {'texts': _sw_meaning(texts), 'items': items, 'load': load, 'err': err, 'bad': bad, 'extra': extra}
    tag = f'offsw-{phase}-{trip}-{screen}'
    try:
        if s is not None:
            tour_shot(tag, s, run='offsw')
    except Exception as e:
        print(f'INFO {tag} shot: {e!r}', flush=True)
    sample = ' ¦ '.join(t[:40] for t in texts if len(t.strip()) > 3)[:260]
    if phase == 'on':
        SW[(trip, screen)] = rec
        print(f'INFO {tag}: items {items} load {load} err {err} bad {bad} {extra} :: {sample}', flush=True)
        return rec
    on = SW.get((trip, screen))
    why = []
    if on is not None and on['items'] is not None and items is not None and items < on['items']:
        why.append(f'items {items} vs {on["items"]} online')
    if on is None and items == 0:
        why.append('nothing listed')
    if load:
        why.append(f'still loading {load}')
    if bad:
        why.append(f'bad text {bad}')
    ratio = None
    if on is not None and on['texts']:
        ratio = len(on['texts'] & rec['texts']) / len(on['texts'])
        if ratio < 0.5 and on['items'] is None:
            why.append(f'only {ratio:.0%} of the online texts')
    ok = not why
    V.check(tag, ok, ('; '.join(why) + ' | ' if why else '') + f'items {items} (online {on["items"] if on else "-"}), texts kept {ratio if ratio is None else f"{ratio:.0%}"}, '
            f'err {err} {extra} :: {sample}'[:600])
    return rec


def _sw_wait_trip(tries=6):
    p = C.capture(4)
    for _ in range(tries):
        if any(re.match(r'Day \d+, ', c['label']) for c in p.clickables) or any(c['label'].startswith('Trip menu') for c in p.clickables):
            return p
        p = C.capture(3)
    return None


def _sw_open(trip):
    """Fresh app, then the trip's page. Returns the trip page capture or None (and why in the log)."""
    if trip == 'teton':
        return open_live()
    s = V.home()
    if trip == 'yosep':
        if not V.has(s, 'Training trips'):
            V.find_scroll('Training trips', 8)
        else:
            V.tap_text(s, 'Training trips')
        t = C.capture(3)
        if not V.tap_text(t, 'Yosemite Winter 2027 · training') and not V.tap_text(t, 'Yosemite Winter 2027'):
            print('INFO offsw: no Yosemite training row: ' + ' | '.join(t.all_texts)[:300], flush=True); return None
    else:
        name = {'yose': 'Yosemite Winter 2027', 'gt': 'Grand Teton Winter 2026'}[trip]
        if not V.tap_text(s, name) and not V.find_scroll(name, 10):
            print(f'INFO offsw: no {name} row: ' + ' | '.join(C.capture(0.5).all_texts)[:300], flush=True); return None
    p = _sw_wait_trip()
    if p is None:
        print(f'INFO offsw: {trip} page not drawn: ' + ' | '.join(C.capture(0.5).all_texts)[:400], flush=True)
    return p


def _sw_tiles(s):
    return [c for c in s.clickables if re.match(r'Day \d+, ', c['label'])]


def _sw_day(n):
    """Tap the week tile for day n (swiping the tile row). True when tapped."""
    scroll_top(4)
    s = C.capture(1)
    for k in range(8):
        hit = next((c for c in s.clickables if c['label'].startswith(f'Day {n}, ')), None)
        if hit is not None:
            C.tap(hit['xy']); return True
        tl = _sw_tiles(s)
        y = str(tl[0]['xy'][1]) if tl else '560'
        lo = min((int(re.match(r'Day (\d+)', c['label']).group(1)) for c in tl), default=99)
        if n < lo:
            C.adb('shell', 'input', 'swipe', '200', y, '950', y, '300')
        else:
            C.adb('shell', 'input', 'swipe', '950', y, '200', y, '300')
        s = C.capture(0.8)
    return False


def _sw_rows():
    """Every timeline row label of the open day (scrolling down)."""
    rows, last = [], None
    s = C.capture(2)
    for _ in range(7):
        rows += [c['label'].split(' | ')[0][:60] for c in s.clickables if SW_ROW.match(c['label'])]
        if tuple(s.all_texts) == last:
            break
        last = tuple(s.all_texts)
        C.swipe_up(); s = C.capture(1.0)
    seen = list(dict.fromkeys(rows))
    return seen


def _sw_stops_view(trip, phase):
    s = C.capture(1.5)
    tab = None
    for k in range(4):
        tab = next((c for c in s.clickables if c['label'].lower().startswith('stops: all')), None)
        if tab is not None:
            break
        tl = _sw_tiles(s)
        y = str(tl[0]['xy'][1]) if tl else '384'
        C.adb('shell', 'input', 'swipe', '150', y, '1000', y, '300'); s = C.capture(1.0)
    if tab is None:
        _sw_rec(trip, 'stops', phase, s, items=0, extra='NO Stops tab'); return None
    C.tap(tab['xy'])
    v = C.capture(3)
    cards = []
    for k in range(4):   # offline the list may fill in late
        cards = [c for c in v.clickables if c['label'].lower().startswith('stop card:')]
        if cards:
            break
        v = C.capture(3)
    first = v
    try:   # the picture now, before the list is scrolled (else tour_shot finds the screen moved on and saves none)
        tour_shot(f'offsw-{phase}-{trip}-stops-top', v, run='offsw')
    except Exception as e:
        print(f'INFO offsw stops-top shot: {e!r}', flush=True)
    names, last = [], None
    for _ in range(10):
        names += [c['label'].split(' | ')[0][11:50] for c in v.clickables if c['label'].lower().startswith('stop card:')]
        if tuple(v.all_texts) == last:
            break
        last = tuple(v.all_texts)
        C.swipe_up(); v = C.capture(1.0)
    names = list(dict.fromkeys(names))
    _sw_rec(trip, 'stops', phase, first, items=len(names), extra=f'tab "{tab["label"][:40]}" cards: ' + ', '.join(names[:8]))
    return names


def _sw_stop_page(trip, screen, phase, three_d=True):
    """On an open stop page: photos + Find spot pill, the page's texts, Sun & Moon 3D. Leaves the stop page open."""
    t = C.capture(4)
    name = next((x for x in t.all_texts if len(x) > 3), '?')
    pill = None
    if V.tap_text(t, 'Open reference photos'):
        v = C.capture(3)
        pill = next((c['label'] for c in v.clickables if c['label'].split(' | ')[0].startswith(('Find spot', 'Your spot', 'Finding where', 'Needs a signal', 'Spot found'))), 'no pill')
        _sw_rec(trip, screen + '-photo', phase, v, extra=f'pill {pill!r}')
        V.back(); time.sleep(1.5)
        t = C.capture(1.5)
    else:
        pill = 'no reference photo thumbnail'
    seen, _ = V.texts_all(6)
    keys = {k: any(k.lower() in x.lower() for x in seen) for k in ('°', 'SUN & MOON', 'T · ', 'camera', 'Sunrise', 'MAP')}
    _sw_rec(trip, screen, phase, t, texts=seen, extra=f'{name[:40]} keys {[k for k, v in keys.items() if v]} pill {pill!r}')
    if not three_d:
        return
    st = scroll_find('SUN & MOON', 10)
    if st is None:
        _sw_rec(trip, screen + '-3d', phase, C.capture(0.5), extra='no Sun & Moon section'); return
    st = mid_screen(st, 'SUN & MOON')
    V.tap_text(st, '3D', exact=True)
    f0 = scroll_find('Open the 3D view full screen', 6)
    if f0 is not None:
        mid_screen(f0, 'Open the 3D view full screen')
    c = C.capture(2); ok = False; t0 = time.time()
    for _ in range(20):
        if V.has(c, 'Looking '):
            ok = True; break
        c = C.capture(3)
    _sw_rec(trip, screen + '-3d', phase, c, extra=f'3D drawn {ok} after {time.time() - t0:.0f} s; '
            + ' ¦ '.join(x for x in c.all_texts if re.search(r'3D|terrain|saved|Looking|signal|sun', x, re.I))[:200])


def _sw_back_to_trip():
    for _ in range(3):
        s = C.capture(1)
        if any(c['label'].startswith('Trip menu') for c in s.clickables) or _sw_tiles(s):
            return s
        V.back(); time.sleep(1.5)
    return C.capture(1)


def _sw_review_btn(trip, phase):
    """offline fix (15 Dec 2026): yesterday's day bar must keep its Review button offline when it had one online.
    CHECK offsw-<phase>-<trip>-review-btn (online: INFO only; no button online = SKIP: the trip has no past day)."""
    _sw_back_to_trip()
    d0 = datetime.datetime.now(ZoneInfo('America/Denver')) - datetime.timedelta(days=1)
    tile = f"{d0.strftime('%a')} {d0.day}".upper()
    s = C.capture(1); hit = False
    for _ in range(5):
        if V.tap_text(s, tile, exact=True):
            hit = True; break
        C.adb('shell', 'input', 'swipe', '300', '560', '900', '560', '300'); s = C.capture(0.8)
    b = None
    if hit:
        time.sleep(2); scroll_top(5)
        for _ in range(3):
            s = C.capture(2)
            b = next((c for c in s.clickables if c['label'].split(' | ')[0] in ('Review your day', 'Review this day') or c['label'].split(' | ')[0].endswith(' reviewed')), None)
            if b is not None:
                break
        try:
            tour_shot(f'offsw-{phase}-{trip}-pastday', s, run='offsw')
        except Exception as e:
            print(f'INFO offsw pastday shot: {e!r}', flush=True)
    lab = b['label'].split(' | ')[0] if b is not None else None
    key = (trip, 'review-btn')
    if phase == 'on':
        SW[key] = lab
        print(f'INFO offsw-on-{trip}-review-btn: tile {tile} found {hit} button {lab!r}', flush=True)
        return
    on = SW.get(key)
    if not on:
        V.check(f'offsw-{phase}-{trip}-review-btn', None, f'no review button online on {tile} (tile found {hit}): the trip has no past day to review')
        return
    V.check(f'offsw-{phase}-{trip}-review-btn', lab is not None, f'{tile}: online {on!r}, offline {lab!r}')


def _sw_stops_count(trip, phase, names):
    """offline fix (15 Dec 2026): the Stops page lists as many places offline as online. CHECK offsw-<phase>-<trip>-stops-count."""
    n = len(names) if names is not None else 0
    if phase == 'on':
        SW[(trip, 'stops-count')] = n; return
    on = SW.get((trip, 'stops-count'))
    if not on:
        V.check(f'offsw-{phase}-{trip}-stops-count', None, f'no places online ({on})'); return
    V.check(f'offsw-{phase}-{trip}-stops-count', n == on, f'{n} places offline vs {on} online')


def _sw_trip(trip, phase, deep=True):
    p = _sw_open(trip)
    if p is None:
        if phase == 'on':
            print(f'INFO offsw: {trip} did not open online', flush=True)
        else:
            V.check(f'offsw-{phase}-{trip}-opens', False, 'trip page not drawn: ' + ' | '.join(C.capture(0.5).all_texts)[:300])
        return
    tiles = _sw_tiles(p)
    _sw_rec(trip, 'trip', phase, p, items=len(tiles), extra='tiles: ' + ' ; '.join(c['label'][:34] for c in tiles[:4]))
    # header buttons: weather grid, live feeds, trip menu
    for lab, screen in (('Weather grid', 'wgrid'), ('Open the live feeds', 'feeds'), ('Trip menu', 'menu')):
        if not deep:
            break
        try:
            s = _sw_back_to_trip(); scroll_top(3); s = C.capture(1)
            b = next((c for c in s.clickables if c['label'].startswith(lab)), None)
            if b is None:
                _sw_rec(trip, screen, phase, s, items=0, extra=f'no "{lab}" button'); continue
            C.tap(b['xy']); g = C.capture(5)
            if screen == 'wgrid':
                for _ in range(3):
                    if _wg_cells(g) or V.has(g, 'No forecast yet'):
                        break
                    g = C.capture(3)
                _sw_rec(trip, screen, phase, g, items=len(_wg_cells(g)))
            elif screen == 'feeds':
                g = C.capture(4)
                rows = [x for x in g.all_texts if re.search(r'\b(live|frozen|night|offline)\b', x, re.I)]
                _sw_rec(trip, screen, phase, g, items=len(g.clickables), extra=' ¦ '.join(rows[:5])[:200])
                _sw_feeds_saved(trip, phase, g)
            else:
                _sw_rec(trip, screen, phase, g)
                _sw_spend(trip, phase, g)
                if not V.tap_text(g, 'Close the menu') and not V.tap_text(g, 'Close', exact=True):
                    V.back()
                time.sleep(1); continue
            V.back(); time.sleep(1.5)
        except Exception as e:
            print(f'INFO offsw {trip} {screen}: {e!r}', flush=True)
    # Stops page and one stop from it
    try:
        _sw_back_to_trip(); scroll_top(3)
        names = _sw_stops_view(trip, phase)
        _sw_stops_count(trip, phase, names)
        if names and deep:
            scroll_top(6); v = C.capture(1)
            card = next((c for c in v.clickables if c['label'].lower().startswith('stop card:') and 0.25 * R.screen_h() <= c['xy'][1] <= 0.8 * R.screen_h()), None)
            if card is not None:
                C.tap(card['xy']); _sw_stop_page(trip, 'stopA', phase)
            V.back(); time.sleep(1.5)
    except Exception as e:
        print(f'INFO offsw {trip} stops: {e!r}', flush=True)
    # every day tab
    n_days = len(tiles) if tiles else 7
    for n in range(1, min(n_days, 8) + 1):
        try:
            _sw_back_to_trip()
            if not _sw_day(n):
                _sw_rec(trip, f'day{n}', phase, C.capture(0.5), items=0, extra='tile not found'); continue
            d = C.capture(3)
            rows = _sw_rows()
            scroll_top(5)
            _sw_rec(trip, f'day{n}', phase, d, items=len(rows), extra='rows: ' + ' ; '.join(rows[:5]))
            if not deep:
                break
        except Exception as e:
            print(f'INFO offsw {trip} day{n}: {e!r}', flush=True)
    if trip in ('teton', 'yose') and phase in ('on', 'off', 'off2'):
        try:
            _sw_review_btn(trip, phase)
        except Exception as e:
            V.check(f'offsw-{phase}-{trip}-review-btn', False, f'error {e!r}'[:200]) if phase != 'on' else print(f'INFO offsw {trip} review-btn: {e!r}', flush=True)
    if not deep:
        return
    # a stop from today's day (or the first day) + Tell T + day review
    try:
        _sw_back_to_trip()
        today = _o3_today_tile() if trip in ('teton', 'yosep') else _sw_day(1)
        time.sleep(2); scroll_top(5)
        nm = _o3_open_shoot_stop()
        if nm:
            _sw_stop_page(trip, 'stopB', phase, three_d=False)
        else:
            _sw_rec(trip, 'stopB', phase, C.capture(0.5), items=0, extra='no photo stop row on the day')
        _sw_back_to_trip()
        if trip in ('teton', 'yosep'):
            scroll_top(5)
            sh = open_tell_sheet()
            if sh is not None:
                _sw_rec(trip, 'tellt', phase, sh)
                close_tell_sheet()
            else:
                _sw_rec(trip, 'tellt', phase, C.capture(0.5), extra='no Tell T sheet (button missing or sheet did not open)')
            # day review: today's bar, else yesterday's
            _sw_back_to_trip(); got = None
            for tile_shift in (0, -1):
                if tile_shift:
                    d0 = datetime.datetime.now(ZoneInfo('America/Denver')) - datetime.timedelta(days=1)
                    s = C.capture(1)
                    for _ in range(4):
                        if V.tap_text(s, f"{d0.strftime('%a')} {d0.day}".upper(), exact=True): break
                        C.adb('shell', 'input', 'swipe', '300', '560', '900', '560', '300'); s = C.capture(0.8)
                scroll_top(5); s = C.capture(2)
                b = next((c for c in s.clickables if c['label'].split(' | ')[0] in ('Review your day', 'Review this day') or c['label'].split(' | ')[0].endswith(' reviewed')), None)
                if b is not None:
                    C.tap(b['xy']); got = C.capture(4); break
            if got is not None:
                _sw_rec(trip, 'review', phase, got)
                V.back(); time.sleep(1.5)
            else:
                _sw_rec(trip, 'review', phase, C.capture(0.5), extra='no review button today or yesterday')
    except Exception as e:
        print(f'INFO offsw {trip} stopB/tell/review: {e!r}', flush=True)


# ---- offline fixes 3-5 (16 Dec 2026, Phil approved): Feeds keeps a saved copy, Claude spend never loads for ever, a trip
# never opened with signal says why. CHECK offsw-feeds-saved, offsw-spend-not-loading, offsw-unopened-trip-words.
SW_CAMS = {}     # trip -> camera names seen on Feeds online


def _sw_feeds_saved(trip, phase, g):
    # each camera card's name sits just above its 'N km from your nearest stop' line
    tx = list(g.all_texts)
    names = [tx[i - 1] for i, x in enumerate(tx) if i and 'km from your nearest stop' in x]
    if phase == 'on':
        SW_CAMS[trip] = names
        print(f'INFO offsw-on-{trip}-feeds names {names[:6]}', flush=True); return
    if phase != 'off' or trip != 'teton':
        return
    t0 = time.time(); line = None
    for _ in range(10):   # the saved copy shows at once; 'No signal' once the call fails (solverAction gives up after 20 s)
        line = next((x for x in g.all_texts if x.startswith('No signal · showing cameras from')), None)
        if line:
            break
        g = C.capture(3)
    kept = [n for n in SW_CAMS.get(trip, []) if n in g.all_texts]
    try:
        tour_shot('offsw-fix-feeds', g, run='offsw')
    except Exception as e:
        print(f'INFO offsw-fix-feeds shot: {e!r}', flush=True)
    V.check('offsw-feeds-saved', bool(line) and (bool(kept) or not SW_CAMS.get(trip)),
            f'line {line!r} after {time.time() - t0:.0f} s; cameras kept {kept[:4]} of online {SW_CAMS.get(trip, [])[:4]} :: '
            + ' ¦ '.join(x[:40] for x in g.all_texts[:14])[:300])


def _sw_spend(trip, phase, g):
    if phase != 'off' or trip != 'teton':
        if phase == 'on':
            print(f'INFO offsw-on-{trip}-spend: ' + ' ¦ '.join(x for x in g.all_texts if 'Claude' in x)[:160], flush=True)
        return
    t0 = time.time(); line = None
    for _ in range(9):    # a failed call gives up within 15 s
        line = next((x for x in g.all_texts if x.startswith(('Claude this month', 'Claude spend'))), None)
        if line and 'loading' not in line.lower():
            break
        g = C.capture(3)
    try:
        tour_shot('offsw-fix-spend', g, run='offsw')
    except Exception as e:
        print(f'INFO offsw-fix-spend shot: {e!r}', flush=True)
    V.check('offsw-spend-not-loading', bool(line) and 'loading' not in line.lower(), f'{line!r} after {time.time() - t0:.0f} s')


def _sw_unopened():
    """A trip never opened with signal (Grand Teton Winter 2026: never opened in this fresh install; its saved copy is
    also removed when the build lets run-as in). CHECK offsw-unopened-trip-words: the words and a Try again button,
    and Try again brings the words back (still no signal)."""
    gt = 'files/pf_cache/trip_5e247891-d800-4d07-b5e0-8ad748ae2754.json'
    r = (C.adb('shell', 'run-as', V.PKG, 'rm', '-f', gt) or '').strip()
    print(f'INFO offsw unopened: run-as rm -> {r[:120] or "ok"} (a release build refuses run-as; the trip is never opened in this run)', flush=True)
    s = V.home()
    if not V.tap_text(s, 'Grand Teton Winter 2026') and not V.find_scroll('Grand Teton Winter 2026', 10):
        V.check('offsw-unopened-trip-words', False, 'no Grand Teton Winter 2026 row: ' + ' | '.join(C.capture(0.5).all_texts)[:300]); return
    t0 = time.time(); g = C.capture(3); words = None
    for _ in range(15):
        words = next((x for x in g.all_texts if "hasn't been opened with signal" in x), None)
        if words or any(re.match(r'Day \d+, ', c['label']) for c in g.clickables):
            break
        g = C.capture(3)
    btn = next((c for c in g.clickables if c['label'].split(' | ')[0] == 'Try again'), None)
    try:
        tour_shot('offsw-fix-unopened', g, run='offsw')
    except Exception as e:
        print(f'INFO offsw-fix-unopened shot: {e!r}', flush=True)
    again = None
    if btn is not None:
        C.tap(btn['xy']); h = C.capture(2)
        for _ in range(10):
            again = next((x for x in h.all_texts if "hasn't been opened with signal" in x), None)
            if again:
                break
            h = C.capture(3)
    V.check('offsw-unopened-trip-words', bool(words) and btn is not None and bool(again),
            f'words {words!r} after {time.time() - t0:.0f} s, Try again {"found" if btn else "missing"}, after Try again {again is not None} :: '
            + ' ¦ '.join(x[:50] for x in g.all_texts[:10])[:300])


def offline_sweep():
    orig = V.check
    # 1. online warm-up
    s = V.home()
    _sw_rec('all', 'trips', 'on', s)
    for trip in ('teton', 'yose', 'yosep'):
        try:
            _sw_trip(trip, 'on')
        except Exception as e:
            print(f'INFO offsw online {trip}: {e!r}', flush=True)
    # 2. no network, fresh start
    V.net(False)
    try:
        ping = (C.adb('shell', 'ping', '-c', '1', '-W', '2', '8.8.8.8') or '').strip().splitlines()
        orig('offsw-network-off', not any(' 0% packet loss' in l for l in ping), (ping[-1] if ping else 'no answer')[:100])
        s = V.home()
        _sw_rec('all', 'trips', 'off', s)
        for trip in ('teton', 'yose', 'yosep'):
            try:
                _sw_trip(trip, 'off')
            except Exception as e:
                orig(f'offsw-off-{trip}', False, f'error {e!r}'[:200])
        # 3. second fresh start after a force-stop
        C.adb('shell', 'am', 'force-stop', V.PKG); time.sleep(3)
        s = V.home()
        _sw_rec('all', 'trips', 'off2', s)
        for trip in ('teton', 'yose'):
            try:
                _sw_trip(trip, 'off2', deep=False)
            except Exception as e:
                orig(f'offsw-off2-{trip}', False, f'error {e!r}'[:200])
        # 4. a trip never opened online
        try:
            _sw_unopened()
        except Exception as e:
            orig('offsw-unopened-trip-words', False, f'error {e!r}'[:200])
        try:
            _sw_trip('gt', 'cold', deep=False)
        except Exception as e:
            orig('offsw-cold-gt', False, f'error {e!r}'[:200])
        orig('offsw-alive', C.app_alive())
    finally:
        V.net(True)
        C.adb('shell', 'svc', 'wifi', 'enable'); C.adb('shell', 'svc', 'data', 'enable'); time.sleep(5)
        ping = (C.adb('shell', 'ping', '-c', '1', '-W', '3', '8.8.8.8') or '').strip().splitlines()
        print('INFO offsw network back: ' + (ping[-1] if ping else 'no answer')[:100], flush=True)


def borrowed_temp():
    """#65 (24 Dec 2026): a place T adds to a day you have no row of it borrows a stop's temperature. When that reading is
    not for the page's time (more than 50 min away), the card prints the reading's own time beside it ("at 12:00 PM").
    Read-only on the real trip's first day (your rows: the airport and the Lodge)."""
    if _sw_open('gt') is None:
        V.check('borrowed-temp', None, 'trip page not open'); return
    if not _sw_day(1):
        V.check('borrowed-temp', None, 'no Day 1 tile'); return
    st, added = C.capture(4), None
    for _ in range(12):
        added = next((t for t in st.all_texts if 'T adds this' in t), None)
        if added is not None:
            break
        C.adb('shell', 'input', 'swipe', '540', '1500', '540', '900', '500'); st = C.capture(1.2)
    if added is None:
        V.check('borrowed-temp', None, 'no T-added card on day 1: ' + ' | '.join(st.all_texts)[:200]); return
    if not V.tap_text(mid_screen(st, added), added):
        V.check('borrowed-temp', False, 'tap failed: ' + added[:60]); return
    C.capture(5)
    seen, last = V.texts_all(3)
    tour_shot('borrowed-temp', last, run='ba')
    norm = lambda t: re.sub(r'[\u00a0\u202f]', ' ', t)
    seen = [norm(t) for t in seen]
    T12 = r'(\d{1,2}:\d\d ?[AP]M)'
    foot = next((m for t in seen for m in [re.search(r"Numbers: (.+?)'s forecast, " + T12, t)] if m), None)
    wx = next((m for t in seen for m in [re.match(r'Weather at ' + T12 + r': (-?\d+)°F( at ' + T12 + r')?', t)] if m), None)
    print(f"INFO borrowed-temp: card {added[:50]!r}; weather {wx.group(0) if wx else None!r}; foot {foot.group(0) if foot else None!r}", flush=True)
    if wx is None or foot is None:
        V.check('borrowed-temp', None, f"no borrowed numbers on this page (weather {bool(wx)}, foot {bool(foot)}): " + ' | '.join(t for t in seen if '°F' in t or 'Numbers' in t)[:200])
    else:
        page, lender, shown = pf_min(wx.group(1)), pf_min(foot.group(2)), wx.group(4)
        far = page is not None and lender is not None and abs(page - lender) > 50
        ok = (shown is not None and pf_min(shown) == lender) if far else shown is None
        V.check('borrowed-temp', ok, f"page {wx.group(1)}, numbers from {foot.group(1)[:30]} {foot.group(2)}: temperature {wx.group(2)}°F" + (f" at {shown}" if shown else ' with no time of its own')
                + ('; wanted its own time beside it' if far and not ok else '; wanted no second time' if not far and not ok else ''))
    V.back()


def main():
    sections = R.SECTIONS + (trip_order, find_spot, sun_3d, overhead_walk, stops_page, today_auto_open, side_by_side_card, plan_check_card, replan_now_card, ghost_accept, plans_tab, tell_t, tell_t_setup, faroes_3d, emily_3d, yose_3d, offline_3d, jenny_3d, offline_jenny, option3_shots, option3_checks, weather_grid, offline_o3, sense_tour, sense_tour_deep, sense_tour_deep2, sense_proof, day_review, bug_hunt2, day_ttag, day_fold, offline_sweep, streak_warn, snow_look, offline_snow_look, yose3d_real, offline_yose3d_real, yose3d_copy, offline_yose3d_copy, borrowed_temp)
    # E2E_ONLY = comma list of section names: the workflow runs the sections on several emulators at once (16 Nov 2026)
    only = [x.strip() for x in os.environ.get('E2E_ONLY', '').split(',') if x.strip()]
    if only:
        sections = tuple(st for st in sections if st.__name__ in only)
        print('INFO sections this emulator: ' + ', '.join(st.__name__ for st in sections), flush=True)
    for st in sections:
        # Every section starts on a fresh app (16 Nov 2026): one software-graphics freeze in 3D used to leave the app hung
        # and fail every later section with 'no Training trips row'. offline_3d makes its own fresh start.
        if st not in (offline_3d, offline_jenny, offline_sweep, offline_snow_look, offline_yose3d_real, offline_yose3d_copy):
            try:
                C.launch()
            except Exception as e:
                print(f'INFO relaunch before {st.__name__} failed: {e!r}', flush=True)
        try:
            st()
        except Exception as e:
            V.check(st.__name__, False, f'error {e!r}')
        if C.check_crash(st.__name__):
            V.check(st.__name__ + '-crash', False, 'app died')
    print('SUMMARY ' + ' '.join(f'{n}={t}' for n, t, _ in V.results), flush=True)


if __name__ == '__main__':
    main()
