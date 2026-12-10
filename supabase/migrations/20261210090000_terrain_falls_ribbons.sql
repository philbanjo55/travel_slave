-- Waterfall ribbons in the 3D view (Phil, 10 Dec 2026: falls must be obvious for framing).
-- One small JSON file per region in bucket `terrain` (tools/sun3d/yosemite/falls_yo.py): every named waterfall
-- (OpenStreetMap via Overture Maps) traced brink -> base, heights USGS 3DEP. The app sends it to the page after the plain
-- view; the page draws each fall as a white ribbon at any distance. Drawing only: never in the sun times.
-- New columns are nullable: older app builds read terrain_regions with '*' and ignore them; a region without a file
-- (Grand Teton, Faroes) draws exactly as before.
alter table public.terrain_regions add column if not exists falls_path text;
alter table public.terrain_regions add column if not exists falls_bytes bigint;

update public.terrain_regions set falls_path = 'yo_falls.json', falls_bytes = 59562 where id = 'yosemite';
