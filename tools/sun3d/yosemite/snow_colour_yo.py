#!/usr/bin/env python3
"""Yosemite 'snowy day' colour: the wide, near and close-up colour files rebuilt from the snowiest clear Sentinel-2 pass.

  snow_colour_yo.py <col work> --near <near.json> --det <det work> [--masks <lidar work>/updates.json + files] --out <dir>

Why: 6 Mar 2026 (the first build's pass) had a bare valley floor: 0.4 % of the floor's 20 m pixels snow, 1.4 % of its
open ground (snow_scan.py). The snowiest clear pass of late Feb - mid Mar 2017-2026 with no cloud on the floor is
7 Mar 2023 (the big 2023 winter): 42.6 % of the whole floor (forest included: snow under trees hardly shows from space),
75.3 % of its open ground (meadows, flats, roads). 2 Mar 2023 (0 % cloud, 41.3 / 73.4 %) fills what 7 Mar lacks (cloud
on tile 11SKC). Same method as the Teton / first Yosemite colour (colour_yo.py, build_teton_colour.py): trees and rock
keep their colour, snow-covered open ground, meadows and roofs go white. Reflectance offset of processing baseline
04.00 on (-0.1) taken off.
Files: yosemite_s2_snow.jpg (wide), <near id>_colour_snow.jpg, <detail id>_colour_snow.jpg; rows in <out>/snow.json.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colour_yo as cy   # noqa: E402
import build_teton_colour as tc   # noqa: E402
from PIL import Image

S2 = cy.S2
SNOW_SCENES = [   # (id, folder, sun azimuth, elevation, tile upper-left x, y in EPSG:32611, reflectance offset)
    ('S2A_11SKB_20230307_0_L2A', S2 + 'KB/2023/3/S2A_11SKB_20230307_0_L2A/', 153.25, 43.88, 199980.0, 4200000.0, -0.1),
    ('S2A_11SKC_20230307_0_L2A', S2 + 'KC/2023/3/S2A_11SKC_20230307_0_L2A/', 153.52, 43.05, 199980.0, 4300020.0, -0.1),
    ('S2B_11SKB_20230302_0_L2A', S2 + 'KB/2023/3/S2B_11SKB_20230302_0_L2A/', 153.87, 41.99, 199980.0, 4200000.0, -0.1),
    ('S2B_11SKC_20230302_0_L2A', S2 + 'KC/2023/3/S2B_11SKC_20230302_0_L2A/', 154.10, 41.15, 199980.0, 4300020.0, -0.1),
]
DATE = '7 Mar 2023'
NOTE = ('Ground colour: Copernicus Sentinel-2 (ESA), 7 Mar 2023 (2 Mar 2023 where cloudy), a snowy day: snow on the valley floor. '
        'Aerial photos: USDA NAIP via USGS, summer, snow added from that pass.')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('work'); ap.add_argument('--near', required=True); ap.add_argument('--det', required=True)
    ap.add_argument('--masks'); ap.add_argument('--only'); ap.add_argument('--skip-wide', action='store_true')
    a = ap.parse_args(); F = os.path.join(a.work, 'files'); rows = dict(wide=None, near=[], detail=[])
    win = cy.Winter(a.work, scenes=SNOW_SCENES)
    if not a.skip_wide: cy.wide(a.work, win, name='yosemite_s2_snow.jpg', ecache='wide_E_snow.npy')
    E = np.load(os.path.join(a.work, 'cache', 'wide_E_snow.npy'))
    p = os.path.join(F, 'yosemite_s2_snow.jpg'); rows['wide'] = dict(id='yosemite', color_path=os.path.basename(p), color_bytes=os.path.getsize(p))
    nears = json.load(open(a.near))
    if a.only: nears = [r for r in nears if r['id'] in a.only.split(',')]
    rows['near'] = cy.near(a.work, nears, win, E, suffix='_snow')
    ups = json.load(open(os.path.join(a.masks, 'updates.json')))['detail'] if a.masks else {}
    for r in json.load(open(os.path.join(a.det, 'detail.json'))):
        if a.only and r['id'] not in a.only.split(','): continue
        mp = os.path.join(a.masks, 'files', ups[r['id']]['mask_path']) if r['id'] in ups else os.path.join(a.det, 'files', r['mask_path'])
        mask = np.array(Image.open(mp))
        seen, st, _ = cy.detail(a.work, dict(id=r['id'], north=r['north'], south=r['south'], west=r['west'], east=r['east'], n=r['n']), mask, win, E)
        p = os.path.join(F, f"{r['id']}_colour_snow.jpg"); b = tc.save_jpeg(p, seen, 82)
        rows['detail'].append(dict(id=r['id'], color_path=os.path.basename(p), color_bytes=b, mask_from=os.path.basename(mp), **st)); print('detail', r['id'], b, st, flush=True)
        json.dump(rows, open(os.path.join(a.work, 'snow.json'), 'w'), indent=1)
    json.dump(rows, open(os.path.join(a.work, 'snow.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
