#!/usr/bin/env python3
"""Yosemite 'typical early March' colour: snow where at least half of the clear Sentinel-2 passes of 20 Feb - 20 Mar
(2017-2026) saw snow, for the app's snow toggle (beside the 6 Mar 2026 look and the snowy 7 Mar 2023 look).

  typ_yo.py freq   <col work>                       the snow-frequency map -> <col work>/cache/typ_freq.npz
  typ_yo.py colour <col work> --near <near.json> --near-files <dir> --det <det work>   *_typ.jpg files + <col work>/typ.json

freq: every L2A pass of tiles 11SKB and 11SKC in the window (one per tile and date: the newest processing), read at
20 m over the wide region (B03 from its 20 m overview, B11, SCL); a pixel's pass counts when SCL is not no-data,
saturated, cloud shadow, cloud or cirrus (0, 1, 3, 8, 9, 10); snow = NDSI over 0.4 and green over 0.15 (reflectance,
the -0.1 offset of baseline 04.00 on taken off). freq = snow passes / clear passes.
colour: white where freq >= 0.5 (eased over 0.4-0.6), the same method as the other two looks: wide = the 6 Mar 2026
picture's own ground with snow laid where freq says; near / close-up = NAIP turned to winter by that snow, steep ground
(40-55 deg and up) keeps the photo's rock colour (snow_colour_yo.py).
"""
import argparse, concurrent.futures as cf, json, os, shutil, sys
import numpy as np, requests
from scipy import ndimage
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import colour_yo as cy   # noqa: E402
import build_teton_colour as tc   # noqa: E402
import snow_colour_yo as sc   # noqa: E402

STAC = 'https://earth-search.aws.element84.com/v1/search'
X0 = 199980.0; RES = 20.0
WIN = ('02-20', '03-20'); YEARS = range(2017, 2027)


def grid():
    lng, lat = tc.latlng_grid(cy.REGION, 64, 64); e, n = tc.TO_UTM.transform(lng, lat)
    c0 = int((e.min() - 200 - X0) // RES); c1 = int((e.max() + 200 - X0) // RES) + 1
    ytop = n.max() + 200; ybot = n.min() - 200
    return c0, c1, ytop, ybot


def items():
    poly = dict(type='Polygon', coordinates=[[[cy.REGION['west'], cy.REGION['south']], [cy.REGION['east'], cy.REGION['south']], [cy.REGION['east'], cy.REGION['north']],
                                              [cy.REGION['west'], cy.REGION['north']], [cy.REGION['west'], cy.REGION['south']]]])
    best = {}
    for y in YEARS:
        body = dict(collections=['sentinel-2-l2a'], intersects=poly, datetime=f'{y}-{WIN[0]}T00:00:00Z/{y}-{WIN[1]}T23:59:59Z', limit=200)
        for f in requests.post(STAC, json=body, timeout=120).json()['features']:
            tile = f['id'].split('_')[1]
            if tile not in ('11SKB', '11SKC') or f['properties'].get('eo:cloud_cover', 100) > 90: continue
            k = (tile, f['properties']['datetime'][:10]); proc = int(f['id'].split('_')[3])
            if k not in best or proc > best[k][0]: best[k] = (proc, f)
    return [v[1] for v in sorted(best.values(), key=lambda v: v[1]['id'])]


def one(f, work, c0, c1, ytop, ybot, nr):
    A = f['assets']; Y0 = A['scl']['proj:transform'][5]
    r0 = int((Y0 - ytop) // RES); r1 = int((Y0 - ybot) // RES) + 1; ra, rb = max(0, r0), min(5490, r1)
    if ra >= rb: return None
    cache = os.path.join(work, 'cache', 'typ_tmp', f['id']); os.makedirs(cache, exist_ok=True)
    try:
        off = (A['green'].get('raster:bands', [{}])[0].get('offset', 0.0) or 0.0)
        scl = tc.cog_window(cache, A['scl']['href'], 0, ra, rb, c0, c1)[..., 0]
        g = tc.cog_window(cache, A['green']['href'], 1, ra, rb, c0, c1)[..., 0].astype(np.float32) * 1e-4 + off
        w = tc.cog_window(cache, A['swir16']['href'], 0, ra, rb, c0, c1)[..., 0].astype(np.float32) * 1e-4 + off
    finally:
        shutil.rmtree(cache, ignore_errors=True)
    clear = ~np.isin(scl, [0, 1, 3, 8, 9, 10])
    snow = clear & ((g - w) / np.maximum(g + w, 1e-3) > 0.4) & (g > 0.15)
    gr0 = ra - r0   # row in the global grid (row 0 = ytop)
    return f['id'], gr0, clear, snow


def freq(work):
    c0, c1, ytop, ybot = grid(); nr = int((ytop - ybot) // RES) + 1; nc = c1 - c0
    cn = np.zeros((nr, nc), np.int16); sn = np.zeros((nr, nc), np.int16); used = []
    its = sorted(items(), key=lambda f: (f['properties']['datetime'][:10], f['id']))
    print(len(its), 'passes (11SKB + 11SKC, one per tile and date, tile cloud <= 90 %)', flush=True)
    seen = np.zeros((nr, nc), bool); cur = None
    with cf.ThreadPoolExecutor(4) as ex:
        for f, res in zip(its, ex.map(lambda f: one(f, work, c0, c1, ytop, ybot, nr), its)):
            if res is None: continue
            sid, gr0, clear, snow = res; h = min(clear.shape[0], nr - gr0); w_ = clear.shape[1]
            date = f['properties']['datetime'][:10]
            if date != cur: seen[:] = False; cur = date
            # two tiles overlap: on one date a pixel counts once (the first tile with a clear look at it)
            new = clear[:h] & ~seen[gr0:gr0 + h, :w_]
            cn[gr0:gr0 + h, :w_] += new; sn[gr0:gr0 + h, :w_] += new & snow[:h]; seen[gr0:gr0 + h, :w_] |= clear[:h]
            used.append(dict(id=sid, date=date, clear=float(clear.mean()), snow=float(snow.sum() / max(1, clear.sum()))))
            print(sid, f"clear {clear.mean():.0%}, snow {snow.sum() / max(1, clear.sum()):.0%} of clear", flush=True)
    np.savez_compressed(os.path.join(work, 'cache', 'typ_freq.npz'), clear=cn, snow=sn, c0=c0, ytop=ytop, res=RES)
    json.dump(used, open(os.path.join(work, 'typ_passes.json'), 'w'), indent=1)


class Freq:
    def __init__(s, work):
        d = np.load(os.path.join(work, 'cache', 'typ_freq.npz')); s.cn = d['clear'].astype(np.float32); s.sn = d['snow'].astype(np.float32)
        s.c0 = int(d['c0']); s.ytop = float(d['ytop']); s.f = s.sn / np.maximum(s.cn, 1)

    def rc(s, lng, lat):
        e, n = tc.TO_UTM.transform(lng, lat)
        return (s.ytop - n) / RES - 0.5, (e - X0) / RES - 0.5 - s.c0

    def at(s, lng, lat, what='f'):
        r, c = s.rc(lng, lat); a = getattr(s, what)
        return ndimage.map_coordinates(a, [r, c], order=1, mode='nearest')


def ease(f): return tc.smooth(f, 0.4, 0.6)


def colour(a):
    F = os.path.join(a.work, 'files'); Q = Freq(a.work); rows = dict(wide=None, near=[], detail=[])
    # wide: the 6 Mar 2026 picture's ground (light divided out, as colour_yo.wide), snow laid where freq >= 0.5
    only = a.only.split(',') if getattr(a, 'only', None) else None   # --only: just these close-up boxes (no wide, no near)
    win = cy.Winter(a.work); n = tc.WIDE_PX; lng, lat = tc.latlng_grid(cy.REGION, n, n)
    if not only:
        if not os.path.exists(os.path.join(a.work, 'cache', 'wide_E.npy')): cy.wide(a.work, win, name='_wide_E_rebuild.jpg')   # the light of 6 Mar 2026 only
        col, ndsi, green, used = win.sample(lng, lat); E = np.load(os.path.join(a.work, 'cache', 'wide_E.npy')).astype(np.float32)
        E = np.clip(E, 0.22, 1.6); refl = col * 0.255
        fs26 = tc.snow_frac(col, ndsi, green, E); ft = ease(Q.at(lng, lat))
        bare = np.clip(refl / E[..., None] * 1.25, 0, 1); g = bare @ np.array([0.3, 0.59, 0.11]); bare = np.clip(g[..., None] + (bare - g[..., None]) * 0.8, 0, 1)
        # where 6 Mar 2026 had snow but the typical day has none, its 'ground' is that snow: use the snow-free mean of the
        # pixels round it (a dormant tan-grey) in its place
        lowsnow = fs26 < 0.3
        nb_ = np.stack([ndimage.uniform_filter(np.where(lowsnow, bare[..., i], 0), 31) / np.maximum(ndimage.uniform_filter(lowsnow.astype(float), 31), 1e-3) for i in range(3)], -1)
        bare = np.where((fs26 >= 0.3)[..., None], nb_, bare)
        alb = bare * (1 - ft[..., None]) + (tc.SNOW ** 1.613) * ft[..., None]; seen = alb ** 0.62
        p = os.path.join(F, 'yosemite_s2_typ.jpg'); b = tc.save_jpeg(p, seen, 84); rows['wide'] = dict(id='yosemite', file=os.path.basename(p), bytes=b, white=float(ft.mean()))
        print('wide', b, 'white', round(float(ft.mean()), 3), flush=True)

    def box(r, px, hpath, base, step, wm, dm, kind=None):
        if kind is None: nb = tc.naip(a.work, dict(id=r['id'], north=r['north'], south=r['south'], west=r['west'], east=r['east']), px, px)
        else:
            import build_detail_yo as D
            nb = D.naip_rgbn(a.work, (r['north'], r['south'], r['west'], r['east']), px, r['id'])
        lo, la = tc.latlng_grid(r, px, px); f = Q.at(lo, la); ft = ease(f)
        nd = 0.21 + (f - 0.5); fs = ft * 0.9
        st_ = sc.steep_share(hpath, base, step, wm, dm, px); fs = fs * (1 - st_); nd = nd * (1 - st_) - 0.5 * st_
        seen, st = tc.winterize(nb, fs, nd, kind)
        alb = np.clip(nb[..., :3], 0, 1) ** 1.613; gl = alb @ np.array([0.3, 0.59, 0.11]); rock = (gl[..., None] + (alb - gl[..., None]) * 0.5) ** 0.62
        w = st_[..., None] if kind is None else (st_ * (kind < 3))[..., None]
        return np.clip(seen * (1 - w) + rock * w, 0, 1), dict(st, white=float((ft * (1 - st_)).mean()), clear_passes_p50=float(np.median(Q.at(lo, la, 'cn'))))

    for r in ([] if only else json.load(open(a.near))):
        px = min(2048, 2 * r['n'])
        seen, st = box(r, px, os.path.join(a.near_files, r['path']), 0.0, 0.5, r['width_m'], r['depth_m'])
        p = os.path.join(F, f"{r['id']}_colour_typ.jpg"); b = tc.save_jpeg(p, seen, 82)
        rows['near'].append(dict(id=r['id'], file=os.path.basename(p), bytes=b, **st)); print('near', r['id'], b, st, flush=True)
    for r in json.load(open(os.path.join(a.det, 'detail.json'))):
        if only and r['id'] not in only: continue
        mask = np.array(Image.open(os.path.join(a.det, 'files', r['mask_path'])))
        seen, st = box(r, r['n'], os.path.join(a.det, 'files', r['path']), r['base_m'], r['step_m'], r['width_m'], r['depth_m'], mask)
        p = os.path.join(F, f"{r['id']}_colour_typ.jpg"); b = tc.save_jpeg(p, seen, 82)
        rows['detail'].append(dict(id=r['id'], file=os.path.basename(p), bytes=b, **st)); print('detail', r['id'], b, st, flush=True)
        json.dump(rows, open(os.path.join(a.work, 'typ.json'), 'w'), indent=1)
    json.dump(rows, open(os.path.join(a.work, 'typ.json'), 'w'), indent=1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['freq', 'colour']); ap.add_argument('work')
    ap.add_argument('--near'); ap.add_argument('--near-files'); ap.add_argument('--det'); ap.add_argument('--only')
    a = ap.parse_args()
    if a.cmd == 'freq': freq(a.work)
    else: colour(a)


if __name__ == '__main__':
    main()
