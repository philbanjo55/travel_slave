#!/usr/bin/env python3
"""Past many-version forecasts for the Yosemite storm-watch test, read at the grid point by the valley.
  python3 ens_fetch.py ecmwf <YYYY-MM> [max_days]     ECMWF open data, 51 versions (Google mirror; from 2023-07)
  python3 ens_fetch.py gefs  <YYYY-MM> [max_days]     NOAA GEFS as run, 31 versions (AWS; from 2020-10)
Writes tools/yose_storm/<source>/<YYYY-MM>.csv.gz: init,member,kind,hour,value
  kind p = precipitation in mm over the 6 hours ending at `hour`; kind t = 850 hPa temperature (K) at `hour`.
ECMWF precipitation is stored as a running total, so 6-hour amounts are differences of the totals (hours 18..234);
its temperature is read every 12 hours (24..228). GEFS: 6-hour buckets and temperature every 6 hours (6..240).
Only single fields are fetched (byte ranges from the index files). Needs: pip install eccodes."""
import sys, os, gzip, json, time, calendar, datetime as dt, urllib.request, concurrent.futures as cf
LAT, LON = 37.7456, -119.5936
here = os.path.dirname(os.path.abspath(__file__))
EC = 'https://storage.googleapis.com/ecmwf-open-data'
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


def point(blob):
    import eccodes as ec
    g = ec.codes_new_from_message(blob)
    try:
        n = ec.codes_grib_find_nearest(g, LAT, LON % 360 if ec.codes_get(g, 'longitudeOfLastGridPointInDegrees') > 180 else LON)
        return n[0]['value']
    finally:
        ec.codes_release(g)


def ecmwf_step(args):
    """one step file of one start day: [(member, param, value)]"""
    init, step, want = args
    out = []
    for path in ('ifs/0p25', '0p4-beta', 'ifs/0p4-beta'):
        base = f'{EC}/{init}/00z/{path}/enfo/{init}000000-{step}h-enfo-ef'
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
        try: out.append((mem, par, point(b)))
        except Exception: pass
    return init, step, out


def gefs_file(args):
    """one member, one forecast hour: [(kind, value)]"""
    init, mem, h = args
    name = f"{'gec00' if mem == 0 else 'gep%02d' % mem}.t00z.pgrb2a.0p50.f{h:03d}"
    url = f'{GE}/gefs.{init}/00/atmos/pgrb2ap5/{name}'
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
        try: out.append((kind, point(b)))
        except Exception: pass
    return init, mem, h, out


def main():
    src, ym = sys.argv[1], sys.argv[2]; max_days = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    y, m = int(ym[:4]), int(ym[5:7])
    days = [dt.date(y, m, d) for d in range(1, calendar.monthrange(y, m)[1] + 1)]
    lo = dt.date(2023, 7, 12) if src == 'ecmwf' else dt.date(2020, 10, 1)
    days = [d for d in days if lo <= d <= dt.date.today() - dt.timedelta(days=1)]
    if max_days: days = days[:max_days]
    os.makedirs(os.path.join(here, src), exist_ok=True)
    out = os.path.join(here, src, f'{ym}.csv.gz')
    t0 = time.time(); n = 0
    with gzip.open(out, 'wt') as f:
        f.write('init,member,kind,hour,value\n')
        if src == 'ecmwf':
            TP = list(range(18, 235, 6)); T = list(range(24, 229, 12))
            for d in days:
                init = d.strftime('%Y%m%d')
                tasks = [(init, s, ('tp', 't') if s in T and s in TP else ('tp',) if s in TP else ('t',)) for s in sorted(set(TP) | set(T))]
                tot = {}; rows = 0
                with cf.ProcessPoolExecutor(os.cpu_count() or 4) as ex:
                    for _, step, res in ex.map(ecmwf_step, tasks, chunksize=1):
                        for mem, par, v in res:
                            if par == 'tp': tot[(mem, step)] = v * 1000.0
                            else: f.write(f'{init},{mem},t,{step},{v:.2f}\n'); rows += 1
                for (mem, step), v in sorted(tot.items()):
                    if (mem, step - 6) in tot: f.write(f'{init},{mem},p,{step},{max(0.0, v - tot[(mem, step - 6)]):.2f}\n'); rows += 1
                n += 1
                print(f'{init}: rows {rows}, {time.time() - t0:.0f}s', flush=True)
        else:
            H = list(range(6, 241, 6))
            for d in days:
                init = d.strftime('%Y%m%d'); rows = 0
                tasks = [(init, mem, h) for mem in range(31) for h in H]
                with cf.ThreadPoolExecutor(48) as ex:
                    for _, mem, h, res in ex.map(gefs_file, tasks):
                        for kind, v in res:
                            f.write(f'{init},{mem},{kind},{h},{v:.2f}\n'); rows += 1
                n += 1
                print(f'{init}: rows {rows}, {time.time() - t0:.0f}s', flush=True)
    print(f'done {src} {ym}: {n} days, {time.time() - t0:.0f}s -> {out}')


if __name__ == '__main__':
    main()
