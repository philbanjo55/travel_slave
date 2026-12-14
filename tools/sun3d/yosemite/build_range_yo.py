#!/usr/bin/env python3
"""Yosemite variant of build_range.py (the 5 m "range" level that feeds the sun times), plus the 1 m DEM reader the
other Yosemite builders share.

  build_range_yo.py check <work> --pins <pins.json> [--wide yosemite_z13.png]   data check: summits, stops, wide grid
  build_range_yo.py plan  <work> --pins <pins.json> --wide <file>                which boxes the shots need
  build_range_yo.py build <work> --pins <pins.json> --wide <file> [--only id,id]
  build_range_yo.py near  <work> --wide <file> --near-boxes <boxes.json>   the fine (near) boxes from the 1 m DEM at their own cell size
  build_range_yo.py custom <work> --wide <file> --id yor_valley --center 37.732,-119.586 --cell 6
      one box of N x N at --cell m round a given centre (14 Dec 2026: the 12.3 km valley box that holds El Capitan and
      Half Dome together; its row goes in terrain_range_regions_stop, picked only by terrain.ts pickRangeForStop)

Source: USGS 3DEP 1 m DEM (bare earth, NAVD88), CA_YosemiteNP_2019_D19 (2019 lidar of the park), then
CA_SierraNevada_B22, then the 1/3 arc-second DEM (n38w120), then the wide grid. Read as build_range.py does: only the
needed overview's 512 x 512 blocks, by HTTP range requests, kept in <work>/tnm.

Boxes: as build_range.py (2048 x 2048 at 5 m on a lattice of centres every 5.12 km; a shot's box = the lattice centre
nearest its subject moved toward the stand pin by min(1.5 km, half the distance), the same point the app's
terrain.ts rangeFor measures from), kept where the wide grid has a wall or a summit (1,800 m or more) within 3 km:
in Yosemite every subject is a cliff, a dome or a fall on the valley wall.
"""
import argparse, json, math, os, subprocess, sys
import numpy as np
from pyproj import Transformer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import build_range as br   # noqa: E402
from build_trip_terrain import read_png, at   # noqa: E402

N, CELL, STEP = br.N, br.CELL, br.STEP
LAT0, LNG0 = 37.72, -119.60
DLAT = N * CELL / 2 / Y.KZ; DLNG = N * CELL / 2 / Y.KX(37.73)
MOUNTAIN_M, MOUNTAIN_KM = 1800.0, 3.0
to_utm = Transformer.from_crs('EPSG:4326', Y.EPSG_UTM, always_xy=True)
SRC_NAMES = {1: 'lidar_2019', 2: 'lidar_2022', 3: 'dem_10m', 4: 'wide'}


def list_keys(work):
    path = f"{work}/keys.txt"
    if os.path.exists(path): return open(path).read().split()
    keys = []
    for p in Y.DEM_PROJECTS:
        for x in range(22, 32):
            t = subprocess.run(['curl', '-sS', f"https://prd-tnm.s3.amazonaws.com/?list-type=2&prefix=StagedProducts/Elevation/1m/Projects/{p}/TIFF/USGS_1M_{Y.UTM_ZONE}_x{x}y&max-keys=1000"], capture_output=True, text=True).stdout
            keys += [k.split('</Key>')[0] for k in t.split('<Key>')[1:]]
    open(path, 'w').write('\n'.join(keys) + '\n'); return keys


def tiles_for(E0, E1, N0, N1, keys):
    out = []
    for k, proj in enumerate(Y.DEM_PROJECTS):
        for x in range(int(E0 // 10000), int(E1 // 10000) + 1):
            for y in range(int(N0 // 10000) + 1, int(N1 // 10000) + 2):
                name = f"USGS_1M_{Y.UTM_ZONE}_x{x}y{y}_{proj}.tif"
                key = next((q for q in keys if q.endswith(name)), None)
                if key: out.append((k + 1, f"https://prd-tnm.s3.amazonaws.com/{key}"))
    return out


def heights(work, box, n, keys, wide=None, level=2.0, m=None):
    """n x n (or n x m) heights over a lat / lng box (row 0 = north, cell centres) and their source (SRC_NAMES)."""
    north, south, west, east = box; m = m or n
    lat = north - (np.arange(n) + .5) * (north - south) / n; lng = west + (np.arange(m) + .5) * (east - west) / m
    LA, LO = np.meshgrid(lat, lng, indexing='ij'); E, Nn = to_utm.transform(LO, LA)
    h = np.full(LA.shape, np.nan, np.float64); src = np.zeros(LA.shape, np.uint8)
    cache = f"{work}/tnm"; os.makedirs(cache, exist_ok=True); pad = 20
    for code, url in tiles_for(E.min() - pad, E.max() + pad, Nn.min() - pad, Nn.max() + pad, keys):
        w = br.window(url, cache, level, E.min() - pad, E.max() + pad, Nn.min() - pad, Nn.max() + pad, url.split('/')[-1])
        if w is None: continue
        before = np.isnan(h); br.sample(w, E, Nn, h); src[before & ~np.isnan(h)] = code
    if np.isnan(h).any():
        url = f"{br.TNM}/13/TIFF/current/{Y.DEM13}/USGS_13_{Y.DEM13}.tif"
        w = br.window(url, cache, 0.0, LO.min() - .001, LO.max() + .001, LA.min() - .001, LA.max() + .001, f"1/3 arc-second {Y.DEM13}")
        if w is not None:
            before = np.isnan(h); br.sample(w, LO, LA, h); src[before & ~np.isnan(h)] = 3
    if np.isnan(h).any() and wide is not None:
        before = np.isnan(h); v = at(wide, Y.WBOX, LA, LO); h[before] = v[before]; src[before & ~np.isnan(h)] = 4
    return h, src, LA, LO


def check(work, keys, wide, stops):
    lines = []; ok = True
    def say(t): lines.append(t); print(t, flush=True)
    for name, la, lo, want, r in Y.SUMMITS:
        box = (la + r / Y.KZ, la - r / Y.KZ, lo - r / Y.KX(la), lo + r / Y.KX(la))
        h, src, LA, LO = heights(work, box, int(r * 2 / 3), keys, level=1.0)
        got = float(np.nanmax(h)); im = np.nanargmax(h); off = math.hypot((LA.ravel()[im] - la) * Y.KZ, (LO.ravel()[im] - lo) * Y.KX(la)); d = got - want; ok &= abs(d) <= 8
        wv = float(np.nanmax(at(wide, Y.WBOX, *np.meshgrid(np.linspace(box[0], box[1], 9), np.linspace(box[2], box[3], 9), indexing='ij')))) if wide is not None else float('nan')
        say(f"  {name}: {got:.1f} m (published {want}, {d:+.1f}; source {[SRC_NAMES[s] for s in sorted(set(src.ravel().tolist())) if s]}, top {off:.0f} m from the listed spot); wide grid {wv:.0f} m ({wv - want:+.0f})")
    if stops:
        ds = []; dw = []; seen = set()
        for s in stops:
            if s.get('elevation_m') is None: continue
            la, lo = s.get('elevation_lat') or s['lat'], s.get('elevation_lng') or s['lng']
            if (round(la, 4), round(lo, 4)) in seen or not (Y.WBOX[1] < la < Y.WBOX[0] and Y.WBOX[2] < lo < Y.WBOX[3]): continue
            seen.add((round(la, 4), round(lo, 4)))
            box = (la + 10 / Y.KZ, la - 10 / Y.KZ, lo - 10 / Y.KX(la), lo + 10 / Y.KX(la))
            h, src, _, _ = heights(work, box, 4, keys, level=1.0)
            if src.min() == 0 or src.max() > 2: continue
            v = float(np.nanmean(h)); ds.append(v - s['elevation_m'])
            if wide is not None: dw.append(float(at(wide, Y.WBOX, [la], [lo])[0]) - v)
            say(f"    {s['name'][:40]:40s} stored {s['elevation_m']:7.1f}  1 m DEM {v:7.1f}  ({v - s['elevation_m']:+.1f})" + (f"  wide grid - DEM {dw[-1]:+.1f}" if dw else ''))
        if ds:
            ds = np.array(ds); say(f"  stops' stored heights ({len(ds)} places inside the 1 m data): DEM minus stored: middle {np.median(ds):+.1f} m, {np.mean(np.abs(ds) <= 25):.0%} within 25 m")
            ok &= np.mean(np.abs(ds) <= 25) >= 0.8
            if dw: say(f"  the wide terrarium grid at the same places: minus the 1 m DEM, middle {np.median(dw):+.1f} m")
    say('  DATA CHECK ' + ('PASS' if ok else 'FAIL'))
    open(f"{work}/check.txt", 'w').write('\n'.join(lines) + '\n')
    return ok


def choose(shot, wide):
    v, s = shot['v'], shot['s']; kx = Y.KX(s['lat'])
    dx, dz = (v['lng'] - s['lng']) * kx, (v['lat'] - s['lat']) * Y.KZ; d = math.hypot(dx, dz) or 1
    t = min(1500.0, d * 0.5); plat, plng = s['lat'] + dz / d * t / Y.KZ, s['lng'] + dx / d * t / kx
    if wide is not None:
        k = 25; la = plat + (np.arange(k) - k // 2) * MOUNTAIN_KM * 2000 / k / Y.KZ; lo = plng + (np.arange(k) - k // 2) * MOUNTAIN_KM * 2000 / k / kx
        LA, LO = np.meshgrid(la, lo, indexing='ij')
        if np.nanmax(at(wide, Y.WBOX, LA, LO)) < MOUNTAIN_M: return None
    i, j = round((plat - LAT0) / DLAT), round((plng - LNG0) / DLNG)
    return (round(LAT0 + i * DLAT, 5), round(LNG0 + j * DLNG, 5)), (i, j)


def box_of(clat, clng):
    hz = N * CELL / 2 / Y.KZ; hx = N * CELL / 2 / Y.KX(clat)
    return (round(clat + hz, 6), round(clat - hz, 6), round(clng - hx, 6), round(clng + hx, 6))


def shots_of(pins):
    return [dict(key=f"{s['stop']} / {s.get('vname') or s['subject']}", stop=s['stop'], v=dict(lat=s['vlat'], lng=s['vlng']), s=dict(lat=s['slat'], lng=s['slng'])) for s in pins['shots']]


def look(path, h, cell):
    from PIL import Image
    g = np.gradient(h, cell); sh = np.clip(0.5 + (-g[1] + g[0]) * 0.35, 0, 1)
    Image.fromarray((sh * 255).astype(np.uint8)).resize((1024, 1024)).save(path)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['plan', 'build', 'check', 'near', 'custom']); ap.add_argument('work')
    ap.add_argument('--pins'); ap.add_argument('--wide'); ap.add_argument('--only'); ap.add_argument('--prefix', default='yor'); ap.add_argument('--near-boxes', help='json list of the fine boxes {id, north, south, west, east, n, width_m, depth_m} (build_trip_terrain.py plan)')
    ap.add_argument('--id'); ap.add_argument('--center'); ap.add_argument('--cell', type=float, default=CELL); ap.add_argument('--parent', default=Y.REGION)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True)
    wide = read_png(a.wide, Y.WIDE['base'], Y.WIDE['step']) if a.wide else None
    keys = list_keys(a.work); pins = json.load(open(a.pins)) if a.pins else {}
    if a.cmd == 'check': sys.exit(0 if check(a.work, keys, wide, pins.get('stops', [])) else 1)
    F = f"{a.work}/files"; os.makedirs(F, exist_ok=True); os.makedirs(f"{a.work}/look", exist_ok=True)
    if a.cmd == 'near':
        out = []
        for r in json.load(open(a.near_boxes)):
            bid = r['id']; box = (r['north'], r['south'], r['west'], r['east']); nn = r['n']; cell = max(r['width_m'], r['depth_m']) / nn
            print(f"\n{bid}: {nn} at ~{cell:.1f} m", flush=True)
            h, src, LA, LO = heights(a.work, box, nn, keys, wide, level=4.0 if cell >= 4 else 2.0)
            path = f"{F}/{bid}_dem.png"; br.write_heights(path, h, 0.0, 0.5)
            wv = at(wide, Y.WBOX, LA[::8, ::8], LO[::8, ::8]); df = wv - h[::8, ::8]
            share = {SRC_NAMES[k]: float((src == k).mean()) for k in SRC_NAMES if (src == k).any()}
            print(f"  heights {h.min():.0f}..{h.max():.0f}; {share}; wide grid minus this: middle {np.nanmedian(df):+.1f} m, 9 in 10 within {np.nanpercentile(np.abs(df), 90):.0f} m; {os.path.getsize(path) / 1e6:.2f} MB", flush=True)
            look(f"{a.work}/look/{bid}.png", h, cell); out.append(dict(r, path=os.path.basename(path), bytes=os.path.getsize(path), sources=share))
        json.dump(out, open(f"{a.work}/near.json", 'w'), indent=1); return
    if a.cmd == 'custom':
        clat, clng = map(float, a.center.split(',')); hz = N * a.cell / 2 / Y.KZ; hx = N * a.cell / 2 / Y.KX(clat)
        box = (round(clat + hz, 6), round(clat - hz, 6), round(clng - hx, 6), round(clng + hx, 6))
        h, src, LA, LO = heights(a.work, box, N, keys, wide, level=4.0 if a.cell >= 4 else 2.0)
        if np.isnan(h).any(): h = np.where(np.isnan(h), np.nanmin(h), h)
        base = math.floor(float(h.min())) - 5
        path = f"{F}/{a.id}.png"; br.write_heights(path, h, base, STEP)
        assert np.abs(read_png(path, base, STEP) - h).max() <= STEP / 2 + 1e-6
        share = {SRC_NAMES[k]: float((src == k).mean()) for k in SRC_NAMES if (src == k).any()}
        wv = at(wide, Y.WBOX, LA[::16, ::16], LO[::16, ::16]); df = h[::16, ::16] - wv
        look(f"{a.work}/look/{a.id}.png", h, a.cell)
        kx = Y.KX(clat)
        r = dict(id=a.id, parent=a.parent, north=box[0], south=box[1], west=box[2], east=box[3], n=N, width_m=round((box[3] - box[2]) * kx, 1),
                 depth_m=round((box[0] - box[1]) * Y.KZ, 1), base_m=base, step_m=STEP, cell_m=a.cell, path=os.path.basename(path), bytes=os.path.getsize(path), sources=share)
        print(f"  heights {h.min():.0f}..{h.max():.0f} m; {share}; file {r['bytes'] / 1e6:.2f} MB; against the wide grid: middle {np.nanmedian(df):+.1f} m, 9 in 10 within {np.nanpercentile(np.abs(df), 90):.0f} m", flush=True)
        for name, la, lo, want_m, _ in Y.SUMMITS:
            if box[1] < la < box[0] and box[2] < lo < box[3]:
                i0, j0 = int((box[0] - la) / (box[0] - box[1]) * N), int((lo - box[2]) / (box[3] - box[2]) * N); k = 40
                print(f"  {name}: {h[max(0, i0 - k):i0 + k, max(0, j0 - k):j0 + k].max():.1f} m (published {want_m})")
        json.dump([r], open(f"{a.work}/{a.id}.json", 'w'), indent=1); return
    want = {}
    for j in shots_of(pins):
        c = choose(j, wide)
        print(f"  {j['key']}: {'no wall where it looks' if c is None else c[0]}")
        if c: want.setdefault(c, []).append(j['key'])
    boxes = []
    for ((clat, clng), (i, jj)), who in sorted(want.items()):
        boxes.append(dict(id=f"{a.prefix}_{i + 10:02d}_{jj + 10:02d}", clat=clat, clng=clng, box=box_of(clat, clng), shots=who))
    print(f"{len(boxes)} range boxes ({N} x {N} at {CELL:g} m):")
    for b in boxes: print(f"  {b['id']}: {b['box']} for {len(b['shots'])} shots")
    if a.cmd == 'plan': return
    if not check(a.work, keys, wide, pins.get('stops', [])): sys.exit('data check failed: nothing built')
    if a.only: boxes = [b for b in boxes if b['id'] in a.only.split(',')]
    rows = []
    for b in boxes:
        print(f"\n{b['id']}", flush=True)
        h, src, LA, LO = heights(a.work, b['box'], N, keys, wide)
        if np.isnan(h).any(): h = np.where(np.isnan(h), np.nanmin(h), h)
        base = math.floor(float(h.min())) - 5
        path = f"{F}/{b['id']}.png"; br.write_heights(path, h, base, STEP)
        assert np.abs(read_png(path, base, STEP) - h).max() <= STEP / 2 + 1e-6
        share = {SRC_NAMES[k]: float((src == k).mean()) for k in SRC_NAMES if (src == k).any()}
        wv = at(wide, Y.WBOX, LA[::16, ::16], LO[::16, ::16]); df = h[::16, ::16] - wv
        look(f"{a.work}/look/{b['id']}.png", h, CELL)
        kx = Y.KX((b['box'][0] + b['box'][1]) / 2)
        r = dict(id=b['id'], parent=Y.REGION, north=b['box'][0], south=b['box'][1], west=b['box'][2], east=b['box'][3], n=N,
                 width_m=round((b['box'][3] - b['box'][2]) * kx, 1), depth_m=round((b['box'][0] - b['box'][1]) * Y.KZ, 1), base_m=base, step_m=STEP, cell_m=CELL,
                 path=os.path.basename(path), bytes=os.path.getsize(path), sources=share, shots=b['shots'])
        rows.append(r)
        print(f"  heights {h.min():.0f}..{h.max():.0f} m; {share}; file {r['bytes'] / 1e6:.2f} MB; against the wide grid: middle {np.nanmedian(df):+.1f} m, 9 in 10 within {np.nanpercentile(np.abs(df), 90):.0f} m", flush=True)
    json.dump(rows, open(f"{a.work}/range.json", 'w'), indent=1)
    print(f"\n{len(rows)} files, {sum(r['bytes'] for r in rows) / 1e6:.1f} MB")


if __name__ == '__main__':
    main()
