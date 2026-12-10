#!/usr/bin/env python3
"""Collect the Yosemite 3D files into one folder, write the upload list and ONE draft migration (not applied).

  sql_yo.py <yose3d dir> <out dir> <migration path>

Reads: <yose3d>/wide/files/yosemite_z13.png, <yose3d>/col/files/yosemite_s2_winter.jpg + <id>_colour.jpg (near boxes),
<yose3d>/range/near.json + range.json + files/, <yose3d>/det/detail.json + files/, <yose3d>/houses/house_tiles.json + files/,
<yose3d>/trees/tree_tiles.json + files/. Writes <out>/<every file>, <out>/upload.txt (local path, bucket path, bytes,
sha256), <out>/rows.json (every row, for the render check) and the migration.
"""
import hashlib, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yose as Y   # noqa: E402
import colour_yo as cy   # noqa: E402

Yd, OUT, MIG = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
J = lambda p: json.load(open(os.path.join(Yd, p)))
files = {}


def take(src, name=None):
    name = name or os.path.basename(src); dst = os.path.join(OUT, name); shutil.copy(src, dst); files[name] = dst; return os.path.getsize(dst)


kx = Y.KX((Y.WIDE['north'] + Y.WIDE['south']) / 2)
R = dict(id=Y.REGION, north=Y.WIDE['north'], south=Y.WIDE['south'], west=Y.WIDE['west'], east=Y.WIDE['east'], n=Y.WIDE['n'],
         width_m=round((Y.WIDE['east'] - Y.WIDE['west']) * kx, 1), depth_m=round((Y.WIDE['north'] - Y.WIDE['south']) * Y.KZ, 1), base_m=0, step_m=0.5,
         path=Y.WIDE['path'], ground='snow', color_path='yosemite_s2_winter.jpg', color_credit=cy.CREDIT,
         note='Public terrarium tiles, zoom 13 at 2048 (about 33 x 25 m a point), checked against Copernicus GLO-30 (-3.2 m) and the 3DEP 1 m DEM (+2.3 m at the stops).')
R['bytes'] = take(f"{Yd}/wide/files/{R['path']}"); R['color_bytes'] = take(f"{Yd}/col/files/{R['color_path']}")
nc = {r['id']: r for r in J('col/near_colour.json')}
NEAR = []
for r in J('range/near.json'):
    r = dict(r); r['parent'] = Y.REGION; r['base_m'] = 0; r['step_m'] = 0.5; r['bytes'] = take(f"{Yd}/range/files/{r['path']}")
    r['color_path'] = nc[r['id']]['color_path']; r['color_bytes'] = take(f"{Yd}/col/files/{r['color_path']}")
    r['note'] = f"USGS 3DEP 1 m DEM (CA_YosemiteNP_2019_D19, 2019 lidar) at about {max(r['width_m'], r['depth_m']) / r['n']:.0f} m a point. Colour: USDA NAIP, snow from Sentinel-2 6 Mar 2026."
    NEAR.append(r)
RANGE = []
for r in J('range/range.json'):
    r = dict(r); r['bytes'] = take(f"{Yd}/range/files/{r['path']}")
    r['note'] = 'USGS 3DEP 1 m DEM CA_YosemiteNP_2019_D19 (2019 lidar), bare earth at 5 m: the valley walls, domes and falls (feeds sun times).'
    RANGE.append(r)
DET = []
for r in sorted(J('det/detail.json'), key=lambda r: r['id']):
    r = dict(r)
    for k in ('path', 'mask_path', 'leaf_mask_path', 'water_path', 'color_path') + (('brush_path',) if r.get('brush_path') else ()): r[k.replace('path', 'bytes')] = take(f"{Yd}/det/files/{r[k]}")
    r['note'] = ('USGS 3DEP 1 m DEM CA_YosemiteNP_2019_D19 (2019 lidar), 1.5 km at 1 m round the stand spots: bare ground and water. '
                 'Water: OpenStreetMap via Overture Maps (the Merced, creeks and falls as streams). Trees: Meta / WRI canopy height (satellite), '
                 'bare or evergreen in early March from Sentinel-2 6 Mar 2026. Low brush 0.5-2 m (brush_path) from the same canopy model. Colour: USDA NAIP, snow from Sentinel-2. Buildings are the yob_* house tiles.')
    DET.append(r)
HT = []
for r in J('houses/house_tiles.json'):
    r = dict(r); r['bytes'] = take(f"{Yd}/houses/files/{r['path']}")
    r['note'] = 'Overture Maps footprints (OpenStreetMap, Microsoft, Esri, ODbL), heights from the map where given (about a fifth), else guessed by kind and size. Gable roofs at 32 deg up to 14 m across.'
    HT.append(r)
TT = []
for r in J('trees/tree_tiles.json'):
    if r['id'].startswith('none'): continue
    r = dict(r); r['bytes'] = take(f"{Yd}/trees/files/{r['path']}"); r['leaf_bytes'] = take(f"{Yd}/trees/files/{r['leaf_path']}")
    r['note'] = 'Meta / WRI canopy height (California v5, 2018-2020, satellite and aerial photo model with GEDI lidar), 3 m and up. Bare in early March below 1,700 m where Sentinel-2 6 Mar 2026 NDVI is under 0.4.'
    TT.append(r)
TT.sort(key=lambda r: (r['lod'], r['id']))

lines = ['# local path\tbucket path (bucket terrain)\tbytes\tsha256']
for name in sorted(files):
    by = open(files[name], 'rb').read(); lines.append(f"{files[name]}\tterrain/{name}\t{len(by)}\t{hashlib.sha256(by).hexdigest()}")
open(os.path.join(OUT, 'upload.txt'), 'w').write('\n'.join(lines) + '\n')
json.dump(dict(region=R, near=NEAR, range=RANGE, detail=DET, houses=HT, trees=TT), open(os.path.join(OUT, 'rows.json'), 'w'), indent=1)
total = sum(os.path.getsize(p) for p in files.values())

q = lambda v: 'null' if v is None else ('true' if v is True else 'false' if v is False else "'" + v.replace("'", "''") + "'" if isinstance(v, str) else str(v))
def vals(rows, cols): return ',\n'.join('  (' + ', '.join(q(r.get(c)) for c in cols) + ')' for r in rows)
C_R = ['id', 'north', 'south', 'west', 'east', 'n', 'width_m', 'depth_m', 'base_m', 'step_m', 'path', 'bytes', 'ground', 'note', 'color_path', 'color_bytes', 'color_credit']
C_N = ['id', 'parent', 'north', 'south', 'west', 'east', 'n', 'width_m', 'depth_m', 'base_m', 'step_m', 'path', 'bytes', 'note', 'color_path', 'color_bytes']
C_G = ['id', 'parent', 'north', 'south', 'west', 'east', 'n', 'width_m', 'depth_m', 'base_m', 'step_m', 'cell_m', 'path', 'bytes', 'note']
C_D = ['id', 'parent', 'north', 'south', 'west', 'east', 'n', 'width_m', 'depth_m', 'base_m', 'step_m', 'cell_m', 'path', 'bytes', 'mask_path', 'mask_bytes', 'water_path', 'water_bytes',
       'water_n', 'water_north', 'water_south', 'water_west', 'water_east', 'color_path', 'color_bytes', 'bare', 'leaf_mask_path', 'leaf_mask_bytes', 'brush_path', 'brush_bytes', 'brush_count', 'note']
C_H = ['id', 'parent', 'north', 'south', 'west', 'east', 'path', 'bytes', 'count', 'note']
C_T = ['id', 'parent', 'north', 'south', 'west', 'east', 'n', 'lod', 'step_m', 'cell_m', 'path', 'bytes', 'trees', 'note', 'leaf_path', 'leaf_bytes']
nb = sum(r['count'] for r in HT)
sql = f"""-- 3D sun view for 'Yosemite Winter 2027' (trip {Y.TRIP}, 3-7 Mar 2027). DRAFT, NOT applied.
-- Built by tools/sun3d/yosemite/ (README.md there), the NEW_TRIP_SOP 4b stack, new rows only (ids 'yosemite', yo*):
--   wide region 'yosemite' (67 x 52 km): public terrarium tiles zoom 13 at 2048 (~33 m), data check PASS (Copernicus -3.2 m,
--     3DEP 1 m DEM +2.3 m at the stops). Colour: Sentinel-2 L2A 6 Mar 2026 (snow on the rims, light of 11 AM divided out);
--   {len(NEAR)} near boxes (5.6-8 km, ~7 m): USGS 3DEP 1 m DEM CA_YosemiteNP_2019_D19 (the terrarium boxes failed the data check),
--     colour USDA NAIP turned to early March by the Sentinel-2 snow index;
--   {len(RANGE)} range boxes (10.24 km at 5 m, feed sun times): the same 1 m DEM. Data check: Half Dome +0.3 m, El Capitan +0.6,
--     Clouds Rest +1.4, Sentinel Dome +0.4 against the published heights;
--   {len(DET)} close-up boxes (1.5 km at 1 m, bare = true): the 1 m DEM, water from OpenStreetMap (Overture Maps base / water:
--     river areas, lakes, creeks and falls as streams), trees from Meta / WRI canopy height (no lidar point cloud reachable),
--     mask v6 bare or evergreen from Sentinel-2 NDVI 6 Mar 2026, NAIP colour;
--   {len(HT)} house tiles (yob_*, {nb:,} buildings): Overture Maps footprints (OSM, Microsoft, Esri, ODbL), heights mostly guessed;
--   {len(TT) // 2} tree tiles x 2 levels (yoc_* / yocc_*, bare bit in yol_* / yoll_*): Meta / WRI canopy height.
--   low brush (0.5-2 m) per close-up box: new columns brush_path / brush_bytes / brush_count on terrain_detail_regions_v4,
--     read only by an app with the brush page (branch claude/sun3d-yosemite), older apps ignore them.
-- Before applying: upload the {len(files)} files listed in upload.txt (bucket terrain, same names, {total:,} bytes).
-- No other region's row is touched (dem_regions 'yosemite' is a different table and is left alone).
insert into public.terrain_regions ({', '.join(C_R)}) values
{vals([R], C_R)}
on conflict (id) do nothing;
insert into public.terrain_near_regions ({', '.join(C_N)}) values
{vals(NEAR, C_N)}
on conflict (id) do nothing;
insert into public.terrain_range_regions ({', '.join(C_G)}) values
{vals(RANGE, C_G)}
on conflict (id) do nothing;
alter table public.terrain_detail_regions_v4 add column if not exists brush_path text,
  add column if not exists brush_bytes integer, add column if not exists brush_count integer;
insert into public.terrain_detail_regions_v4 ({', '.join(C_D)}) values
{vals(DET, C_D)}
on conflict (id) do nothing;
insert into public.terrain_house_tiles ({', '.join(C_H)}) values
{vals(HT, C_H)}
on conflict (id) do nothing;
insert into public.terrain_tree_tiles ({', '.join(C_T)}) values
{vals(TT, C_T)}
on conflict (id) do nothing;
"""
body = sql.replace(';\n', '\n'); assert ';' not in body, 'a semicolon inside a string literal'
low = sql.lower(); assert 'drop' not in low and 'delete from' not in low
open(MIG, 'w').write(sql)
print(f"{len(files)} files, {total / 1e6:.1f} MB; rows: region 1, near {len(NEAR)}, range {len(RANGE)}, detail {len(DET)}, house tiles {len(HT)} ({nb:,} buildings), tree tiles {len(TT)}")
print('wrote', os.path.join(OUT, 'upload.txt'), 'and', MIG)
