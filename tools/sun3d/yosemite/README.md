# Yosemite 3D terrain (trip 'Yosemite Winter 2027', 3-7 Mar 2027)

The NEW_TRIP_SOP 4b stack for region `yosemite` (files `yo*`), built by these scripts (Yosemite variants: the Teton,
Faroes and Bethlehem builders are imported, never changed). Work dirs below are under the session scratchpad
(`yose3d/`); nothing here writes to the database or Storage: `sql_yo.py` writes the upload list and ONE draft migration.

| Layer | Table / files | Source | Check |
|---|---|---|---|
| wide (67 x 52 km, ~33 m) | `terrain_regions` `yosemite`, `yosemite_z13.png` | terrarium tiles zoom 13 (`build_trip_terrain.py build --region yosemite --prefix yo`) | Copernicus GLO-30 -3.2 m, 1 m DEM +2.3 m at the stops: PASS |
| wide colour | `yosemite_s2_winter.jpg` | Sentinel-2 L2A 11SKB + 11SKC, 6 Mar 2026 (fill 1 Mar 2025), light divided out | `colour_yo.py wide` |
| near (4 boxes, ~7 m) | `terrain_near_regions` `yo_*`, `yo_*_dem.png` + `_colour.jpg` | USGS 3DEP 1 m DEM CA_YosemiteNP_2019_D19 (`build_range_yo.py near`), NAIP to March (`colour_yo.py near`) | the terrarium z14 boxes FAILED (2 of 4 broken) and were replaced |
| range (7 boxes, 10.24 km at 5 m; sun times) | `terrain_range_regions` `yor_*` | the same 1 m DEM (`build_range_yo.py build`) | Half Dome +0.3, El Capitan +0.6, Clouds Rest +1.4, Sentinel Dome +0.4 m: PASS |
| close-up (14 boxes, 1.5 km at 1 m, bare) | `terrain_detail_regions_v4` `yod15_*` | 1 m DEM; water OpenStreetMap (Overture base/water); trees Meta / WRI canopy height; bare / evergreen Sentinel-2 NDVI 6 Mar 2026; NAIP colour (`build_detail_yo.py`) | ground vs the wide grid per box in `det/detail.json` |
| low brush (0.5-2 m, close-up boxes) | `terrain_detail_regions_v4.brush_path` (new columns), `yod15_*_brush.png` | the same canopy model cell by cell, 2.5 m clear of crowns 3 m+, plant per local top (`brush_yo.py`) | drawn only, needs the brush page (branch commit b36c0ce); brush off = pixel-identical page |
| houses (park) | `terrain_house_tiles` `yob4_*` (14 Dec 2026; was `yob3_*`, `yob_*`) | Overture Maps footprints (`houses_yo.py`); heights and roofs measured in the 2019 laser survey where it covers them (`houses_lidar_yo.py`), else from the map or guessed | chapel ridge 12.1 m measured vs 11.1 m model; Ahwahnee 11 / 22 / 27 m |
| trees (park, 12.5 km round the stand spots) | `terrain_tree_tiles` `yoc_*` / `yocc_*`, leaf `yol_*` / `yoll_*` | Meta / WRI canopy height California v5 at 2.4 m (`trees_yo.py`) | |

Not reachable here (proxy refused; not worked around): `rockyweb.usgs.gov` (the 2019 Yosemite lidar point cloud, LAZ),
`tnmaccess.nationalmap.gov`, `index.nationalmap.gov`, `hydro.nationalmap.gov` (NHD water), `opentopography.org`. The
public Entwine EPT bucket's `CA_SierraNevada_11_B22` has no points in or near the valley. So the laser-derived layers
use the survey's 1 m bare-earth DEM, and trees / buildings / water come from the other public sources above.

Order (work dirs under `yose3d/`):

    python3 build_range_yo.py check range --pins wide/pins.json --wide wide/files/yosemite_z13.png
    python3 build_range_yo.py near  range --wide wide/files/yosemite_z13.png --near-boxes near_boxes.json
    python3 build_range_yo.py build range --pins wide/pins.json --wide wide/files/yosemite_z13.png
    python3 colour_yo.py wide col ; python3 colour_yo.py near col --near range/near.json
    python3 build_detail_yo.py build det --pins wide/pins.json --near near_boxes.json --dem-work range --col-work col \
        --buildings houses/overture_buildings.json --water water/overture_water.json
    python3 houses_yo.py build houses --buildings houses/overture_buildings.json --dem-work range --wide wide/files/yosemite_z13.png
    python3 trees_yo.py build trees --pins wide/pins.json --col-work col --wide wide/files/yosemite_z13.png
    python3 brush_yo.py build det --col-work col --buildings houses/overture_buildings.json
    python3 sql_yo.py yose3d yose3d/out supabase/migrations/20261209100000_terrain_yosemite.sql
    python3 render_jobs.py yose3d/out/rows.json wide/pins.json jobs.json ; node rv_yo.js page out renders jobs.json   # BRUSH=0 leaves the brush out
    python3 sheet_yo.py renders jobs.json renders/sheet

Overture footprints / water: `release/2026-11-18.0` on `overturemaps-us-west-2` (S3, parquet row groups read by range
request; scratchpad `ov_read.py` / `ov_water.py`). Credits (in the region row's `color_credit`): USGS 3DEP, Copernicus
Sentinel-2 (ESA), USDA NAIP, Meta / WRI canopy height (CC BY 4.0), Overture Maps / OpenStreetMap (ODbL).

Known limits: canopy heights are a model (tall conifers read low, ~30 m at most where real ones reach 40-50 m); house
heights are guessed for four buildings in five; the bare / evergreen call is a satellite NDVI threshold, not a fitted
model; stored stop heights (`stops.elevation_m`) are ~6 m above the DEM in the middle and up to 57 m off (not the DEM).

Low brush (Phil, Dec 2026: the Teton build draws nothing under 2 m): `brush_yo.py` keeps model cells of 0.5-2 m that are
not tree / water / stream / building, read as a plant on the summer photo and lie 2.5 m or more from any crown 3 m or
taller (the model smooths every crown down to the ground over 1-3 m: that flank is not brush). Meadows read ~0 in the
model, so grass is not called brush. Result: 2-10% of each box, 3,600-10,000 plants a box, 13-29 KB a file. The model is
weak below 2 m, so this finds the larger shrub patches, not every bush. The page draws them as small trees in the tree
mesh (same switch, 8 m clear zone, thinning while moving); measured on 6 shots: same sun times, same peak memory, the
foreground ~0.3 s slower in a CPU-slowed headless browser.

## Second round (9 Dec 2026): snowy-day colour, laser trees

**Snowy day** (`snow_scan.py`, `snow_colour_yo.py`): the first build's pass (Sentinel-2, 6 Mar 2026) had a bare valley
floor, so the close-ups lost the snow the plain first view paints. `snow_scan.py col` rated every 11SKB pass of 20 Feb -
20 Mar 2017-2026 on the valley floor (37.712-37.756 N, 119.665-119.545 W, ground under 1,250 m: 11.3 km2 of 20 m pixels)
by cloud (SCL 3 / 8 / 9 / 10) and snow (NDSI over 0.4, green over 0.15, the -0.1 offset of baseline 04.00 on taken off),
also on the open ground the close-up masks know (no canopy, 2.3 km2). Winner: **7 Mar 2023**, 0 % cloud on the floor,
snow on 42.6 % of the floor (forest included) and 75.3 % of its open ground; 6 Mar 2026: 0.4 / 1.4 %. 2 Mar 2023 fills
(0 % cloud). Then the same Teton method with those scenes, plus one rule: ground steeper than 40-55 degrees (from the
box's own DEM) keeps the photo's rock colour, so the walls and spires stay rock. Files `yosemite_s2_snow.jpg`,
`<near id>_colour_snow.jpg`, `<detail id>_colour_snow.jpg`.

    python3 snow_scan.py col
    python3 snow_colour_yo.py col --near range/near.json --near-files out --det det [--masks lidar] [--only id --skip-wide]

**Laser trees** (`lidar_yo.py`, `apply_lidar_yo.py`): the 2019 survey's point cloud (CA_YosemiteNP_2019_D19, 1 km LAZ
tiles of 170-615 MB, only on rockyweb.usgs.gov, ~120 KB/s, 429 waiting room on quick repeats: `get_laz.sh` one stream,
resumes, waits 2-5 min on a 429). `lidar_yo.py grid lidar <tile.laz>` = per 1 m cell ground (mean class 2), canopy
(highest class 3-5 return above it), low vegetation 0.5-2 m, building class tops; `lidar_yo.py apply lidar --det det
--trees trees --col-work col --grids <npz,...> --pins wide/pins.json --buildings houses/overture_buildings.json --wide
col/files/yosemite_z13.png` puts it into the close-up masks (yod2_*), brush and tree tiles (yoc2_*, yocc2_*, yol2_*,
yoll2_*) where a tile covers them, the canopy model elsewhere. `sql_lidar_snow_yo.py lidar col out <migration>` = the
update migration (updates only, new names) + `out/upload2.txt`.

**Typical early March** (`typ_yo.py`, for the app's snow toggle; files `*_typ.jpg`, no migration: the app picks the
set): per 20 m pixel, the share of its clear passes (92 passes of 11SKB + 11SKC, 20 Feb - 20 Mar 2017-2026, one per
tile and date, cloud masked per pixel by SCL; 27-38 clear looks a pixel) that saw snow; white where that share is 0.5
or more (eased over 0.4-0.6), steep ground keeps the rock colour. Wide ground from the 6 Mar 2026 picture (its own
snow patches outside the typical snow replaced by the snow-free ground round them). Valley floor open ground white:
1.6 % (6 Mar 2026: 1.4 %, 7 Mar 2023: 75.3 %); high country over 2,000 m 80 %. `typ_stats_yo.py` (run in the work
root) prints these numbers.

    python3 typ_yo.py freq col ; python3 typ_yo.py colour col --near range/near.json --near-files out --det det

Laser tile 11SKB6377 (9 Dec): 57.0 M points, classes 1 15.6 M, 2 3.2 M, 3-5 38.1 M, 6 none. Cliff rule in `Grids`:
where the ground drops over 30 m within 15 m a tree is measured from the highest ground within 2 m, cap 65 m. Masks
keep the Teton format's limits (old mask 49.4 m, v6 48.6 m).

## The falls (10 Dec 2026)

The page draws a mask stream cell (4) on ground over 40 degrees, or just below one, as white falling water, and only inside
a close-up box. Two problems kept Yosemite's falls from drawing: no stand spot's box reached Yosemite Falls (the footbridge
shot used `yod15_sentinel_bridge`, whose north edge is at the foot of the lower fall), and a 2.5 m OpenStreetMap line is a
hair at a kilometre; at Bridalveil the creek's water polygon above the brink covered the line, and the bank rule left the
wall as plain ground.

- `build_detail_yo.py build ... --box yod15_yosemite_falls:37.760467,37.746933,-119.605042,-119.587958 --fall-names "Yosemite Creek" --fall-width 20`:
  a box placed by hand (upper fall, Middle Cascades, lower fall, the footbridge); the named creek widened to 20 m where it
  crosses ground over 40 degrees (`fall_cells`), steep ground only. Then the usual stack: `brush_yo.py build`, the laser
  (`apply_lidar_yo.detail` with tiles 11SKB7080 / 7180 / 7181, 51 % of the box), `snow_colour_yo.py --only ... --skip-wide`,
  `typ_yo.py colour ... --only` (new: one box, no wide / near).
- `build_detail_yo.py falls <work> --rows <live detail rows> --id yod15_bridalveil_fall_base --files <live files> --water ... --fall-names "Bridalveil Creek" --fall-width 15 --fall-drop 40`:
  an existing box's masks patched in place (new names `yod6_*`; heights, water, colour unchanged); `--fall-drop` keeps the
  widening to a real cliff (40 m of relief within 15 m), not the creek's steep banks above the brink.
- `rv_yo.js` takes `TREES=0` (trees off) to see what the ground draws.

Horsetail Fall (El Capitan's east face, 37.7313 N) is in no close-up box (the El Capitan boxes end at 37.7295 N) and no stand
spot looks at it: not drawn.

## Waterfall ribbons (10 Dec 2026)

Phil: falls must be obvious when framing, at any distance. Every named waterfall is now drawn as a ribbon in every level
(wide grid, range, near and close-up boxes), not only as mask cells inside a close-up box.

- `falls_yo.py <rows.json> <files dir> <overture_water.json> <out.json> [--region yosemite] [--report]`: each OpenStreetMap
  waterfall node (Overture Maps water) is followed along its creek line to the steep run beside it (drop from the range
  grids, else the wide grid), traced brink -> base every 5 m with the outward direction of the wall. 24 falls, 62 KB
  (`yo_falls.json`). Left out: Carlon, Little Nellie, Quaking Aspen (no steep ground at the node), Cascade Fall and Tenaya
  Creek Waterslide (under 10 m).
- Widths are true scale for a typical early March (Phil: "accurate to real life"), a width per point along the fall
  (`wp`, narrow at the brink, wider low down where the spray spreads). Measured on the trip's reference photos where they
  show the fall (`falls_widths/measure.md`, scripts `prof.py` / `geo.py` there): Bridalveil from two winter photos
  (6.5 m at the brink, 14 m half-way, 17 m low down); Upper Yosemite (5 / 12.5 / 20 m) and Lower Yosemite (5.8 / 7 /
  9.5 m) from late-spring photos scaled to winter flow by Bridalveil's own winter / spring ratio. The rest are guesses
  from the creek's size (`ws` says which). Flow varies a lot from year to year: a wet March can be 1.5x these.
- Stored as `terrain_regions.falls_path` / `falls_bytes` (bucket `terrain`), saved with the trip's terrain for offline.
- Page (`app_view.js`, "Waterfall ribbons"): `S3D.falls(base64 | json)` after `ready`; rebuilt when the range or close-up
  level arrives, laid on the ground as drawn (search along the wall's outward line for the fall's height), pushed out
  max(1 m, 0.4 % of the distance), unlit pure white at its true width with a 1 px dark edge outside it, never under 1 px
  on screen (a far fall stays a hairline), drawn after the terrain. Never in `lit()` / first and last light. No file = nothing drawn (Grand Teton, Faroes unchanged).
- `rv_yo.js` takes `FALLS=<json>`; renders in scratchpad `yose3d/ribbons/`.

## Measured building heights (13 Dec 2026, backlog Y11)

`houses_lidar_yo.py build <work> --live <live yob*_*.json> --grids '<grids dir>/*.npz' --buildings houses/overture_buildings.json`
reads the 29 laser grids (`lidar_yo.py grid`, stored in Storage `uploads/lidar_yose/<tile>_grid.npz`) and replaces the
guessed eave / ridge / roof of every footprint they cover with the survey's own (class-6 'building' returns only: the
class-1 returns inside footprints with no class 6 are trees, median 21 m). Roof = the Teton builder's gable-or-flat fit;
a big building no single roof fits gets a flat base at its median height and up to three higher flat parts (Ahwahnee
11.1 / 22.3 / 27.1 m, highest return 29.3 m). Footprints often sit 1-6 m off the laser's roofs (OpenStreetMap / Esri
tracing): offsets up to 5 m are tried and the heights read at the best one; the outline stays where the map has it
(`off` = [dx, dz] in the record). Each record has `src` laser / map / guess / model (the chapel, kept as built).

Result: 753 measured, 406 from the map, 1,059 guessed, chapel model 1 (of 2,219). Within 2 km of a stand spot 753 of
1,446 measured. Not measured where covered: no class-6 returns (tent cabins, Housekeeping Camp, small sheds under trees,
523), too few (27). Not covered (915), the valley ones by tile: 11SKB7281 (Yosemite Village: visitor centre, Ansel Adams
Gallery, post office, Degnan's, clinic), 7279 (Yosemite Valley Lodge units), 7480, 7378, 7278. Fetch those LAZ with
`get_laz.sh`, grid them, rerun this, then `yob4_*`. Done 14 Dec 2026 (34 tiles, `yob4_*`, migration `20261214060000`): measured 861, map 378, guess 979, model 1; 108 newly measured (Village, Valley Lodge), not measured: no building returns 550, no cover 780, few returns 27. A rate-limited download can leave a complete file that the server answers 416 for: `get_laz.sh` takes 416 as done. Check: the chapel's Overture box measured on its own reads gable
5.1 / 12.1 m (hand model 6.1 / 11.1 m, spire 20.7 m).
