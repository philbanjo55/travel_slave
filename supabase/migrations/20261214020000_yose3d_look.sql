-- Yosemite 3D look fixes (14 Dec 2026, Phil's Tunnel View screenshot), data side.
--
-- 1. A whole-stop range box: 12.3 km at 6 m (2048 x 2048, USGS 3DEP 1 m DEM, 2019 lidar; Half Dome 2693.5 m, El Capitan
--    2307.5 m, Sentinel Dome 2476.1 m against published 2694 / 2307 / 2476), centred 37.732, -119.586, so El Capitan and
--    Half Dome are sharp in one view (Tunnel View drew Half Dome from the 33 m wide grid). Built by
--    tools/sun3d/yosemite/build_range_yo.py custom; file terrain/yor_valley.png. Its own table, read only by the app's
--    terrain.ts pickRangeForStop (a stop takes the box that holds most of its subjects): every older app reads
--    terrain_range_regions only, so nothing changes on a phone until the app that reads this ships.
create table if not exists public.terrain_range_regions_stop (like public.terrain_range_regions including defaults including constraints);
alter table public.terrain_range_regions_stop add primary key (id);
alter table public.terrain_range_regions_stop add constraint terrain_range_regions_stop_parent_fkey foreign key (parent) references public.terrain_regions(id);
alter table public.terrain_range_regions_stop enable row level security;
create policy app_read on public.terrain_range_regions_stop for select using (true);
insert into public.terrain_range_regions_stop (id, parent, north, south, west, east, n, width_m, depth_m, base_m, step_m, cell_m, path, bytes, note)
values ('yor_valley', 'yosemite', 37.787286, 37.676714, -119.655786, -119.516214, 2048, 12288.1, 12288.1, 1180, 0.05, 6.0, 'yor_valley.png', 3406182,
        'Whole-stop box: El Capitan to Half Dome at 6 m (USGS 3DEP 1 m DEM, 2019 lidar). 14 Dec 2026.')
on conflict (id) do nothing;

-- 2. YO-ELCAP position fitted from its skyline (scratchpad yocam fit, 13 Dec 2026). Was 37.714, -119.704.
update public.webcam_cameras set lat = 37.71385, lng = -119.7058 where code = 'YO-ELCAP';

-- 3. webcam_frames.sun_altitude at the picture's own time, not its hour slot (captured_at is only the slot: a picture
--    taken at :37 read the sun of :00). The time: the camera's printed time, else the source's Last-Modified, else the
--    fetch, else the slot; one more than 2 h off the slot (a misread clock) falls back to the fetch time.
create or replace function public.webcam_frame_sun() returns trigger language plpgsql set search_path = public as $$
declare t timestamptz; la double precision; lo double precision;
begin
  select c.lat, c.lng into la, lo from webcam_cameras c where c.code = new.camera_code;
  if la is null or lo is null then return new; end if;
  t := coalesce(new.camera_time, new.source_time, new.fetched_at, new.captured_at);
  if new.captured_at is not null and abs(extract(epoch from t - new.captured_at)) > 7200 then t := coalesce(new.fetched_at, new.captured_at); end if;
  if t is null then return new; end if;
  new.sun_altitude := round((select altitude from sun_position(t, la, lo))::numeric, 4);
  return new;
end $$;
drop trigger if exists webcam_frame_sun on public.webcam_frames;
create trigger webcam_frame_sun before insert or update of camera_time, source_time, fetched_at, captured_at on public.webcam_frames
  for each row execute function public.webcam_frame_sun();
create table if not exists public.webcam_frames_sunalt_20261214 as select id, sun_altitude from public.webcam_frames;   -- the slot values, for undo
alter table public.webcam_frames_sunalt_20261214 enable row level security;
-- every stored frame once, the same rule written out (an update of sun_altitude alone: the stale check is not run again)
update public.webcam_frames f set sun_altitude = round((select altitude from sun_position(
    case when f.captured_at is not null and abs(extract(epoch from coalesce(f.camera_time, f.source_time, f.fetched_at, f.captured_at) - f.captured_at)) > 7200
      then coalesce(f.fetched_at, f.captured_at) else coalesce(f.camera_time, f.source_time, f.fetched_at, f.captured_at) end, c.lat, c.lng))::numeric, 4)
from webcam_cameras c
where c.code = f.camera_code and c.lat is not null and c.lng is not null and coalesce(f.camera_time, f.source_time, f.fetched_at, f.captured_at) is not null;
