#!/usr/bin/env python3
"""Find the snowiest clear Sentinel-2 L2A pass over the Yosemite Valley floor (late Feb to mid March, 2017-2026).

  snow_scan.py <work> [--from MM-DD] [--to MM-DD] [--years 2017-2026]

Per pass of tile 11SKB (Element84 earth-search STAC, sentinel-cogs on AWS): over the valley floor (the box
37.712-37.756 N, 119.665-119.545 W, ground under 1,250 m in the wide grid), the share of 20 m pixels under cloud or
cloud shadow (SCL 3, 8, 9, 10), and of the rest the share that is snow (NDSI = (B03 - B11) / (B03 + B11) over 0.4 and
B03 over 0.15, reflectance with the processing-baseline offset taken off). 'open' = the floor pixels the close-up
boxes' tree mask calls open ground (no canopy): meadows, flats, roads, roofs; snow under trees is hard to see from space.
Writes <work>/scan.json, sorted snowiest first among passes under 10 % cloud on the floor.
"""
import json, os, sys, glob, datetime
import numpy as np, requests
from pyproj import Transformer
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import build_teton_colour as tc   # noqa: E402

STAC = 'https://earth-search.aws.element84.com/v1/search'
VB = dict(north=37.756, south=37.712, west=-119.665, east=-119.545)
FLOOR_M = 1250.0
U = Transformer.from_crs('EPSG:4326', 'EPSG:32611', always_xy=True)


def items(y0, y1, d0, d1):
    out = []
    for y in range(y0, y1 + 1):
        body = dict(collections=['sentinel-2-l2a'], intersects=dict(type='Point', coordinates=[-119.60, 37.733]),
                    datetime=f'{y}-{d0}T00:00:00Z/{y}-{d1}T23:59:59Z', limit=100, query={'s2:mgrs_tile': {'eq': '11SKB'}} if False else {})
        fs = requests.post(STAC, json=body, timeout=90).json()['features']
        out += [f for f in fs if f['id'].split('_')[1] == '11SKB']
    return out


def main():
    work = sys.argv[1]; a = sys.argv
    d0 = a[a.index('--from') + 1] if '--from' in a else '02-20'; d1 = a[a.index('--to') + 1] if '--to' in a else '03-20'
    ys = a[a.index('--years') + 1] if '--years' in a else '2017-2026'; y0, y1 = map(int, ys.split('-'))
    cache = os.path.join(work, 'cache', 's2scan')
    # the floor mask on a 20 m UTM grid over the valley box
    lng, lat = tc.latlng_grid(dict(VB), 8, 8); e, n = U.transform(lng, lat)
    E0, E1, N0, N1 = e.min() - 100, e.max() + 100, n.min() - 100, n.max() + 100
    xs = np.arange(E0, E1, 20) + 10; ys_ = np.arange(N1, N0, -20) - 10; EE, NN = np.meshgrid(xs, ys_)
    tl = Transformer.from_crs('EPSG:32611', 'EPSG:4326', always_xy=True); LO, LA = tl.transform(EE, NN)
    wh = tc.read_heights(os.path.join(work, 'files', Y.WIDE['path']), Y.WIDE['base'], Y.WIDE['step'])
    hh = tc.at_box(wh, LA, LO) if hasattr(tc, 'at_box') else None
    if hh is None:
        R = Y.WIDE; m = wh.shape[0]
        r = ((R['north'] - LA) / (R['north'] - R['south']) * m - .5).round().astype(int).clip(0, m - 1)
        c = ((LO - R['west']) / (R['east'] - R['west']) * m - .5).round().astype(int).clip(0, m - 1); hh = wh[r, c]
    inbox = (LA <= VB['north']) & (LA >= VB['south']) & (LO >= VB['west']) & (LO <= VB['east'])
    floor = inbox & (hh < FLOOR_M)
    # open ground from the close-up boxes' masks (mask 0 = ground / snow, 2 building; 8+ tree)
    openm = np.zeros_like(floor); known = np.zeros_like(floor)
    for row in json.load(open(os.path.join(work, '..', 'det', 'detail.json'))):
        p = os.path.join(work, '..', 'out', row['mask_path'])
        if not os.path.exists(p): continue
        mk = np.asarray(Image.open(p)); k = mk.shape[0]
        ins = (LA <= row['north']) & (LA >= row['south']) & (LO >= row['west']) & (LO <= row['east'])
        if not ins.any(): continue
        tree = (mk >= 8).astype(np.float32); from scipy import ndimage
        rr = (row['north'] - LA[ins]) / (row['north'] - row['south']) * k - .5; cc = (LO[ins] - row['west']) / (row['east'] - row['west']) * k - .5
        share = ndimage.uniform_filter(tree, 20)
        t = ndimage.map_coordinates(share, [rr, cc], order=1, mode='nearest'); w = ndimage.map_coordinates((mk == 3).astype(np.float32), [rr, cc], order=1, mode='nearest')
        known[ins] = True; openm[ins] = (t < 0.15) & (w < 0.2)
    openf = floor & known & openm
    print(f'valley floor: {floor.sum()} pixels of 20 m ({floor.sum() * 0.0004:.1f} km2), open ground known in boxes: {openf.sum()} ({openf.sum() * 0.0004:.2f} km2)', flush=True)
    res = []
    for f in items(y0, y1, d0, d1):
        A = f['assets']; tr = A['scl']['proj:transform']; X0, Y0 = tr[2], tr[5]
        c0, c1 = int((E0 - X0) // 20), int((E1 - X0) // 20) + 1; r0, r1 = int((Y0 - N1) // 20), int((Y0 - N0) // 20) + 1
        def band(key, lvl):
            off = A[key].get('raster:bands', [{}])[0].get('offset', 0.0) or 0.0
            v = tc.cog_window(cache, A[key]['href'], lvl, r0, r1, c0, c1)[..., 0].astype(np.float32)
            return v, off
        try:
            scl, _ = band('scl', 0); g, go = band('green', 1); w, wo = band('swir16', 0)
        except Exception as ex:
            print(f['id'], 'read failed', ex, flush=True); continue
        # sample on the 20 m grid
        rr = ((Y0 - NN) / 20 - .5 - r0).round().astype(int).clip(0, scl.shape[0] - 1); cc = ((EE - X0) / 20 - .5 - c0).round().astype(int).clip(0, scl.shape[1] - 1)
        s = scl[rr, cc]; G = g[rr, cc] * 1e-4 + go; W = w[rr, cc] * 1e-4 + wo
        valid = floor & (s > 0)
        if valid.sum() < 0.8 * floor.sum(): print(f['id'], 'partial cover', flush=True); continue
        cloud = np.isin(s, [3, 8, 9, 10]) & valid; clear = valid & ~cloud
        ndsi = (G - W) / np.maximum(G + W, 1e-3); snow = (ndsi > 0.4) & (G > 0.15)
        cf = cloud.sum() / valid.sum(); sf = (snow & clear).sum() / max(1, clear.sum())
        oc = openf & clear; so = (snow & oc).sum() / max(1, oc.sum())
        p = f['properties']; r = dict(id=f['id'], date=p['datetime'][:10], tile_cloud=round(p.get('eo:cloud_cover', -1), 1), floor_cloud=round(100 * cf, 1),
                                      floor_snow=round(100 * sf, 1), open_snow=round(100 * so, 1), sun_el=round(p['view:sun_elevation'], 1), sun_az=round(p['view:sun_azimuth'], 2),
                                      baseline=p.get('s2:processing_baseline'), offset=A['green'].get('raster:bands', [{}])[0].get('offset', 0.0) or 0.0, url=A['green']['href'].rsplit('/', 1)[0] + '/', X0=X0, Y0=Y0)
        res.append(r); print(r['date'], r['id'], 'cloud', r['floor_cloud'], 'snow floor', r['floor_snow'], 'open', r['open_snow'], flush=True)
    res.sort(key=lambda r: (r['floor_cloud'] >= 10, -r['open_snow'], -r['floor_snow']))
    json.dump(res, open(os.path.join(work, 'scan.json'), 'w'), indent=1)
    for r in res[:12]: print('TOP', r['date'], r['floor_cloud'], r['floor_snow'], r['open_snow'])


if __name__ == '__main__': main()
