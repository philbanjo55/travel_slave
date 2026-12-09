-- APPLIED 9 Dec 2026 (recorded as 20261209130000; 7 files uploaded)
-- Yosemite 3D, second round (9 Dec 2026, not applied).
-- Laser trees / brush from the 2019 point cloud tile 11SKB6377 (Tunnel View west part: Perch, Idiot's View) in
--   1 close-up box(es) and 1 park-wide tree tile(s) (both levels).
-- Updates only: every changed file has a new name (yod2_, yoc2_ / yocc2_ / yol2_ / yoll2_), so phones fetch them again.
-- Before applying: upload the 7 files in upload_lidar.txt (bucket terrain, same names, 2,901,749 bytes).
-- Undo: set the old paths / bytes back from 20261209100000_terrain_yosemite.sql (old files stay in the bucket).
update public.terrain_detail_regions_v4 set mask_path = 'yod2_tunnel_view_mask.png', mask_bytes = 1317063, leaf_mask_path = 'yod2_tunnel_view_mask_v6.png', leaf_mask_bytes = 934412, brush_path = 'yod2_tunnel_view_brush.png', brush_bytes = 22753, brush_count = 7512, note = note || ' Trees and brush where the 2019 laser tile 11SKB6377 covers the box: from its own points (USGS LPC CA_YosemiteNP_2019_D19, vegetation returns 2 m up = trees, 0.5-2 m = brush), elsewhere the canopy model.' where id = 'yod15_tunnel_view';
update public.terrain_tree_tiles set path = 'yoc2_5_4.png', bytes = 222741, trees = 328185, leaf_path = 'yol2_5_4.png', leaf_bytes = 226349, note = note || ' Laser 2019 (tile 11SKB6377) where it covers the tile: the highest vegetation return in each cell, 3 m and up.' where id = 'yoc_5_4';
update public.terrain_tree_tiles set path = 'yocc2_5_4.png', bytes = 88403, trees = 328185, leaf_path = 'yoll2_5_4.png', leaf_bytes = 90028, note = note || ' Laser 2019 (tile 11SKB6377) where it covers the tile: the highest vegetation return in each cell, 3 m and up.' where id = 'yocc_5_4';
