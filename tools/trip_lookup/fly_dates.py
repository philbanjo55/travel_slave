#!/usr/bin/env python3
"""Does this morning's storm watch call for the trip lookups, and for which dates?

Reads the watcher's output (the JSON it logs in app_logs each morning) and asks the storm watch's OWN message builder
(tools/yose_storm/message.py, unchanged) what kind of message Phil got. Lookups are wanted only for a fly call
('fly') and for the late option to fly today ('late_fly_today'). Prints one JSON object:
  {"lookups": true|false, "kind": ..., "why": ..., "out": date, "home": date, "room_in": date, "room_out": date,
   "first_night_outside": bool, "clear_morning": date, "storm_starts": date}
Dates: out = the day to fly; home = the first day to fly home; room_in / room_out = valley room check-in / check-out.

  python3 fly_dates.py OUT.json [--away YYYY-MM-DD YYYY-MM-DD] [--rows ROWS.json]
  python3 fly_dates.py --test-dates          (practice run: made-up dates, fly tomorrow)
It changes nothing and decides nothing about the storm: it only repeats the dates of the message already sent."""
import sys, os, json, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'yose_storm'))
DAY = dt.timedelta(days=1)
D = dt.date.fromisoformat

def decide(out, rows=(), away=None, park='unread'):
    import message as M
    try: m = M.build(out, list(rows), park, '', away)
    except Exception as e: return dict(lookups=False, kind='error', why='the message builder failed: %s' % str(e)[:100])
    kind = m.get('kind'); W = (out.get('best') or {}).get('why') or {}
    r = dict(lookups=False, kind=kind, why='', subject=m.get('subject'))
    if kind not in ('fly', 'late_fly_today'):
        r['why'] = 'no fly call today (message kind: %s)' % kind; return r
    need = ('fly_home_from', 'stay_through') + (('fly_on',) if kind == 'fly' else ())
    if any(not W.get(k) for k in need):
        r['why'] = 'a fly message, but its dates are missing from the watcher output'; return r
    today = D(out['read'])
    fly = D(W['fly_on']) if kind == 'fly' else today
    home = D(W['fly_home_from']); stay = D(W['stay_through'])
    room_in = fly if kind == 'fly' else today + DAY
    if not (fly < home and room_in <= stay):
        r['why'] = 'a fly message, but its dates do not make a trip'; return r
    r.update(lookups=True, why='fly call' if kind == 'fly' else 'late option to fly today', out=str(fly), home=str(home),
             room_in=str(room_in), room_out=str(stay + DAY), first_night_outside=(kind != 'fly'),
             clear_morning=W.get('clear_day_most_likely'), storm_starts=W.get('storm_starts'))
    return r

def main():
    a = sys.argv[1:]
    if a and a[0] == '--test-dates':          # a practice run: made-up dates (fly tomorrow, home five days later), no forecast read
        t0 = dt.date.today() + DAY
        print(json.dumps(dict(lookups=True, kind='fly', why='TEST: made-up dates, not a storm call', out=str(t0), home=str(t0 + 5 * DAY), room_in=str(t0),
                              room_out=str(t0 + 5 * DAY), first_night_outside=False, clear_morning=str(t0 + 4 * DAY), storm_starts=str(t0 + DAY), test=True), indent=1)); return
    if not a or a[0].startswith('-'): print(__doc__); sys.exit(1)
    try:
        import message as M
        out = M.load_out(a[0])
        opt = lambda k, n=1: (a[a.index(k) + 1: a.index(k) + 1 + n] if k in a else None)
        aw = opt('--away', 2); away = (D(aw[0]), D(aw[1])) if aw and len(aw) == 2 else None
        if '--rows' in a: rows = json.load(open(opt('--rows')[0]))
        else:
            import watch
            rows = watch.sql("select data->>'read' as read, data->>'verdict' as verdict, data->'long_spell'->>'fires' as long_spell_fires, data->>'nbm_own_fly_tomorrow' as nbm_own_fly_tomorrow, "
                             "data->>'reread_advised' as half, data->'best'->'why' as why from app_logs where message like 'yose_storm_watch3:%' "
                             f"and data->>'read' < '{out['read']}' order by created_at desc limit 24")
            for r in rows:
                if isinstance(r.get('why'), str): r['why'] = json.loads(r['why'])
            seen = set(); rows = [r for r in rows if not (r['read'] in seen or seen.add(r['read']))]
        res = decide(out, rows, away)
    except Exception as e:
        res = dict(lookups=False, kind='error', why='could not decide: %s: %s' % (type(e).__name__, str(e)[:120]))
    print(json.dumps(res, indent=1))

if __name__ == '__main__':
    main()
