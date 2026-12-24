#!/usr/bin/env python3
"""Past many-version forecasts for the Yosemite storm-watch test, read at the grid point by the valley.
  python3 ens_fetch.py ecmwf <YYYY-MM> [max_days]     ECMWF open data, 51 versions (Google mirror; from 2023-07)
  python3 ens_fetch.py gefs  <YYYY-MM> [max_days]     NOAA GEFS as run, 31 versions (AWS; from 2020-10)
Writes tools/yose_storm/<source>/<YYYY-MM>.csv.gz: init,member,kind,hour,value
  kind p = precipitation in mm over the 6 hours ending at `hour`; kind t = 850 hPa temperature (K) at `hour`.
ECMWF precipitation is stored as a running total, so 6-hour amounts are differences of the totals (hours 18..240);
its temperature is read every 12 hours (24..228). GEFS: 6-hour buckets and temperature every 6 hours (6..240).
Only single fields are fetched (byte ranges from the index files). Needs: pip install eccodes."""
import sys, os, gzip, json, time, calendar, datetime as dt, urllib.request, concurrent.futures as cf
LAT, LON = 37.7456, -119.5936
here = os.path.dirname(os.path.abspath(__file__))
EC = 'https://storage.googleapis.com/ecmwf-open-data'
EC_AWS = 'https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com'
GE = 'https://noaa-gefs-pds.s3.amazonaws.com'


def get(url, rng=None, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'Range': f'bytes={rng[0]}-{rng[1]}'} if rng else {})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:
            if getattr(e, 'code', None) in (403, 404): return None
            time.sleep(1.5 + 3 * k)
    return None


def point(blob, expect=None):
    """the value at the grid point by the valley. expect = (YYYYMMDD, cycle hour): refuse a field that belongs to another
    run (a stale file served under today's name would otherwise read as today's forecast; reviewer, 23 Dec 2026)"""
    import eccodes as ec
    g = ec.codes_new_from_message(blob)
    try:
        if expect is not None and (ec.codes_get(g, 'dataDate') != expect[0] or ec.codes_get(g, 'dataTime') != expect[1] * 100):
            raise ValueError('field is from run %s %04d, not %s %02d00' % (ec.codes_get(g, 'dataDate'), ec.codes_get(g, 'dataTime'), expect[0], expect[1]))
        n = ec.codes_grib_find_nearest(g, LAT, LON % 360 if ec.codes_get(g, 'longitudeOfLastGridPointInDegrees') > 180 else LON)
        if n[0]['distance'] > 60: raise ValueError('grid point %.0f km away: the grid changed' % n[0]['distance'])
        return n[0]['value']
    finally:
        ec.codes_release(g)


def ecmwf_step(args):
    """one step file of one start day: [(member, param, value)]"""
    init, step, want = args[:3]; cyc = args[3] if len(args) > 3 else 0
    out = []
    # the Google mirror first; runs before Nov 2023 are only in ECMWF's own bucket on AWS (from 18 Jan 2023)
    hosts = (EC,) if init >= '20231101' else (EC, EC_AWS)
    for base in (f'{h}/{init}/{cyc:02d}z/{path}/enfo/{init}{cyc:02d}0000-{step}h-enfo-ef' for h in hosts for path in ('ifs/0p25', '0p4-beta', 'ifs/0p4-beta')):
        idx = get(base + '.index')
        if idx: break
    else:
        return init, step, out
    jobs = []
    for line in idx.decode().splitlines():
        try: r = json.loads(line)
        except Exception: continue
        if r.get('param') == 'tp' and 'tp' in want or (r.get('param') == 't' and r.get('levelist') == '850' and 't' in want):
            jobs.append((int(r.get('number', 0)) if r.get('type') == 'pf' else 0, r['param'], r['_offset'], r['_length']))
    with cf.ThreadPoolExecutor(24) as ex:
        blobs = list(ex.map(lambda j: get(base + '.grib2', (j[2], j[2] + j[3] - 1)), jobs))
    for (mem, par, _, _), b in zip(jobs, blobs):
        if not b: continue
        try: out.append((mem, par, point(b, (int(init), cyc))))
        except Exception: pass
    return init, step, out


def gefs_file(args):
    """one member, one forecast hour: [(kind, value)]"""
    init, mem, h = args[:3]; cyc = args[3] if len(args) > 3 else 0
    name = f"{'gec00' if mem == 0 else 'gep%02d' % mem}.t{cyc:02d}z.pgrb2a.0p50.f{h:03d}"
    url = f'{GE}/gefs.{init}/{cyc:02d}/atmos/pgrb2ap5/{name}'
    t = get(url + '.idx')
    if not t: return init, mem, h, []
    rows = [l.split(':') for l in t.decode().strip().split('\n')]
    offs = [int(r[1]) for r in rows]
    out = []
    for i, r in enumerate(rows):
        end = offs[i + 1] - 1 if i + 1 < len(rows) else ''
        kind = None
        if r[3] == 'APCP' and r[5].startswith(f'{h - 6}-{h} hour acc'): kind = 'p'
        elif r[3] == 'TMP' and r[4] == '850 mb': kind = 't'
        if not kind: continue
        b = get(url, (offs[i], end))
        if not b: continue
        try: out.append((kind, point(b, (int(init), cyc))))
        except Exception: pass
    return init, mem, h, out


def gefs11_file(args):
    """GEFS v11 (operational to 22 Sep 2020, 21 versions, 1 degree): one member, one forecast hour -> [(kind, value)]"""
    d, mem, h = args
    init = d.strftime('%Y%m%d'); m = 'gec00' if mem == 0 else 'gep%02d' % mem
    if d < dt.date(2018, 7, 27): urls = [f'{GE}/gefs.{init}/00/{m}.t00z.pgrb2af{h:03d}', f'{GE}/gefs.{init}/00/pgrb2a/{m}.t00z.pgrb2af{h:02d}']
    else: urls = [f'{GE}/gefs.{init}/00/pgrb2a/{m}.t00z.pgrb2af{h:02d}', f'{GE}/gefs.{init}/00/{m}.t00z.pgrb2af{h:03d}']
    for url in urls:
        t = get(url + '.idx')
        if t: break
    else: return d, mem, h, []
    rows = [l.split(':') for l in t.decode().strip().split('\n')]
    offs = [int(r[1]) for r in rows]; out = []
    for i, r in enumerate(rows):
        end = offs[i + 1] - 1 if i + 1 < len(rows) else ''
        kind = None
        if r[3] == 'APCP' and r[5].startswith(f'{h - 6}-{h} hour acc'): kind = 'p'
        elif r[3] == 'TMP' and r[4] == '850 mb': kind = 't'
        if not kind: continue
        b = get(url, (offs[i], end))
        if not b: continue
        try: out.append((kind, point(b)))
        except Exception: pass
    return d, mem, h, out


def gefs11_day(d):
    rows = []
    tasks = [(d, mem, h) for mem in range(21) for h in range(6, 241, 6)]
    with cf.ThreadPoolExecutor(48) as ex:
        for _, mem, h, res in ex.map(gefs11_file, tasks):
            for kind, v in res: rows.append((mem, kind, h, v))
    return rows


def ecmwf_day(d, cyc=0):
    """one start day (00 UTC run, or the 12 UTC one with cyc=12) -> [(member, kind, hour, value)], hours counted from the run's start"""
    init = d.strftime('%Y%m%d')
    TP = list(range(18, 241, 6)); T = list(range(24, 229, 12))     # to hour 240 since 23 Dec 2026 (the fly-tomorrow call looks 8 days ahead)
    if cyc == 12: TP = list(range(6, 241, 6)); T = list(range(12, 229, 12))     # the afternoon read needs amounts from hour 12 of this run
    tasks = [(init, s, ('tp', 't') if s in T and s in TP else ('tp',) if s in TP else ('t',), cyc) for s in sorted(set(TP) | set(T))]
    tot = {}; rows = []
    with cf.ProcessPoolExecutor(os.cpu_count() or 4) as ex:
        for _, step, res in ex.map(ecmwf_step, tasks, chunksize=1):
            for mem, par, v in res:
                if par == 'tp': tot[(mem, step)] = v * 1000.0
                else: rows.append((mem, 't', step, v))
    for (mem, step), v in sorted(tot.items()):
        if (mem, step - 6) in tot: rows.append((mem, 'p', step, max(0.0, v - tot[(mem, step - 6)])))
    return rows


def gefs_day(d, cyc=0):
    init = d.strftime('%Y%m%d'); rows = []
    tasks = [(init, mem, h, cyc) for mem in range(31) for h in range(6, 241, 6)]
    with cf.ThreadPoolExecutor(48) as ex:
        for _, mem, h, res in ex.map(gefs_file, tasks):
            for kind, v in res: rows.append((mem, kind, h, v))
    return rows


def main():
    src, ym = sys.argv[1], sys.argv[2]; max_days = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    y, m = int(ym[:4]), int(ym[5:7])
    days = [dt.date(y, m, d) for d in range(1, calendar.monthrange(y, m)[1] + 1)]
    lo = dt.date(2023, 1, 18) if src == 'ecmwf' else dt.date(2017, 1, 1) if src == 'gefs11' else dt.date(2020, 10, 1)
    hi = dt.date(2020, 9, 22) if src == 'gefs11' else dt.date.today() - dt.timedelta(days=1)
    days = [d for d in days if lo <= d <= hi]
    if max_days: days = days[:max_days]
    os.makedirs(os.path.join(here, src), exist_ok=True)
    out = os.path.join(here, src, f'{ym}.csv.gz')
    t0 = time.time(); n = 0
    with gzip.open(out, 'wt') as f:
        f.write('init,member,kind,hour,value\n')
        for d in days:
            rows = ecmwf_day(d) if src == 'ecmwf' else gefs11_day(d) if src == 'gefs11' else gefs_day(d)
            for mem, kind, h, v in rows: f.write(f"{d.strftime('%Y%m%d')},{mem},{kind},{h},{v:.2f}\n")
            n += 1
            print(f'{d}: rows {len(rows)}, {time.time() - t0:.0f}s', flush=True)
    print(f'done {src} {ym}: {n} days, {time.time() - t0:.0f}s -> {out}')


if __name__ == '__main__':
    main()
