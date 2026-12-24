#!/usr/bin/env python3
"""National Blend of Models (NBM) at the Yosemite Valley grid point, as a person has it at 7 AM Eastern.
  python3 nbm_read.py YYYY-MM-DD [--mode full|screen] [--show]

Run read: the 07 UTC cycle of the morning (complete on the public archive about 08:35 UTC = 3:35 AM Eastern; the hourly
cycles after it repeat it beyond 36 hours). Host: noaa-nbm-grib2-pds.s3.amazonaws.com only. Byte-range reads of single
fields (the .idx file says where each field sits), every value cached in cache/<day>.json.
Per six-hour period ending 18 UTC D, 00 UTC D+1, ... 00 UTC D+10 (38 periods, forecast hours 11, 17, ... 233):
  asnow  cell snow (in)            apcp  precipitation (mm)       slv  snow level (m) at the period end
and for chosen days: sky cover (%) at 18, 21, 00 UTC and the 24-hour snow percentiles (cell, in) ending 00 UTC.
Modes: screen = cell snow for every period, the snow level where there is snow; precipitation only if 2 in+ of floor snow
shows in three report days. full = precipitation and snow level for every (wet) period as well.
Winters before Sep 2022 have no snow-level grid: the Wawona text bulletin (WWNC1, 100s of ft, 12-hourly to hour 185) stands in.
Needs: pip install eccodes numpy."""
import sys, os, json, time, threading, datetime as dt, urllib.request, urllib.error, concurrent.futures as cf, re
import numpy as np, eccodes as ec
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache'); os.makedirs(CACHE, exist_ok=True)
B = 'https://noaa-nbm-grib2-pds.s3.amazonaws.com'
LAT, LON = 37.7456, -119.5936
NX, NY, IDX = 2345, 1597, 1749789           # the grid has not changed since 2020 (checked on every field read)
I0, J0 = IDX % NX, IDX // NX
NB = [(J0 + dj) * NX + (I0 + di) for dj in (-1, 0, 1) for di in (-1, 0, 1)]      # 3 x 3 cells around the point (centre = [4])
CYC = 7
M_ALL = list(range(38))                     # period m ends at forecast hour 11 + 6 m
FLOOR_M = 1250.0
STATS = dict(req=0, bytes=0, t0=time.time())
_declock = threading.Lock(); _statlock = threading.Lock()
POOL = cf.ThreadPoolExecutor(int(os.environ.get('NBM_THREADS', '6')))

def get(url, rng=None, tries=4):
    last = None
    for k in range(tries):
        try:
            h = {'User-Agent': 'storm-study'}
            if rng: h['Range'] = rng if isinstance(rng, str) else f'bytes={rng[0]}-{rng[1]}'
            b = urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=90).read()
            with _statlock: STATS['req'] += 1; STATS['bytes'] += len(b)
            return b
        except urllib.error.HTTPError as e:
            if e.code in (404, 403, 416): return None
            last = e
        except Exception as e: last = e
        time.sleep(1.5 * (k + 1))
    raise RuntimeError(f'{url}: {type(last).__name__}: {str(last)[:80]}')

def fh_of(m, fh0=11): return fh0 + 6 * m
def url_of(d, fh, cyc=CYC): return f'{B}/blend.{d:%Y%m%d}/{cyc:02d}/core/blend.t{cyc:02d}z.core.f{fh:03d}.co.grib2'

def index(d, fh, cyc=CYC):
    """{key: (first byte, last byte)} for the fields used, from the .idx file; None if the file is not there"""
    t = get(url_of(d, fh, cyc) + '.idx')
    if not t: return None
    rows = [l.split(':') for l in t.decode().strip().split('\n')]; out = {}
    for i, r in enumerate(rows):
        if len(r) < 7: continue
        a = int(r[1]); b = int(rows[i + 1][1]) - 1 if i + 1 < len(rows) else ''
        var, lev, per, ext = r[3], r[4], r[5], r[6]
        key = None
        if var == 'ASNOW' and per.startswith(f'{fh - 6}-{fh} hour acc') and ext == '': key = 'asnow'
        elif var == 'APCP' and per.startswith(f'{fh - 6}-{fh} hour acc') and ext == '': key = 'apcp'
        elif var == 'SNOWLVL' and ext == '': key = 'slv'
        elif var == 'TCDC' and lev == 'surface' and ext == '': key = 'sky'
        elif var == 'ASNOW' and per.startswith(f'{fh - 24}-{fh} hour acc'):
            if ext == '': key = 's24_mean'
            elif ext.endswith('% level'): key = 's24_p' + ext.split('%')[0]
        if key and key not in out: out[key] = (a, b)
    return out

def decode(blob):
    """the 3 x 3 cells around the valley point from one GRIB message"""
    with _declock:
        g = ec.codes_new_from_message(blob)
        try:
            if ec.codes_get(g, 'Nx') != NX or ec.codes_get(g, 'Ny') != NY: raise ValueError('the grid changed')
            v = ec.codes_get_values(g)
            miss = ec.codes_get(g, 'missingValue')
        finally: ec.codes_release(g)
    return [None if (x == miss or x > 9.0e3 or x != x) else float(x) for x in v[NB]]

UNIT = dict(asnow=39.3701, apcp=1.0, slv=1.0, sky=1.0)
def field(d, fh, key, ix, cyc=CYC):
    """value at the point (and the 3x3) or None if the field is not in the file"""
    if ix is None or key not in ix: return None
    blob = get(url_of(d, fh, cyc), ix[key])
    if not blob: return None
    u = 39.3701 if key.startswith('s24') or key == 'asnow' else 1.0
    v = decode(blob)
    return [None if x is None else round(x * u, 3) for x in v]

# ---------------------------------------------------------------- the Wawona text bulletin (snow level before Sep 2022)
def text_slv(d, cyc=CYC):
    """{forecast hour: snow level m} from the NBE bulletin for WWNC1 (the record sits in the last 700 kB of the file)"""
    t = get(f'{B}/blend.{d:%Y%m%d}/{cyc:02d}/text/blend_nbetx.t{cyc:02d}z', 'bytes=-900000')
    if not t: return {}
    t = t.decode('latin-1'); k = t.find('\n WWNC1 ')
    if k < 0: return {}
    rec = t[k + 1:].split('\n \n')[0].split('\n')[:40]; rows = {}
    for line in rec[1:]:
        if not line.strip(): break
        lab = line[1:4]; rows[lab] = [x for x in line[4:].replace('|', ' ').split()]
    if 'FHR' not in rows or 'SLV' not in rows: return {}
    fhr = [int(x) for x in rows['FHR']]; out = {}
    def col(lab):
        v = rows.get(lab, [])
        return v[:len(fhr)] if len(v) >= len(fhr) else None
    slv = col('SLV'); res = dict(slv={}, q12={}, s12={}, sky={}, psn={})
    for lab, name, f in (('SLV', 'slv', 30.48), ('Q12', 'q12', 0.254), ('S12', 's12', 0.1), ('SKY', 'sky', 1.0), ('PSN', 'psn', 1.0)):
        v = col(lab)
        if v:
            for h, x in zip(fhr, v):
                try: res[name][h] = round(int(x) * f, 2)
                except ValueError: pass
    return res

def slv_from_text(tx, fh):
    """straight line between the 12-hourly values; held at the ends"""
    s = tx.get('slv') or {}
    if not s: return None
    hs = sorted(int(h) for h in s); g = {int(h): v for h, v in s.items()}
    if fh <= hs[0]: return g[hs[0]]
    if fh >= hs[-1]: return g[hs[-1]]
    for a, b in zip(hs, hs[1:]):
        if a <= fh <= b: return g[a] + (g[b] - g[a]) * (fh - a) / (b - a)

# ---------------------------------------------------------------- one run
def cpath(d): return os.path.join(CACHE, f'{d:%Y%m%d}.json')
def load(d):
    p = cpath(d)
    return json.load(open(p)) if os.path.exists(p) else None
def save(d, R):
    tmp = cpath(d) + '.tmp'; json.dump(R, open(tmp, 'w')); os.replace(tmp, cpath(d))

def c(v): return None if v is None else v[4]          # the centre cell

def floor_daily(R, bar=FLOOR_M, how='end'):
    """floor snow (in) per report day n = 1..9 (and n = 0: this morning's one period); None where a piece is missing"""
    P = R['p']; out = {}
    def fs(m):
        p = P.get(str(m))
        if p is None or p.get('asnow') is None: return None
        a = p['asnow'][4]
        if a is None: return None
        if a < 0.005: return 0.0
        s = lvl(R, m, how)
        if s is None: return None
        return a if s <= bar else 0.0
    out[0] = fs(0)
    for n in range(1, 10):
        v = [fs(m) for m in range(4 * n - 3, 4 * n + 1)]
        out[n] = None if None in v else sum(v)
    return out
def lvl(R, m, how='end'):
    P = R['p']
    def one(mm):
        p = P.get(str(mm))
        if p is not None and p.get('slv') is not None and p['slv'][4] is not None: return p['slv'][4]
        if R.get('text'): return slv_from_text(R['text'], fh_of(mm, R.get('fh0', 11)))
        return None
    e = one(m)
    if how == 'end' or m == 0: return e
    s = one(m - 1)
    return e if s is None else None if e is None else (s + e) / 2

def read(d, mode='screen', extra_sky_days=(), force_full=False, log=None):
    """read (or extend from the cache) the 07 UTC run of morning d. Returns the record."""
    R = load(d) or dict(day=str(d), cycle=CYC, mode=None, p={}, sky={}, s24={}, missing=[], notes=[])
    P = R['p']
    sky_need = [n for n in extra_sky_days if str(n) not in R['sky'] and 0 <= n <= 9]
    if not sky_need and (R['mode'] == 'full' or (R['mode'] == 'screen' and mode == 'screen' and not force_full)): return R
    # index files (one per period, cached in the record as byte ranges). If the 07 UTC cycle is not in the archive at all
    # (whole days are missing in places), the 19 UTC cycle of the day before stands in (12 h older; flagged in the record)
    ixs = R.setdefault('ix', {})
    rd, cyc, fh0 = (dt.date.fromisoformat(R['run_date']) if 'run_date' in R else d), R.get('cyc', CYC), R.get('fh0', 11)
    if 'run_date' not in R:
        if index(d, 11) is None and index(d, 17) is None and index(d, 41) is None:
            y = d - dt.timedelta(days=1)
            for rd, cyc, fh0 in ((y, 19, 23), (y, 13, 29)):
                if index(rd, fh0, cyc) is not None or index(rd, fh0 + 30, cyc) is not None: break
            R['notes'].append(f'the 07 UTC cycle is not in the archive: the {cyc} UTC cycle of the day before is read instead')
        R['run_date'], R['cyc'], R['fh0'], R['cycle'] = str(rd), cyc, fh0, cyc
    need = [m for m in M_ALL if str(m) not in ixs]
    for m, ix in zip(need, POOL.map(lambda m: index(rd, fh_of(m, fh0), cyc), need)):
        ixs[str(m)] = ix
    def fetch(key, ms):
        ms = [m for m in ms if ixs.get(str(m)) and key in ixs[str(m)] and key not in P.setdefault(str(m), {})]
        for m, v in zip(ms, POOL.map(lambda m: field(rd, fh_of(m, fh0), key, {k: tuple(x) for k, x in ixs[str(m)].items()}, cyc), ms)):
            P[str(m)][key] = v
    absent = [m for m in M_ALL if not ixs.get(str(m))]
    if absent and not R['missing']: R['missing'] = [fh_of(m, fh0) for m in absent]
    # stage 1: cell snow, every period
    fetch('asnow', M_ALL)
    has_grid_slv = any(ixs.get(str(m)) and 'slv' in ixs[str(m)] for m in M_ALL)
    if not has_grid_slv and 'text' not in R:
        try: R['text'] = text_slv(rd, cyc)
        except Exception as e: R['text'] = {}; R['notes'].append('text bulletin: ' + str(e)[:60])
    # stage 2: the snow level wherever the cell has snow
    snowy = [m for m in M_ALL if P.get(str(m), {}).get('asnow') and (P[str(m)]['asnow'][4] or 0) >= 0.005]
    if has_grid_slv: fetch('slv', snowy)
    fd = floor_daily(R); v = [fd.get(n) or 0.0 for n in range(0, 10)]
    best3 = max(sum(v[n:n + 3]) for n in range(0, 8))
    R['screen_best3_in'] = round(best3, 2)
    if mode == 'full' or force_full or best3 >= 2.0:
        fetch('apcp', M_ALL)
        if has_grid_slv:
            wetm = [m for m in M_ALL if P.get(str(m), {}).get('apcp') and (P[str(m)]['apcp'][4] or 0) >= 0.25]
            fetch('slv', wetm)
        R['mode'] = 'full'
    else:
        R['mode'] = 'screen'
    # sky cover on asked days (18, 21, 00 UTC of D+n) and the 24 h snow percentiles ending 00 UTC of D+n+1 ... (asked days only)
    for n in extra_sky_days:
        if str(n) in R['sky'] or not (0 <= n <= 9): continue
        hrs = [24 * n + fh0, 24 * n + fh0 + 3, 24 * n + fh0 + 6]
        def sk(fh):
            ix = index(rd, fh, cyc)
            return field(rd, fh, 'sky', ix, cyc)
        R['sky'][str(n)] = [c(x) for x in POOL.map(sk, hrs)]
    save(d, R)
    return R

def pct24(d, R, days):
    """24-hour cell snow percentiles (in) for the 24 h ending 00 UTC of D+n+1 (4 PM Pacific of day n), asked days"""
    for n in days:
        if str(n) in R['s24'] or not (0 <= n <= 9): continue
        rd, cyc, fh0 = dt.date.fromisoformat(R.get('run_date', str(d))), R.get('cyc', CYC), R.get('fh0', 11)
        fh = 24 * n + fh0 + 6; ix = index(rd, fh, cyc)
        if not ix: continue
        keys = [k for k in ('s24_p10', 's24_p50', 's24_p90', 's24_mean') if k in ix]
        R['s24'][str(n)] = {k[4:]: c(v) for k, v in zip(keys, POOL.map(lambda k: field(rd, fh, k, ix, cyc), keys))}
    save(d, R)
    return R

if __name__ == '__main__':
    d = dt.date.fromisoformat(sys.argv[1]); mode = sys.argv[sys.argv.index('--mode') + 1] if '--mode' in sys.argv else 'full'
    t = time.time(); R = read(d, mode)
    import nbm_rule as NR
    if '--watch' in sys.argv:      # for watch.py: one JSON object, the reading in short
        r = NR.Reading(R); s5, s3 = r.level(5), r.level(3); best = s5[1] if s5[0] == 'FLY' else s3[1] if s3[0] == 'FLY' else (s5[1] or s3[1])
        print(json.dumps(dict(run=f"{R.get('cyc', 7):02d} UTC" + ('' if R.get('cyc', 7) == 7 else ' of the day before'), mode=R.get('mode'),
                              largest_3day_floor_in=None if r.best3() is None else round(r.best3(), 1), largest_3day_cell_in=None if r.best3('cell') is None else round(r.best3('cell'), 1),
                              level_5in=s5[0], level_3in=s3[0], storm=best, tomorrow_dry=None if not r.full else r.wet(1) is False,
                              floor_snow_in_by_day={str(r.D + n * NR.day): (None if r.s.get(n) is None else round(r.s[n], 1)) for n in range(1, 10)},
                              lines=NR.lines(R), notes=R.get('notes'))))
    elif '--line' in sys.argv: print('\n'.join(NR.lines(R)))
    else: print(json.dumps(NR.summary(R), indent=1))
    print(f"{STATS['req']} requests, {STATS['bytes'] / 1e6:.0f} MB, {time.time() - t:.0f} s", file=sys.stderr)
