#!/usr/bin/env python3
"""ECMWF extended-range REFORECASTS (10 members, 1.5 degree) near Yosemite Valley, from the public WeatherBench 2 bucket.
Every Monday / Thursday of 2016-2022 ECMWF re-ran the same calendar day of the 20 years before it, so the Nov-Mar sets give
about 6,000 past runs, starts 1996-2021 (25 winters), from up to seven model versions on different weekdays.

  python3 ecrefc_fetch.py year 2017 [--out DIR] [--threads 8] [--max-sets N]

Writes DIR/set2017.csv.gz : set,init,cell,member,kind,hour,value
  set = the day the model version ran, init = the past start day (00 UTC), cell = a (37.5N 120.0W) b (37.5N 118.5W) c (39.0N 120.0W)
  kind p = precipitation in mm over the 6 hours ENDING at hour (6..240; the store holds a running total, in metres)
  kind t = 850 hPa temperature in K at hour (0..240 every 24)
and DIR/set2017.report.json. A 29 February set is left out (its past start day is ambiguous). No key, no queue."""
import sys, os, json, gzip, struct, time, argparse, datetime as dt, urllib.request, urllib.error, concurrent.futures as cf
import numpy as np, numcodecs
B = 'https://storage.googleapis.com/weatherbench2/datasets/ifs_extended_range/raw/'
Z6, ZP = 'ifs-ext-reforecast-single-level-inst-6h.zarr', 'ifs-ext-reforecast-pressure-levels-inst-24h.zarr'
CELLS = {'a': (85, 160), 'b': (85, 161), 'c': (86, 160)}           # lat -90 + 1.5 i, lon 1.5 j
D0, SHAPE = dt.date(2016, 1, 4), (10, 23, 121, 240)
def get(u, tries=5):
    for k in range(tries):
        try: return urllib.request.urlopen(u, timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
        except Exception: pass
        time.sleep(2 * (k + 1))
    raise RuntimeError('failed ' + u)
def coord(z, c):
    m = json.loads(get(B + z + '/.zmetadata'))['metadata'][c + '/.zarray']
    raw = get(f'{B}{z}/{c}/0'); raw = numcodecs.get_codec(m['compressor']).decode(raw) if m['compressor'] else raw
    return np.frombuffer(raw, m['dtype'])
def chunk(z, var, key):
    raw = get(f'{B}{z}/{var}/{key}')
    if raw is None: return None
    a = np.frombuffer(numcodecs.Blosc().decode(raw), '<f4').reshape(SHAPE)
    return {c: a[:, :, i, j].astype(float).copy() for c, (i, j) in CELLS.items()}
def one(fd, i6, ip, h):
    init = fd.replace(year=fd.year + h - 20)
    p1, p2 = (chunk(Z6, 'total_precipitation', f'{i6}.0.{h}.{k}.0.0') for k in (0, 1)); t = chunk(ZP, 'temperature', f'{ip}.0.{h}.0.7.0.0')
    miss = [n for n, x in (('p1', p1), ('p2', p2), ('t', t)) if x is None]
    if miss: return init, None, miss
    rows = []
    for c in CELLS:
        run = np.concatenate([np.zeros((10, 1)), p1[c], p2[c]], axis=1)[:, :41] * 1000; d = np.diff(run, axis=1)
        if np.isnan(d).any() or np.isnan(t[c][:, :11]).any(): return init, None, ['nan ' + c]
        for m in range(10):
            rows += [f'{fd:%Y%m%d},{init:%Y%m%d},{c},{m+1},p,{6*(k+1)},{max(d[m, k], 0):.2f}' for k in range(40)]
            rows += [f'{fd:%Y%m%d},{init:%Y%m%d},{c},{m+1},t,{24*k},{t[c][m, k]:.1f}' for k in range(11)]
    return init, rows, [f'neg {d.min():.2f}'] if d.min() < -0.5 else []
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('year', type=int); ap.add_argument('--out', default='out')
    ap.add_argument('--threads', type=int, default=8); ap.add_argument('--max-sets', type=int, default=0); a = ap.parse_args()
    lat, lon = coord(Z6, 'latitude'), coord(Z6, 'longitude'); assert abs(lat[85] - 37.5) < .01 and abs(lon[160] - 240) < .01, (lat[85], lon[160])
    f6, fp = list(coord(Z6, 'forecast_time')), list(coord(ZP, 'forecast_time')); os.makedirs(a.out, exist_ok=True)
    lev = list(coord(ZP, 'level')); assert int(lev[7]) == 850, lev
    sets = [D0 + dt.timedelta(days=int(x)) for x in f6]
    sets = [s for s in sets if s.year == a.year and s.month in (11, 12, 1, 2, 3) and (s.month, s.day) != (2, 29)]
    if a.max_sets: sets = sets[:a.max_sets]
    jobs = [(s, f6.index((s - D0).days), fp.index((s - D0).days), h) for s in sets if (s - D0).days in fp for h in range(20)]
    t0, bad, n = time.time(), {}, 0
    with gzip.open(f'{a.out}/set{a.year}.csv.gz', 'wt', compresslevel=6) as g, cf.ThreadPoolExecutor(a.threads) as ex:
        g.write('set,init,cell,member,kind,hour,value\n')
        for j, (init, rows, note) in zip(jobs, ex.map(lambda j: one(*j), jobs)):
            if note: bad[f'{j[0]} -> {init}'] = note
            if rows: n += 1; g.write('\n'.join(rows) + '\n')
    rep = dict(year=a.year, sets=len(sets), runs_asked=len(jobs), runs_written=n, notes=bad, seconds=round(time.time() - t0))
    json.dump(rep, open(f'{a.out}/set{a.year}.report.json', 'w'), indent=1); print({k: v for k, v in rep.items() if k != 'notes'}, 'notes', len(bad))
