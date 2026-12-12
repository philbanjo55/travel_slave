-- Yosemite Valley Chapel as a real model in the park-wide house tile (Phil, 12 Dec 2026).
-- yob2_4_6.json = yob_4_6.json with building 3480 (a plain gable box) replaced by eight parts of the same id:
-- nave, front vestibule, rear NE wing, tower and a four-sided spire (tools/sun3d/yosemite/chapel_yo.py, shape from the
-- 2019 USGS laser survey). New file name so phones fetch it again (the app keys its saved copy by id + bytes).
-- Undo: path 'yob_4_6.json', bytes 263248, note as before (the old file stays in the bucket).
update terrain_house_tiles
   set path = 'yob2_4_6.json',
       bytes = 264486,
       note = note || ' Yosemite Valley Chapel modelled from the 2019 laser survey (nave, vestibule, rear wing, tower and spire), 12 Dec 2026.'
 where id = 'yob_4_6' and path = 'yob_4_6.json';
