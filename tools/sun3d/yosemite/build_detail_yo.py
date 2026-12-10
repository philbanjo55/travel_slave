#!/usr/bin/env python3
"""Yosemite close-up boxes (terrain_detail_regions_v4 shape, bare = true), 1.5 km a side at 1 m around every stand spot.

  build_detail_yo.py plan  <work> --pins <pins.json> --near <near.json>
  build_detail_yo.py build <work> --pins <pins.json> --near <near.json> --dem-work <range work dir> --col-work <colour work dir> [--only id,id]
        [--box id:north,south,west,east] [--fall-names 'Yosemite Creek' --fall-width 20]   (a box placed by hand; falls widened)
  build_detail_yo.py falls <work> --rows <live detail rows json> --id <box> --files <dir of its live files> --water <json>
        --fall-names 'Bridalveil Creek' --fall-width 15 [--fall-drop 40] [--prefix yod6]                     (an existing box's falls widened in place)

There is no lidar POINT CLOUD to read here: the 2019 Yosemite survey's LAZ files are only on rockyweb.usgs.gov (refused
by this environment's proxy) and the public Entwine bucket's Sierra Nevada survey has no points in or near the valley.
So each box is put together from the survey's products and two other public sources:
  ground  USGS 3DEP 1 m DEM CA_YosemiteNP_2019_D19 (bare earth from that same 2019 lidar; hydro-flattened: rivers and
          lakes are level surfaces), read at full resolution (build_range_yo.heights, level 1);
  water   Overture Maps base / water (OpenStreetMap: the Merced's river areas, lakes, ponds; creeks and falls as lines,
          drawn 2.5 m wide, mask class 4 = stream, a white fall where it crosses a cliff). A river cell 1.5 m or more over
          the water level round it (the map's outline on a bank) stays ground; the water surface = the lowest ground of
          the river within 9 m, smoothed. (The DEM's hydro-flattening and the NAIP photo were tried first: the Merced
          here is narrower than the 30 m the flattening covers, and shade on the valley floor reads like water.) In March
          the river and the falls run: moving (1) in the wide layer, lakes and ponds still (2);
  trees   Meta / World Resources Institute canopy height (California v5, 0.6 m, from aerial photos and GEDI, 2018-2020;
          dataforgood-fb-data on AWS): canopy 2 m or more over 2 cells or more, where the NAIP photo reads a plant and
          no building stands. It is a satellite / photo model, not laser: tops are smoothed and tall conifers read low
          (it rarely gives more than ~30 m where the valley's ponderosas and cedars reach 40-50 m);
  bare    early March: Sentinel-2 NDVI of 6 Mar 2026 (10 m): 0.5 or more = evergreen (ponderosa, cedar, fir, live oak:
          green in March), under 0.4 = bare (black oak, maple, cottonwood, dogwood), between = a weak bare call (class 2);
          above 1,700 m everything is evergreen;
  colour  NAIP summer photo turned to early March by the Sentinel-2 snow index (colour_yo.py / build_teton_colour.py);
  buildings are not in the heights (bare = true): the yob_* house tiles draw them (Overture footprints).
Files per box (<work>/files): <id>_lidar.png (heights, step 0.02 m), <id>_mask.png (v4: 0 ground, 3 water, 8+ tree with
canopy (v - 8) x 0.2 m), <id>_mask_v6.png (8 + 3 x round(h / 0.6) + 0 evergreen / 1 bare / 2 weak bare),
<id>_water.png (6 km around at 4 m, 0 / 1 moving / 2 still), <id>_colour.jpg; <work>/detail.json rows,
<work>/pins_report.json, <work>/look/<id>.png.
"""
import argparse, json, math, os, sys, time
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import build_range as br   # noqa: E402
import build_range_yo as ry   # noqa: E402
import build_detail as bd   # noqa: E402
import build_teton_colour as tc   # noqa: E402
import colour_yo as cy   # noqa: E402
from build_trip_terrain import read_png, at   # noqa: E402

R = 6378137.0
CHM = 'https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/California/alsgedi_ca_v5_float/chm/'
SIDE, CELL = 1504.0, 1.0
BARE_BELOW_M = 1700.0   # broadleaf trees (black oak, maple, cottonwood, dogwood) grow below this; higher up all evergreen
WATER_KM, WATER_CELL = 6.0, 4.0


def quadkey(x, y, z):
    q = ''
    for i in range(z, 0, -1):
        m = 1 << (i - 1); q += str((1 if x & m else 0) + (2 if y & m else 0))
    return q


def merc(lat, lng): return R * np.radians(lng), R * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


def canopy(cache, LA, LO, level=0.6, agg=3):
    """Meta / WRI canopy height (m) at these points: the tallest of the agg x agg model pixels round each (0 = none)."""
    mx, my = merc(LA, LO); out = np.zeros(LA.shape, np.float32); z = 11
    xs = ((LO + 180) / 360 * 2 ** z).astype(int); lr = np.radians(LA)
    ys = ((1 - np.log(np.tan(lr) + 1 / np.cos(lr)) / np.pi) / 2 * 2 ** z).astype(int)
    for x, y in sorted(set(zip(xs.ravel().tolist(), ys.ravel().tolist()))):
        sel = (xs == x) & (ys == y)
        w = br.window(CHM + quadkey(x, y, z) + '.tif', cache, level, mx[sel].min() - 20, mx[sel].max() + 20, my[sel].min() - 20, my[sel].max() + 20, 'canopy ' + quadkey(x, y, z))
        if w is None: continue
        arr, fx, fy, ps = w; arr = ndimage.maximum_filter(np.nan_to_num(arr, nan=0.0), agg)
        c = ((mx - fx) / ps).astype(int); r = ((fy - my) / ps).astype(int)
        ok = sel & (c >= 0) & (r >= 0) & (c < arr.shape[1]) & (r < arr.shape[0])
        out[ok] = arr[r[ok], c[ok]] / 100.0
    return out


def grid(box, n, m=None):
    m = m or n; north, south, west, east = box
    lat = north - (np.arange(n) + .5) * (north - south) / n; lng = west + (np.arange(m) + .5) * (east - west) / m
    return np.meshgrid(lat, lng, indexing='ij')


def naip_rgbn(work, box, n, tag):
    """NAIP over a box at n x n, fetched in pieces of up to 2048 (the ImageServer's limit) and put together."""
    k = int(math.ceil(n / 2000)); out = np.zeros((n, n, 4), np.float32); north, south, west, east = box
    edges = [round(i * n / k) for i in range(k + 1)]
    for i in range(k):
        for j in range(k):
            r0, r1, c0, c1 = edges[i], edges[i + 1], edges[j], edges[j + 1]
            sb = dict(id=f"{tag}_{i}{j}_{n}", north=north - r0 * (north - south) / n, south=north - r1 * (north - south) / n,
                      west=west + c0 * (east - west) / n, east=west + c1 * (east - west) / n)
            out[r0:r1, c0:c1] = tc.naip(work, sb, c1 - c0, r1 - r0)
    return out


STILL = ('lake', 'pond', 'reservoir', 'swimming_pool')


def water_raster(water, box, n, m=None, line_m=2.5):
    """Overture Maps water (OpenStreetMap) drawn on a grid over the box: 1 = river / water area, 2 = still (lake, pond),
    4 = a stream or a fall drawn as a line line_m wide (at least one cell)."""
    from PIL import Image, ImageDraw
    m = m or n; north, south, west, east = box; im = Image.new('L', (m, n), 0); d = ImageDraw.Draw(im)
    kx = Y.KX((north + south) / 2); px_m = (east - west) * kx / m
    xy = lambda ring: [((lo - west) / (east - west) * m, (north - la) / (north - south) * n) for lo, la in ring]
    for pass_ in ('line', 'poly'):
        for w in water:
            bb = w['bbox']
            if bb['xmax'] < west or bb['xmin'] > east or bb['ymax'] < south or bb['ymin'] > north: continue
            if w['subtype'] in ('physical', 'spring') or w.get('class') in ('wastewater',): continue
            for kind, rings in w['geoms']:
                if kind != pass_: continue
                if kind == 'line':
                    d.line(xy(rings[0]), fill=4, width=max(1, int(round(line_m / px_m))))
                else:
                    d.polygon(xy(rings[0]), fill=2 if w['subtype'] in STILL or w.get('class') in STILL else 1)
                    for hole in rings[1:]: d.polygon(xy(hole), fill=0)
    return np.array(im)


def buildings_raster(blds, box, n):
    from PIL import Image, ImageDraw
    north, south, west, east = box; im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im)
    for b in blds:
        bb = b['bbox']
        if bb['xmax'] < west or bb['xmin'] > east or bb['ymax'] < south or bb['ymin'] > north: continue
        for poly in b['polys']:
            ring = poly[0]
            d.polygon([((lo - west) / (east - west) * n, (north - la) / (north - south) * n) for lo, la in ring], fill=1)
    return np.array(im) > 0


def wide_water(water, clat, clng):
    """The 6 km round a box at 4 m (n 1500): 0 none, 1 moving (the Merced, its creeks and falls, open in March), 2 still."""
    kx = Y.KX(clat); hz = WATER_KM * 500 / Y.KZ; hx = WATER_KM * 500 / kx
    box = (round(clat + hz, 6), round(clat - hz, 6), round(clng - hx, 6), round(clng + hx, 6)); n = int(WATER_KM * 1000 / WATER_CELL)
    r = water_raster(water, box, n, line_m=4.0); cls = np.where(r == 2, 2, np.where(r > 0, 1, 0)).astype(np.uint8)
    return dict(box=box, n=n, cls=cls, water_m2=float((cls > 0).sum() * WATER_CELL ** 2), still_m2=float((cls == 2).sum() * WATER_CELL ** 2))


def given_boxes(specs, pins):
    """Boxes placed by hand: 'id:north,south,west,east' (1 m cells, n = the side in metres): e.g. a fall's cliff that no
    stand spot's own box reaches. The stand spots inside are listed for the pins report."""
    out = []
    for spec in specs:
        bid, nums = spec.split(':'); box = tuple(float(v) for v in nums.split(','))
        n = int(round((box[0] - box[1]) * Y.KZ / CELL)); st = [s for s in pins['shots'] if box[1] <= s['vlat'] <= box[0] and box[2] <= s['vlng'] <= box[3]]
        stops = []
        for s in st:
            if s['stop'] not in stops: stops.append(s['stop'])
        out.append(dict(id=bid, box=box, n=n, stops=stops, stands=sorted({(s['vlat'], s['vlng']) for s in st}), outside=[]))
    return out


def fall_cells(water, names, box, n, h, cell, width_m, slope_deg, min_drop=0.0):
    """A fall as wide as it runs in spring: the named creeks' lines (OpenStreetMap) where they cross ground steeper than
    slope_deg (or lie within 3 m of it), widened to width_m across, on steep ground only (the page draws a stream cell on
    ground over 40 degrees, or just below one, as white falling water; a 2.5 m line is a hair at a kilometre)."""
    nm = lambda w: (w.get('names') or {}).get('primary') if isinstance(w.get('names'), dict) else w.get('names')
    sel = [w for w in water if nm(w) in names]
    line = water_raster(sel, box, n) == 4
    hs = ndimage.uniform_filter(h, 3); gy, gx = np.gradient(hs, cell); sl = np.degrees(np.arctan(np.hypot(gx, gy)))
    steep = sl > slope_deg; near_steep = ndimage.binary_dilation(steep, iterations=max(1, int(round(3 / cell))))
    seed = line & near_steep
    if min_drop > 0:   # only where the creek goes over a real cliff: min_drop m of relief or more within 15 m (not a steep bank)
        k = 2 * int(round(15 / cell)) + 1; seed &= (ndimage.maximum_filter(h, k) - ndimage.minimum_filter(h, k)) > min_drop
    if not seed.any(): return np.zeros_like(line)
    d = ndimage.distance_transform_edt(~seed) * cell
    return (d <= width_m / 2) & ndimage.binary_dilation(steep, iterations=max(1, int(round(2 / cell))))


def falls_patch(a):
    """An existing box's falls widened in place (no rebuild): its live mask / mask_v6 / brush read from --files, fall_cells
    added as stream (class 4; a tree or a brush plant on them removed), written under the new prefix (--prefix, so phones
    fetch them again); heights, water and colour files unchanged. <work>/falls_updates.json = the row changes."""
    from PIL import Image
    rows = {r['id']: r for r in json.load(open(a.rows))}; r = rows[a.id]; box = (r['north'], r['south'], r['west'], r['east']); n = r['n']; cell = r['cell_m']
    names = [x.strip() for x in a.fall_names.split(',') if x.strip()]; wat = json.load(open(a.water))
    h = read_png(f"{a.files}/{r['path']}", r['base_m'], r['step_m']).astype(np.float64)
    m = np.array(Image.open(f"{a.files}/{r['mask_path']}")); m6 = np.array(Image.open(f"{a.files}/{r['leaf_mask_path']}"))
    br = np.array(Image.open(f"{a.files}/{r['brush_path']}")) if r.get('brush_path') else None
    add = fall_cells(wat, names, box, n, h, cell, a.fall_width, a.fall_slope, a.fall_drop) & (m != 3) & (m != 4)
    print(f"{a.id}: {int(add.sum()):,} cells to stream (trees on them {int((add & (m >= 8)).sum()):,}, brush plants {int((add & (br > 0)).sum()) if br is not None else 0})", flush=True)
    F = f"{a.work}/files"; os.makedirs(F, exist_ok=True); stem = a.id.replace('yod15_', a.prefix + '_'); ch = {}
    m = m.copy(); m[add] = 4; m6 = m6.copy(); m6[add] = 4
    for k, arr, col in (('mask', m, 'mask_path'), ('mask_v6', m6, 'leaf_mask_path')):
        p_ = f"{F}/{stem}_{k}.png"; bd.write_mask(p_, arr); ch[col] = os.path.basename(p_); ch[col.replace('path', 'bytes')] = os.path.getsize(p_)
    if br is not None:
        br = br.copy(); br[add] = 0; p_ = f"{F}/{stem}_brush.png"; bd.write_mask(p_, br)
        ch.update(brush_path=os.path.basename(p_), brush_bytes=os.path.getsize(p_), brush_count=int((br > 0).sum()))
    up_p = f"{a.work}/falls_updates.json"; ups = json.load(open(up_p)) if os.path.exists(up_p) else {}
    ups[a.id] = dict(ch, added_cells=int(add.sum()), names=names, width_m=a.fall_width); json.dump(ups, open(up_p, 'w'), indent=1)
    print(json.dumps(ups[a.id]))


def plan(pins, nears):
    import argparse as ap_
    for r in nears: r['parent'] = Y.REGION
    p = dict(pins); p['nears'] = nears
    p['regions'] = [dict(id=Y.REGION, north=Y.WIDE['north'], south=Y.WIDE['south'], west=Y.WIDE['west'], east=Y.WIDE['east'],
                         width_m=round((Y.WIDE['east'] - Y.WIDE['west']) * Y.KX(37.735)), depth_m=round((Y.WIDE['north'] - Y.WIDE['south']) * Y.KZ))]
    return bd.plan(p, ap_.Namespace(side=SIDE, cell=CELL, merge=650.0, close=600.0, pad=250.0, prefix='yod15'))


def build(a):
    pins = json.load(open(a.pins)); nears = json.load(open(a.near))
    boxes = given_boxes(a.box, pins) if a.box else plan(pins, nears)
    if a.only: boxes = [b for b in boxes if b['id'] in a.only.split(',')]
    fall_names = [x.strip() for x in (a.fall_names or '').split(',') if x.strip()]
    keys = ry.list_keys(a.dem_work); wide = read_png(f"{a.dem_work}/../wide/files/{Y.WIDE['path']}", Y.WIDE['base'], Y.WIDE['step'])
    blds = json.load(open(a.buildings)) if a.buildings else []
    wat = json.load(open(a.water))
    F = f"{a.work}/files"; os.makedirs(F, exist_ok=True); os.makedirs(f"{a.work}/look", exist_ok=True)
    win = cy.Winter(a.col_work); E = cy.ensure_E(a.col_work, win)
    rows_p = f"{a.work}/detail.json"; rows = {r['id']: r for r in json.load(open(rows_p))} if os.path.exists(rows_p) else {}
    rep_p = f"{a.work}/pins_report.json"; rep = {(r['box'], r['lat'], r['lng']): r for r in json.load(open(rep_p))} if os.path.exists(rep_p) else {}
    ww_cache = {}
    for b in boxes:
        t0 = time.time(); bid, box, n = b['id'], b['box'], b['n']; cell = SIDE / n
        print(f"\n{bid} ({', '.join(b['stops'])})", flush=True)
        h, src, LA, LO = ry.heights(a.dem_work, box, n, keys, wide, level=1.0)
        share = {ry.SRC_NAMES[k]: round(float((src == k).mean()), 4) for k in ry.SRC_NAMES if (src == k).any()}
        h = np.where(np.isnan(h), np.nanmin(h), h).astype(np.float64)
        nb = naip_rgbn(a.col_work, box, n, bid)
        ndv = (nb[..., 3] - nb[..., 0]) / np.maximum(nb[..., 3] + nb[..., 0], 1e-3)
        wr = water_raster(wat, box, n)
        # a river / lake cell of the map whose ground stands 1.5 m or more over the water level round it is a bank the
        # map's outline spills onto: left as ground. The level = the lowest ground of the map's water within 9 m, smoothed.
        area = (wr == 1) | (wr == 2); water = area.copy(); wl = None
        if area.any():
            lo9 = ndimage.minimum_filter(np.where(area, h, np.inf), 9); lo9 = np.where(np.isfinite(lo9), lo9, h)
            wl = ndimage.uniform_filter(bd.fill(np.where(area, lo9, 0.0), area), 15)
            water = area & (h - wl < 1.5)
        stream = (wr == 4) & ~water
        if a.fall_width > 0 and fall_names:
            add = fall_cells(wat, fall_names, box, n, h, cell, a.fall_width, a.fall_slope, a.fall_drop) & ~water & ~stream
            print(f"  falls: {int(add.sum()):,} stream cells added on steep ground ({', '.join(fall_names)}, {a.fall_width:g} m wide)", flush=True)
            stream |= add
        bl = buildings_raster(blds, box, n)
        can = canopy(f"{a.work}/chm", LA, LO)
        tree = (can >= 2.0) & (bd.box3(ndv) >= 0.08) & ~water & ~stream & ~ndimage.binary_dilation(bl, iterations=1)
        lab, nl = ndimage.label(tree); sz = ndimage.sum(tree, lab, range(1, nl + 1)); keep = np.zeros(nl + 1, bool); keep[1:] = sz >= 2; tree = keep[lab]
        # the water surface level: the DEM already holds it (hydro-flattened); smooth it across 3 cells so the page's
        # water sheet does not show the flattening's steps
        surf = h.copy()
        if water.any(): surf = np.where(water, np.minimum(h, wl + 0.05), h)
        mask = np.zeros((n, n), np.uint8); mask[water] = 3; mask[stream] = 4
        hq = np.clip(np.round(can / bd.TREE_STEP), 1, 255 - bd.TREE0).astype(np.int64)
        mask[tree] = (bd.TREE0 + hq[tree]).astype(np.uint8)
        # bare or evergreen in early March: Sentinel-2 6 Mar 2026 NDVI (10 m): evergreen 0.5 or more, bare under 0.4, between = weak
        snd = win.ndvi(LO, LA); snd = np.where(np.isnan(snd), 0.5, snd); nd9 = bd.box3(bd.box3(ndv))
        # (the NAIP summer photo does not tell them apart here: its NDVI is low for every crown); above 1,700 m all evergreen
        cls6 = np.where((snd >= 0.5) | (surf >= BARE_BELOW_M), 0, np.where(snd >= 0.4, 2, 1))
        k6 = np.clip(np.round(can / 0.6), 1, 81).astype(np.int64)
        m6 = np.where(tree, 8 + 3 * k6 + cls6, mask).astype(np.uint8)
        clat, clng = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
        # the 6 km water layer, shared by boxes whose middles are within 1 km (it is centred on the first)
        wkey = next((k for k in ww_cache if math.hypot((k[0] - clat) * Y.KZ, (k[1] - clng) * Y.KX(clat)) < 1000), None)
        if wkey is None: wkey = (clat, clng); ww_cache[wkey] = wide_water(wat, clat, clng)
        ww = ww_cache[wkey]
        base_m = math.floor(float(surf.min())) - 5; step = bd.STEP
        while (surf.max() - base_m) / step > 65535: step *= 2
        hp, mp, m6p, wp = (f"{F}/{bid}_{k}.png" for k in ('lidar', 'mask', 'mask_v6', 'water'))
        bd.write_heights(hp, surf, base_m, step); bd.write_mask(mp, mask); bd.write_mask(m6p, m6); bd.write_bytes(wp, ww['cls'])
        assert np.abs(read_png(hp, base_m, step) - surf).max() <= step / 2 + 1e-6
        seen, cst, _ = cy.detail(a.col_work, dict(id=bid, north=box[0], south=box[1], west=box[2], east=box[3], n=n), mask, win, E)
        cp = f"{F}/{bid}_colour.jpg"; tc.save_jpeg(cp, seen, 82)
        bd.look(f"{a.work}/look/{bid}.png", surf, np.where(mask == 4, 3, mask).astype(np.uint8), cell)
        # data check: against the 5 m range level and the wide grid
        k = 60; L1, L2 = grid(box, k); df = at(surf, box, L1, L2) - at(wide, Y.WBOX, L1, L2)
        kx = Y.KX(clat); nt = int(tree.sum())
        row = dict(id=bid, parent=Y.REGION, north=box[0], south=box[1], west=box[2], east=box[3], n=n, width_m=round((box[3] - box[2]) * kx, 1), depth_m=round((box[0] - box[1]) * Y.KZ, 1),
                   base_m=base_m, step_m=step, cell_m=cell, path=os.path.basename(hp), bytes=os.path.getsize(hp), mask_path=os.path.basename(mp), mask_bytes=os.path.getsize(mp),
                   leaf_mask_path=os.path.basename(m6p), leaf_mask_bytes=os.path.getsize(m6p), water_path=os.path.basename(wp), water_bytes=os.path.getsize(wp), water_n=ww['n'],
                   water_north=ww['box'][0], water_south=ww['box'][1], water_west=ww['box'][2], water_east=ww['box'][3], color_path=os.path.basename(cp), color_bytes=os.path.getsize(cp),
                   bare=True, stops=b['stops'], sources=share,
                   stats=dict(trees=nt, evergreen=float(np.mean(cls6[tree] == 0)) if nt else 0, weak=float(np.mean(cls6[tree] == 2)) if nt else 0, bare=float(np.mean(cls6[tree] == 1)) if nt else 0,
                              canopy_p50=float(np.median(can[tree])) if nt else 0, canopy_p99=float(np.percentile(can[tree], 99)) if nt else 0, water_m2=float(water.sum() * cell * cell), stream_m2=float(stream.sum() * cell * cell),
                              wide_water_m2=ww['water_m2'], buildings_m2=float(bl.sum() * cell * cell), vs_wide_mid=float(np.nanmedian(df)), vs_wide_p90=float(np.nanpercentile(np.abs(df), 90)), colour=cst))
        rows[bid] = row
        # pins: distance to the nearest tree / building cell, slope and drop round the stand spot
        dt = ndimage.distance_transform_edt(~tree) * cell if nt else np.full((n, n), 1e9); db = ndimage.distance_transform_edt(~bl) * cell if bl.any() else np.full((n, n), 1e9)
        dw = ndimage.distance_transform_edt(~water) * cell if water.any() else np.full((n, n), 1e9)
        for la, lo in b['stands']:
            r_ = int((box[0] - la) / (box[0] - box[1]) * n); c_ = int((lo - box[2]) / (box[3] - box[2]) * n)
            if not (2 <= r_ < n - 2 and 2 <= c_ < n - 2): continue
            win5 = surf[max(0, r_ - 5):r_ + 6, max(0, c_ - 5):c_ + 6]
            who = sorted({f"{s['stop']} / {s.get('vname') or s['subject']}" for s in pins['shots'] if abs(s['vlat'] - la) < 1.5e-5 and abs(s['vlng'] - lo) < 1.5e-5})
            rep[(bid, la, lo)] = dict(box=bid, lat=la, lng=lo, shots=who, tree_m=round(float(dt[r_, c_]), 1), tree_h=round(float(can[r_, c_]), 1), building_m=round(float(db[r_, c_]), 1),
                                      water_m=round(float(dw[r_, c_]), 1), ground=round(float(surf[r_, c_]), 1), drop_5m=round(float(surf[r_, c_] - win5.min()), 1), rise_5m=round(float(win5.max() - surf[r_, c_]), 1))
        json.dump(list(rows.values()), open(rows_p, 'w'), indent=1); json.dump(list(rep.values()), open(rep_p, 'w'), indent=1)
        st = row['stats']
        print(f"  {n} at {cell:g} m, sources {share}; heights {surf.min():.0f}..{surf.max():.0f} m (step {step}); trees {nt:,} cells (evergreen {st['evergreen']:.0%}, weak {st['weak']:.0%}, bare {st['bare']:.0%}; canopy p50 {st['canopy_p50']:.1f} p99 {st['canopy_p99']:.1f} m); "
              f"water {st['water_m2'] / 1e4:.2f} ha (6 km layer {ww['water_m2'] / 1e4:.1f} ha); buildings {st['buildings_m2']:.0f} m2; vs wide grid {st['vs_wide_mid']:+.1f} m (90% within {st['vs_wide_p90']:.0f}); "
              f"files {(row['bytes'] + row['mask_bytes'] + row['leaf_mask_bytes'] + row['water_bytes'] + row['color_bytes']) / 1e6:.2f} MB; {time.time() - t0:.0f} s", flush=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['plan', 'build', 'falls']); ap.add_argument('work')
    ap.add_argument('--pins'); ap.add_argument('--near'); ap.add_argument('--dem-work'); ap.add_argument('--col-work')
    ap.add_argument('--rows', help='falls: the live terrain_detail_regions_v4 rows (json)'); ap.add_argument('--id', help='falls: the box')
    ap.add_argument('--files', help='falls: dir with the box\'s live files'); ap.add_argument('--prefix', default='yod6', help='falls: new file prefix')
    ap.add_argument('--buildings', help='Overture buildings json (footprints: no tree drawn on a roof)'); ap.add_argument('--only'); ap.add_argument('--water', help='Overture Maps water json (base theme, OpenStreetMap)')
    ap.add_argument('--box', action='append', help="a box placed by hand, 'id:north,south,west,east' (replaces the plan)")
    ap.add_argument('--fall-names', help='creeks (OpenStreetMap names, comma separated) whose falls are widened on steep ground')
    ap.add_argument('--fall-width', type=float, default=0.0, help='fall width in m (0 = off: the 2.5 m line only)')
    ap.add_argument('--fall-slope', type=float, default=40.0)
    ap.add_argument('--fall-drop', type=float, default=0.0, help='falls: only where the ground drops this much within 15 m (0 = any steep crossing)')
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True)
    if a.cmd == 'falls': falls_patch(a); return
    if a.cmd == 'plan':
        for b in plan(json.load(open(a.pins)), json.load(open(a.near))): print(b['id'], b['box'], b['n'], b['stops'], b['outside'])
        return
    build(a)


if __name__ == '__main__':
    main()
