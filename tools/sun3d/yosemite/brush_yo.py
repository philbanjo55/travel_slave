#!/usr/bin/env python3
"""Low brush for the Yosemite close-up boxes (Phil, Dec 2026): plants about 0.5 to 2 m tall, which the Teton build never
draws (its trees start at 2 m). Drawn only, never in sun times, like the trees.

  brush_yo.py build <det work> --col-work <colour work dir> --buildings <overture buildings json> [--only id,id] [--cap 30000]

Source: the same Meta / WRI canopy height model as the trees (0.6 m, from aerial photos and GEDI), read cell by cell
(not the 3 x 3 maximum the trees use). A cell is brush when the model says 0.5-2 m, it is not a tree, water, stream or
building cell of the box's mask, the summer photo reads a plant (NDVI >= 0.08), and it is 2.5 m or more from any cell the
model calls 3 m or taller: the model smooths a tall crown down to the ground over 1-3 m, so the low band round every
tree is the crown's flank, not brush (meadows read 0 in the model: El Capitan, Cook's and Ahwahnee meadows 61-84% of
cells under 0.3 m, so grass is not called brush). Clumps of fewer than 3 cells are dropped.
Each clump is drawn as plants: a plant at every local top (highest cell within 1.5 m), at most --cap a box (the nearest
to the box's middle kept). Evergreen or bare in early March from the Sentinel-2 NDVI of 6 Mar 2026 as the trees
(evergreen >= 0.5: manzanita, live oak, young conifers; under 0.5 = bare: deer brush, willow, dogwood); above 1,700 m
evergreen.

File per box: <id>_brush.png, an 8-bit PNG one byte a cell (n x n, north up like the mask): 0 = none, else a plant
centred on that cell: bits 0-4 = height in 0.1 m (5-20 -> 0.5-2.0 m), bit 5 = bare, bits 6-7 = the crown's width step
(0: 1 x height, 1: 1.4 x, 2: 1.8 x, 3: 2.2 x). Rows get brush_path / brush_bytes / brush_count in <det work>/detail.json.
"""
import argparse, json, os, sys, time
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import build_detail as bd   # noqa: E402
import build_detail_yo as D   # noqa: E402
import colour_yo as cy   # noqa: E402

LOW, HIGH = 0.5, 2.0          # brush heights (m)
TALL, CLEAR = 3.0, 2.5        # cells this tall or more are crowns; brush must be this far (m) from them
MIN_CLUMP = 3
TOP_R = 1.5                   # a plant per local top within this radius (m)


def build_box(row, a, blds, win):
    t0 = time.time(); bid = row['id']; n = row['n']; box = (row['north'], row['south'], row['west'], row['east']); cell = row['cell_m']
    LA, LO = D.grid(box, n)
    can = D.canopy(f"{a.work}/chm", LA, LO, level=0.6, agg=1)
    from PIL import Image
    m6 = np.array(Image.open(f"{a.work}/files/{row['leaf_mask_path']}"))
    nb = D.naip_rgbn(a.col_work, box, n, bid); ndv = (nb[..., 3] - nb[..., 0]) / np.maximum(nb[..., 3] + nb[..., 0], 1e-3)
    bl = D.buildings_raster(blds, box, n)
    tall = can >= TALL
    far = ndimage.distance_transform_edt(~tall) * cell >= CLEAR if tall.any() else np.ones((n, n), bool)
    br = (can >= LOW) & (can < HIGH) & (m6 < 8) & (m6 != 3) & (m6 != 4) & ~ndimage.binary_dilation(bl, iterations=2) & (bd.box3(ndv) >= 0.08) & far
    lab, nl = ndimage.label(br)
    if nl:
        sz = ndimage.sum(br, lab, range(1, nl + 1)); keep = np.zeros(nl + 1, bool); keep[1:] = sz >= MIN_CLUMP; br = keep[lab]
    # plant tops: highest brush cell within TOP_R (ties to the first), on a lightly smoothed height
    hs = np.where(br, ndimage.uniform_filter(np.where(br, can, 0), 3) / np.maximum(ndimage.uniform_filter(br.astype(float), 3), 1e-6), 0)
    R = int(np.ceil(TOP_R / cell)); yy, xx = np.mgrid[-R:R + 1, -R:R + 1]; fp = (yy * yy + xx * xx) * cell * cell <= TOP_R * TOP_R + 1e-6
    mx = ndimage.maximum_filter(np.where(br, hs, -1), footprint=fp)
    top = br & (hs >= mx - 1e-6)
    # ties on a flat clump: keep one per TOP_R block
    rr, cc = np.nonzero(top); blk = (rr // (R + 1)) * 100000 + (cc // (R + 1)); _, first = np.unique(blk, return_index=True); rr, cc = rr[first], cc[first]
    # crown width: the clump's cells per plant
    lab, nl = ndimage.label(br); per = np.bincount(lab[rr, cc], minlength=nl + 1); cells = ndimage.sum(br, lab, range(nl + 1))
    area = cells[lab[rr, cc]] / np.maximum(per[lab[rr, cc]], 1) * cell * cell; h = np.clip(hs[rr, cc], LOW, HIGH)
    wrel = np.clip(2 * np.sqrt(area / np.pi) / h, 1.0, 2.2); wstep = np.clip(np.round((wrel - 1.0) / 0.4), 0, 3).astype(np.int64)
    snd = win.ndvi(LO[rr, cc], LA[rr, cc]); snd = np.where(np.isnan(snd), 0.5, snd)
    hgt = D.read_png(f"{a.work}/files/{row['path']}", row['base_m'], row['step_m'])[rr, cc]
    bare = (snd < 0.5).astype(np.int64)
    bare[hgt >= D.BARE_BELOW_M] = 0
    # cap: nearest to the middle first
    if len(rr) > a.cap:
        d2 = (rr - n / 2) ** 2 + (cc - n / 2) ** 2; o = np.argsort(d2)[:a.cap]; rr, cc, h, wstep, bare = rr[o], cc[o], h[o], wstep[o], bare[o]
    out = np.zeros((n, n), np.uint8)
    out[rr, cc] = (np.clip(np.round(h * 10), 5, 20).astype(np.int64) | (bare << 5) | (wstep << 6)).astype(np.uint8)
    p = f"{a.work}/files/{bid}_brush.png"; bd.write_mask(p, out)
    row.update(brush_path=os.path.basename(p), brush_bytes=os.path.getsize(p), brush_count=int(len(rr)))
    row.setdefault('stats', {}).update(brush_cells=int(br.sum()), brush_plants=int(len(rr)), brush_bare=float(bare.mean()) if len(rr) else 0.0,
                                       brush_h_p50=float(np.median(h)) if len(rr) else 0.0)
    print(f"{bid}: brush {int(br.sum()):,} cells ({br.mean():.1%}), {len(rr):,} plants (bare {bare.mean() if len(rr) else 0:.0%}, height p50 {np.median(h) if len(rr) else 0:.1f} m), "
          f"file {row['brush_bytes'] / 1e3:.0f} KB, {time.time() - t0:.0f} s", flush=True)
    # a look picture: brush green / bare tan over the mask's look
    lk = f"{a.work}/look/{bid}.png"
    if os.path.exists(lk):
        im = np.array(Image.open(lk).convert('RGB')); k = out > 0
        kk = ndimage.binary_dilation(k, iterations=1)
        col = np.where(((ndimage.maximum_filter(out, 3) >> 5) & 1)[..., None] == 1, [214, 170, 90], [120, 230, 90]).astype(np.uint8)
        if im.shape[:2] == kk.shape: im[kk] = col[kk]; Image.fromarray(im).save(f"{a.work}/look/{bid}_brush.png")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['build']); ap.add_argument('work')
    ap.add_argument('--col-work', required=True); ap.add_argument('--buildings', required=True); ap.add_argument('--only'); ap.add_argument('--cap', type=int, default=30000)
    a = ap.parse_args()
    rows_p = f"{a.work}/detail.json"; rows = json.load(open(rows_p)); blds = json.load(open(a.buildings)); win = cy.Winter(a.col_work)
    for row in rows:
        if a.only and row['id'] not in a.only.split(','): continue
        build_box(row, a, blds, win)
        json.dump(rows, open(rows_p, 'w'), indent=1)


if __name__ == '__main__':
    main()
