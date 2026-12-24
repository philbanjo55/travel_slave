#!/usr/bin/env python3
"""Tap-through crawler for the Philm+Frame TEST app on an Android emulator.

Read-only test: the build it drives has e2e/fetchGuard.ts, which blocks every
Supabase write. On top of that, buttons whose label looks like a write
(delete, save, tick, plan again ...) are never tapped; they are listed instead.

For every screen it reaches it saves a screenshot and the view tree, taps each
button top to bottom (scrolling down the screen), and records what happened:
new screen, change in place, dialog, left the app, crash, or no visible change.
Output: out/report.json, out/shots/*.png, out/xml/*.xml.
"""
import hashlib, json, os, re, subprocess, sys, time
import xml.etree.ElementTree as ET

PKG = os.environ.get('APP_PKG', 'com.philmframe.app.test')
OUT = os.environ.get('OUT', 'out')
TOTAL_MIN = float(os.environ.get('CRAWL_MINUTES', '110'))
MAX_DEPTH = int(os.environ.get('MAX_DEPTH', '5'))
MAX_SCROLLS = int(os.environ.get('MAX_SCROLLS', '6'))
MAX_TAPS_PER_SCREEN = int(os.environ.get('MAX_TAPS', '40'))
# On the trip list, only open trips whose row mentions one of these.
ROOT_FOCUS = [w.strip().lower() for w in os.environ.get('ROOT_FOCUS', 'faroes,teton,test').split(',') if w.strip()]

DENY = re.compile(
    r'\b(delete|remove|archive|unarchive|restore|save|saved|apply|confirm|nailed|missed it|go back for better|'
    r'plan again|replan|re-plan|upload|import|add photo|add photos|choose photo|take photo|camera roll|'
    r'migrate|label|tick|untick|done|mark|reset|clear|send|publish|use this|set as|link|unlink|'
    r'accept|accept all|plan \d+ days?|plan this day|plan day|enable nightly|disable nightly|nightly brief|recalculate|calculate drive|pull weather|refresh weather)\b', re.I)

os.makedirs(f'{OUT}/shots', exist_ok=True)
os.makedirs(f'{OUT}/xml', exist_ok=True)
START = time.time()
DEADLINE = START + TOTAL_MIN * 60
report = {'screens': [], 'events': [], 'skipped': [], 'crashes': []}
visited = set()
shot_n = [0]


def log(*a):
    print(f'[{time.time() - START:7.1f}s]', *a, flush=True)


def adb(*args, timeout=30, binary=False):
    r = subprocess.run(['adb', *args], capture_output=True, timeout=timeout)
    return r.stdout if binary else r.stdout.decode('utf-8', 'replace')


def focus_pkg():
    out = adb('shell', 'dumpsys', 'window')
    m = re.search(r'mCurrentFocus=Window\{[^ ]+ [^ ]+ ([^/ }]+)', out)
    return m.group(1) if m else ''


def app_alive():
    return adb('shell', 'pidof', PKG).strip() != ''


def dump():
    for _ in range(6):
        adb('shell', 'rm', '-f', '/sdcard/w.xml')
        out = adb('shell', 'uiautomator', 'dump', '/sdcard/w.xml', timeout=40)
        if 'dumped' in out:
            raw = adb('exec-out', 'cat', '/sdcard/w.xml', binary=True)
            try:
                return ET.fromstring(raw)
            except ET.ParseError:
                pass
        time.sleep(1.5)
    return None


def bounds(n):
    m = re.findall(r'\d+', n.get('bounds', '[0,0][0,0]'))
    x1, y1, x2, y2 = map(int, m)
    return x1, y1, x2, y2


def texts(node):
    out = []
    for n in node.iter():
        t = (n.get('text') or n.get('content-desc') or '').strip()
        if t:
            out.append(t)
    return out


def norm(t):
    return re.sub(r'\d+', '#', t)


class State:
    def __init__(self, root):
        self.root = root
        app_nodes = [n for n in root.iter('node') if n.get('package') == PKG] if root is not None else []
        self.all_texts = [t for n in app_nodes for t in [(n.get('text') or n.get('content-desc') or '').strip()] if t]
        self.textset = set(norm(t) for t in self.all_texts)
        self.sig = hashlib.sha1('\n'.join(sorted(self.textset)).encode()).hexdigest()[:12]
        self.dialog = any((n.get('resource-id') or '').startswith('android:id/') and
                          (n.get('resource-id') or '').endswith(('alertTitle', 'message', 'button1'))
                          for n in app_nodes)
        self.clickables = []
        self.inputs = []
        for n in app_nodes:
            cls = n.get('class', '')
            x1, y1, x2, y2 = bounds(n)
            if x2 - x1 < 8 or y2 - y1 < 8:
                continue
            if 'EditText' in cls:
                self.inputs.append({'label': (n.get('text') or n.get('hint') or '').strip()[:60],
                                    'xy': ((x1 + x2) // 2, (y1 + y2) // 2)})
            elif n.get('clickable') == 'true' and n.get('enabled') == 'true':
                lab = ' | '.join(texts(n))[:90] or n.get('resource-id') or f'<unlabelled {cls.split(".")[-1]}>'
                # 'full' = the label uncut (24 Dec 2026: ", the day you opened" sat past the 90th character)
                self.clickables.append({'label': lab, 'full': ' | '.join(texts(n)) or lab, 'xy': ((x1 + x2) // 2, (y1 + y2) // 2), 'y': y1})
        self.clickables.sort(key=lambda c: (c['y'], c['xy'][0]))


def similarity(a, b):
    if not a.textset and not b.textset:
        return 1.0
    return len(a.textset & b.textset) / max(1, len(a.textset | b.textset))


def screenshot(tag):
    shot_n[0] += 1
    name = f'{shot_n[0]:04d}_{re.sub(r"[^A-Za-z0-9]+", "-", tag)[:50]}'
    png = adb('exec-out', 'screencap', '-p', binary=True)
    with open(f'{OUT}/shots/{name}.png', 'wb') as f:
        f.write(png)
    return name


def save_xml(name, root):
    if root is not None:
        ET.ElementTree(root).write(f'{OUT}/xml/{name}.xml', encoding='utf-8')


def capture(settle=2.0):
    time.sleep(settle)
    root = dump()
    if root is not None and any("isn't responding" in (n.get('text') or '') for n in root.iter('node')):
        dismiss_system_dialogs()
        root = dump()
    return State(root)


_ANR_DUMPED = [0]
_OURS_SINCE = [None]


def anr_report():
    """13 Nov 2026: our app stopped answering on the emulator. The first four times, print why: the system's ANR reason,
    what is using the CPU, and OUR app's main-thread stack (14 Nov 2026: the newest /data/anr file was system_server's own,
    so now the app is asked for a fresh stack with kill -3 and that file is read)."""
    if _ANR_DUMPED[0] >= 4:
        return
    _ANR_DUMPED[0] += 1
    try:
        lines = adb('logcat', '-d', '-t', '8000', timeout=90).splitlines()
        hits = [i for i, l in enumerate(lines) if 'ANR in' in l]
        for i in hits[-2:]:
            for l in lines[i:i + 4]:
                print('ANRLOG ' + l[:260], flush=True)
        adb('root', timeout=30); time.sleep(3)
        for l in adb('shell', 'top -b -n 1 -m 12', timeout=30).splitlines()[:20]:
            print('ANRTOP ' + l[:200], flush=True)
        mem = adb('shell', f'dumpsys meminfo {PKG} | grep -E "TOTAL|Native Heap|Java Heap"', timeout=30)
        for l in mem.splitlines()[:6]:
            print('ANRMEM ' + l[:200], flush=True)
        pid = adb('shell', f'pidof {PKG}', timeout=20).strip().split()
        if not pid:
            print('ANRSTACK app not running', flush=True)
            return
        before = set(adb('shell', 'ls /data/anr', timeout=30).split())
        adb('shell', f'kill -3 {pid[0]}', timeout=20); time.sleep(6)
        names = adb('shell', 'ls -t /data/anr', timeout=30).split()
        fresh = [n for n in names if n not in before] or names
        txt = adb('shell', f'cat /data/anr/{fresh[0]}', timeout=60) if fresh else ''
        if f'pid {pid[0]}' not in txt[:400]:
            print(f'ANRSTACK newest trace is not pid {pid[0]}: ' + txt[:160].replace(chr(10), ' '), flush=True)
        m = re.search(r'"main" prio=.*?(?:\n\n|$)', txt, re.S)
        for l in (m.group(0) if m else txt[:4000]).splitlines()[:70]:
            print('ANRSTACK ' + l[:260], flush=True)
        for name in ('mqt_js', 'mqt_native', 'RenderThread'):
            m = re.search(r'"' + name + r'[^"]*" .*?(?:\n\n|$)', txt, re.S)
            for l in (m.group(0).splitlines()[:25] if m else []):
                print('ANRSTACK ' + l[:260], flush=True)
    except Exception as e:
        print('ANRSTACK could not read: ' + str(e)[:200], flush=True)


def dismiss_system_dialogs():
    """Close an emulator 'X isn't responding' box. Our own app: press Wait (13 Nov 2026: pressing Close app killed the app
    mid-test and the run read a slow moment on the emulator's software graphics as a crash; a real crash still shows as one).
    Any other app (the launcher / System UI often hang on CI): press Close app, since Wait left that box up for the whole run
    (13 Nov 2026, two runs lost)."""
    for _ in range(3):
        root = dump()
        if root is None:
            return
        title = ''
        for n in root.iter('node'):
            t = (n.get('text') or '').strip()
            if "isn't responding" in t:
                title = t
        ours = 'Philm' in title or 'philmframe' in title.lower()
        if not title:
            _OURS_SINCE[0] = None
        want = 'Wait' if ours else 'Close app'
        if ours:
            anr_report()
            if _OURS_SINCE[0] is None:
                _OURS_SINCE[0] = time.time()
            elif time.time() - _OURS_SINCE[0] > 300:
                # 14 Nov 2026: one run pressed Wait 309 times over 70 min; after 5 min it is a hang, not a slow moment
                print(f'HUNG our app has not answered for {int(time.time() - _OURS_SINCE[0])} s: Close app', flush=True)
                want = 'Close app'
                _OURS_SINCE[0] = None
        hit = None
        for n in root.iter('node'):
            t = (n.get('text') or '').strip()
            if n.get('package') == 'android' and t in ('Close app', 'Wait', 'OK', 'Close'):
                if hit is None or t == want:
                    hit = n
                if t == want:
                    break
        if hit is None:
            return
        x1, y1, x2, y2 = bounds(hit)
        log('  dismissed system dialog:', hit.get('text'), '|', title or '(no title)')
        tap(((x1 + x2) // 2, (y1 + y2) // 2))
        time.sleep(2)


def our_hang_showing():
    """Our app's "isn't responding" box is on screen now (nothing is pressed)."""
    root = dump()
    return root is not None and any("isn't responding" in (n.get('text') or '') and ('Philm' in (n.get('text') or ''))
                                    for n in root.iter('node'))


def app_hung():
    """Does our app answer? A key it ignores harmlessly, then 7 s for Android to call it 'isn't responding'. A box that was
    just closed with Wait comes back this way when the app is still stuck."""
    if our_hang_showing():
        return True
    adb('shell', 'input', 'keyevent', 'KEYCODE_DPAD_UP')
    time.sleep(7)
    return our_hang_showing()


def restart_android():
    """The emulator's software graphics can wedge after the 3D web view (run 2 of 1 Dec 2026: from the first 'isn't
    responding', every fresh start of the app answered 'isn't responding' too, for the rest of the job, so the tours lost
    every screen after it). A restart of Android's framework (not the emulator) drops every graphics client."""
    log('HUNG a fresh start of our app does not answer either: restarting the Android framework')
    try:
        adb('root', timeout=30); time.sleep(3)
        adb('shell', 'stop', timeout=60); time.sleep(4)
        adb('shell', 'start', timeout=60)
        t0 = time.time()
        while time.time() - t0 < 240:
            time.sleep(6)
            if 'package:' in adb('shell', 'pm', 'path', PKG, timeout=20) and 'mCurrentFocus' in adb('shell', 'dumpsys', 'window', timeout=20):
                break
        time.sleep(20)
        adb('shell', 'input', 'keyevent', '82')
        log(f'HUNG framework back after {int(time.time() - t0)} s')
    except Exception as e:
        log('HUNG framework restart failed:', repr(e)[:200])


def _start():
    adb('shell', 'am', 'force-stop', PKG)
    adb('shell', 'am', 'start', '-W', '-n', f'{PKG}/.MainActivity')
    time.sleep(12)
    # A wedged app shows its box only once it misses an input: send a harmless key (focus moves, nothing is pressed).
    adb('shell', 'input', 'keyevent', 'KEYCODE_DPAD_UP')
    time.sleep(7)
    if our_hang_showing():
        return False
    dismiss_system_dialogs()
    if focus_pkg() != PKG:
        adb('shell', 'monkey', '-p', PKG, '-c', 'android.intent.category.LAUNCHER', '1')
        time.sleep(8)
        if our_hang_showing():
            return False
        dismiss_system_dialogs()
    return True


def launch():
    dismiss_system_dialogs()
    # A fresh start that answers "isn't responding" at once is not a slow moment: try once more after a pause, then
    # restart the framework, then start again.
    for k in range(3):
        if _start():
            break
        log(f'HUNG our app did not answer right after a fresh start (try {k + 1})')
        if k == 0:
            time.sleep(20)
        elif k == 1:
            restart_android()
    dismiss_system_dialogs()
    return capture(2)


def swipe_up():
    adb('shell', 'input', 'swipe', '540', '1700', '540', '750', '450')


def tap(xy):
    adb('shell', 'input', 'tap', str(xy[0]), str(xy[1]))


def find_and_tap(label, scrolls):
    for _ in range(scrolls):
        swipe_up()
        time.sleep(0.8)
    s = capture(1.0)
    for c in s.clickables:
        if c['label'] == label:
            tap(c['xy'])
            return True
    return False


def replay(path):
    """Relaunch and redo the taps that led to the screen. Returns its State."""
    log('  replay', [p[1][:30] for p in path])
    s = launch()
    for scrolls, label in path:
        if not find_and_tap(label, scrolls):
            log('  replay failed at', label)
            return None
        s = capture(2.5)
    return s


def restore(before, path, scrolls):
    """Get back to `before` (same screen, same scroll)."""
    for _ in range(2):
        adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
        s = capture(1.5)
        if focus_pkg() == PKG and similarity(s, before) > 0.6:
            return s
        if focus_pkg() != PKG:
            break
    s = replay(path)
    if s is None:
        return None
    for _ in range(scrolls):
        swipe_up()
        time.sleep(0.8)
    return capture(1.0)


def check_crash(where):
    if not app_alive():
        log('  CRASH after', where)
        crash = adb('logcat', '-d', '-b', 'crash', timeout=60)[-6000:]
        js = adb('logcat', '-d', '-s', 'ReactNativeJS:E', 'ReactNative:E', 'AndroidRuntime:E', timeout=60)[-6000:]
        report['crashes'].append({'after': where, 'crash_log': crash, 'js_log': js})
        adb('logcat', '-c')
        return True
    return False


def explore(path, depth, deadline, came_from):
    if time.time() > min(deadline, DEADLINE):
        return
    s = capture(1.0)
    if s.sig in visited:
        return
    visited.add(s.sig)
    name = screenshot('screen-' + (came_from or 'start'))
    save_xml(name, s.root)
    entry = {'shot': name, 'depth': depth, 'path': [p[1] for p in path], 'texts': s.all_texts[:80],
             'inputs': [i['label'] for i in s.inputs], 'taps': []}
    report['screens'].append(entry)
    log(f'SCREEN d{depth} {name} ({len(s.clickables)} buttons)')

    # Type into inputs (calculators etc.). Writes are blocked by the guard.
    for inp in s.inputs[:4]:
        tap(inp['xy']); time.sleep(0.5)
        adb('shell', 'input', 'text', '12')
        adb('shell', 'input', 'keyevent', 'KEYCODE_ENTER')
        t = capture(1.5)
        n2 = screenshot(f'typed-{inp["label"] or "field"}')
        entry['taps'].append({'label': f'[typed 12 into] {inp["label"]}', 'result': 'typed', 'shot': n2,
                              'new_texts': sorted(set(t.all_texts) - set(s.all_texts))[:20]})
        adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')  # hide keyboard
        time.sleep(0.5)
    if s.inputs:
        s = restore(s, path, 0) or s

    tapped = set()
    taps = 0
    for scrolls in range(MAX_SCROLLS + 1):
        if scrolls:
            prev = s
            swipe_up()
            s = capture(1.0)
            if s.sig == prev.sig:
                break
        todo = [c for c in s.clickables if c['label'] not in tapped]
        for c in todo:
            now = time.time()
            if now > min(deadline, DEADLINE) or taps >= MAX_TAPS_PER_SCREEN:
                return
            tapped.add(c['label'])
            lab = c['label']
            if DENY.search(lab):
                report['skipped'].append({'screen': name, 'label': lab})
                continue
            if depth == 0 and ('—' in lab or ' - ' in lab) and not any(k in lab.lower() for k in ROOT_FOCUS):
                report['skipped'].append({'screen': name, 'label': lab, 'why': 'trip not in focus'})
                continue
            taps += 1
            before = s
            tap(c['xy'])
            after = capture(2.5)
            pkg = focus_pkg()
            rec = {'label': lab, 'scroll': scrolls}
            if check_crash(f'{name} > {lab}'):
                rec['result'] = 'CRASH'
                entry['taps'].append(rec)
                s = replay(path) or launch()
                for _ in range(scrolls):
                    swipe_up(); time.sleep(0.8)
                s = capture(1.0)
                continue
            if pkg != PKG:
                rec['result'] = f'left app -> {pkg}'
                rec['shot'] = screenshot(f'left-{lab}')
                entry['taps'].append(rec)
                s = restore(before, path, scrolls) or before
                continue
            if after.sig == before.sig:
                rec['result'] = 'no visible change'
                entry['taps'].append(rec)
                continue
            if after.dialog:
                rec['result'] = 'dialog'
                rec['dialog'] = after.all_texts[:20]
                rec['shot'] = screenshot(f'dialog-{lab}')
                entry['taps'].append(rec)
                adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
                s = capture(1.0)
                if similarity(s, before) < 0.6:
                    s = restore(before, path, scrolls) or before
                continue
            sim = similarity(after, before)
            rec['result'] = 'changed in place' if sim > 0.5 else 'new screen'
            rec['similarity'] = round(sim, 2)
            rec['new_texts'] = sorted(set(after.all_texts) - set(before.all_texts))[:25]
            entry['taps'].append(rec)
            left = max(1, len([x for x in s.clickables if x['label'] not in tapped]) + 1)
            child_deadline = time.time() + (min(deadline, DEADLINE) - time.time()) / left
            if depth < MAX_DEPTH and after.sig not in visited:
                explore(path + [(scrolls, lab)], depth + 1, child_deadline, lab)
            s = restore(before, path, scrolls)
            if s is None:
                log('  could not get back; stopping this screen')
                return


def main():
    adb('logcat', '-c')
    s = launch()
    if focus_pkg() != PKG:
        log('app did not open; focus is', focus_pkg())
    if check_crash('launch'):
        s = launch()
    try:
        explore([], 0, DEADLINE, None)
    finally:
        report['elapsed_min'] = round((time.time() - START) / 60, 1)
        report['screens_seen'] = len(report['screens'])
        with open(f'{OUT}/report.json', 'w') as f:
            json.dump(report, f, indent=1, ensure_ascii=False)
        log('done', report['screens_seen'], 'screens,', len(report['crashes']), 'crashes')


if __name__ == '__main__':
    main()
