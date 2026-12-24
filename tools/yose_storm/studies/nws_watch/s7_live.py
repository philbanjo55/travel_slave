#!/usr/bin/env python3
"""Question 7: what api.weather.gov returns for the valley, read once on 24 Dec 2026 (cache/live/, fetched by the
commands listed in RESULTS.md) and reduced to the lines a watcher message could carry. Reads the cache only.
Writes results_live.json and out_s7_live.txt (stdout)."""
import os, re, json, datetime as dt
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(HERE, 'cache', 'live')
import sys; sys.path.insert(0, HERE)
import nwlib as N
PT = ZoneInfo('America/Los_Angeles'); FLOOR_M = 1220
J = lambda n: json.load(open(os.path.join(L, n)))
out = {}
for name, f in (('valley point', 'alerts_point.json'), ('zone CAZ324 Yosemite Valley', 'alerts_zone_CAZ324.json'), ('zone CAZ323 Yosemite NP outside of the valley', 'alerts_zone_CAZ323.json')):
    d = J(f); A = []
    for x in d['features']:
        p = x['properties']; t = N.parse_text(p['description'])
        A.append(dict(event=p['event'], sent=p['sent'], onset=p['onset'], ends=p['ends'], vtec=p['parameters'].get('VTEC'), zones=p['geocode'].get('UGC'),
                      what=(re.search(r'\* WHAT\.\.\.(.+?)(?=\* WHERE)', N.flat(p['description'])) or [None, None])[1], lowest_height_ft=t['min_elev'], floor_amount_in=t['floor_amt']))
    out[name] = dict(updated=d.get('updated'), alerts=A)
    print(f"{name}: {len(A)} active alert(s) at {d.get('updated')}")
    for a in A: print(f"   {a['event']} | sent {a['sent']} | hazard {a['onset']} to {a['ends']} | VTEC {a['vtec']} | lowest height in the text {a['lowest_height_ft']} ft | WHAT: {a['what']}")
p = J('points.json')['properties']
out['point'] = dict(grid=f"{p['gridId']}/{p['gridX']},{p['gridY']}", forecast_zone=p['forecastZone'].rsplit('/', 1)[-1], county=p['county'].rsplit('/', 1)[-1], fire_zone=p['fireWeatherZone'].rsplit('/', 1)[-1])
print('point 37.745,-119.59 ->', out['point'])
g = J('gridpoint_HNX_67_143.json')['properties']
elev = g['elevation']['value']
print(f"grid cell HNX/67,143: elevation {elev:.0f} m = {elev * 3.28084:.0f} ft, {elev - FLOOR_M:.0f} m ({(elev - FLOOR_M) * 3.28084:.0f} ft) above the valley floor | updated {g['updateTime']} | valid {g['validTimes']}")
def series(k):
    r = []
    for v in g[k]['values']:
        t, dur = v['validTime'].split('/'); m = re.match(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?)?', dur)
        r.append((dt.datetime.fromisoformat(t), int(m.group(1) or 0) * 24 + int(m.group(2) or 0), v['value']))
    return r
sl = series('snowLevel'); sf = series('snowfallAmount'); qp = series('quantitativePrecipitation')
def sl_at(t):
    c = [v for a, h, v in sl if a <= t < a + dt.timedelta(hours=h)]
    return c[0] if c else None
print(f"fields: snowLevel {len(sl)} values ({g['snowLevel']['uom']}, hourly then 3-hourly, to {sl[-1][0]}), snowfallAmount {len(sf)} values (6-hourly, mm), quantitativePrecipitation {len(qp)}")
rows = []
print('6-hour periods with precipitation: start (Pacific) | water mm | snow at the cell in | snow level at the start and end of the period ft | snow level against the floor (4,000 ft)')
for (a, h, q) in qp:
    if not q: continue
    s = next((v for b, hh, v in sf if b == a), None)
    l0, l1 = sl_at(a), sl_at(a + dt.timedelta(hours=h - 1))
    f = lambda x: None if x is None else round(x * 3.28084 / 100) * 100
    rows.append(dict(start=a.astimezone(PT).strftime('%a %d %b %H:%M'), water_mm=round(q, 1), snow_in=None if s is None else round(s / 25.4, 1), snow_level_ft=(f(l0), f(l1))))
    where = 'not given' if l0 is None or l1 is None else 'below the floor' if (l0 or 9e9) * 3.28084 <= 4000 and (l1 or 9e9) * 3.28084 <= 4000 else ('above the floor' if (l0 or 0) * 3.28084 > 4000 and (l1 or 0) * 3.28084 > 4000 else 'crosses the floor')
    print(f"   {rows[-1]['start']} | {q:5.1f} | {rows[-1]['snow_in']} | {f(l0)} to {f(l1)} | {where}")
out['grid'] = dict(elevation_m=elev, above_floor_m=round(elev - FLOOR_M), updated=g['updateTime'], periods=rows, snowfall_total_in=round(sum(v or 0 for _, _, v in sf) / 25.4, 1))
a = J('afd_latest.json'); f = N.afd_facts(a['productText'])
out['afd'] = dict(issued=a['issuanceTime'], lowest_snow_level_ft=f['sl_min'], lowest_height_ft=f['el_min'], sentences=[s for s in N.afd_sentences(a['productText'], re.compile('SNOW', re.I))][:8])
print(f"newest discussion {a['issuanceTime']}: lowest snow level named {f['sl_min']}, lowest height in a snow sentence {f['el_min']}")
for s in out['afd']['sentences']: print('   -', s[:240])
N.jdump(out, 'results_live.json')
