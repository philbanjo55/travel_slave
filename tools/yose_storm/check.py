#!/usr/bin/env python3
"""Yosemite storm watch (Phil, 22 Dec 2026: "we need a storm watch or something").

Looks for a snow storm on the Yosemite Valley floor worth chasing, and prints one JSON object + a plain verdict line.
  python3 check.py [--log]     (--log also writes the result to app_logs, source 'yose_storm_watch')

Signs (first guesses from one storm, 20-21 Dec 2026; tune as storms come):
  1 agree   40+ of 51 ECMWF versions give 20 mm (0.8 in) of water or more (about 3 in of snow on the floor) in a 2-day window, in the 2 newest pulls
  2 cold    NWS: snow level at or under 1,350 m (4,430 ft; the floor is 1,220 m) while it falls
  3 enough  NWS: 3 in (76 mm) of snow or more in the window at its grid point (1,450 m, a little above the floor)
  4 clears  26+ of 51 versions free of low cloud around midday on one of the 2 days after
Water: weather_ensemble.precip_mm10 holds ONE HOUR's precipitation at each stored step (every 3 h, every 6 h beyond
144 h), not the step total, so each value is multiplied by its step length (found by a checker, 22 Dec 2026).
GO = all four, window starting 2-5 days ahead. HEADS-UP (within 6 days) = cold + enough by NWS with 25+ versions wet,
or a GO missing one sign, or an NWS winter storm watch / warning. WATCHING (log only) = 25+ versions wet 4-10 days
ahead. none otherwise. Reads only; SQL goes through the Supabase Management API
(the environment's network secret adds the token); NWS through api.weather.gov.
"""
import json, subprocess, sys, datetime as dt
from zoneinfo import ZoneInfo

TZ = ZoneInfo('America/Los_Angeles')
PROJ = 'https://api.supabase.com/v1/projects/ohshrzlvvxyovcjmdajc/database/query'
GRID = 'https://api.weather.gov/gridpoints/HNX/67,143'
ALERTS = 'https://api.weather.gov/alerts/active?point=37.7456,-119.5936'
UA = 'trip-planner (weather check)'
WET_MM, AGREE, HINT, SNOW_MM, LEVEL_M, CLEAR = 20.0, 40, 25, 76.0, 1350.0, 26


def curl(args):
    out = subprocess.run(['curl', '-s', '-m', '90'] + args, capture_output=True, text=True).stdout
    return json.loads(out)


def sql(q):
    r = curl(['-X', 'POST', PROJ, '-H', 'Content-Type: application/json', '--data', json.dumps({'query': q})])
    if isinstance(r, dict) and r.get('message'):
        raise SystemExit('sql failed: ' + r['message'][:300])
    return r


ENS = """
with p as (select id, pulled_at, row_number() over (order by pulled_at desc) rk from weather_ensemble_pulls
           where exists (select 1 from weather_ensemble e where e.pull_id = weather_ensemble_pulls.id and e.cell_key = '37.75,-119.5')
           order by pulled_at desc limit 2),
s as (select p.rk, e.valid_at, e.precip_mm10,
             coalesce(extract(epoch from e.valid_at - lag(e.valid_at) over (partition by p.rk order by e.valid_at)) / 3600, 3) h
      from p join weather_ensemble e on e.pull_id = p.id and e.cell_key = '37.75,-119.5' and e.model = 'ecmwf_ifs025'),
m as (select s.rk, (s.valid_at at time zone 'America/Los_Angeles' - interval '1 hour')::date d, u.i, sum(u.x * s.h) mm10
      from s, unnest(s.precip_mm10) with ordinality u(x, i)
      where s.valid_at > now() group by 1, 2, 3),
w as (select a.rk, a.d, a.i, a.mm10 + coalesce(b.mm10, 0) mm10 from m a left join m b on b.rk = a.rk and b.i = a.i and b.d = a.d + 1),
wet as (select rk, d, count(*) filter (where mm10 >= %d) n_wet, count(*) n,
               round((percentile_cont(0.5) within group (order by mm10))::numeric / 10, 1) med_mm from w group by 1, 2),
c as (select p.rk, (e.valid_at at time zone 'America/Los_Angeles')::date d,
             max((select count(*) from unnest(e.cloud_low) x where x < 30)) clear
      from p join weather_ensemble e on e.pull_id = p.id and e.cell_key = '37.75,-119.5' and e.model = 'ecmwf_ifs025'
      where extract(hour from e.valid_at at time zone 'America/Los_Angeles') between 9 and 15 group by 1, 2)
select wet.rk, wet.d::text d, wet.n_wet, wet.n, wet.med_mm, c2.clear clear_d2, c3.clear clear_d3,
       (select to_char(pulled_at at time zone 'America/New_York', 'Dy DD Mon HH12:MI AM') from p where p.rk = wet.rk) pulled
from wet left join c c2 on c2.rk = wet.rk and c2.d = wet.d + 2 left join c c3 on c3.rk = wet.rk and c3.d = wet.d + 3
order by wet.d, wet.rk
""" % int(WET_MM * 10)


def spans(vals):
    """NWS grid values -> (start local datetime, hours, value)."""
    for v in vals:
        t, dur = v['validTime'].split('/')
        s = dt.datetime.fromisoformat(t).astimezone(TZ)
        h = 0; num = ''; day = True
        for ch in dur[1:]:
            if ch == 'T': day = False
            elif ch.isdigit(): num += ch
            else:
                h += int(num) * (24 if ch == 'D' and day else 1 if ch == 'H' else 0); num = ''
        yield s, max(h, 1), v['value']


def nws():
    g = curl(['-A', UA, GRID])['properties']
    days = {}
    for s, h, val in spans(g['snowfallAmount']['values']):
        if val: days.setdefault(str(s.date()), {'snow_mm': 0.0, 'qpf_mm': 0.0, 'level_m': None})['snow_mm'] += val
    wet_hours = []
    for s, h, val in spans(g['quantitativePrecipitation']['values']):
        if val:
            days.setdefault(str(s.date()), {'snow_mm': 0.0, 'qpf_mm': 0.0, 'level_m': None})['qpf_mm'] += val
            wet_hours += [s + dt.timedelta(hours=k) for k in range(h)]
    wet_hours = set(x.replace(minute=0) for x in wet_hours)
    for s, h, val in spans(g['snowLevel']['values']):
        for k in range(h):
            t = s + dt.timedelta(hours=k)
            if t.replace(minute=0) in wet_hours and val is not None:
                d = days.setdefault(str(t.date()), {'snow_mm': 0.0, 'qpf_mm': 0.0, 'level_m': None})
                d['level_m'] = val if d['level_m'] is None else min(d['level_m'], val)
    last = max((s for s, _, _ in spans(g['snowLevel']['values'])), default=None)
    al = [f['properties']['event'] + ': ' + (f['properties'].get('headline') or '') for f in curl(['-A', UA, ALERTS])['features']]
    return days, (str(last.date()) if last else None), al


def main():
    today = dt.datetime.now(TZ).date()
    rows = sql(ENS)
    by = {}
    for r in rows: by.setdefault(r['d'], {})[r['rk']] = r
    try:
        nd, nws_to, alerts = nws()
    except Exception as e:  # NWS down: ensemble only
        nd, nws_to, alerts = {}, None, ['NWS not reachable: ' + str(e)[:80]]
    out = []
    for d in sorted(by):
        new, old = by[d].get(1), by[d].get(2)
        if not new or new['n'] < 40: continue
        D = dt.date.fromisoformat(d); ahead = (D - today).days
        if ahead < 1: continue
        d2 = str(D + dt.timedelta(days=1))
        snow = sum(nd.get(x, {}).get('snow_mm', 0) for x in (d, d2))
        lv = [nd[x]['level_m'] for x in (d, d2) if x in nd and nd[x]['level_m'] is not None]
        in_nws = nws_to is not None and d2 <= nws_to
        s = dict(start=d, days_ahead=ahead, wet_new=new['n_wet'], wet_prev=old['n_wet'] if old else None, med_mm=float(new['med_mm']),
                 nws_snow_in=round(snow / 25.4, 1) if in_nws else None, nws_level_ft=round(min(lv) * 3.281) if lv else None,
                 clear_after=max(new['clear_d2'] or 0, new['clear_d3'] or 0))
        s['agree'] = new['n_wet'] >= AGREE and bool(old) and old['n_wet'] >= AGREE
        s['cold'] = bool(lv) and min(lv) <= LEVEL_M
        s['enough'] = in_nws and snow >= SNOW_MM
        s['clears'] = s['clear_after'] >= CLEAR
        n = sum([s['agree'], s['cold'], s['enough'], s['clears']])
        s['verdict'] = ('GO' if n == 4 and 2 <= ahead <= 5 else
                        'HEADS-UP' if ahead <= 6 and ((n == 3 and s['agree']) or (s['cold'] and s['enough'] and new['n_wet'] >= HINT)) else
                        'WATCHING' if new['n_wet'] >= HINT and ahead >= 4 else 'none')
        out.append(s)
    best = sorted(out, key=lambda s: ({'GO': 0, 'HEADS-UP': 1, 'WATCHING': 2, 'none': 3}[s['verdict']], -s['wet_new']))[:1]
    verdict = best[0]['verdict'] if best else 'none'
    if verdict == 'none' and any('Winter Storm' in a for a in alerts): verdict = 'HEADS-UP'
    res = dict(checked=dt.datetime.now(ZoneInfo('America/New_York')).strftime('%a %d %b %I:%M %p ET'), verdict=verdict,
               pull=rows[0]['pulled'] if rows else None, best=best[0] if best else None, alerts=alerts,
               windows=[s for s in out if s['verdict'] != 'none' or s['wet_new'] >= 15])
    print(json.dumps(res, indent=1))
    print('VERDICT:', verdict)
    if '--log' in sys.argv:
        import base64
        b = base64.b64encode(json.dumps(res).encode()).decode()
        sql("insert into app_logs (level, message, data) values ('info', 'yose_storm_watch: %s', convert_from(decode('%s','base64'),'UTF8')::jsonb)" % (verdict, b))


if __name__ == '__main__':
    main()
