#!/usr/bin/env python3
"""lidar_yo.py apply: put the laser tile grids into the close-up boxes, the park-wide tree tiles and the brush.

Inside a grid (covered) the laser decides; outside the old files' numbers stay, so a box half on a laser tile is half
laser, half canopy model. New names: yod15_<x> -> yod2_<x>, yoc_ -> yoc2_, yol_ -> yol2_, yocc_ -> yocc2_, yoll_ -> yoll2_.
Writes the files to <work>/files and the row changes to <work>/updates.json (detail / tree rows, the columns that change).
"""
import json, os, time
import numpy as np
from scipy import ndimage
from PIL import Image
import yose as Y   # noqa: E402
import build_detail as bd   # noqa: E402
import build_detail_yo as D   # noqa: E402
import colour_yo as cy   # noqa: E402
import brush_yo as B   # noqa: E402
import trees_yo as T   # noqa: E402
from build_trip_terrain import read_png, at   # noqa: E402

TREE_MIN, LOW, HIGH, MIN_RET = 2.0, 0.5, 2.0, 2


def rd(p): return np.array(Image.open(p))


def stats(a):
    return dict(p50=round(float(np.median(a)), 1), p90=round(float(np.percentile(a, 90)), 1), p99=round(float(np.percentile(a, 99)), 1)) if a.size else {}


def plant(br, hs, cell):
    """brush_yo's planting: one plant per local top within 1.5 m, crown width from the clump's cells per plant."""
    R = int(np.ceil(B.TOP_R / cell)); yy, xx = np.mgrid[-R:R + 1, -R:R + 1]; fp = (yy * yy + xx * xx) * cell * cell <= B.TOP_R * B.TOP_R + 1e-6
    mx = ndimage.maximum_filter(np.where(br, hs, -1), footprint=fp); top = br & (hs >= mx - 1e-6)
    rr, cc = np.nonzero(top); blk = (rr // (R + 1)) * 100000 + (cc // (R + 1)); _, first = np.unique(blk, return_index=True); rr, cc = rr[first], cc[first]
    lab, nl = ndimage.label(br); per = np.bincount(lab[rr, cc], minlength=nl + 1); cells = ndimage.sum(br, lab, range(nl + 1))
    area = cells[lab[rr, cc]] / np.maximum(per[lab[rr, cc]], 1) * cell * cell; h = np.clip(hs[rr, cc], LOW, HIGH)
    wrel = np.clip(2 * np.sqrt(area / np.pi) / h, 1.0, 2.2); wstep = np.clip(np.round((wrel - 1.0) / 0.4), 0, 3).astype(np.int64)
    return rr, cc, h, wstep


def detail(a, G, row, F, blds, ups, rep):
    t0 = time.time(); bid = row['id']; n = row['n']; cell = row['cell_m']; box = (row['north'], row['south'], row['west'], row['east'])
    LA, LO = D.grid(box, n)
    C, cov = G.sample(LA, LO, 'can')
    if not cov.any(): return
    low, _ = G.sample(LA, LO, 'low'); lown, _ = G.sample(LA, LO, 'lown'); unc, _ = G.sample(LA, LO, 'unc'); vn, _ = G.sample(LA, LO, 'vn')
    C = np.nan_to_num(C); low = np.nan_to_num(low); lown = np.nan_to_num(lown)
    O = f"{a.det}/files"; m_old = rd(f"{O}/{row['mask_path']}"); m6_old = rd(f"{O}/{row['leaf_mask_path']}")
    br_old = rd(f"{O}/{row['brush_path']}") if row.get('brush_path') else np.zeros((n, n), np.uint8)
    surf = read_png(f"{O}/{row['path']}", row['base_m'], row['step_m'])
    can_old = np.where(m_old >= 8, (m_old.astype(np.float32) - bd.TREE0) * bd.TREE_STEP, 0.0)
    water = (m_old == 3) | (m_old == 4); bl = D.buildings_raster(blds, box, n)
    # laser trees: vegetation returns 2 m or more up, patches of 2 cells or more, never on water or a building
    tl = cov & (C >= TREE_MIN) & ~water & ~ndimage.binary_dilation(bl, iterations=1)
    lab, nl = ndimage.label(tl)
    if nl: sz = ndimage.sum(tl, lab, range(1, nl + 1)); keep = np.zeros(nl + 1, bool); keep[1:] = sz >= 2; tl = keep[lab]
    told = (m_old >= 8) & ~cov
    tree = tl | told; can = np.where(cov, C, can_old)
    mask = np.where((m_old >= 8) & cov, 0, m_old).astype(np.uint8)
    mask[tree] = (bd.TREE0 + np.clip(np.round(can / bd.TREE_STEP), 1, 255 - bd.TREE0)).astype(np.uint8)[tree]
    # bare or evergreen, as build_detail_yo.py: Sentinel-2 6 Mar 2026 NDVI, everything evergreen above 1,700 m
    win = cy.Winter(a.col_work, box=dict(north=box[0], south=box[1], west=box[2], east=box[3]))
    snd = win.ndvi(LO, LA); snd = np.where(np.isnan(snd), 0.5, snd)
    cls6 = np.where((snd >= 0.5) | (surf >= D.BARE_BELOW_M), 0, np.where(snd >= 0.4, 2, 1))
    k6 = np.clip(np.round(can / 0.6), 1, 81).astype(np.int64)
    m6 = np.where((m6_old >= 8) & cov, 0, m6_old).astype(np.uint8)
    m6 = np.where(tl, 8 + 3 * k6 + cls6, m6).astype(np.uint8)
    # brush: cells whose highest vegetation return is 0.5-2 m (two returns or more), 2.5 m clear of anything 3 m tall
    tall = cov & (C >= B.TALL) | (~cov & (can_old >= B.TALL))
    far = ndimage.distance_transform_edt(~tall) * cell >= B.CLEAR
    br = cov & (C >= LOW) & (C < HIGH) & (lown >= MIN_RET) & (m6 < 8) & ~water & ~ndimage.binary_dilation(bl, iterations=2) & far
    lab, nl = ndimage.label(br)
    if nl: sz = ndimage.sum(br, lab, range(1, nl + 1)); keep = np.zeros(nl + 1, bool); keep[1:] = sz >= B.MIN_CLUMP; br = keep[lab]
    hs = np.where(br, ndimage.uniform_filter(np.where(br, C, 0), 3) / np.maximum(ndimage.uniform_filter(br.astype(float), 3), 1e-6), 0)
    rr, cc, h, wstep = plant(br, hs, cell)
    bare = (np.nan_to_num(win.ndvi(LO[rr, cc], LA[rr, cc]), nan=0.5) < 0.5).astype(np.int64); bare[surf[rr, cc] >= D.BARE_BELOW_M] = 0
    bout = np.where(cov, 0, br_old).astype(np.uint8)
    bout[rr, cc] = (np.clip(np.round(h * 10), 5, 20).astype(np.int64) | (bare << 5) | (wstep << 6)).astype(np.uint8)
    if (bout > 0).sum() > a.cap:
        r2, c2 = np.nonzero(bout); d2 = (r2 - n / 2) ** 2 + (c2 - n / 2) ** 2; o = np.argsort(d2)[a.cap:]; bout[r2[o], c2[o]] = 0
    nid = bid.replace('yod15_', 'yod2_')
    paths = {k: f"{F}/{nid}_{k}.png" for k in ('mask', 'mask_v6', 'brush')}
    bd.write_mask(paths['mask'], mask); bd.write_mask(paths['mask_v6'], m6); bd.write_mask(paths['brush'], bout)
    ch = dict(mask_path=os.path.basename(paths['mask']), mask_bytes=os.path.getsize(paths['mask']), leaf_mask_path=os.path.basename(paths['mask_v6']),
              leaf_mask_bytes=os.path.getsize(paths['mask_v6']), brush_path=os.path.basename(paths['brush']), brush_bytes=os.path.getsize(paths['brush']), brush_count=int((bout > 0).sum()))
    ups['detail'][bid] = ch
    # the numbers: laser vs canopy model on the same covered cells
    tc_ = tl.sum(); to_ = ((m_old >= 8) & cov).sum(); both = tl & (m_old >= 8) & cov
    st = dict(covered_share=round(float(cov.mean()), 3), covered_m2=int(cov.sum() * cell * cell), laser_tree_cells=int(tc_), model_tree_cells=int(to_),
              both=int(both.sum()), laser_only=int((tl & ~(m_old >= 8)).sum()), model_only=int(((m_old >= 8) & cov & ~tl).sum()),
              laser_h=stats(C[tl]), model_h=stats(can_old[(m_old >= 8) & cov]), diff_both=stats((C - can_old)[both]),
              laser_evergreen=round(float(np.mean(cls6[tl] == 0)), 3) if tc_ else None,
              brush_laser_plants=int(len(rr)), brush_model_plants_same_area=int(((br_old > 0) & cov).sum()), brush_laser_h=stats(h),
              brush_bare=round(float(bare.mean()), 3) if len(rr) else None, brush_total=int((bout > 0).sum()), unclassified_over2m_cells=int((cov & (np.nan_to_num(unc) >= 2)).sum()))
    rep['detail'][bid] = st
    # the stand spots in the laser area: canopy over them, nearest tree
    dt = ndimage.distance_transform_edt(~tree) * cell
    for s in json.load(open(a.pins))['shots']:
        la, lo = s['vlat'], s['vlng']
        r_ = int((box[0] - la) / (box[0] - box[1]) * n); c_ = int((lo - box[2]) / (box[3] - box[2]) * n)
        if not (0 <= r_ < n and 0 <= c_ < n) or not cov[r_, c_]: continue
        rep['pins'].append(dict(box=bid, shot=f"{s['stop']} / {s.get('vname') or s['subject']}", lat=la, lng=lo, laser_canopy_here=round(float(C[r_, c_]), 1),
                                model_canopy_here=round(float(can_old[r_, c_]), 1), nearest_tree_m=round(float(dt[r_, c_]), 1),
                                tallest_within_10m=round(float(C[max(0, r_ - 10):r_ + 11, max(0, c_ - 10):c_ + 11].max()), 1)))
    print(f"{bid} -> {nid}: {json.dumps(st)} ({time.time() - t0:.0f} s)", flush=True)


def tree_tile(a, G, row, row1, F, ups, rep, wide):
    box = (row['north'], row['south'], row['west'], row['east']); N = row['n']; LA, LO = D.grid(box, N)
    C, cov = G.block_max(LA, LO, row['cell_m'])
    if not cov.any(): return
    C = np.nan_to_num(C); O = f"{a.trees}/files"
    v_old = rd(f"{O}/{row['path']}"); vl_old = rd(f"{O}/{row['leaf_path']}")
    can_old = v_old.astype(np.float32) * T.STEP_M; tree_old = v_old > 0; bare_old = vl_old >= 128
    elev = at(wide, Y.WBOX, LA, LO)
    win = cy.Winter(a.col_work, box=dict(north=box[0], south=box[1], west=box[2], east=box[3]))
    nd = win.ndvi(LO, LA)
    tl = cov & (C >= T.MIN_H); tree = np.where(cov, tl, tree_old); can = np.where(cov, C, can_old)
    bare_new = (elev < T.BARE_BELOW_M) & (np.nan_to_num(nd, nan=1.0) < T.BARE_NDVI)
    bare = tree & np.where(cov, bare_new, bare_old)
    v = np.where(tree, np.clip(np.round(can / T.STEP_M), 1, 255), 0).astype(np.uint8)
    vl = (np.where(tree, np.clip(np.round(can / T.STEP_M), 1, 127), 0) + np.where(bare, 128, 0)).astype(np.uint8)
    h2 = N // 2; c4 = tree.reshape(h2, 2, h2, 2).sum((1, 3)); hm = np.where(tree, can, 0).reshape(h2, 2, h2, 2).max((1, 3))
    b4 = bare.reshape(h2, 2, h2, 2).sum((1, 3)) * 2 > c4
    v1 = np.where(c4 > 0, (c4 - 1) * 64 + np.clip(np.round(hm / T.STEP_M), 1, 63), 0).astype(np.uint8)
    v1l = np.where(c4 > 0, (c4 - 1) * 32 + np.clip(np.round(hm / T.STEP_M), 1, 31) + np.where(b4, 128, 0), 0).astype(np.uint8)
    for r_, arr, arrl in ((row, v, vl), (row1, v1, v1l)):
        p = f"{F}/{r_['path'].replace('yoc_', 'yoc2_').replace('yocc_', 'yocc2_')}"; pl = f"{F}/{r_['leaf_path'].replace('yol_', 'yol2_').replace('yoll_', 'yoll2_')}"
        bd.write_bytes(p, arr); bd.write_bytes(pl, arrl)
        ups['tree'][r_['id']] = dict(path=os.path.basename(p), bytes=os.path.getsize(p), trees=int(tree.sum()), leaf_path=os.path.basename(pl), leaf_bytes=os.path.getsize(pl))
    rep['tree'][row['id']] = dict(covered_cells=int(cov.sum()), laser_tree=int(tl.sum()), model_tree=int((tree_old & cov).sum()),
                                  laser_h=stats(C[tl]), model_h=stats(can_old[tree_old & cov]), diff_both=stats((C - can_old)[tl & tree_old]))
    print(f"tree tile {row['id']}: {json.dumps(rep['tree'][row['id']])}", flush=True)


def run(a, G):
    a.cap = 30000; F = f"{a.work}/files"; os.makedirs(F, exist_ok=True)
    blds = json.load(open(a.buildings)); ups = dict(detail={}, tree={}); rep = dict(detail={}, tree={}, pins=[], buildings={})
    for row in json.load(open(f"{a.det}/detail.json")): detail(a, G, row, F, blds, ups, rep)
    tt = {r['id']: r for r in json.load(open(f"{a.trees}/tree_tiles.json")) if not r['id'].startswith('none')}
    wide = read_png(a.wide, Y.WIDE['base'], Y.WIDE['step'])
    for rid, r in tt.items():
        if r['lod'] == 0: tree_tile(a, G, r, tt[rid.replace('yoc_', 'yocc_')], F, ups, rep, wide)
    # buildings: the survey's building class against the Overture footprints (heights guessed) in the covered area
    for g in G.g:
        bn = g['bn']; btop = g['btop']; lab, nl = ndimage.label(bn > 0)
        sz = ndimage.sum(bn > 0, lab, range(1, nl + 1)) if nl else np.array([])
        big = [i + 1 for i, s_ in enumerate(sz) if s_ >= 25]
        n_, so, w, e = g['box']
        ov = [b for b in blds if so <= (b['bbox']['ymin'] + b['bbox']['ymax']) / 2 <= n_ and w <= (b['bbox']['xmin'] + b['bbox']['xmax']) / 2 <= e]
        rep['buildings'][f"{n_:.4f},{w:.4f}"] = dict(laser_building_patches_25m2=len(big), laser_heights=[round(float(ndimage.maximum(btop, lab, i)), 1) for i in big][:40],
                                                      overture_in_tile=len(ov))
    json.dump(ups, open(f"{a.work}/updates.json", 'w'), indent=1); json.dump(rep, open(f"{a.work}/report.json", 'w'), indent=1)
    print(json.dumps(rep['buildings']))
