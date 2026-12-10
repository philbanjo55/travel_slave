#!/usr/bin/env python3
"""Yosemite park-wide trees (terrain_tree_tiles, the Teton format with the bare bit in leaf_path).

  trees_yo.py build <work> --pins <pins.json> --col-work <colour work dir> --wide <yosemite_z13.png>

The wide grid is cut into 10 x 12 tiles (0.047 x 0.0633 deg, ~5.2 x 5.6 km); a tile is made when it lies within 12.5 km
of a stand spot (the app draws park-wide trees within 12 km of the eye) and holds a tree. Per tile two levels, as
build_canopy.py / build_leaf.py write them:
  lod 0  n 800 (~6.5 x 7 m cells): path  value = canopy top / 2 m (1-255);    leaf_path value = h / 2 m (1-127) + 128 if bare
  lod 1  n 400 (2 x 2 cells in one): path value = (cells - 1) x 64 + tallest / 2 m (1-63); leaf_path = 128 if most are
         bare + (cells - 1) x 32 + tallest / 2 m (1-31)
Source: Meta / World Resources Institute canopy height, California v5 (0.6 m, aerial photos + GEDI lidar, 2018-2020),
read at its 2.4 m overview, the tallest pixel in each cell; a tree = 3 m or more. A satellite / photo model, not laser:
tall conifers read low (it seldom gives more than ~30 m). Bare in early March: broadleaf country (under 1,700 m) where
Sentinel-2 NDVI of 6 Mar 2026 is under 0.40 (black oak, maple, cottonwood); higher up everything is evergreen
(pine, fir, cedar).
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import build_detail as bd   # noqa: E402
import build_detail_yo as D   # noqa: E402
import colour_yo as cy   # noqa: E402
from build_trip_terrain import read_png, at   # noqa: E402

TR, TC, N = 10, 12, 800
STEP_M, MIN_H, BARE_BELOW_M, BARE_NDVI, KEEP_KM = 2.0, 3.0, 1700.0, 0.40, 12.5
NORTH, SOUTH, WEST, EAST = Y.WBOX


def tile_box(tr, tc):
    dlat, dlng = (NORTH - SOUTH) / TR, (EAST - WEST) / TC
    return (round(NORTH - tr * dlat, 6), round(NORTH - (tr + 1) * dlat, 6), round(WEST + tc * dlng, 6), round(WEST + (tc + 1) * dlng, 6))


def near_km(box, pts):
    best = 1e9
    for la, lo in pts:
        cla = min(max(la, box[1]), box[0]); clo = min(max(lo, box[2]), box[3])
        best = min(best, math.hypot((la - cla) * Y.KZ, (lo - clo) * Y.KX(la)) / 1000)
    return best


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['build', 'plan']); ap.add_argument('work')
    ap.add_argument('--pins', required=True); ap.add_argument('--col-work'); ap.add_argument('--wide', required=True)
    a = ap.parse_args(); os.makedirs(f"{a.work}/files", exist_ok=True)
    pins = json.load(open(a.pins)); pts = sorted({(s['vlat'], s['vlng']) for s in pins['shots']})
    want = [(tr, tc) for tr in range(TR) for tc in range(TC) if near_km(tile_box(tr, tc), pts) <= KEEP_KM]
    print(f"{len(want)} tiles within {KEEP_KM} km of the {len(pts)} stand spots", flush=True)
    if a.cmd == 'plan': return
    wide = read_png(a.wide, Y.WIDE['base'], Y.WIDE['step']); win = cy.Winter(a.col_work)
    rows_p = f"{a.work}/tree_tiles.json"; rows = {r['id']: r for r in json.load(open(rows_p))} if os.path.exists(rows_p) else {}
    for tr, tc in want:
        if f"yoc_{tr}_{tc}" in rows or f"none_{tr}_{tc}" in rows: continue
        box = tile_box(tr, tc); LA, LO = D.grid(box, N)
        can = D.canopy(f"{a.work}/chm", LA, LO, level=2.4, agg=3)
        tree = can >= MIN_H
        cnt = int(tree.sum())
        if cnt == 0: rows[f"none_{tr}_{tc}"] = dict(id=f"none_{tr}_{tc}"); continue
        elev = at(wide, Y.WBOX, LA, LO); nd = win.ndvi(LO, LA)
        bare = tree & (elev < BARE_BELOW_M) & (np.nan_to_num(nd, nan=1.0) < BARE_NDVI)
        v = np.where(tree, np.clip(np.round(can / STEP_M), 1, 255), 0).astype(np.uint8)
        vl = (np.where(tree, np.clip(np.round(can / STEP_M), 1, 127), 0) + np.where(bare, 128, 0)).astype(np.uint8)
        c4 = tree.reshape(N // 2, 2, N // 2, 2).sum((1, 3)); hm = np.where(tree, can, 0).reshape(N // 2, 2, N // 2, 2).max((1, 3))
        b4 = bare.reshape(N // 2, 2, N // 2, 2).sum((1, 3)) * 2 > c4
        v1 = np.where(c4 > 0, (c4 - 1) * 64 + np.clip(np.round(hm / STEP_M), 1, 63), 0).astype(np.uint8)
        v1l = np.where(c4 > 0, (c4 - 1) * 32 + np.clip(np.round(hm / STEP_M), 1, 31) + np.where(b4, 128, 0), 0).astype(np.uint8)
        cell = round((box[0] - box[1]) / N * Y.KZ, 2)
        for lod, arr, arrl, nn, pre, prel in ((0, v, vl, N, 'yoc', 'yol'), (1, v1, v1l, N // 2, 'yocc', 'yoll')):
            p, pl = f"{a.work}/files/{pre}_{tr}_{tc}.png", f"{a.work}/files/{prel}_{tr}_{tc}.png"; bd.write_bytes(p, arr); bd.write_bytes(pl, arrl)
            rows[f"{pre}_{tr}_{tc}"] = dict(id=f"{pre}_{tr}_{tc}", parent=Y.REGION, north=box[0], south=box[1], west=box[2], east=box[3], n=nn, lod=lod, step_m=STEP_M,
                                         cell_m=cell * (1 if lod == 0 else 2), path=os.path.basename(p), bytes=os.path.getsize(p), trees=cnt, leaf_path=os.path.basename(pl), leaf_bytes=os.path.getsize(pl))
        print(f"  tile {tr},{tc}: {cnt:,} tree cells ({cnt / N / N:.0%}), bare {bare.sum() / cnt:.0%}, canopy p50 {np.median(can[tree]):.1f} p99 {np.percentile(can[tree], 99):.1f} m", flush=True)
        json.dump(list(rows.values()), open(rows_p, 'w'), indent=1)
    real = [r for r in rows.values() if not r['id'].startswith('none')]
    json.dump(list(rows.values()), open(rows_p, 'w'), indent=1)
    print(f"{len(real) // 2} tiles with trees, {sum(r['bytes'] + r['leaf_bytes'] for r in real) / 1e6:.1f} MB")


if __name__ == '__main__':
    main()
