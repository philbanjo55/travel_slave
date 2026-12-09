#!/usr/bin/env python3
"""Yosemite trees and brush from the 2019 laser survey's own points (USGS LPC CA_YosemiteNP_2019_D19, 1 km LAZ tiles).

  lidar_yo.py grid  <work> <tile.laz>                      the tile's points -> <work>/<tile>_grid.npz (1 m lat / lng cells)
  lidar_yo.py apply <work> --det <det work> --trees <trees work> --col-work <colour work> --grids a.npz,b.npz [--suffix 2]

The LAZ files are only on rockyweb.usgs.gov (not the S3 mirror, not the Entwine bucket), NAD83(2011) / UTM 11N + NAVD88,
about 57 points a m2; classes 1 unclassified, 2 ground, 3-5 low / medium / high vegetation, 6 building, 7 / 18 noise,
9 water. A tile is read twice in chunks (ground first, then heights above it), so memory stays small.

grid: per 1 m cell (a lat / lng grid over the tile): ground = mean ground return (filled under trees, smoothed over 3 m);
canopy = the highest vegetation return above that ground (classes 3, 4, 5; class 1 too where a cell has no ground near
a cliff is NOT counted: unclassified returns on granite walls are rock, not trees); low = the highest vegetation return
0.5-2 m up and the number of such returns; building = the highest building-class return and the number of them.

apply: the close-up boxes, the park-wide tree tiles and the brush, where a grid covers them, get the laser's numbers in
place of the canopy model's (Meta / WRI, 0.6 m, from photos); outside the grids the old numbers stay. New file names
(<old id with yod15 -> yod2, yoc -> yoc2 ...>) so phones fetch them again; the rows to update go to <work>/updates.json.
"""
import argparse, json, os, sys, time
import numpy as np
from scipy import ndimage
from pyproj import Transformer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import build_detail as bd   # noqa: E402

VEG = (3, 4, 5)
T2L = Transformer.from_crs('EPSG:6340', 'EPSG:4326', always_xy=True)


def tile_grid(path):
    import laspy
    with laspy.open(path) as f:
        h = f.header; x0, y0, x1, y1 = h.mins[0], h.mins[1], h.maxs[0], h.maxs[1]
    lo, la = T2L.transform(np.array([x0, x1, x0, x1]), np.array([y0, y0, y1, y1]))
    north, south, west, east = la.max(), la.min(), lo.min(), lo.max()
    kz = Y.KZ; kx = Y.KX((north + south) / 2)
    nr = int(round((north - south) * kz)); nc = int(round((east - west) * kx))
    return dict(north=north, south=south, west=west, east=east, nr=nr, nc=nc, utm=(x0, y0, x1, y1))


def cells(G, x, y):
    lo, la = T2L.transform(x, y)
    r = ((G['north'] - la) / (G['north'] - G['south']) * G['nr']).astype(np.int64)
    c = ((lo - G['west']) / (G['east'] - G['west']) * G['nc']).astype(np.int64)
    ok = (r >= 0) & (r < G['nr']) & (c >= 0) & (c < G['nc'])
    return r, c, ok


def grid(work, path):
    import laspy
    t0 = time.time(); G = tile_grid(path); nr, nc = G['nr'], G['nc']
    gs = np.zeros((nr, nc)); gn = np.zeros((nr, nc), np.int32); cnt = np.zeros((nr, nc), np.int32); hist = np.zeros(256, np.int64)
    with laspy.open(path) as f:
        for ch in f.chunk_iterator(4_000_000):
            c_ = np.asarray(ch.classification); hist += np.bincount(c_, minlength=256)
            x, y, z = np.asarray(ch.x), np.asarray(ch.y), np.asarray(ch.z)
            r, c, ok = cells(G, x, y); np.add.at(cnt, (r[ok], c[ok]), 1)
            g = ok & (c_ == 2); np.add.at(gs, (r[g], c[g]), z[g]); np.add.at(gn, (r[g], c[g]), 1)
    print(f"{os.path.basename(path)}: {hist.sum():,} points, classes " + ', '.join(f"{k}: {v:,}" for k, v in enumerate(hist) if v), flush=True)
    has = gn > 0
    ground = bd.fill(gs / np.maximum(gn, 1), has)
    for _ in range(4): ground = np.where(has, ground, bd.box3(ground))
    ground = bd.box3(ground)
    can = np.zeros((nr, nc), np.float32); low = np.zeros((nr, nc), np.float32); lown = np.zeros((nr, nc), np.int32); vn = np.zeros((nr, nc), np.int32)
    btop = np.zeros((nr, nc), np.float32); bn = np.zeros((nr, nc), np.int32); unc = np.zeros((nr, nc), np.float32)
    with laspy.open(path) as f:
        for ch in f.chunk_iterator(4_000_000):
            c_ = np.asarray(ch.classification); x, y, z = np.asarray(ch.x), np.asarray(ch.y), np.asarray(ch.z)
            r, c, ok = cells(G, x, y); r, c, z, c_ = r[ok], c[ok], z[ok], c_[ok]
            hag = (z - ground[r, c]).astype(np.float32)
            v = np.isin(c_, VEG) & (hag < 90)
            np.maximum.at(can, (r[v], c[v]), hag[v]); np.add.at(vn, (r[v], c[v]), 1)
            lw = v & (hag >= 0.5) & (hag < 2.0)
            np.maximum.at(low, (r[lw], c[lw]), hag[lw]); np.add.at(lown, (r[lw], c[lw]), 1)
            b = c_ == 6; np.maximum.at(btop, (r[b], c[b]), hag[b]); np.add.at(bn, (r[b], c[b]), 1)
            u = (c_ == 1) & (hag < 90); np.maximum.at(unc, (r[u], c[u]), hag[u])
    out = os.path.join(work, os.path.basename(path).split('_')[-1].replace('.laz', '_grid.npz'))
    np.savez_compressed(out, can=can, low=low, lown=lown, vn=vn, btop=btop, bn=bn, unc=unc, ground=ground.astype(np.float32), cnt=cnt,
                        box=np.array([G['north'], G['south'], G['west'], G['east']]), hist=hist)
    print(f"  grid {nr} x {nc} (1 m), points a cell p50 {np.median(cnt):.0f}; canopy >= 2 m in {np.mean(can >= 2):.1%} of cells, p50 {np.median(can[can >= 2]) if (can >= 2).any() else 0:.1f} "
          f"p99 {np.percentile(can[can >= 2], 99) if (can >= 2).any() else 0:.1f} m; low vegetation 0.5-2 m in {np.mean(lown > 0):.1%}; building cells {int((bn > 0).sum())}; {time.time() - t0:.0f} s -> {out}", flush=True)
    return out


class Grids:
    """Several tile grids, sampled anywhere (nearest cell); covered = inside a tile, 2 m in from its edges."""

    def __init__(s, paths):
        s.g = [dict(np.load(p)) for p in paths]
        for g in s.g:
            # cliffs: the cell's ground is the mean of its ground returns, filled from round about where it has none,
            # so a tree on a ledge reads as tall as the wall under it (up to 78 m in 11SKB6377, on ground with 67 m of
            # relief within 15 m). Where the ground drops more than 30 m within 15 m, a tree is measured from the
            # highest ground within 2 m instead, and nothing is over 65 m (Yosemite's tallest pines and firs).
            gr = g['ground'].astype(np.float64); rel = ndimage.maximum_filter(gr, 15) - ndimage.minimum_filter(gr, 15)
            top = g['can'] + gr; hi = ndimage.maximum_filter(gr, 5); cliff = rel > 30
            can = np.where(cliff & (g['can'] > 0), np.maximum(top - hi, 0), g['can'])
            g['cliff_fixed'] = int((cliff & (g['can'] >= 2)).sum()); g['can'] = np.minimum(can, 65.0).astype(np.float32)

    def sample(s, LA, LO, key):
        out = np.full(LA.shape, np.nan, np.float32); cov = np.zeros(LA.shape, bool)
        for g in s.g:
            n, so, w, e = g['box']; nr, nc = g[key].shape
            r = ((n - LA) / (n - so) * nr).astype(np.int64); c = ((LO - w) / (e - w) * nc).astype(np.int64)
            ok = (r >= 2) & (r < nr - 2) & (c >= 2) & (c < nc - 2) & ~cov
            out[ok] = g[key][r[ok], c[ok]]; cov |= ok
        return out, cov

    def block_max(s, LA, LO, cell_m, key='can'):
        """The highest value within a cell of cell_m around each point (the tree tiles' 6.5 m cells)."""
        out = np.full(LA.shape, np.nan, np.float32); cov = np.zeros(LA.shape, bool)
        for g in s.g:
            n, so, w, e = g['box']; a = g[key]; nr, nc = a.shape; k = max(1, int(round(cell_m)))
            mx = ndimage.maximum_filter(a, size=k, mode='nearest')
            r = ((n - LA) / (n - so) * nr).astype(np.int64); c = ((LO - w) / (e - w) * nc).astype(np.int64)
            m = k // 2 + 2
            ok = (r >= m) & (r < nr - m) & (c >= m) & (c < nc - m) & ~cov
            out[ok] = mx[r[ok], c[ok]]; cov |= ok
        return out, cov


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['grid', 'apply']); ap.add_argument('work'); ap.add_argument('laz', nargs='?')
    ap.add_argument('--det'); ap.add_argument('--trees'); ap.add_argument('--col-work'); ap.add_argument('--grids'); ap.add_argument('--pins'); ap.add_argument('--buildings'); ap.add_argument('--wide')
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True)
    if a.cmd == 'grid': grid(a.work, a.laz); return
    import apply_lidar_yo as A
    A.run(a, Grids(a.grids.split(',')))


if __name__ == '__main__':
    main()
