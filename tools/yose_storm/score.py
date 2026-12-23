#!/usr/bin/env python3
"""Storm watch scoreboard (backlog Y52): the watcher's logged calls against what the valley cameras saw.
  STORM_Q=<sql helper> python3 score.py [from-date] [--md out.md]
Reads SQL function yose_storm_scoreboard (migration 20261223200000). The cameras give 'clear' and 'snow in the picture';
inches come later from the station record (it runs about two months behind)."""
import sys, os, json, subprocess, urllib.request
def sql(q):
    s = os.environ.get('STORM_Q')
    if s: return json.loads(subprocess.run([s, q], capture_output=True, text=True, timeout=120).stdout)
    req = urllib.request.Request('https://api.supabase.com/v1/projects/ohshrzlvvxyovcjmdajc/database/query', data=json.dumps({'query': q}).encode(),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('SUPABASE_ACCESS_TOKEN', 'sbp_' + '0' * 40)})
    return json.load(urllib.request.urlopen(req, timeout=90))
a = [x for x in sys.argv[1:] if not x.startswith('--')]
frm = a[0] if a and a[0][:2] == '20' else '2026-12-01'
s = sql(f"select yose_storm_scoreboard('{frm}') as s")[0]['s']
L = [f"Storm watch scoreboard from {frm}", '', f"Mornings read: {s['watch_days']}. Levels: {s['verdicts']}", '']
calls = s['calls'] or []
L.append('Calls (heads-up or stronger) and what the cameras saw on the day aimed at and the next:')
if not calls: L.append('  none yet')
for c in calls:
    cam = ', '.join(f"{x['day']}: cliffs in {int(float(x['clear_share']) * 100)}% of pictures, snow noted in {int(float(x['snow_share']) * 100)}%" for x in (c['cameras_on_the_clear_day_and_next'] or [])) or 'not on camera yet'
    L.append(f"  {c['read_day']} {c['verdict']} (clear day {c['clear_day']}{', fly ' + c['fly_on'] if c.get('fly_on') else ''}): {cam}. Prize-like day seen: {'yes' if c['prize_like_day_seen'] else 'no / not yet'}")
L.append(''); L.append('Clear days with snow right after a storm, on camera, and whether the watcher had called them:')
pz = s['prize_like_days_on_camera'] or []
if not pz: L.append('  none')
for p in pz:
    cb = p['called_before']
    L.append(f"  {p['day']}: " + ('called: ' + ', '.join(f"{x['read']} {x['verdict']}" for x in cb) if cb else 'no call logged before it'))
L.append(''); L.append('Camera days (9 AM - 3 PM, four valley cameras): day, pictures, cliffs visible, snow noted')
for c in s['camera_days'] or []:
    L.append(f"  {c['day']}  {c['frames']:3}  {int(float(c['clear_share']) * 100):3}%  {int(float(c['snow_share']) * 100):3}%  {'clear' if c['clear'] else 'stormy' if c['stormy'] else 'mixed'}{' + snow' if c['snow'] else ''}")
txt = '\n'.join(L); print(txt)
if '--md' in sys.argv: open(sys.argv[sys.argv.index('--md') + 1], 'w').write('```\n' + txt + '\n```\n')
