#!/usr/bin/env python3
"""Extra fields for the rain/snow test, adapted from tools/yose_storm/ens_fetch.py (get / point are its functions).
  python3 fetch_new.py gefs  <YYYYMMDD> [hours]    -> new/gefs_<init>.csv   init,member,field,hour,value
  python3 fetch_new.py ecmwf <YYYYMMDD> [hours]    -> new/ecmwf_<init>.csv
GEFS (noaa-gefs-pds): pgrb2a TMP 700 mb, HGT 700 mb, RH 700 mb, RH 850 mb, TMP 2 m, CSNOW; pgrb2b HGT 0C isotherm, TMP 1829 m, HGT surface.
ECMWF (storage.googleapis.com): t 700, gh 700, r 700, r 850, 2t (+ ptype, sf, 2d when the run has them).
Only these hosts are used; a refused host raises."""
import sys, os, json, time, concurrent.futures as cf
import ens_fetch_copy as F
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'new'); os.makedirs(OUT, exist_ok=True)
MEMS_G = list(range(0, 31)); 
GA = {('TMP', '700 mb'): 't700', ('HGT', '700 mb'): 'z700', ('RH', '700 mb'): 'r700', ('TMP', '2 m above ground'): 't2m', ('CSNOW', 'surface'): 'csnow',
      }
GB = {('HGT', '0C isotherm'): 'z0c'}      # model ground at this point: 1957.6 m (HGT surface, read once); TMP at 1829 m is below it (missing)
BYTES = [0]

def gefs_one(args):
    init, mem, h, which = args
    m = 'gec00' if mem == 0 else 'gep%02d' % mem
    sub, tag, want = ('pgrb2ap5', 'pgrb2a', GA) if which == 'a' else ('pgrb2bp5', 'pgrb2b', GB)
    url = f'{F.GE}/gefs.{init}/00/atmos/{sub}/{m}.t00z.{tag}.0p50.f{h:03d}'
    t = F.get(url + '.idx')
    if not t: return init, mem, h, []
    rows = [l.split(':') for l in t.decode().strip().split('\n')]
    offs = [int(r[1]) for r in rows]; out = []
    for i, r in enumerate(rows):
        k = want.get((r[3], r[4]))
        if not k: continue
        end = offs[i + 1] - 1 if i + 1 < len(rows) else ''
        b = F.get(url, (offs[i], end))
        if not b: continue
        BYTES[0] += len(b)
        try: out.append((k, F.point(b)))
        except Exception as e: pass
    return init, mem, h, out

def gefs(init, hours, mems):
    rows = []
    tasks = [(init, mem, h, w) for mem in mems for h in hours for w in 'ab']
    with cf.ThreadPoolExecutor(32) as ex:
        for _, mem, h, res in ex.map(gefs_one, tasks):
            for k, v in res: rows.append((mem, k, h, v))
    return rows

EW = {('t', '700'): 't700', ('gh', '700'): 'z700', ('r', '700'): 'r700', ('2t', None): 't2m'}      # model ground here: about 743 hPa (sp, read once)
def ecmwf_step(args):
    init, step, mems = args; out = []
    for path in ('ifs/0p25', '0p4-beta', 'ifs/0p4-beta'):
        base = f'{F.EC}/{init}/00z/{path}/enfo/{init}000000-{step}h-enfo-ef'
        idx = F.get(base + '.index')
        if idx: break
    else: return init, step, out
    jobs = []
    for line in idx.decode().splitlines():
        try: r = json.loads(line)
        except Exception: continue
        k = EW.get((r.get('param'), r.get('levelist')))
        if not k: continue
        mem = int(r.get('number', 0)) if r.get('type') == 'pf' else 0
        if mem not in mems: continue
        jobs.append((mem, k, r['_offset'], r['_length']))
    with cf.ThreadPoolExecutor(24) as ex:
        blobs = list(ex.map(lambda j: F.get(base + '.grib2', (j[2], j[2] + j[3] - 1)), jobs))
    for (mem, k, _, _), b in zip(jobs, blobs):
        if not b: continue
        BYTES[0] += len(b)
        try: out.append((mem, k, F.point(b)))
        except Exception: pass
    return init, step, out

def ecmwf(init, hours, mems):
    rows = []
    with cf.ThreadPoolExecutor(4) as ex:
        for _, step, res in ex.map(ecmwf_step, [(init, s, mems) for s in hours]):
            for mem, k, v in res: rows.append((mem, k, step, v))
    return rows

if __name__ == '__main__':
    src, init = sys.argv[1], sys.argv[2]
    hours = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [24, 30, 36, 42]
    mems = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else list(range(0, 11))
    out = os.path.join(OUT, f'{src}_{init}.csv')
    if os.path.exists(out) and os.path.getsize(out) > 200: print('have', out); sys.exit(0)
    t0 = time.time()
    rows = gefs(init, hours, mems) if src == 'gefs' else ecmwf(init, hours, mems)
    with open(out, 'w') as f:
        f.write('init,member,field,hour,value\n')
        for mem, k, h, v in sorted(rows): f.write(f'{init},{mem},{k},{h},{v:.3f}\n')
    print(f'{src} {init}: rows {len(rows)}, {BYTES[0] / 1e6:.0f} MB, {time.time() - t0:.0f}s', flush=True)
