#!/usr/bin/env python3
"""The update migration for the laser trees / brush (lidar_yo.py apply) and the snowy-day colour (snow_colour_yo.py).

  sql_lidar_snow_yo.py <lidar work> <col work> <out dir> <migration.sql>

Updates only (no inserts, no deletes) on the rows the first Yosemite migration (20261209100000) made; every changed file
has a new name, so phones fetch it again. Writes <out dir>/upload2.txt (local path -> bucket path) and copies nothing.
"""
import json, os, sys, hashlib

lw, cw, out, mig = sys.argv[1:5]
L = json.load(open(f"{lw}/updates.json")) if os.path.exists(f"{lw}/updates.json") else dict(detail={}, tree={})
S = json.load(open(f"{cw}/snow.json"))
q = lambda s: "'" + str(s).replace("'", "''") + "'"
files = []; sql = []
CREDIT = ('Heights: USGS 3DEP (lidar 2019, 1 m DEM, terrarium tiles beyond). Ground colour: Copernicus Sentinel-2 (ESA), 7 Mar 2023, '
          'a snowy day (2 Mar 2023 where cloudy). Aerial photos: USDA NAIP via USGS, summer, snow added. Trees: USGS 3DEP lidar 2019 '
          'point cloud where loaded, else Meta / WRI canopy height (satellite). Buildings: Overture Maps (OSM, Microsoft, Esri, ODbL), heights guessed.')
w = S['wide']; files.append(f"{cw}/files/{w['color_path']}")
sql.append(f"update public.terrain_regions set color_path = {q(w['color_path'])}, color_bytes = {w['color_bytes']}, color_credit = {q(CREDIT)} where id = 'yosemite';")
for r in S['near']:
    files.append(f"{cw}/files/{r['color_path']}")
    sql.append(f"update public.terrain_near_regions set color_path = {q(r['color_path'])}, color_bytes = {r['color_bytes']} where id = {q(r['id'])};")
snow_note = ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.'
laser_note = (' Trees and brush where the 2019 laser tile 11SKB6377 covers the box: from its own points (USGS LPC CA_YosemiteNP_2019_D19, '
              'vegetation returns 2 m up = trees, 0.5-2 m = brush), elsewhere the canopy model.')
for r in S['detail']:
    files.append(f"{cw}/files/{r['color_path']}")
    sets = [f"color_path = {q(r['color_path'])}", f"color_bytes = {r['color_bytes']}"]; note = snow_note
    u = L['detail'].get(r['id'])
    if u:
        for k in ('mask_path', 'leaf_mask_path', 'brush_path'): files.append(f"{lw}/files/{u[k]}")
        sets += [f"{k} = {q(v) if isinstance(v, str) else v}" for k, v in u.items()]; note += laser_note
    sets.append(f"note = note || {q(note)}")
    sql.append(f"update public.terrain_detail_regions_v4 set {', '.join(sets)} where id = {q(r['id'])};")
for rid, u in L['tree'].items():
    files += [f"{lw}/files/{u['path']}", f"{lw}/files/{u['leaf_path']}"]
    sets = [f"{k} = {q(v) if isinstance(v, str) else v}" for k, v in u.items()]
    sets.append(f"note = note || {q(' Laser 2019 (tile 11SKB6377) where it covers the tile: the highest vegetation return in each cell, 3 m and up.')}")
    sql.append(f"update public.terrain_tree_tiles set {', '.join(sets)} where id = {q(rid)};")
for s in sql:
    body = s.split(" where ")[0]
    assert ';' not in body.replace("';", "'").rstrip(';'), s
tot = sum(os.path.getsize(f) for f in files)
head = [f"-- Yosemite 3D, second round (9 Dec 2026, not applied): snowy-day colour (Sentinel-2 7 Mar 2023: valley floor 42.6 % snow, its open ground",
        f"--   75.3 %, against 0.4 / 1.4 % on 6 Mar 2026) for the wide region, {len(S['near'])} near and {len(S['detail'])} close-up boxes,",
        f"--   and laser trees / brush from the 2019 point cloud tile 11SKB6377 (Tunnel View west part: Perch, Idiot's View) in",
        f"--   {len(L['detail'])} close-up box(es) and {len(L['tree']) // 2} park-wide tree tile(s) (both levels).",
        "-- Updates only: every changed file has a new name (_snow, yod2_, yoc2_ / yocc2_ / yol2_ / yoll2_), so phones fetch them again.",
        f"-- Before applying: upload the {len(files)} files in upload2.txt (bucket terrain, same names, {tot:,} bytes).",
        "-- Undo: re-run the update parts of 20261209100000_terrain_yosemite.sql's values (old files stay in the bucket)."]
open(mig, 'w').write('\n'.join(head + sql) + '\n')
with open(f"{out}/upload2.txt", 'w') as f:
    for p in files: f.write(f"{os.path.abspath(p)}\tterrain/{os.path.basename(p)}\t{os.path.getsize(p)}\t{hashlib.sha256(open(p, 'rb').read()).hexdigest()}\n")
print(len(sql), 'updates,', len(files), 'files,', tot, 'bytes ->', mig)
