#!/usr/bin/env python3
"""Part 1: model terrain at the four GEFS corners and the European point, against a 3 km terrain (HRRR) as the
stand-in for the real ground. Hosts: noaa-gefs-pds.s3.amazonaws.com, storage.googleapis.com only."""
import sys, os, json, math, urllib.request, time
import numpy as np, eccodes as ec
HERE = os.path.dirname(os.path.abspath(__file__)); GEO = os.path.join(HERE, 'geo')
LAT, LON = 37.7456, -119.5936
GE = 'https://noaa-gefs-pds.s3.amazonaws.com'; GC = 'https://storage.googleapis.com'
def get(url, rng=None):
    req = urllib.request.Request(url, headers={'Range': f'bytes={rng[0]}-{rng[1]}'} if rng else {})
    with urllib.request.urlopen(req, timeout=120) as r: return r.read()
def idx_rows(url):
    rows = [l.split(':') for l in get(url + '.idx').decode().strip().split('\n')]
    offs = [int(r[1]) for r in rows]
    return [(r, offs[i], (offs[i + 1] - 1) if i + 1 < len(rows) else '') for i, r in enumerate(rows)]
def msg(url, pick, cache):
    f = os.path.join(GEO, cache)
    if os.path.exists(f): return open(f, 'rb').read()
    for r, a, b in idx_rows(url):
        if pick(r):
            blob = get(url, (a, b)); open(f, 'wb').write(blob); return blob
    raise LookupError('field not in ' + url)
def km(a, b, c, d):
    p = math.pi / 180; x = (d - b) * p * math.cos((a + c) / 2 * p); y = (c - a) * p
    return 6371 * math.hypot(x, y)
def near(blob, lat, lon, n4=False):
    g = ec.codes_new_from_message(blob)
    try:
        lo = lon % 360 if ec.codes_get(g, 'longitudeOfLastGridPointInDegrees') > 180 else lon
        r = ec.codes_grib_find_nearest(g, lat, lo, is_lsm=False, npoints=4 if n4 else 1)
        return [dict(lat=x['lat'], lon=((x['lon'] + 180) % 360) - 180, value=x['value'], km=x['distance']) for x in r]
    finally: ec.codes_release(g)
def field(blob):
    g = ec.codes_new_from_message(blob)
    try:
        return ec.codes_get_array(g, 'latitudes'), ec.codes_get_array(g, 'longitudes'), ec.codes_get_values(g)
    finally: ec.codes_release(g)
FT = 3.28084
day = sys.argv[1] if len(sys.argv) > 1 else '20261222'
out = {}
# --- GEFS 0.5 degree model terrain and land share
u = f'{GE}/gefs.{day}/00/atmos/pgrb2ap5/gec00.t00z.pgrb2a.0p50.f000'
hg = msg(u, lambda r: r[3] == 'HGT' and r[4] == 'surface', 'gefs_hgt.grib2')
ub = f'{GE}/gefs.{day}/00/atmos/pgrb2bp5/gec00.t00z.pgrb2b.0p50.f000'
ld = msg(ub, lambda r: r[3] == 'LAND' and r[4] == 'surface', 'gefs_land.grib2')
CORN = [(37.5, -119.5), (38.0, -119.5), (37.5, -120.0), (38.0, -120.0)]
EXTRA = [(37.5, -120.5), (38.0, -120.5), (37.5, -119.0), (38.0, -119.0), (37.0, -119.5), (38.5, -119.5)]
print('nearest GEFS point to the valley:', near(hg, LAT, LON))
# --- HRRR 3 km terrain (Google mirror)
hr = None
for d in (day, ):
    try:
        uh = f'{GC}/high-resolution-rapid-refresh/hrrr.{d}/conus/hrrr.t00z.wrfsfcf00.grib2'
        hr = msg(uh, lambda r: r[3] == 'HGT' and r[4] == 'surface', 'hrrr_hgt.grib2')
    except Exception as e: print('HRRR terrain not read:', e)
H = None
if hr:
    la, lo, v = field(hr); lo = ((lo + 180) % 360) - 180; H = (la, lo, v)
def hrrr_stats(lat, lon, half):
    """HRRR terrain: nearest 3 km cell, and mean / min / max over a box of +-half degrees"""
    la, lo, v = H
    d2 = ((la - lat) ** 2 + ((lo - lon) * math.cos(lat * math.pi / 180)) ** 2); k = int(np.argmin(d2))
    m = (abs(la - lat) <= half) & (abs(lo - lon) <= half)
    return dict(pt_ft=round(v[k] * FT), box_mean_ft=round(float(v[m].mean()) * FT), box_min_ft=round(float(v[m].min()) * FT), box_max_ft=round(float(v[m].max()) * FT), cells=int(m.sum()))
rows = []
for (a, b) in CORN + EXTRA:
    n = near(hg, a, b)[0]; l = near(ld, a, b)[0]
    r = dict(point=f'{a:.1f}N {abs(b):.1f}W', km_from_valley=round(km(LAT, LON, a, b)), gefs_model_ft=round(n['value'] * FT), gefs_model_m=round(n['value']), land=l['value'])
    if H: r.update(hrrr3km=hrrr_stats(a, b, 0.25))
    rows.append(r)
out['gefs'] = rows
if H:
    out['valley_hrrr3km'] = hrrr_stats(LAT, LON, 0.03); out['valley_box_0p25'] = hrrr_stats(LAT, LON, 0.125)
    out['ec_point_hrrr_box_0p125'] = hrrr_stats(37.75, -119.5, 0.125); out['ec_west_point_hrrr_box_0p125'] = hrrr_stats(37.75, -119.75, 0.125)
# --- GFS 0.25 degree terrain (the same model family at the European grid spacing), Google mirror
try:
    ug = f'{GC}/global-forecast-system/gfs.{day}/00/atmos/gfs.t00z.pgrb2.0p25.f000'
    gg = msg(ug, lambda r: r[3] == 'HGT' and r[4] == 'surface', 'gfs025_hgt.grib2')
    out['gfs_0p25'] = [dict(point=f'{a}N {abs(b)}W', model_ft=round(near(gg, a, b)[0]['value'] * FT)) for a, b in ((37.75, -119.5), (37.75, -119.75), (37.5, -119.5), (38.0, -119.5), (37.5, -120.0), (38.0, -120.0))]
except Exception as e: print('GFS 0.25 terrain not read:', e)
# --- ECMWF open data: is an orography / surface geopotential field there?
try:
    found = set(); base = None
    for path in ('ifs/0p25',):
        for stream, name in (('enfo', 'enfo-ef'), ('oper', 'oper-fc')):
            t = get(f'{GC}/ecmwf-open-data/{day}/00z/{path}/{stream}/{day}000000-0h-{name}.index').decode()
            for line in t.splitlines():
                r = json.loads(line); found.add((stream, r.get('param'), r.get('levtype')))
                if r.get('param') in ('z', 'orog') and r.get('levtype') == 'sfc' and base is None:
                    base = (f'{GC}/ecmwf-open-data/{day}/00z/{path}/{stream}/{day}000000-0h-{name}.grib2', r['_offset'], r['_length'], r.get('param'), stream)
    out['ecmwf_sfc_params'] = sorted({p for s, p, l in found if l == 'sfc'})
    if base:
        f = os.path.join(GEO, 'ecmwf_orog.grib2')
        blob = open(f, 'rb').read() if os.path.exists(f) else get(base[0], (base[1], base[1] + base[2] - 1)); open(f, 'wb').write(blob)
        div = 9.80665 if base[3] == 'z' else 1.0
        pts = []
        for x in near(blob, LAT, LON, n4=True): pts.append(dict(lat=round(x['lat'], 3), lon=round(x['lon'], 3), km=round(x['km'], 1), model_ft=round(x['value'] / div * FT), model_m=round(x['value'] / div)))
        out['ecmwf'] = dict(field=base[3], stream=base[4], four_nearest=sorted(pts, key=lambda p: p['km']))
        if H:
            for p in out['ecmwf']['four_nearest']: p['hrrr3km'] = hrrr_stats(p['lat'], p['lon'], 0.125)
    else: out['ecmwf'] = 'no orography or surface geopotential in the open data index'
except Exception as e: print('ECMWF index not read:', e)
json.dump(out, open(os.path.join(HERE, 'out', 'geo.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
