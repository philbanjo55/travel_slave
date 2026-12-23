"""Shared loader for the rain/snow study. Reads the stored forecasts (read-only source) into numpy arrays, cached here."""
import sys, os, pickle, gzip, csv, glob, datetime as dt
import numpy as np
SRC = '/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
_argv = sys.argv[:]; sys.argv = ['x', 'x']
sys.path.insert(0, SRC)
import chase as C
sys.argv = _argv
D = dt.date; day = dt.timedelta(days=1)
# the valley station file holds another (much colder, snow-covered) site's reports on 2-14 Jan 2024 (TMIN to -25 C, 24 in of
# snow depth, while Hetch Hetchy had 0-7 in): dropped here so Hetch Hetchy stands in. IMP_KEEP_BAD=1 keeps them (the stored tests).
BAD_VALLEY = [D(2024, 1, 2) + dt.timedelta(days=k) for k in range(13)]
if os.environ.get('IMP_KEEP_BAD') != '1':
    for _d in BAD_VALLEY: C.VAL.pop(_d, None)
SETS = ('reforecast', 'gefs11', 'gefs', 'ecmwf')
SCALE = {'reforecast': 0.740, 'gefs': 0.725, 'gefs11': 1.348, 'ecmwf': 0.907}
HOURS = list(range(0, 241, 6))           # index = hour // 6
RT = np.array([a for a, b in C.RATIO], float); RV = np.array([b for a, b in C.RATIO], float)

def ratio_cur(tc):
    """the watcher's curve, vectorised (tc in C); identical to chase.ratio"""
    return np.interp(tc, RT, RV, left=RV[0], right=0.0)

def load(src):
    """{init: (P[m, 41] mm in the 6 h ending at hour, T[m, 41] K with chase.t_at filling)} ; NaN = missing"""
    f = os.path.join(CACHE, 'fc_' + src + '.pkl')
    if os.path.exists(f): return pickle.load(open(f, 'rb'))
    F = C.load_fc(src); out = {}
    for init, mem in F.items():
        keys = sorted(mem)
        P = np.full((len(keys), 41), np.nan); T = np.full((len(keys), 41), np.nan)
        for k, key in enumerate(keys):
            p, t = mem[key]
            for h, v in p.items():
                if 0 <= h <= 240 and h % 6 == 0: P[k, h // 6] = v
            for h in range(6, 241, 6):
                v = C.t_at(t, h)
                if v is not None: T[k, h // 6] = v
        out[init] = (P, T)
    pickle.dump(out, open(f, 'wb'))
    return out

def report(P, T, n, curve=ratio_cur):
    """report day n (1..9): per version water (mm), snow by `curve` (in, unscaled), precip-weighted T850 (C), mean T850 (C).
    NaN where the version does not cover the day (as chase.Member)."""
    idx = [(n * 24 + k) // 6 for k in (0, 6, 12, 18)]
    p = P[:, idx]; t = T[:, idx] - 273.15
    ok = ~(np.isnan(p).any(1) | np.isnan(t).any(1))
    w = np.where(ok, np.nansum(p, 1), np.nan)
    s = np.where(ok, np.nansum(p / 25.4 * curve(t), 1), np.nan)
    with np.errstate(invalid='ignore', divide='ignore'):
        tw = np.where(ok & (w > 0), np.nansum(p * t, 1) / w, np.nan)
    tm = np.where(ok, np.nanmean(t, 1), np.nan)
    return w, s, tw, tm

# ---------------------------------------------------------------- station truth per report day
def st(S, d, k):
    x = S.get(d)
    return None if x is None or k not in x else x[k]
def truth_day(d):
    """dict for the report of day d (about 8-10 AM d-1 to 8-10 AM d): snow (in, chase.snow), valley/hetch raw values"""
    o = dict(snow=C.snow(d))
    for nm, S in (('v', C.VAL), ('h', C.HET)):
        o[nm + 'snow'] = C.snow1(S, d)
        pr = st(S, d, 'PRCP'); o[nm + 'prcp'] = None if pr is None else pr / 10.0        # mm
        for k in ('TMAX', 'TMIN', 'TOBS', 'SNWD'):
            v = st(S, d, k); o[nm + k.lower()] = None if v is None else (v / 10.0 if k != 'SNWD' else v / 25.4)
        raw = st(S, d, 'SNOW'); o[nm + 'snow_raw'] = None if raw is None else raw / 25.4
    return o
def wyear(d): return C.wyear(d)
