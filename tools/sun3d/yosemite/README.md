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
| houses (park) | `terrain_house_tiles` `yob_*` | Overture Maps footprints, heights mostly guessed (`houses_yo.py`) | |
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
    python3 sql_yo.py yose3d yose3d/out supabase/migrations/20261209100000_terrain_yosemite.sql
    python3 render_jobs.py yose3d/out/rows.json wide/pins.json jobs.json ; node rv_yo.js page out renders jobs.json

Overture footprints / water: `release/2026-11-18.0` on `overturemaps-us-west-2` (S3, parquet row groups read by range
request; scratchpad `ov_read.py` / `ov_water.py`). Credits (in the region row's `color_credit`): USGS 3DEP, Copernicus
Sentinel-2 (ESA), USDA NAIP, Meta / WRI canopy height (CC BY 4.0), Overture Maps / OpenStreetMap (ODbL).

Known limits: canopy heights are a model (tall conifers read low, ~30 m at most where real ones reach 40-50 m); house
heights are guessed for four buildings in five; the bare / evergreen call is a satellite NDVI threshold, not a fitted
model; stored stop heights (`stops.elevation_m`) are ~6 m above the DEM in the middle and up to 57 m off (not the DEM).
