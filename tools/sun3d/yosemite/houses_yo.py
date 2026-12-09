#!/usr/bin/env python3
"""Yosemite buildings (terrain_house_tiles, the Teton house-tile JSON), from Overture Maps footprints.

  houses_yo.py build <work> --buildings <overture_buildings.json> --dem-work <range work dir> --wide <yosemite_z13.png>

There is no laser point cloud to find the buildings in (see build_detail_yo.py), so the footprints come from Overture
Maps (release 2026-11-18.0, theme buildings: OpenStreetMap, Microsoft, Esri Community Maps; ODbL), every building inside
-119.84..-119.44, 37.62..37.85 (the valley, El Portal, Foresta, Crane Flat, Wawona Road). Heights: Overture's own height
/ roof height / floors where a mapper gave them (about a fifth), else guessed from the building's kind and size
(toilet or shed 2.2 m to the eaves, cabin 2.6, house 3.0, small building 3.2, lodge / hotel 6-9 m, other big buildings
5-7 m). Roofs: a gable along the long side when the building is at most 14 m across (pitch 32 deg: snow country),
else flat. Ground = the 3DEP 1 m DEM at the building's middle (read at 2 m). Tiles as the park-wide trees (10 x 12 over
the wide grid); file yob_<row>_<col>.json:
  { "v": 1, "box": [north, south, west, east], "b": [ {p, g, e, r, a, hw, roof, c, n6, id, part}, ... ] }
p = outline (metres east and south of the tile's north-west corner, 0.1 m), g = ground (m), e / r = eave / ridge over the
ground, a = ridge direction (degrees from east toward south), hw = half the width across the ridge, c = the middle,
n6 = 1 (a mapped footprint), id, part 0. Drawn only: never in the sun times.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import build_range_yo as ry   # noqa: E402
import trees_yo as T   # noqa: E402
from build_trip_terrain import read_png, at   # noqa: E402

PITCH = math.radians(32.0)


def rect(xy):
    """The smallest rectangle round the points: (centre x, z, long-axis angle rad, half long, half short)."""
    from scipy.spatial import ConvexHull
    try: hull = xy[ConvexHull(xy).vertices]
    except Exception: hull = xy
    best = None
    for i in range(len(hull)):
        d = hull[(i + 1) % len(hull)] - hull[i]
        if not d.any(): continue
        t = math.atan2(d[1], d[0]); c, s = math.cos(t), math.sin(t)
        u = hull @ np.array([c, s]); v = hull @ np.array([-s, c])
        area = (u.max() - u.min()) * (v.max() - v.min())
        if best is None or area < best[0]: best = (area, t, u.min(), u.max(), v.min(), v.max())
    _, t, u0, u1, v0, v1 = best; c, s = math.cos(t), math.sin(t)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2; cx, cz = cu * c - cv * s, cu * s + cv * c
    hu, hv = (u1 - u0) / 2, (v1 - v0) / 2
    if hv > hu: t += math.pi / 2; hu, hv = hv, hu
    return cx, cz, t, hu, hv


def guess(b, area):
    cls = (b.get('class') or '').lower(); sub = (b.get('subtype') or '').lower()
    if cls in ('toilets', 'kiosk', 'shed', 'storage_tank', 'roof') or area < 25: return 2.2, 'kind'
    if cls == 'cabin': return 2.6, 'kind'
    if cls == 'house': return 3.0, 'kind'
    if cls in ('hotel', 'apartments', 'dormitory') or sub in ('commercial',) and area > 300: return (9.0 if area > 800 else 6.0), 'kind'
    if area < 80: return 2.6, 'size'
    if area < 300: return 3.2, 'size'
    if area < 1000: return 5.0, 'size'
    return 7.0, 'size'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['build']); ap.add_argument('work')
    ap.add_argument('--buildings', required=True); ap.add_argument('--dem-work', required=True); ap.add_argument('--wide', required=True)
    a = ap.parse_args(); F = f"{a.work}/files"; os.makedirs(F, exist_ok=True)
    blds = json.load(open(a.buildings)); wide = read_png(a.wide, Y.WIDE['base'], Y.WIDE['step']); keys = ry.list_keys(a.dem_work)
    tiles = {}; hows = {}
    for i, b in enumerate(blds):
        for k, poly in enumerate(b['polys']):
            ring = np.array(poly[0], float)
            if len(ring) > 1 and (ring[0] == ring[-1]).all(): ring = ring[:-1]
            if len(ring) < 3: continue
            clng, clat = ring[:, 0].mean(), ring[:, 1].mean()
            tr, tc = int((T.NORTH - clat) / (T.NORTH - T.SOUTH) * T.TR), int((clng - T.WEST) / (T.EAST - T.WEST) * T.TC)
            if not (0 <= tr < T.TR and 0 <= tc < T.TC): continue
            tiles.setdefault((tr, tc), []).append((i, k, b, ring))
    rows = []; allb = 0
    for (tr, tc), L in sorted(tiles.items()):
        tn, ts, tw, te = T.tile_box(tr, tc); kx = Y.KX((tn + ts) / 2)
        la = np.array([r[:, 1].mean() for _, _, _, r in L]); lo = np.array([r[:, 0].mean() for _, _, _, r in L])
        pad = 0.002; box = (la.max() + pad, la.min() - pad, lo.min() - pad, lo.max() + pad)
        nn = int(max(8, (box[0] - box[1]) * Y.KZ / 2)); mm = int(max(8, (box[3] - box[2]) * kx / 2))
        nn = mm = max(nn, mm); h, src, _, _ = ry.heights(a.dem_work, box, nn, keys, wide, level=2.0)
        out = []
        for i, k, b, ring in L:
            x = (ring[:, 0] - tw) * kx; z = (tn - ring[:, 1]) * Y.KZ; xy = np.stack([x, z], 1)
            area = 0.5 * abs(np.dot(x, np.roll(z, 1)) - np.dot(z, np.roll(x, 1)))
            if area < 6: continue
            cx, cz, t, hu, hv = rect(xy)
            if len(xy) > 40: c, s = math.cos(t), math.sin(t); xy = np.array([[cx + du * hu * c - dv * hv * s, cz + du * hu * s + dv * hv * c] for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            clat_, clng_ = tn - cz / Y.KZ, tw + cx / kx
            g = float(at(h, box, np.array([clat_]), np.array([clng_]))[0])
            H = b.get('height'); RH = b.get('roof_height'); FL = b.get('num_floors'); shape = (b.get('roof_shape') or '').lower()
            gable = hv <= 7.0 and shape not in ('flat',)
            if H:
                r = float(H); e = r - (float(RH) if RH else (min(hv * math.tan(PITCH), 0.45 * r) if gable else 0.0)); how = 'height'
            elif FL:
                e = 3.0 * float(FL) + 0.3; r = e + (hv * math.tan(PITCH) if gable else 0.0); how = 'floors'
            else:
                e, how = guess(b, area); r = e + (hv * math.tan(PITCH) if gable else 0.0)
            hows[how] = hows.get(how, 0) + 1
            e = max(1.8, e); r = max(r, e)
            out.append(dict(p=[round(float(q), 1) for q in xy.ravel()], g=round(g, 1), e=round(e, 1), r=round(r, 1), a=round(math.degrees(t) % 180, 1),
                            hw=round(hv if gable else 0.0, 1), roof='gable' if gable and r > e + 0.3 else 'flat', c=[round(cx, 1), round(cz, 1)], n6=1.0, id=i * 4 + k, part=0))
        if not out: continue
        path = f"{F}/yob_{tr}_{tc}.json"; open(path, 'w').write(json.dumps(dict(v=1, box=[tn, ts, tw, te], b=out), separators=(',', ':')))
        rows.append(dict(id=f"yob_{tr}_{tc}", parent=Y.REGION, north=tn, south=ts, west=tw, east=te, path=os.path.basename(path), bytes=os.path.getsize(path), count=len(out)))
        allb += len(out); print(f"  tile {tr},{tc}: {len(out)} buildings, {rows[-1]['bytes'] / 1e3:.0f} KB", flush=True)
    json.dump(rows, open(f"{a.work}/house_tiles.json", 'w'), indent=1)
    print(f"{allb:,} buildings in {len(rows)} tiles, {sum(r['bytes'] for r in rows) / 1e6:.2f} MB; heights from {hows}")


if __name__ == '__main__':
    main()
