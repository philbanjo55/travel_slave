"""Two more checks on the overlap runs already in out_validate/.cache (no big fetch):
 1. thresholds: how many of members 1-50 are over X mm in days 2-5 (hours 30..120) and over the whole 24..234 h, WB2 vs stored
 2. is 37.75 N 119.50 W the same point as the stored file's? compare the 8 neighbours too (one wet lead, one temperature lead)
  python3 validate_more.py <stored ecmwf dir> YYYY-MM-DD ..."""
import sys, os, csv, gzip, json, struct, datetime as dt, concurrent.futures as cf
import numpy as np
import wb2_fetch as W
from numcodecs import blosc
sdir, dates = sys.argv[1], sys.argv[2:]
here = os.path.dirname(os.path.abspath(__file__))
def stored(init):
    F = {}
    for r in csv.DictReader(gzip.open(os.path.join(sdir, f'{init[:4]}-{init[4:6]}.csv.gz'), 'rt')):
        if r['init'] == init: F.setdefault(r['kind'], {}).setdefault(int(r['hour']), {})[int(r['member'])] = float(r['value'])
    return F
TH = [10, 20, 40, 60, 80, 100, 127]
agree = {x: [0, 0] for x in ('d25', 'all')}; pool = {'p': [], 't': [], 'ptot': []}
print('members (of 50) over the threshold, WB2 / stored; in brackets how many of the 50 members get a different answer')
for ds in dates:
    init = ds.replace('-', ''); j = json.load(open(os.path.join(here, 'out_validate/.cache/2016-2024', init + '.json'))); S = stored(init)
    hrs = [h for h in range(24, 235, 6) if str(h) in j['p']]
    Wp = np.array([j['p'][str(h)] for h in hrs]).T; Sp = np.array([[S['p'][h][m] for h in hrs] for m in range(1, 51)])
    th = [h for h in W.T_HOURS if str(h) in j['t']]
    Wt = np.array([j['t'][str(h)] for h in th]).T; St = np.array([[S['t'][h][m] for h in th] for m in range(1, 51)])
    pool['p'].append(np.round(Wp, 2) - Sp); pool['t'].append(np.round(Wt, 2) - St); pool['ptot'].append((Wp.sum(1), Sp.sum(1)))
    i25 = [i for i, h in enumerate(hrs) if 30 <= h <= 120]
    line = f'{init}:'
    for name, idx in (('days 2-5', i25), ('24-234 h', list(range(len(hrs))))):
        a, b = Wp[:, idx].sum(1), Sp[:, idx].sum(1)
        line += f'\n   {name} (stored mean {b.mean():.0f} mm, WB2 {a.mean():.0f} mm): ' + '  '.join(f'>={x}: {(a >= x).sum()}/{(b >= x).sum()} [{((a >= x) != (b >= x)).sum()}]' for x in TH)
        k = 'd25' if name == 'days 2-5' else 'all'
        for x in TH: agree[k][0] += int(((a >= x) != (b >= x)).sum()); agree[k][1] += 50
    print(line)
P = np.concatenate([x.ravel() for x in pool['p']]); T = np.concatenate([x.ravel() for x in pool['t']])
tw = np.concatenate([a for a, b in pool['ptot']]); ts = np.concatenate([b for a, b in pool['ptot']])
print(f"\npooled over {len(dates)} runs: p {P.size} values, mean |diff| {np.abs(P).mean():.3f} mm, bias {P.mean():+.3f} mm, exactly equal {100 * (np.abs(P) < 0.005).mean():.0f}%, within 0.5 mm {100 * (np.abs(P) <= 0.5).mean():.0f}%, within 2 mm {100 * (np.abs(P) <= 2).mean():.1f}%")
print(f"   t {T.size} values, mean |diff| {np.abs(T).mean():.3f} K, bias {T.mean():+.3f} K, exactly equal {100 * (np.abs(T) < 0.005).mean():.0f}%, within 0.5 K {100 * (np.abs(T) <= 0.5).mean():.0f}%, max {np.abs(T).max():.2f} K")
print(f"   member 10-day totals: {tw.size} member-runs, WB2 mean {tw.mean():.1f} mm vs stored {ts.mean():.1f} mm ({100 * (tw.mean() / ts.mean() - 1):+.1f}%), correlation {np.corrcoef(tw, ts)[0, 1]:.4f}, mean |diff| {np.abs(tw - ts).mean():.2f} mm")
print(f"   threshold answers that differ: days 2-5 {agree['d25'][0]} of {agree['d25'][1]} member-threshold pairs, whole run {agree['all'][0]} of {agree['all'][1]}")

# 2. neighbours
def at(ch, m, ilat, ilon, lev=None, cache={}):
    off = (((m * ch.nlev + (lev or 0)) * W.NLAT + ilat) * W.NLON + ilon) * 4; k = off // ch.bs
    if (ch.path, k) not in cache:
        a = int(ch.starts[k]); jx = int(np.searchsorted(ch.order, a)) + 1; b = int(ch.order[jx]) if jx < len(ch.order) else ch.cbytes
        blk, _ = W.get_range(ch.path, a, b); usz = min(ch.bs, ch.nbytes - k * ch.bs); ver, verlz, flags, tsz = ch.hdr
        cache[(ch.path, k)] = np.frombuffer(blosc.decompress(struct.pack('<BBBBIII', ver, verlz, flags, tsz, usz, usz, 20 + len(blk)) + struct.pack('<I', 20) + blk), '<f4')
    return float(cache[(ch.path, k)][(off - k * ch.bs) // 4])
for ds, hp, ht in (('2024-03-01', 30, 36), ('2024-11-22', 36, 48)):
    d = dt.date.fromisoformat(ds); init = ds.replace('-', ''); S = stored(init); ti = W.time_index('2016-2024', d)
    for var, h, nlev, lev, kind, scale in (('total_precipitation_6hr', hp, 1, None, 'p', 1000.0), ('temperature', ht, 3, W.ILEV, 't', 1.0)):
        try: ch = W.Chunk(W.PATH.format(store='2016-2024', var=var, key=f'{ti}.0.{h // 6}.0.0' + ('.0' if nlev == 3 else '')), nlev)
        except W.Missing: print(ds, var, h, 'chunk missing, skipped'); continue
        s = np.array([S[kind][h][m] for m in range(1, 51)])
        print(f"\n{init} {kind} +{h}h (stored mean {s.mean():.2f}): mean |WB2 - stored| over the 50 members at each point (rows north to south 38.00, 37.75, 37.50; columns west to east 119.75, 119.50, 119.25 W)")
        with cf.ThreadPoolExecutor(16) as ex:
            for dl in (1, 0, -1):
                row = []
                for dn in (-1, 0, 1):
                    v = np.array(list(ex.map(lambda m: at(ch, m, W.ILAT + dl, W.ILON + dn, lev), range(50)))) * scale
                    row.append(f'{np.abs(v - s).mean():7.3f}')
                print('   ' + ' '.join(row) + ('   <- the point used is the middle one' if dl == 0 else ''))
