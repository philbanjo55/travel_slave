#!/usr/bin/env python3
"""Reviewer 2: what the National Blend of Models (public archive, 2.5 km) held at the valley grid point for a storm window,
from the 12 UTC cycle of given mornings. python3 nbm_storm.py <first wet day YYYY-MM-DD> <clear day YYYY-MM-DD> <cycle days...>"""
import sys, datetime as dt, urllib.request, concurrent.futures as cf, eccodes as ec
B = 'https://noaa-nbm-grib2-pds.s3.amazonaws.com'; LAT, LON = 37.7456, -119.5936
def get(url, rng=None):
    for k in range(3):
        try:
            req = urllib.request.Request(url, headers={'Range': f'bytes={rng[0]}-{rng[1]}'} if rng else {})
            return urllib.request.urlopen(req, timeout=120).read()
        except Exception as e:
            err = e
    return None
def fields(day, cyc, fh):
    u = f'{B}/blend.{day}/{cyc}/core/blend.t{cyc}z.core.f{fh:03d}.co.grib2'
    t = get(u + '.idx')
    if not t: return fh, None
    rows = [l.split(':') for l in t.decode().strip().split('\n')]; out = {}
    for i, r in enumerate(rows):
        key = None
        if r[3] == 'ASNOW' and r[6] == '' and r[5].startswith(f'{fh - 6}-{fh} hour'): key = 'snow_in'
        elif r[3] == 'APCP' and r[6] == '' and r[5].startswith(f'{fh - 6}-{fh} hour'): key = 'water_mm'
        elif r[3] == 'SNOWLVL' and r[6] == '': key = 'snowlvl_m'
        elif r[3] == 'TCDC' and r[6] == '': key = 'sky'
        if not key: continue
        a = int(r[1]); b = int(rows[i + 1][1]) - 1 if i + 1 < len(rows) else ''
        blob = get(u, (a, b))
        if not blob: continue
        g = ec.codes_new_from_message(blob)
        try: v = ec.codes_grib_find_nearest(g, LAT, LON % 360)[0]['value']
        finally: ec.codes_release(g)
        out[key] = v * 39.37 if key == 'snow_in' else v
    return fh, out
S = dt.date.fromisoformat(sys.argv[1]); X = dt.date.fromisoformat(sys.argv[2])
for cd in sys.argv[3:]:
    Dd = dt.date.fromisoformat(cd); h0 = (S - Dd).days * 24; h1 = (X - Dd).days * 24
    hrs = [h for h in range(h0 + 6, h1 + 13, 6) if 6 <= h <= 264]      # 12 UTC of S (4 AM Pacific) to 00 UTC after the clear day
    with cf.ThreadPoolExecutor(8) as ex: res = dict(ex.map(lambda h: fields(Dd.strftime('%Y%m%d'), '12', h), hrs))
    ok = {h: r for h, r in res.items() if r}
    storm = [h for h in ok if h <= h1]
    snow = sum(ok[h].get('snow_in', 0) for h in storm); water = sum(ok[h].get('water_mm', 0) for h in storm)
    sl = [(ok[h]['snowlvl_m'], ok[h].get('water_mm', 0)) for h in storm if 'snowlvl_m' in ok[h]]
    wet = [s for s, w in sl if w >= 1.0]
    sky = {h - h1: round(ok[h]['sky']) for h in ok if h > h1 and 'sky' in ok[h]}
    fl = [h for h in storm if ok[h].get('snowlvl_m', 9999) <= 1250]
    fsnow = sum(ok[h].get('snow_in', 0) for h in fl); fwater = sum(ok[h].get('water_mm', 0) for h in fl)
    print(f"  [{cd}] with the snow level at or under the floor (1,250 m): water {fwater:.0f} mm, snow {fsnow:.1f} in, in {len(fl)} of {len(storm)} six-hour periods")
    print(f"cycle {cd} 12Z (storm {(S - Dd).days} days ahead; {len(ok)} of {len(hrs)} files): storm water {water:.0f} mm, snow {snow:.1f} in | snow level while wet: {('%d-%d m' % (min(wet), max(wet))) if wet else 'n/a'} (floor 1,220 m) | sky cover % on the clear day at +6h (10 AM), +12h (4 PM): {sky}")
