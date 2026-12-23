#!/usr/bin/env python3
"""GEFS as run (31 versions, 0.5 degree) at the FOUR grid corners round Yosemite Valley, from one download.
Copied from tools/yose_storm/ens_fetch.py (gefs_file / gefs_day) and changed: the GRIB message holds the whole grid, so
the same byte range gives all four corners. Writes data/<YYYYMMDD>.csv.gz: init,member,kind,hour,pt,value
  pt: A = 37.5N 119.5W (the stored point), B = 38.0N 119.5W, C = 37.5N 120.0W, D = 38.0N 120.0W
  python3 grid_fetch.py <YYYYMMDD> [last_hour=240] ...   (several days: one after another)
Host: noaa-gefs-pds.s3.amazonaws.com only."""
import sys, os, gzip, time, datetime as dt, urllib.request, concurrent.futures as cf, threading
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, 'data')
GE = 'https://noaa-gefs-pds.s3.amazonaws.com'
PTS = {'A': (37.5, -119.5), 'B': (38.0, -119.5), 'C': (37.5, -120.0), 'D': (38.0, -120.0)}
THREADS = int(os.environ.get('GRID_THREADS', '40'))
_lock = threading.Lock()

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

def points(blob):
    """the four corners out of one message: {pt: value}. One decode of the field; the grid is checked on every message
    (0.5 degree, 720 x 361, from 90N 0E, rows north to south), so each corner is an exact grid point."""
    import eccodes as ec
    with _lock:                                   # eccodes handles are not thread-safe in every build
        g = ec.codes_new_from_message(blob)
        try:
            if (ec.codes_get(g, 'Ni'), ec.codes_get(g, 'Nj')) != (720, 361) or abs(ec.codes_get(g, 'latitudeOfFirstGridPointInDegrees') - 90) > 1e-6 \
               or abs(ec.codes_get(g, 'longitudeOfFirstGridPointInDegrees')) > 1e-6 or abs(ec.codes_get(g, 'iDirectionIncrementInDegrees') - 0.5) > 1e-6 \
               or abs(ec.codes_get(g, 'jDirectionIncrementInDegrees') - 0.5) > 1e-6 or ec.codes_get(g, 'jScansPositively') != 0 or ec.codes_get(g, 'iScansNegatively') != 0:
                raise ValueError('the grid changed')
            v = ec.codes_get_values(g)
            return {k: float(v[int(round((90 - la) / 0.5)) * 720 + int(round((lo % 360) / 0.5))]) for k, (la, lo) in PTS.items()}
        finally:
            ec.codes_release(g)

def gefs_file(args):
    """one member, one forecast hour: [(kind, {pt: value})]"""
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
        try: out.append((kind, points(b)))
        except Exception as e: sys.stderr.write(f'{init} m{mem} h{h} {kind}: {e}\n')
    return init, mem, h, out

def gefs_day(d, last=240):
    init = d.strftime('%Y%m%d'); rows = []
    tasks = [(init, mem, h) for mem in range(31) for h in range(6, last + 1, 6)]
    with cf.ThreadPoolExecutor(THREADS) as ex:
        for _, mem, h, res in ex.map(gefs_file, tasks):
            for kind, v in res:
                for k in sorted(v): rows.append((mem, kind, h, k, v[k]))
    return rows

def fetch(init, last=240):
    out = os.path.join(DATA, f'{init}.csv.gz')
    if os.path.exists(out):
        return out
    d = dt.date(int(init[:4]), int(init[4:6]), int(init[6:8])); t0 = time.time()
    rows = gefs_day(d, last)
    want = 31 * (last // 6) * 2 * 4
    tmp = out + '.tmp'
    with gzip.open(tmp, 'wt') as f:
        f.write('init,member,kind,hour,pt,value\n')
        for mem, kind, h, k, v in rows: f.write(f'{init},{mem},{kind},{h},{k},{v:.2f}\n')
    if len(rows) >= 0.8 * want: os.rename(tmp, out)
    else: os.rename(tmp, out + '.short')
    print(f'{init}: rows {len(rows)} of {want} to hour {last}, {time.time() - t0:.0f}s', flush=True)
    return out

if __name__ == '__main__':
    os.makedirs(DATA, exist_ok=True)
    a = sys.argv[1:]; i = 0
    while i < len(a):
        last = 240
        if i + 1 < len(a) and len(a[i + 1]) <= 3: last = int(a[i + 1]); fetch(a[i], last); i += 2
        else: fetch(a[i]); i += 1
