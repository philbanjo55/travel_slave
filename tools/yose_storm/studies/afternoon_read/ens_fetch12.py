#!/usr/bin/env python3
"""GEFS as run, 31 versions, any cycle (copy of tools/yose_storm/ens_fetch.py's GEFS part with the cycle added).
  python3 ens_fetch12.py <YYYY-MM-DD> [<YYYY-MM-DD> ...] [--cycle 12] [--out gefs12] [--members 0,1,2]
Writes <out>/<YYYYMMDD>.csv.gz: init,member,kind,hour,value   (hour counted from the run's own start)
  kind p = precipitation in mm over the 6 hours ending at `hour`; kind t = 850 hPa temperature (K) at `hour`.
Only single fields are fetched (byte ranges from the index files). Host: noaa-gefs-pds.s3.amazonaws.com only."""
import sys, os, gzip, time, datetime as dt, urllib.request, concurrent.futures as cf
LAT, LON = 37.7456, -119.5936
here = os.path.dirname(os.path.abspath(__file__))
GE = 'https://noaa-gefs-pds.s3.amazonaws.com'
THREADS = 32
REFUSED = []


def get(url, rng=None, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'Range': f'bytes={rng[0]}-{rng[1]}'} if rng else {})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:
            code = getattr(e, 'code', None)
            if code == 404: return None
            if code in (403, 407): REFUSED.append((code, url)); return None
            time.sleep(1.5 + 3 * k)
    return None


def point(blob):
    import eccodes as ec
    g = ec.codes_new_from_message(blob)
    try:
        n = ec.codes_grib_find_nearest(g, LAT, LON % 360 if ec.codes_get(g, 'longitudeOfLastGridPointInDegrees') > 180 else LON)
        if n[0]['distance'] > 60: raise ValueError('grid point %.0f km away: the grid changed' % n[0]['distance'])
        return n[0]['value']
    finally:
        ec.codes_release(g)


def gefs_file(args):
    """one member, one forecast hour of one cycle: [(kind, value)]"""
    init, cyc, mem, h = args
    name = f"{'gec00' if mem == 0 else 'gep%02d' % mem}.t{cyc:02d}z.pgrb2a.0p50.f{h:03d}"
    url = f'{GE}/gefs.{init}/{cyc:02d}/atmos/pgrb2ap5/{name}'
    t = get(url + '.idx')
    if not t: return init, mem, h, []
    rows = [l.split(':') for l in t.decode().strip().split('\n')]
    offs = [int(r[1]) for r in rows]
    out = []
    for i, r in enumerate(rows):
        if r[2] != f'd={init}{cyc:02d}': raise ValueError(f'{name}: index says {r[2]}')      # the file is the run asked for
        end = offs[i + 1] - 1 if i + 1 < len(rows) else ''
        kind = None
        if r[3] == 'APCP' and r[5].startswith(f'{h - 6}-{h} hour acc'): kind = 'p'
        elif r[3] == 'TMP' and r[4] == '850 mb' and r[5].startswith(f'{h} hour fcst'): kind = 't'
        if not kind: continue
        b = get(url, (offs[i], end))
        if not b: continue
        try: out.append((kind, point(b)))
        except Exception: pass
    return init, mem, h, out


def gefs_run(d, cyc=12, members=range(31)):
    init = d.strftime('%Y%m%d'); rows = []
    tasks = [(init, cyc, mem, h) for mem in members for h in range(6, 241, 6)]
    with cf.ThreadPoolExecutor(THREADS) as ex:
        for _, mem, h, res in ex.map(gefs_file, tasks):
            for kind, v in res: rows.append((mem, kind, h, v))
    return rows


def main():
    a = sys.argv[1:]; cyc = 12; out = 'gefs12'; members = range(31)
    if '--cycle' in a: k = a.index('--cycle'); cyc = int(a[k + 1]); del a[k:k + 2]
    if '--out' in a: k = a.index('--out'); out = a[k + 1]; del a[k:k + 2]
    if '--members' in a: k = a.index('--members'); members = [int(x) for x in a[k + 1].split(',')]; del a[k:k + 2]
    os.makedirs(os.path.join(here, out), exist_ok=True)
    t0 = time.time()
    for s in a:
        d = dt.date.fromisoformat(s); f = os.path.join(here, out, d.strftime('%Y%m%d') + '.csv.gz')
        if os.path.exists(f): print(f'{d}: already there', flush=True); continue
        rows = gefs_run(d, cyc, members)
        if REFUSED: print('HOST REFUSED', REFUSED[:3], flush=True); sys.exit(3)
        want = len(list(members)) * 40 * 2
        with gzip.open(f + '.tmp', 'wt') as g:
            g.write('init,member,kind,hour,value\n')
            for mem, kind, h, v in rows: g.write(f"{d.strftime('%Y%m%d')},{mem},{kind},{h},{v:.2f}\n")
        os.replace(f + '.tmp', f)
        print(f'{d} {cyc:02d}Z: rows {len(rows)} of {want}, {time.time() - t0:.0f}s', flush=True)
        time.sleep(2)


if __name__ == '__main__':
    main()
