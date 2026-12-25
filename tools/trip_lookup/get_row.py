#!/usr/bin/env python3
"""Saves this morning's storm watch output (the row the watcher logs in app_logs) as a file for fly_dates.py.

  python3 get_row.py OUT.json [--wait MINUTES]
Prints one JSON line: {"found": true, "read": date, "verdict": ...} or {"found": false, "why": ...}.
With --wait it asks again every 5 minutes until the row is there (the morning watch can take a while). Read-only."""
import sys, os, json, time, datetime as dt
a = sys.argv[1:]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'yose_storm'))
def main():
    if not a or a[0].startswith('-'): print(__doc__); sys.exit(1)
    wait = float(a[a.index('--wait') + 1]) if '--wait' in a else 0
    import watch                                              # the watcher's own SQL helper (Management API; the network adds the token)
    end = time.time() + wait * 60; why = ''
    while True:
        today = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).date()       # the watcher's own day
        try:
            r = watch.sql(f"select data from app_logs where message like 'yose_storm_watch3:%' and data->>'read' = '{today}' order by created_at desc limit 1")
            if r:
                d = r[0]['data']; d = json.loads(d) if isinstance(d, str) else d
                json.dump(d, open(a[0], 'w'))
                print(json.dumps(dict(found=True, read=d.get('read'), verdict=d.get('verdict')))); return
            why = f'no morning row for {today} yet'
        except Exception as e:
            why = f'the log could not be read: {type(e).__name__}: {str(e)[:80]}'
        if time.time() >= end: break
        time.sleep(300)
    print(json.dumps(dict(found=False, why=why)))
main()
