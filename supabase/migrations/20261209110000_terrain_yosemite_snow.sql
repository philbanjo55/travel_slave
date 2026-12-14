-- APPLIED 9 Dec 2026 (files uploaded to bucket terrain, 19 of 19)
-- Yosemite 3D, second round (9 Dec 2026, not applied).
-- Snowy-day colour: Sentinel-2 L2A 7 Mar 2023 (2 Mar 2023 where cloudy). Valley floor 42.6 % snow, its open ground 75.3 %,
--   against 0.4 / 1.4 % on 6 Mar 2026 (the first build's pass). Wide region, 4 near and 14 close-up boxes.
--   Steep ground (40-55 deg and up) keeps the aerial photo's rock colour.
-- Updates only: every changed file has a new name (_snow), so phones fetch them again.
-- Before applying: upload the 19 files in upload_snow.txt (bucket terrain, same names, 15,918,527 bytes).
-- Undo: set the old paths / bytes back from 20261209100000_terrain_yosemite.sql (old files stay in the bucket).
update public.terrain_regions set color_path = 'yosemite_s2_snow.jpg', color_bytes = 1583347, color_credit = 'Heights: USGS 3DEP (lidar 2019, 1 m DEM, terrarium tiles beyond). Ground colour: Copernicus Sentinel-2 (ESA), 7 Mar 2023, a snowy day (2 Mar 2023 where cloudy). Aerial photos: USDA NAIP via USGS, summer, snow added. Trees: Meta / WRI canopy height (satellite). Buildings: Overture Maps (OSM, Microsoft, Esri, ODbL), heights guessed.' where id = 'yosemite';
update public.terrain_near_regions set color_path = 'yo_cascade_creek_and_colour_snow.jpg', color_bytes = 1114655 where id = 'yo_cascade_creek_and';
update public.terrain_near_regions set color_path = 'yo_valley_view_gates_colour_snow.jpg', color_bytes = 2238180 where id = 'yo_valley_view_gates';
update public.terrain_near_regions set color_path = 'yo_swinging_bridge_and_colour_snow.jpg', color_bytes = 2160814 where id = 'yo_swinging_bridge_and';
update public.terrain_near_regions set color_path = 'yo_curry_village_colour_snow.jpg', color_bytes = 2074982 where id = 'yo_curry_village';
update public.terrain_detail_regions_v4 set color_path = 'yod15_ahwahnee_meadow_colour_snow.jpg', color_bytes = 459797, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_ahwahnee_meadow';
update public.terrain_detail_regions_v4 set color_path = 'yod15_big_oak_flat_colour_snow.jpg', color_bytes = 550232, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_big_oak_flat';
update public.terrain_detail_regions_v4 set color_path = 'yod15_bridalveil_fall_base_colour_snow.jpg', color_bytes = 484125, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_bridalveil_fall_base';
update public.terrain_detail_regions_v4 set color_path = 'yod15_cascade_creek_and_colour_snow.jpg', color_bytes = 608843, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_cascade_creek_and';
update public.terrain_detail_regions_v4 set color_path = 'yod15_curry_village_colour_snow.jpg', color_bytes = 662744, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_curry_village';
update public.terrain_detail_regions_v4 set color_path = 'yod15_curry_village_2_colour_snow.jpg', color_bytes = 579390, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_curry_village_2';
update public.terrain_detail_regions_v4 set color_path = 'yod15_curry_village_3_colour_snow.jpg', color_bytes = 413558, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_curry_village_3';
update public.terrain_detail_regions_v4 set color_path = 'yod15_el_capitan_meadow_colour_snow.jpg', color_bytes = 418207, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_el_capitan_meadow';
update public.terrain_detail_regions_v4 set color_path = 'yod15_el_capitan_river_colour_snow.jpg', color_bytes = 366353, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_el_capitan_river';
update public.terrain_detail_regions_v4 set color_path = 'yod15_sentinel_bridge_colour_snow.jpg', color_bytes = 425494, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_sentinel_bridge';
update public.terrain_detail_regions_v4 set color_path = 'yod15_swinging_bridge_and_colour_snow.jpg', color_bytes = 417957, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_swinging_bridge_and';
update public.terrain_detail_regions_v4 set color_path = 'yod15_tunnel_view_colour_snow.jpg', color_bytes = 501713, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_tunnel_view';
update public.terrain_detail_regions_v4 set color_path = 'yod15_turtleback_dome_colour_snow.jpg', color_bytes = 500368, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_turtleback_dome';
update public.terrain_detail_regions_v4 set color_path = 'yod15_valley_view_gates_colour_snow.jpg', color_bytes = 357768, note = note || ' Colour since 9 Dec: snowy day, Sentinel-2 7 Mar 2023.' where id = 'yod15_valley_view_gates';
