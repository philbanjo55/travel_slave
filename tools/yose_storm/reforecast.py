#!/usr/bin/env python3
"""Past forecasts for the Yosemite storm-watch test: NOAA GEFS v12 reforecast (2000-2019, 5 versions a day, 00 UTC,
0.25 deg, days 1-10), public on AWS. For one winter (1 Nov - 31 Mar) it reads, per start day and version, the 6-hour
precipitation and the 850 hPa temperature at the grid point nearest Yosemite Valley and writes
tools/yose_storm/reforecast/<winter>.csv.gz (init, member, kind p|t, hour, nearest value, mean of the 4 nearest).
  python3 reforecast.py <winter = year it ends> [max_days]
Needs: pip install eccodes. Only single fields are fetched (byte ranges from the .idx files)."""
import sys, os, io, gzip, time, datetime as dt, urllib.request, concurrent.futures as cf
LAT, LON = 37.7456, 360 - 119.5936
BASE = 'https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast'
MEMBERS = ['c00', 'p01', 'p02', 'p03', 'p04']


def get(url, rng=None, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'Range': f'bytes={rng[0]}-{rng[1]}'} if rng else {})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            if getattr(e, 'code', None) in (403, 404): return None
            time.sleep(1 + 2 * k)
    return None


def wanted(var, init, mem):
    """[(kind, hour, offset, end)] for the 6-hour precipitation buckets / 850 hPa temperatures at 6-hour steps"""
    name = f'{var}_{init}00_{mem}.grib2'
    url = f'{BASE}/{init[:4]}/{init}00/{mem}/Days%3A1-10/{name}'
    t = get(url + '.idx')
    if not t: return url, []
    rows = [l.split(':') for l in t.decode().strip().split('\n')]
    offs = [int(r[1]) for r in rows]
    out = []
    for i, r in enumerate(rows):
        end = offs[i + 1] - 1 if i + 1 < len(rows) else ''
        if var == 'apcp_sfc':
            a = r[5].split(' ')[0]
            if '-' not in a: continue
            x, y = a.split('-'); x, y = int(x), int(y)
            if 'day' in r[5]: continue
            if y - x == 6 and y % 6 == 0: out.append(('p', y, offs[i], end))
        else:
            if r[4] != '850 mb': continue
            h = int(r[5].split(' ')[0])
            if 'hour fcst' in r[5] and h % 6 == 0: out.append(('t', h, offs[i], end))
    return url, out


def task(args):
    import eccodes as ec
    init, mem = args
    jobs = []
    for var in ('apcp_sfc', 'tmp_pres'):
        url, w = wanted(var, init, mem)
        jobs += [(url, k, h, a, b) for k, h, a, b in w]
    rows = []
    with cf.ThreadPoolExecutor(16) as ex:
        blobs = list(ex.map(lambda j: get(j[0], (j[3], j[4])), jobs))
    for (url, k, h, a, b), blob in zip(jobs, blobs):
        if not blob: continue
        try:
            g = ec.codes_new_from_message(blob)
            n = ec.codes_grib_find_nearest(g, LAT, LON, npoints=4)
            ec.codes_release(g)
        except Exception as e:
            continue
        near = min(n, key=lambda x: x['distance'])['value']; m4 = sum(x['value'] for x in n) / 4
        rows.append(f'{init},{mem},{k},{h},{near:.2f},{m4:.2f}')
    return init, mem, rows


def main():
    w = int(sys.argv[1]); max_days = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    d0, d1 = dt.date(w - 1, 11, 1), dt.date(w, 3, 31)
    days = [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)]
    days = [d for d in days if dt.date(2000, 1, 1) <= d <= dt.date(2019, 12, 31)]
    if max_days: days = days[:max_days]
    tasks = [(d.strftime('%Y%m%d'), m) for d in days for m in MEMBERS]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reforecast', f'{w}.csv.gz')
    t0 = time.time(); n = 0; empty = 0
    with gzip.open(out, 'wt') as f, cf.ProcessPoolExecutor(os.cpu_count() or 4) as ex:
        f.write('init,member,kind,hour,near,mean4\n')
        for init, mem, rows in ex.map(task, tasks, chunksize=1):
            n += 1; empty += not rows
            if rows: f.write('\n'.join(rows) + '\n')
            if n % 50 == 0: print(f'{n}/{len(tasks)} {init} {mem} rows {len(rows)} empty {empty} {time.time() - t0:.0f}s', flush=True)
    print(f'done {w}: {n} tasks, {empty} empty, {time.time() - t0:.0f}s -> {out}')


if __name__ == '__main__':
    main()
