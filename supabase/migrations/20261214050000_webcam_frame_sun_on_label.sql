-- webcam_frame_sun also runs when a label arrives later (14 Dec 2026, found by 2 of 3 checkers).
-- A later label writes only camera_time_text; the stale trigger then fills camera_time inside the same
-- BEFORE trigger chain, but an UPDATE OF list only sees the columns named in the SET clause, so the sun
-- height kept the source / fetch time. Triggers of the same timing run in name order: webcam_frame_stale
-- runs before webcam_frame_sun, so the sun trigger sees the new camera_time.
-- Undo: recreate the trigger with the old column list (camera_time, source_time, fetched_at, captured_at).
create or replace trigger webcam_frame_sun
  before insert or update of camera_time, camera_time_text, source_time, fetched_at, captured_at
  on public.webcam_frames for each row execute function webcam_frame_sun();
