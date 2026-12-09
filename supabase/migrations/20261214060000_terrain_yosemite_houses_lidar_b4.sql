-- Yosemite house tiles, batch 4 (14 Dec 2026, Phil's backlog Y11): the last 5 laser tiles (11SKB7281 Yosemite Village,
-- 7279 Valley Lodge, 7480, 7378, 7278) added, so 34 tiles in all. Built by tools/sun3d/yosemite/houses_lidar_yo.py from the
-- same live inputs as yob3. Measured 753 -> 861 of 2,219 (map 378, guess 979, chapel model 1). New names yob4_* so phones
-- fetch them again. Houses are drawn only, never in sun times.
-- Undo: rows copied to terrain_house_tiles_backup_20261214; old values:
--   yob_2_3: path yob3_2_3.json, bytes 1933, count 10
--   yob_2_6: path yob3_2_6.json, bytes 242, count 1
--   yob_2_7: path yob3_2_7.json, bytes 3479, count 18
--   yob_2_8: path yob3_2_8.json, bytes 613, count 3
--   yob_3_3: path yob3_3_3.json, bytes 3696, count 20
--   yob_3_6: path yob3_3_6.json, bytes 2075, count 11
--   yob_3_7: path yob3_3_7.json, bytes 1342, count 7
--   yob_3_8: path yob3_3_8.json, bytes 237, count 1
--   yob_4_2: path yob3_4_2.json, bytes 6664, count 33
--   yob_4_3: path yob3_4_3.json, bytes 1754, count 9
--   yob_4_4: path yob3_4_4.json, bytes 778, count 4
--   yob_4_6: path yob3_4_6.json, bytes 288588, count 1394
--   yob_4_7: path yob3_4_7.json, bytes 1059, count 5
--   yob_5_2: path yob3_5_2.json, bytes 293, count 1
--   yob_5_3: path yob3_5_3.json, bytes 15387, count 75
--   yob_5_4: path yob3_5_4.json, bytes 1787, count 9
--   yob_5_5: path yob3_5_5.json, bytes 1012, count 5
--   yob_5_6: path yob3_5_6.json, bytes 7068, count 36
--   yob_5_7: path yob3_5_7.json, bytes 642, count 3
--   yob_6_2: path yob3_6_2.json, bytes 22335, count 95
--   yob_6_3: path yob3_6_3.json, bytes 54567, count 266
--   yob_6_4: path yob3_6_4.json, bytes 36293, count 175
--   yob_6_5: path yob3_6_5.json, bytes 4004, count 20
--   yob_6_6: path yob3_6_6.json, bytes 249, count 1
--   yob_6_7: path yob3_6_7.json, bytes 264, count 1
--   yob_7_3: path yob3_7_3.json, bytes 955, count 5
--   yob_7_4: path yob3_7_4.json, bytes 1936, count 10
--   yob_7_6: path yob3_7_6.json, bytes 239, count 1
create table if not exists public.terrain_house_tiles_backup_20261214 as select * from public.terrain_house_tiles where id like 'yob%';
alter table public.terrain_house_tiles_backup_20261214 enable row level security;
update public.terrain_house_tiles set path = 'yob4_4_6.json', bytes = 288801, count = 1394 where id = 'yob_4_6';
update public.terrain_house_tiles set path = 'yob4_2_3.json', bytes = 1933, count = 10 where id = 'yob_2_3';
update public.terrain_house_tiles set path = 'yob4_2_6.json', bytes = 242, count = 1 where id = 'yob_2_6';
update public.terrain_house_tiles set path = 'yob4_2_7.json', bytes = 3479, count = 18 where id = 'yob_2_7';
update public.terrain_house_tiles set path = 'yob4_2_8.json', bytes = 613, count = 3 where id = 'yob_2_8';
update public.terrain_house_tiles set path = 'yob4_3_3.json', bytes = 3696, count = 20 where id = 'yob_3_3';
update public.terrain_house_tiles set path = 'yob4_3_6.json', bytes = 2075, count = 11 where id = 'yob_3_6';
update public.terrain_house_tiles set path = 'yob4_3_7.json', bytes = 1342, count = 7 where id = 'yob_3_7';
update public.terrain_house_tiles set path = 'yob4_3_8.json', bytes = 237, count = 1 where id = 'yob_3_8';
update public.terrain_house_tiles set path = 'yob4_4_2.json', bytes = 6664, count = 33 where id = 'yob_4_2';
update public.terrain_house_tiles set path = 'yob4_4_3.json', bytes = 1754, count = 9 where id = 'yob_4_3';
update public.terrain_house_tiles set path = 'yob4_4_4.json', bytes = 778, count = 4 where id = 'yob_4_4';
update public.terrain_house_tiles set path = 'yob4_4_7.json', bytes = 1059, count = 5 where id = 'yob_4_7';
update public.terrain_house_tiles set path = 'yob4_5_2.json', bytes = 293, count = 1 where id = 'yob_5_2';
update public.terrain_house_tiles set path = 'yob4_5_3.json', bytes = 15387, count = 75 where id = 'yob_5_3';
update public.terrain_house_tiles set path = 'yob4_5_4.json', bytes = 1787, count = 9 where id = 'yob_5_4';
update public.terrain_house_tiles set path = 'yob4_5_5.json', bytes = 1012, count = 5 where id = 'yob_5_5';
update public.terrain_house_tiles set path = 'yob4_5_6.json', bytes = 7071, count = 36 where id = 'yob_5_6';
update public.terrain_house_tiles set path = 'yob4_5_7.json', bytes = 642, count = 3 where id = 'yob_5_7';
update public.terrain_house_tiles set path = 'yob4_6_2.json', bytes = 22335, count = 95 where id = 'yob_6_2';
update public.terrain_house_tiles set path = 'yob4_6_3.json', bytes = 54567, count = 266 where id = 'yob_6_3';
update public.terrain_house_tiles set path = 'yob4_6_4.json', bytes = 36293, count = 175 where id = 'yob_6_4';
update public.terrain_house_tiles set path = 'yob4_6_5.json', bytes = 4004, count = 20 where id = 'yob_6_5';
update public.terrain_house_tiles set path = 'yob4_6_6.json', bytes = 249, count = 1 where id = 'yob_6_6';
update public.terrain_house_tiles set path = 'yob4_6_7.json', bytes = 264, count = 1 where id = 'yob_6_7';
update public.terrain_house_tiles set path = 'yob4_7_3.json', bytes = 955, count = 5 where id = 'yob_7_3';
update public.terrain_house_tiles set path = 'yob4_7_4.json', bytes = 1936, count = 10 where id = 'yob_7_4';
update public.terrain_house_tiles set path = 'yob4_7_6.json', bytes = 239, count = 1 where id = 'yob_7_6';
