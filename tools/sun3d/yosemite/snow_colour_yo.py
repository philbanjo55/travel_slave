#!/usr/bin/env python3
"""Yosemite 'snowy day' colour: the wide, near and close-up colour files rebuilt from the snowiest clear Sentinel-2 pass.

  snow_colour_yo.py <col work> --near <near.json> --det <det work> [--masks <lidar work>/updates.json + files] --out <dir>

Why: 6 Mar 2026 (the first build's pass) had a bare valley floor: 0.4 % of the floor's 20 m pixels snow, 1.4 % of its
open ground (snow_scan.py). The snowiest clear pass of late Feb - mid Mar 2017-2026 with no cloud on the floor is
7 Mar 2023 (the big 2023 winter): 42.6 % of the whole floor (forest included: snow under trees hardly shows from space),
75.3 % of its open ground (meadows, flats, roads). 2 Mar 2023 (0 % cloud, 41.3 / 73.4 %) fills what 7 Mar lacks (cloud
on tile 11SKC). Same method as the Teton / first Yosemite colour (colour_yo.py, build_teton_colour.py): trees and rock
keep their colour, snow-covered open ground, meadows and roofs go white. Reflectance offset of processing baseline
04.00 on (-0.1) taken off. One rule more for Yosemite's granite: in the near and close-up boxes, ground steeper than 40-55
degrees (from the box's own 1 m DEM heights) loses the snow (a 20 m satellite pixel on a wall mixes in the snow at its
foot and top), so the walls, domes and Cathedral spires stay rock.
Files: yosemite_s2_snow.jpg (wide), <near id>_colour_snow.jpg, <detail id>_colour_snow.jpg; rows in <out>/snow.json.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colour_yo as cy   # noqa: E402
import build_teton_colour as tc   # noqa: E402
from PIL import Image
from scipy import ndimage
from build_trip_terrain import read_png   # noqa: E402

S2 = cy.S2
SNOW_SCENES = [   # (id, folder, sun azimuth, elevation, tile upper-left x, y in EPSG:32611, reflectance offset)
    ('S2A_11SKB_20230307_0_L2A', S2 + 'KB/2023/3/S2A_11SKB_20230307_0_L2A/', 153.25, 43.88, 199980.0, 4200000.0, -0.1),
    ('S2A_11SKC_20230307_0_L2A', S2 + 'KC/2023/3/S2A_11SKC_20230307_0_L2A/', 153.52, 43.05, 199980.0, 4300020.0, -0.1),
    ('S2B_11SKB_20230302_0_L2A', S2 + 'KB/2023/3/S2B_11SKB_20230302_0_L2A/', 153.87, 41.99, 199980.0, 4200000.0, -0.1),
    ('S2B_11SKC_20230302_0_L2A', S2 + 'KC/2023/3/S2B_11SKC_20230302_0_L2A/', 154.10, 41.15, 199980.0, 4300020.0, -0.1),
]
DATE = '7 Mar 2023'
STEEP = (40.0, 55.0)   # degrees: snow fades out over this slope range


def steep_share(hpath, base, step, width_m, depth_m, px):
    """0 (flat) .. 1 (wall) on a px x px picture of the box, from its heights file."""
    h = read_png(hpath, base, step).astype(np.float64); n, m = h.shape
    gy, gx = np.gradient(h, depth_m / n, width_m / m); sl = np.degrees(np.arctan(np.hypot(gx, gy)))
    sl = ndimage.zoom(sl, (px / n, px / m), order=1)[:px, :px]
    return tc.smooth(sl, *STEEP)


def colour_box(work, win, E, r, px, hpath, base, step, width_m, depth_m, kind=None):
    nb = tc.naip(work, dict(id=r['id'], north=r['north'], south=r['south'], west=r['west'], east=r['east']), px, px) if kind is None else None
    if kind is not None:
        import build_detail_yo as D
        nb = D.naip_rgbn(work, (r['north'], r['south'], r['west'], r['east']), px, r['id'])
    fs, nd = tc.winter_at(win, E, r, px, px); st_ = steep_share(hpath, base, step, width_m, depth_m, px)
    fs = fs * (1 - st_); nd = nd * (1 - st_) - 0.5 * st_
    seen, st = tc.winterize(nb, fs, nd, kind)
    # on the steep ground: the photo's own rock colour, greyed by half (granite, not the dormant-grass tan)
    alb = np.clip(nb[..., :3], 0, 1) ** 1.613; gl = alb @ np.array([0.3, 0.59, 0.11]); rock = (gl[..., None] + (alb - gl[..., None]) * 0.5) ** 0.62
    w = st_[..., None] if kind is None else (st_ * ((kind < 3) | (kind == 2)))[..., None]
    seen = seen * (1 - w) + rock * w
    st['steep_share'] = float(st_.mean()); return np.clip(seen, 0, 1), st
NOTE = ('Ground colour: Copernicus Sentinel-2 (ESA), 7 Mar 2023 (2 Mar 2023 where cloudy), a snowy day: snow on the valley floor. '
        'Aerial photos: USDA NAIP via USGS, summer, snow added from that pass.')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('work'); ap.add_argument('--near', required=True); ap.add_argument('--det', required=True)
    ap.add_argument('--masks'); ap.add_argument('--near-files', required=True); ap.add_argument('--only'); ap.add_argument('--skip-wide', action='store_true')
    a = ap.parse_args(); F = os.path.join(a.work, 'files'); rows = dict(wide=None, near=[], detail=[])
    win = cy.Winter(a.work, scenes=SNOW_SCENES)
    if not a.skip_wide: cy.wide(a.work, win, name='yosemite_s2_snow.jpg', ecache='wide_E_snow.npy')
    E = np.load(os.path.join(a.work, 'cache', 'wide_E_snow.npy'))
    p = os.path.join(F, 'yosemite_s2_snow.jpg'); rows['wide'] = dict(id='yosemite', color_path=os.path.basename(p), color_bytes=os.path.getsize(p))
    nears = json.load(open(a.near))
    if a.only: nears = [r for r in nears if r['id'] in a.only.split(',')]
    for r in nears:
        px = min(2048, 2 * r['n'])
        seen, st = colour_box(a.work, win, E, r, px, os.path.join(a.near_files, r['path']), 0.0, 0.5, r['width_m'], r['depth_m'])
        p = os.path.join(F, f"{r['id']}_colour_snow.jpg"); b = tc.save_jpeg(p, seen, 82)
        rows['near'].append(dict(id=r['id'], color_path=os.path.basename(p), color_bytes=b, px=px, **st)); print('near', r['id'], px, b, st, flush=True)
    ups = json.load(open(os.path.join(a.masks, 'updates.json')))['detail'] if a.masks else {}
    for r in json.load(open(os.path.join(a.det, 'detail.json'))):
        if a.only and r['id'] not in a.only.split(','): continue
        mp = os.path.join(a.masks, 'files', ups[r['id']]['mask_path']) if r['id'] in ups else os.path.join(a.det, 'files', r['mask_path'])
        mask = np.array(Image.open(mp))
        seen, st = colour_box(a.work, win, E, r, r['n'], os.path.join(a.det, 'files', r['path']), r['base_m'], r['step_m'], r['width_m'], r['depth_m'], mask)
        p = os.path.join(F, f"{r['id']}_colour_snow.jpg"); b = tc.save_jpeg(p, seen, 82)
        rows['detail'].append(dict(id=r['id'], color_path=os.path.basename(p), color_bytes=b, mask_from=os.path.basename(mp), **st)); print('detail', r['id'], b, st, flush=True)
        json.dump(rows, open(os.path.join(a.work, 'snow.json'), 'w'), indent=1)
    json.dump(rows, open(os.path.join(a.work, 'snow.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
