#!/usr/bin/env python3
"""Yosemite colour files for the 3D view (the Teton colour build, build_teton_colour.py, given Yosemite's scenes).

  colour_yo.py wide  <work>                      yosemite_s2_winter.jpg over the wide grid (needs <work>/files/yosemite_z13.png)
  colour_yo.py near  <work> --near <near.json>   <id>_colour.jpg for each fine box (NAIP turned to early March)

Sources (public):
  Copernicus Sentinel-2 L2A (ESA), tiles 11SKB + 11SKC, 6 Mar 2026 18:54 UTC (10:54 AM PST, sun 43 deg up, cloud 0-1.4 %):
  the trip's own dates a year early, snow on the rims and the high country. 1 Mar 2025 fills what 6 Mar 2026 lacks.
  The tiles' grids differ only in their top (y) edge; each scene is read in its own pixel grid.
  USDA NAIP via USGS The National Map ImageServer (summer, leaf-on), turned to early March by the Sentinel-2 snow index.
The light of 11 AM is divided out with our own heights (the page lights the ground with its own sun), as for the Tetons.
"""
import json, math, os, sys
import numpy as np
from pyproj import Transformer
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import build_teton_colour as tc   # noqa: E402

S2 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/11/S/'
SCENES = [   # (id, folder, sun azimuth, sun elevation, tile upper-left x, y in EPSG:32611); first = main, then fills
    ('S2B_11SKB_20260306_1_L2A', S2 + 'KB/2026/3/S2B_11SKB_20260306_1_L2A/', 153.36, 43.61, 199980.0, 4200000.0),
    ('S2B_11SKC_20260306_1_L2A', S2 + 'KC/2026/3/S2B_11SKC_20260306_1_L2A/', 153.61, 42.77, 199980.0, 4300020.0),
    ('S2B_11SKB_20250301_0_L2A', S2 + 'KB/2025/3/S2B_11SKB_20250301_0_L2A/', 153.93, 41.81, 199980.0, 4200000.0),
    ('S2B_11SKC_20250301_0_L2A', S2 + 'KC/2025/3/S2B_11SKC_20250301_0_L2A/', 154.16, 40.97, 199980.0, 4300020.0),
]
CREDIT = ('Heights: USGS 3DEP (lidar 2019, 1 m DEM, terrarium tiles beyond). Ground colour: Copernicus Sentinel-2 (ESA), 6 Mar 2026. '
          'Aerial photos: USDA NAIP via USGS, summer, snow added. Trees: Meta / WRI canopy height (satellite). Buildings: Overture Maps (OSM, Microsoft, Esri, ODbL), heights guessed.')
REGION = dict(id=Y.REGION, north=Y.WIDE['north'], south=Y.WIDE['south'], west=Y.WIDE['west'], east=Y.WIDE['east'], n=Y.WIDE['n'], base=Y.WIDE['base'], step=Y.WIDE['step'])
tc.REGION = REGION
tc.TO_UTM = Transformer.from_crs('EPSG:4326', 'EPSG:32611', always_xy=True)
log = tc.log


class Winter:
    """tc.Winter with one pixel grid per scene (two tiles), plus NDVI (B04 / B08, 10 m) for the bare-or-evergreen call."""

    def __init__(s, work, box=None, m=400, scenes=None):
        s.cache = os.path.join(work, 'cache', 's2'); box = box or REGION
        g = tc.latlng_grid(box, 64, 64); e, n = tc.TO_UTM.transform(g[0], g[1]); s.sc = []
        for sc_ in (scenes or SCENES):
            sid, url, saz, sel, X0, Y0 = sc_[:6]; off = sc_[6] if len(sc_) > 6 else 0.0   # reflectance offset (baseline 04.00 on: -0.1)
            c0, c1 = int((e.min() - m - X0) // 10), int((e.max() + m - X0) // 10) + 1
            r0, r1 = int((Y0 - n.max() - m) // 10), int((Y0 - n.min() + m) // 10) + 1
            if r1 <= 0 or r0 >= 10980: continue
            r0, r1 = max(0, r0), min(10980, r1); r0 -= r0 % 2; c0 -= c0 % 2
            log('scene', sid, r0, r1, c0, c1)
            tci = tc.cog_window(s.cache, url + 'TCI.tif', 0, r0, r1, c0, c1)
            g20 = tc.cog_window(s.cache, url + 'B03.tif', 1, r0 // 2, r1 // 2 + 1, c0 // 2, c1 // 2 + 1)[..., 0]
            w20 = tc.cog_window(s.cache, url + 'B11.tif', 0, r0 // 2, r1 // 2 + 1, c0 // 2, c1 // 2 + 1)[..., 0]
            scl = tc.cog_window(s.cache, url + 'SCL.tif', 0, r0 // 2, r1 // 2 + 1, c0 // 2, c1 // 2 + 1)[..., 0]
            s.sc.append(dict(id=sid, url=url, tci=tci, g=g20, w=w20, scl=scl, az=saz, el=sel, X0=X0, Y0=Y0, r0=r0, c0=c0, r1=r1, c1=c1, off=off))

    def _rc(s, sc, lng, lat):
        e, n = tc.TO_UTM.transform(lng, lat)
        return ((sc['Y0'] - n) / 10 - 0.5 - sc['r0'], (e - sc['X0']) / 10 - 0.5 - sc['c0'],
                (sc['Y0'] - n) / 20 - 0.5 - sc['r0'] // 2, (e - sc['X0']) / 20 - 0.5 - sc['c0'] // 2)

    def sample(s, lng, lat):
        shape = np.shape(lng); col = np.zeros(shape + (3,)); ndsi = np.zeros(shape); green = np.zeros(shape); used = np.full(shape, -1, np.int8)
        for k, sc in enumerate(s.sc):
            r10, c10, r20, c20 = s._rc(sc, lng, lat)
            inside = (r10 >= 0) & (c10 >= 0) & (r10 < sc['tci'].shape[0] - 1) & (c10 < sc['tci'].shape[1] - 1)
            rgb = np.stack([ndimage.map_coordinates(sc['tci'][..., i].astype(np.float32), [r10, c10], order=1, mode='nearest') for i in range(3)], -1) / 255
            g = ndimage.map_coordinates(sc['g'].astype(np.float32), [r20, c20], order=1, mode='nearest') * 1e-4 + sc.get('off', 0.0)
            w = ndimage.map_coordinates(sc['w'].astype(np.float32), [r20, c20], order=1, mode='nearest') * 1e-4 + sc.get('off', 0.0)
            cl = ndimage.map_coordinates(sc['scl'], [np.round(r20), np.round(c20)], order=0, mode='nearest')
            raw = ndimage.map_coordinates(sc['tci'][..., 1], [np.round(r10), np.round(c10)], order=0, mode='nearest')
            ok = inside & (raw > 0) & ~np.isin(cl, [0, 1, 8, 9, 10]) & (used < 0)
            col[ok] = rgb[ok]; ndsi[ok] = ((g - w) / np.maximum(g + w, 1e-3))[ok]; green[ok] = g[ok]; used[ok] = k
        return col, ndsi, green, used

    def ndvi(s, lng, lat):
        """Sentinel-2 NDVI (10 m, bilinear) at these points, main scene first; nan where no scene has it."""
        out = np.full(np.shape(lng), np.nan)
        for sc in s.sc:
            if 'b4' not in sc:
                sc['b4'] = tc.cog_window(s.cache, sc['url'] + 'B04.tif', 0, sc['r0'], sc['r1'], sc['c0'], sc['c1'])[..., 0]
                sc['b8'] = tc.cog_window(s.cache, sc['url'] + 'B08.tif', 0, sc['r0'], sc['r1'], sc['c0'], sc['c1'])[..., 0]
            r10, c10, r20, c20 = s._rc(sc, lng, lat)
            inside = (r10 >= 0) & (c10 >= 0) & (r10 < sc['b4'].shape[0] - 1) & (c10 < sc['b4'].shape[1] - 1)
            b4 = ndimage.map_coordinates(sc['b4'].astype(np.float32), [r10, c10], order=1, mode='nearest')
            b8 = ndimage.map_coordinates(sc['b8'].astype(np.float32), [r10, c10], order=1, mode='nearest')
            cl = ndimage.map_coordinates(sc['scl'], [np.round(r20), np.round(c20)], order=0, mode='nearest')
            ok = inside & (b4 > 0) & ~np.isin(cl, [0, 1, 8, 9, 10]) & np.isnan(out)
            out[ok] = ((b8 - b4) / np.maximum(b8 + b4, 1))[ok]
        return out


def wide(work, win=None, name='yosemite_s2_winter.jpg', ecache='wide_E.npy'):
    win = win or Winter(work); F = os.path.join(work, 'files'); n = tc.WIDE_PX
    lng, lat = tc.latlng_grid(REGION, n, n); col, ndsi, green, used = win.sample(lng, lat)
    log('wide: ' + ', '.join(f"{sc['id'][4:20]} {100 * np.mean(used == k):.1f} %" for k, sc in enumerate(win.sc)) + f", none {100 * np.mean(used < 0):.2f} %")
    h = tc.read_heights(os.path.join(F, Y.WIDE['path']), REGION['base'], REGION['step'])
    kx = Y.KX((REGION['north'] + REGION['south']) / 2) * (REGION['east'] - REGION['west']) / h.shape[1]; kz = Y.KZ * (REGION['north'] - REGION['south']) / h.shape[0]
    E = np.ones((n, n))
    for k, sc in enumerate(win.sc):
        if not (used == k).any(): continue
        ek = ndimage.zoom(tc.illum(h, kx, kz, sc['az'], sc['el']), n / h.shape[0], order=1)
        E[used == k] = ek[used == k]
    E = np.clip(E, 0.22, 1.6); refl = col * 0.255
    fs = tc.snow_frac(col, ndsi, green, E)
    bare = np.clip(refl / E[..., None] * 1.25, 0, 1); g = bare @ np.array([0.3, 0.59, 0.11])
    bare = np.clip(g[..., None] + (bare - g[..., None]) * 0.8, 0, 1)
    alb = bare * (1 - fs[..., None]) + (tc.SNOW ** 1.613) * fs[..., None]
    seen = alb ** 0.62
    miss = used < 0
    if miss.any():
        import build_detail as bd
        for i in range(3): seen[..., i] = np.where(miss, bd.fill(seen[..., i], ~miss), seen[..., i])
    log('wide: snow %.0f %% of the area, E 5/50/95 %%: %s' % (100 * fs.mean(), np.percentile(E, [5, 50, 95]).round(2)))
    p = os.path.join(F, name); nb = tc.save_jpeg(p, seen, 84); log('wide file', p, nb, 'bytes')
    np.save(os.path.join(work, 'cache', ecache), E.astype(np.float16))
    return win


def ensure_E(work, win, ecache='wide_E.npy', name='yosemite_s2_winter.jpg'):
    p = os.path.join(work, 'cache', ecache)
    if not os.path.exists(p): wide(work, win, name, ecache)
    return np.load(p)


def near(work, rows, win=None, E=None, suffix=''):
    win = win or Winter(work); E = ensure_E(work, win) if E is None else E; F = os.path.join(work, 'files'); out = []
    for r in rows:
        px = min(2048, 2 * r['n'])
        nb = tc.naip(work, r, px, px); fs, nd = tc.winter_at(win, E, r, px, px)
        seen, st = tc.winterize(nb, fs, nd)
        p = os.path.join(F, f"{r['id']}_colour{suffix}.jpg"); b = tc.save_jpeg(p, seen, 82)
        out.append(dict(id=r['id'], color_path=os.path.basename(p), color_bytes=b, px=px, **st)); log('near', r['id'], px, b, st)
    json.dump(out, open(os.path.join(work, f'near_colour{suffix}.json'), 'w'), indent=1)
    return out


def detail(work, row, kind, win=None, E=None):
    """One close-up box: NAIP at the box's n, turned to March, with the box's mask (kind: 0 ground, 3 water, 8+ tree)."""
    n = row['n']; nb = tc.naip(work, row, n, n); fs, nd = tc.winter_at(win, E, row, n, n)
    seen, st = tc.winterize(nb, fs, nd, kind)
    return seen, st, nb


if __name__ == '__main__':
    cmd, work = sys.argv[1], sys.argv[2]
    if cmd == 'wide': wide(work)
    elif cmd == 'near': near(work, json.load(open(sys.argv[sys.argv.index('--near') + 1])))
