#!/usr/bin/env python3
"""ECMWF 50-member ensemble (TIGGE copy in WeatherBench 2) at the grid point by Yosemite Valley, in the storm-watch CSV.

  python3 wb2_fetch.py month YYYY-MM [--store auto|2018-2022|2016-2024] [--out DIR] [--threads N] [--p-from 24] [--max-days N]
  python3 wb2_fetch.py run YYYY-MM-DD [same options]         one 00 UTC run, prints a summary (and keeps its cache)

Writes DIR/YYYY-MM.csv.gz  (init,member,kind,hour,value; the format of tools/yose_storm/ecmwf/*.csv.gz)
  kind p = precipitation in mm over the 6 hours ending at `hour` (hours 24..240), kind t = 850 hPa temperature in K
  at `hour` (24..228 every 12 h). member = the ECMWF perturbed-member number 1..50. There is NO member 0: the control
  run is not in this archive (the open-data files have 0..50).
and DIR/YYYY-MM.report.json (per run: what was there, what was rebuilt, what is missing).

Source: https://storage.googleapis.com/weatherbench2/datasets/ifs_ens/<store>-1440x721.zarr (public, no key).
  2018-2022 = complete; 2016-2024 = about 1 chunk in 5 missing (use it only outside 2018-2022; `auto` does that).
A chunk is one run x one lead x the whole globe x 50 members (130-300 MB), compressed with blosc in 512 KB blocks,
so only the block that holds the grid point is fetched for each member (HTTP range requests): about 14 MB per
precipitation lead and 12 MB per temperature lead instead of the whole chunk.
Gaps: a missing 6-hour precipitation chunk is rebuilt from the running total (total_precipitation at hour minus at
hour - 6) when both exist, else from any other known sum that has it as its only unknown (running totals further
apart, the 24-hour totals) - see plan_rebuild; a missing temperature lead is left out and recorded (the reader
fills from neighbours).
Resumable: every finished run is kept in DIR/.cache/<store>/<YYYYMMDD>.json and is not fetched again.
Only 00 UTC runs, only months Nov-Mar (pass --any-month to lift that).

Needs: pip install numpy numcodecs      (nothing else; Python 3.9+)
"""
import sys, os, json, gzip, time, struct, calendar, argparse, threading, http.client, ssl, urllib.parse
import datetime as dt, concurrent.futures as cf
import numpy as np
from numcodecs import blosc

LAT, LON = 37.7456, -119.5936           # the valley, as in ens_fetch.py; the nearest 0.25 degree point is 37.75 N 119.50 W
NLAT, NLON, NMEM = 721, 1440, 50        # latitude -90..90 ascending, longitude 0..359.75, members number 1..50
ILAT = round((LAT + 90) / 0.25)         # 511 -> 37.75
ILON = round((LON % 360) / 0.25)        # 962 -> 240.50 = 119.50 W
LEVELS = (500, 700, 850); ILEV = 2      # temperature chunk holds three levels; 850 hPa is the third
HOST = 'storage.googleapis.com'
PATH = '/weatherbench2/datasets/ifs_ens/{store}-1440x721.zarr/{var}/{key}'
STORES = {'2018-2022': (dt.date(2018, 1, 1), dt.date(2022, 12, 31)), '2016-2024': (dt.date(2016, 1, 1), dt.date(2024, 12, 31))}
T_HOURS = list(range(24, 229, 12))
VERSION = 4                             # bump to throw away old per-run caches

_tl = threading.local()
_lock = threading.Lock()
STAT = {'bytes': 0, 'requests': 0, 'retries': 0}


class Missing(Exception):
    """the object is not in the bucket (HTTP 404)"""


def _conn():
    c = getattr(_tl, 'c', None)
    if c is None:
        ctx = ssl.create_default_context()
        proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
        if proxy:
            u = urllib.parse.urlparse(proxy)
            c = http.client.HTTPSConnection(u.hostname, u.port or 3128, timeout=90, context=ctx); c.set_tunnel(HOST, 443)
        else:
            c = http.client.HTTPSConnection(HOST, 443, timeout=90, context=ctx)
        _tl.c = c
    return c


def _drop():
    c = getattr(_tl, 'c', None)
    if c is not None:
        try: c.close()
        except Exception: pass
    _tl.c = None


def get_range(path, a, b, tries=6):
    """bytes [a, b) of an object, on this thread's kept-open connection. Returns (data, total object size).
    Raises Missing on 404, RuntimeError when it still fails after `tries`."""
    err = None
    for k in range(tries):
        try:
            c = _conn()
            c.request('GET', path, headers={'Range': f'bytes={a}-{b - 1}', 'Host': HOST, 'Accept-Encoding': 'identity'})
            r = c.getresponse(); d = r.read()
            if r.status == 404: raise Missing(path)
            if r.status == 206:
                cr = r.getheader('Content-Range', '')            # "bytes a-b/total"
                total = int(cr.rsplit('/', 1)[1]) if '/' in cr and cr.rsplit('/', 1)[1].isdigit() else None
                want = (min(b, total) if total else b) - a
                if len(d) != want: raise IOError(f'short read {len(d)} of {want}')
                with _lock: STAT['bytes'] += len(d); STAT['requests'] += 1
                return d, total
            if r.status == 416: raise IOError('range not satisfiable')     # not a retry case, but never expected
            raise IOError(f'HTTP {r.status}')
        except Missing:
            raise
        except Exception as e:
            err = e; _drop()
            with _lock: STAT['retries'] += 1
            time.sleep(min(30, 1.0 + 2.5 * k))
    raise RuntimeError(f'{path} [{a},{b}): {err}')


class Chunk:
    """the blosc header + block index of one chunk"""
    __slots__ = ('path', 'hdr', 'bs', 'nbytes', 'cbytes', 'starts', 'order', 'nlev')

    def __init__(self, path, nlev):
        self.path, self.nlev = path, nlev
        want = NMEM * nlev * NLAT * NLON * 4
        d, total = get_range(path, 0, 8192)
        ver, verlz, flags, ts, nbytes, bs, cbytes = struct.unpack('<BBBBIII', d[:16])
        if ts != 4 or nbytes != want or bs <= 0:
            raise RuntimeError(f'{path}: unexpected chunk header (typesize {ts}, {nbytes} bytes, want {want})')
        if flags & 0x2: raise RuntimeError(f'{path}: stored uncompressed, not handled')
        if total is not None and cbytes != total: raise RuntimeError(f'{path}: header says {cbytes} bytes, object is {total}')
        nb = -(-nbytes // bs)
        if 16 + 4 * nb > len(d): d += get_range(path, len(d), 16 + 4 * nb)[0]
        self.hdr = (ver, verlz, flags, ts); self.bs, self.nbytes, self.cbytes = bs, nbytes, cbytes
        self.starts = np.frombuffer(d[16:16 + 4 * nb], '<u4').astype(np.int64)
        self.order = np.sort(self.starts)

    def value(self, m):
        """the grid-point value of member index m (0..49)"""
        off = (((m * self.nlev + (ILEV if self.nlev > 1 else 0)) * NLAT + ILAT) * NLON + ILON) * 4
        k = off // self.bs
        a = int(self.starts[k]); j = int(np.searchsorted(self.order, a)) + 1
        b = int(self.order[j]) if j < len(self.order) else self.cbytes
        blk, _ = get_range(self.path, a, b)
        usz = min(self.bs, self.nbytes - k * self.bs)
        ver, verlz, flags, ts = self.hdr
        mini = struct.pack('<BBBBIII', ver, verlz, flags, ts, usz, usz, 20 + len(blk)) + struct.pack('<I', 20) + blk
        arr = np.frombuffer(blosc.decompress(mini), '<f4')
        return float(arr[(off - k * self.bs) // 4])


def time_index(store, d):
    return (d - STORES[store][0]).days * 2          # two runs a day, 00 and 12 UTC; 00 UTC is the even one


def pick_store(d, store='auto'):
    if store != 'auto': return store
    return '2018-2022' if STORES['2018-2022'][0] <= d <= STORES['2018-2022'][1] else '2016-2024'


def plan_rebuild(p_hours, have6, cum, p24):
    """Which missing 6-hour amounts can be worked out, and from what.
    have6 = hours whose 6-hour chunk exists, cum = hours whose running-total chunk exists, p24 = hours whose 24-hour-total
    chunk exists. A known sum over a set of 6-hour buckets with exactly one unknown bucket gives that bucket:
      running total at b minus running total at a   = buckets a+6..b   (the running total is 0 at hour 0)
      24-hour total at h                            = buckets h-18..h
    Returns {hour: (kind, a, b, [other bucket hours])} for every bucket that had to be derived (wanted or stepping stone).
    The plain difference of two neighbouring running totals is tried first, then the sums that need the fewest extra chunks."""
    cs = sorted(set(cum) | {0})
    eqs = [('cum', x, y, list(range(x + 6, y + 6, 6))) for i, x in enumerate(cs) for y in cs[i + 1:]]
    eqs += [('p24', h - 24, h, list(range(h - 18, h + 6, 6))) for h in sorted(p24) if h >= 24]
    want = set(p_hours)
    def cost(e):                    # chunks to fetch that are not fetched anyway
        return (1 if e[0] == 'p24' or e[1] == 0 else 2) + sum(1 for h in e[3] if h not in want)
    eqs.sort(key=lambda e: (len(e[3]) != 1, cost(e), len(e[3]), e[2]))
    known = set(have6); how = {}; moved = True
    while moved:
        moved = False
        for kind, x, y, bk in eqs:
            u = [h for h in bk if h not in known]
            if len(u) == 1:
                how[u[0]] = (kind, x, y, [h for h in bk if h != u[0]]); known.add(u[0]); moved = True
    # keep only what the wanted hours need
    need = {}; stack = [h for h in p_hours if h not in have6 and h in how]
    while stack:
        h = stack.pop()
        if h in need: continue
        need[h] = how[h]
        stack += [o for o in how[h][3] if o not in have6]
    return need


def fetch_run(d, store, ex, p_hours):
    """one 00 UTC run -> {'p': {hour: [50 mm]}, 't': {hour: [50 K]}, 'report': {...}} ; values None where missing"""
    t0 = time.time(); b0 = STAT['bytes']
    ti = time_index(store, d)
    P6, CUM, P24, T = 'total_precipitation_6hr', 'total_precipitation', 'total_precipitation_24hr', 'temperature'
    def path(var, h): return PATH.format(store=store, var=var, key=f'{ti}.0.{h // 6}.0.0' + ('.0' if var == T else ''))
    failed = []; heads = {}
    def head(job):
        var, h = job
        try: return job, Chunk(path(var, h), 3 if var == T else 1), None
        except Missing: return job, None, None
        except Exception as e: return job, None, str(e)
    def get_heads(jobs):
        for job, ch, err in ex.map(head, [j for j in jobs if j not in heads]):
            heads[job] = ch
            if err: failed.append(f'{job[0]} +{job[1]}h: {err}')
    get_heads([(P6, h) for h in p_hours] + [(T, h) for h in T_HOURS])
    gone = [h for h in p_hours if heads[(P6, h)] is None]
    plan = {}
    if gone and not failed:
        # look (16 KB each, no data yet) at what else is there around the run: 6-hour amounts just outside the wanted
        # hours, the running total and the 24-hour totals, to hour 264
        span = list(range(6, 265, 6))
        get_heads([(P6, h) for h in span] + [(CUM, h) for h in span] + [(P24, h) for h in span if h >= 24])
        plan = plan_rebuild(p_hours, {h for h in span if heads.get((P6, h))}, {h for h in span if heads.get((CUM, h))}, {h for h in span if heads.get((P24, h))})
    # the chunks whose values are needed
    use = {(P6, h) for h in p_hours if heads[(P6, h)]} | {(T, h) for h in T_HOURS if heads[(T, h)]}
    for h, (kind, x, y, others) in plan.items():
        use |= {(P6, o) for o in others if o not in plan}
        use |= ({(CUM, y)} | ({(CUM, x)} if x > 0 else set())) if kind == 'cum' else {(P24, y)}
    def val(task):
        job, m = task
        try: return task, heads[job].value(m), None
        except Exception as e: return task, None, str(e)
    vals = {}
    for (job, m), v, err in ex.map(val, [(job, m) for job in sorted(use) for m in range(NMEM)]):
        vals.setdefault(job, [None] * NMEM)[m] = None if v is None or v != v else v * (1.0 if job[0] == T else 1000.0)   # m -> mm
        if err: failed.append(f'{job[0]} +{job[1]}h member {m + 1}: {err}')
    out = {'p': {}, 't': {}}
    rep = {'init': d.strftime('%Y%m%d'), 'store': store, 'time_index': ti, 'p_direct': [], 'p_rebuilt': [], 'p_rebuilt_how': {},
           'p_missing': [], 't_missing': [], 'short_members': [], 'failed': failed}
    six = {h: vals[(P6, h)] for (v, h) in vals if v == P6}          # unclipped 6-hour amounts, per member
    def solve(h):
        if h in six: return six[h]
        kind, x, y, others = plan[h]
        if kind == 'cum':
            tot = vals[(CUM, y)] if x == 0 else [None if p is None or q is None else p - q for p, q in zip(vals[(CUM, y)], vals[(CUM, x)])]
        else:
            tot = vals[(P24, y)]
        res = list(tot)
        for o in others:
            ov = solve(o)
            res = [None if r is None or w is None else r - w for r, w in zip(res, ov)]
        six[h] = res
        return res
    if not failed:
        for h in p_hours:
            if heads[(P6, h)]:
                rep['p_direct'].append(h)
            elif h in plan:
                solve(h); kind, x, y, others = plan[h]
                rep['p_rebuilt'].append(h)
                rep['p_rebuilt_how'][h] = (f'running total +{y}h minus +{x}h' if kind == 'cum' else f'24-hour total ending +{y}h') + (f' minus 6-hour amounts {others}' if others else '')
            else:
                rep['p_missing'].append(h); continue
            out['p'][h] = [None if v is None else max(0.0, v) for v in six[h]]
        for h in T_HOURS:
            if (T, h) in vals: out['t'][h] = vals[(T, h)]
            else: rep['t_missing'].append(h)
    for kind in ('p', 't'):
        for h, a in out[kind].items():
            n = sum(v is not None for v in a)
            if n != NMEM: rep['short_members'].append([kind, h, n])
            if kind == 't' and any(v is not None and not 180 < v < 330 for v in a): failed.append(f't +{h}h: value out of range')
            if kind == 'p' and any(v is not None and not v < 500 for v in a): failed.append(f'p +{h}h: value out of range')
    rep['n_p'] = len(out['p']); rep['n_t'] = len(out['t'])
    rep['complete'] = not rep['p_missing'] and not rep['t_missing'] and not rep['short_members'] and not failed
    rep['absent'] = rep['n_p'] == 0 and rep['n_t'] == 0 and not failed
    rep['seconds'] = round(time.time() - t0, 1); rep['bytes'] = STAT['bytes'] - b0
    out['report'] = rep
    return out


def cache_path(out_dir, store, d):
    return os.path.join(out_dir, '.cache', store, d.strftime('%Y%m%d') + '.json')


def get_run(d, store, ex, p_hours, out_dir, passes=3, log=print):
    """the run from its cache, else fetched (again, up to `passes` times, while requests keep failing) and cached"""
    cp = cache_path(out_dir, store, d)
    key = {'version': VERSION, 'store': store, 'p_hours': list(p_hours), 't_hours': T_HOURS, 'ilat': ILAT, 'ilon': ILON}
    if os.path.exists(cp):
        try:
            j = json.load(open(cp))
            if j.get('key') == key and not j['report']['failed']:
                j['report']['from_cache'] = True
                return {'p': {int(h): a for h, a in j['p'].items()}, 't': {int(h): a for h, a in j['t'].items()}, 'report': j['report']}
        except Exception:
            pass
    for k in range(passes):
        r = fetch_run(d, store, ex, p_hours)
        if not r['report']['failed']: break
        log(f"  {d}: {len(r['report']['failed'])} requests failed (pass {k + 1}): {r['report']['failed'][:2]}")
        time.sleep(20)
    if not r['report']['failed']:
        os.makedirs(os.path.dirname(cp), exist_ok=True)
        tmp = cp + '.tmp'
        json.dump({'key': key, 'p': r['p'], 't': r['t'], 'report': r['report']}, open(tmp, 'w'))
        os.replace(tmp, cp)
    return r


def rows_of(r):
    init = r['report']['init']; rows = []
    for m in range(NMEM):
        for kind in ('t', 'p'):
            for h in sorted(r[kind]):
                v = r[kind][h][m]
                if v is not None: rows.append(f'{init},{m + 1},{kind},{h},{v:.2f}')
    return rows


def month(ym, store, out_dir, threads, p_hours, any_month=False, max_days=0):
    y, mo = int(ym[:4]), int(ym[5:7])
    if not any_month and mo not in (11, 12, 1, 2, 3):
        sys.exit(f'{ym}: only Nov-Mar months are fetched (--any-month to lift)')
    days = [dt.date(y, mo, k) for k in range(1, calendar.monthrange(y, mo)[1] + 1)]
    if max_days: days = days[:max_days]          # for a quick test only
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time(); reports = []; lines = []; bad = 0
    with cf.ThreadPoolExecutor(threads) as ex:
        for d in days:
            s = pick_store(d, store)
            if not STORES[s][0] <= d <= STORES[s][1]:
                reports.append({'init': d.strftime('%Y%m%d'), 'store': s, 'outside_store': True}); continue
            r = get_run(d, s, ex, p_hours, out_dir); rep = r['report']; reports.append(rep)
            if rep['failed']: bad += 1
            else: lines += rows_of(r)
            print(f"{d} {s}: p {rep['n_p']}/{len(p_hours)} (rebuilt {len(rep['p_rebuilt'])}, missing {len(rep['p_missing'])}), "
                  f"t {rep['n_t']}/{len(T_HOURS)}, {'cache' if rep.get('from_cache') else '%.0f s, %.0f MB' % (rep['seconds'], rep['bytes'] / 1e6)}"
                  f"{' FAILED' if rep['failed'] else ''}; total {time.time() - t0:.0f} s", flush=True)
    real = [r for r in reports if not r.get('outside_store')]
    summary = {
        'month': ym, 'grid_point': {'lat': -90 + ILAT * 0.25, 'lon': ILON * 0.25 - 360}, 'members': NMEM, 'member_numbers': '1..50 (no control run)',
        'p_hours': list(p_hours), 't_hours': T_HOURS, 'days_in_month': len(days), 'runs_in_store': len(real),
        'runs_with_data': sum(1 for r in real if not r['failed'] and not r['absent']),
        'runs_complete': sum(1 for r in real if r['complete']),
        'runs_absent': [r['init'] for r in real if r['absent']],
        'runs_failed': [r['init'] for r in real if r['failed']],
        'p_leads_direct': sum(len(r['p_direct']) for r in real), 'p_leads_rebuilt': sum(len(r['p_rebuilt']) for r in real),
        'p_leads_missing': sum(len(r['p_missing']) for r in real), 't_leads_missing': sum(len(r['t_missing']) for r in real),
        'leads_with_fewer_than_50_members': sum(len(r['short_members']) for r in real),
        'seconds_this_invocation': round(time.time() - t0, 1), 'bytes_this_invocation': STAT['bytes'], 'requests': STAT['requests'], 'retries': STAT['retries'],
        'seconds_all_runs': round(sum(r.get('seconds', 0) for r in real), 1), 'bytes_all_runs': sum(r.get('bytes', 0) for r in real),
        'threads': threads, 'status': 'incomplete: some requests kept failing, run again' if bad else 'ok', 'rows': len(lines)}
    json.dump({'summary': summary, 'runs': reports}, open(os.path.join(out_dir, f'{ym}.report.json'), 'w'), indent=1)
    if bad:
        print(f'{ym}: {bad} runs had requests that kept failing; no CSV written, run again (finished runs are cached)'); return 2
    out = os.path.join(out_dir, f'{ym}.csv.gz')
    with gzip.open(out + '.tmp', 'wt') as f:
        f.write('init,member,kind,hour,value\n')
        for ln in lines: f.write(ln + '\n')
    os.replace(out + '.tmp', out)
    print(f"done {ym}: {summary['runs_with_data']} runs ({summary['runs_complete']} complete), {len(lines)} rows, "
          f"p rebuilt {summary['p_leads_rebuilt']} / missing {summary['p_leads_missing']}, t missing {summary['t_leads_missing']}, "
          f"{summary['seconds_this_invocation']:.0f} s, {STAT['bytes'] / 1e6:.0f} MB now ({summary['bytes_all_runs'] / 1e6:.0f} MB for all runs) -> {out}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('cmd', choices=('month', 'run')); ap.add_argument('when')
    ap.add_argument('--store', default='auto', choices=('auto',) + tuple(STORES))
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))
    ap.add_argument('--threads', type=int, default=16)
    ap.add_argument('--p-from', type=int, default=24, help='first precipitation hour (24 = as stored; 6 for all)')
    ap.add_argument('--any-month', action='store_true')
    ap.add_argument('--max-days', type=int, default=0, help='only the first N days of the month (testing)')
    a = ap.parse_args()
    p_hours = list(range(a.p_from, 241, 6))
    if a.cmd == 'month': sys.exit(month(a.when, a.store, a.out, a.threads, p_hours, a.any_month, a.max_days))
    d = dt.date.fromisoformat(a.when); s = pick_store(d, a.store)
    with cf.ThreadPoolExecutor(a.threads) as ex: r = get_run(d, s, ex, p_hours, a.out)
    print(json.dumps(r['report']))
    return 2 if r['report']['failed'] else 0


if __name__ == '__main__':
    sys.exit(main())
