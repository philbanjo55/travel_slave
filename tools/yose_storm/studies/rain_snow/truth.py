"""Station truth per report day: snow (as chase.snow), the water of the SAME station, snow-to-water ratio, temperatures."""
import lib, numpy as np
C = lib.C; day = lib.day
_T = {}
def T(d):
    """dict: snow (in), src ('v'|'h'|None), water (mm, same station as the snow), slr (in snow per in water, None if water < 2.5 mm),
    tmax/tmin (C, valley if present else Hetch Hetchy), report of day d"""
    if d in _T: return _T[d]
    o = lib.truth_day(d)
    v, h = o['vsnow'], o['hsnow']
    src = 'v' if v is not None else ('h' if h is not None else None)
    snow = v if v is not None else h
    water = None if src is None else o[src + 'prcp']
    # the valley gauge often has PRCP when SNOW is missing: keep its water for the amount checks
    r = dict(d=d, snow=snow, src=src, water=water, vprcp=o['vprcp'], hprcp=o['hprcp'], vsnow=v, hsnow=h,
             tmax=o['vtmax'] if o['vtmax'] is not None else o['htmax'], tmin=o['vtmin'] if o['vtmin'] is not None else o['htmin'],
             vtmax=o['vtmax'], vtmin=o['vtmin'], htmax=o['htmax'], htmin=o['htmin'])
    r['slr'] = (snow * 25.4 / water) if (snow is not None and water is not None and water >= 2.5) else None
    _T[d] = r
    return r
def sum3(d, key='snow'):
    """sum over the three reports ending on day d; None if any is unknown"""
    v = [T(d - k * day)[key] for k in range(3)]
    return None if any(x is None for x in v) else sum(v)
if __name__ == '__main__':
    import collections
    days = [lib.D(1999, 11, 1) + k * day for k in range((C.TRUTH_END - lib.D(1999, 11, 1)).days)]
    days = [d for d in days if d.month in (11, 12, 1, 2, 3, 4)]
    R = [T(d) for d in days]
    print('winter days', len(R), 'snow known', sum(r['snow'] is not None for r in R), 'from valley', sum(r['src'] == 'v' for r in R), 'hetch', sum(r['src'] == 'h' for r in R))
    wet = [r for r in R if r['slr'] is not None and r['water'] >= 6.35]
    print('wet days (water >= 0.25 in) with snow+water known:', len(wet), 'valley', sum(r['src'] == 'v' for r in wet), 'hetch', sum(r['src'] == 'h' for r in wet))
    for src in 'vh':
        w = [r for r in wet if r['src'] == src]
        print(' ', src, 'n', len(w), 'all rain (snow 0)', sum(r['snow'] == 0 for r in w), 'snow >= 1 in', sum(r['snow'] >= 1 for r in w), 'snow >= 3 in', sum(r['snow'] >= 2.99 for r in w),
              'pooled ratio', round(sum(r['snow'] for r in w) * 25.4 / sum(r['water'] for r in w), 2))
    print('ratio by station TMIN / TMAX of the report day (wet days, both stations): n, share with snow >= 1 in, pooled ratio, median ratio of snowy days')
    for key, bins in (('tmin', [(-30, -4), (-4, -2), (-2, -1), (-1, 0), (0, 1), (1, 2), (2, 4), (4, 30)]), ('tmax', [(-30, 2), (2, 4), (4, 6), (6, 8), (8, 10), (10, 13), (13, 40)])):
        for lo, hi in bins:
            b = [r for r in wet if r[key] is not None and lo <= r[key] < hi]
            if not b: continue
            sn = [r['slr'] for r in b if r['snow'] >= 1]
            print(f'  {key} {lo:>3}..{hi:<3} n {len(b):4d}  snow>=1in {sum(r["snow"] >= 1 for r in b) / len(b):.2f}  pooled ratio {sum(r["snow"] for r in b) * 25.4 / sum(r["water"] for r in b):5.2f}  median ratio when snowy {np.median(sn) if sn else float("nan"):.1f}')
    # the two stations on the same wet days
    both = [r for r in R if r['vsnow'] is not None and r['hsnow'] is not None and (r['vprcp'] or 0) >= 6.35]
    print('wet days with both stations:', len(both), 'valley snow>=1:', sum(r['vsnow'] >= 1 for r in both), 'hetch snow>=1:', sum(r['hsnow'] >= 1 for r in both),
          'agree on snow>=1:', sum((r['vsnow'] >= 1) == (r['hsnow'] >= 1) for r in both), 'valley total', round(sum(r['vsnow'] for r in both)), 'hetch total', round(sum(r['hsnow'] for r in both)))
    print('by winter: wet days with truth (valley/hetch)')
    cc = collections.Counter((C.wyear(r['d']), r['src']) for r in wet)
    print('  ', {w: (cc[(w, 'v')], cc[(w, 'h')]) for w in range(2000, 2027)})
