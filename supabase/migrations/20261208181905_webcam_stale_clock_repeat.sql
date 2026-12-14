CREATE OR REPLACE FUNCTION public.webcam_frame_stale()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
-- 8 Dec 2026 (Phil: "Yes" to fixes A and B, backlog #44):
--  A. The SeeJH stream overlays print "MM/DD/YYYY hh:mm:ss AM/PM"; the reader sometimes leaves out the PM (1:32 PM read as
--     01:32) or reads the date day first (12/04 as 12 Apr). 16 good pictures were thrown away in 3 weeks. Now the printed
--     time counts as right when it matches the fetch time (camera's own zone) within 45 min as written, or 12 hours on
--     (a 12-hour clock), on the fetch date or the day before / after, or that date with day and month swapped.
--  B. A repeat is the same picture as the camera's previous saved one, whatever its age (night slots are skipped, so a
--     camera frozen overnight slipped through on its first morning picture), or any of its pictures in the last 12 h.
declare v_tz text; v_ref timestamptz; v_loc timestamp; v_txt timestamp; v_d date; v_best timestamp; v_gap double precision;
        v_c timestamp; v_g double precision; v_prev text;
begin
  select tz into v_tz from webcam_cameras where code = new.camera_code;
  v_tz := coalesce(v_tz, 'UTC');
  -- Captures run at :37 past the slot hour; older rows have no fetched_at.
  v_ref := coalesce(new.fetched_at, new.captured_at + interval '37 minutes');
  v_loc := v_ref at time zone v_tz;
  new.camera_time := null;
  if coalesce(new.camera_time_text, '') <> '' then
    begin
      v_txt := new.camera_time_text::timestamp;
    exception when others then v_txt := null;
    end;
    if v_txt is not null then
      v_best := v_txt; v_gap := abs(extract(epoch from v_loc - v_txt));
      -- the printed date as read, and with day and month swapped (when that is a real date)
      foreach v_d in array array[v_txt::date,
          case when extract(day from v_txt) <= 12 then make_date(extract(year from v_txt)::int, extract(day from v_txt)::int, extract(month from v_txt)::int) end] loop
        continue when v_d is null or abs(v_d - v_loc::date) > 1;
        for h in 0 .. 1 loop
          v_c := v_d + (v_txt - v_txt::date) + make_interval(hours => 12 * h);
          v_g := abs(extract(epoch from v_loc - v_c));
          if v_g < v_gap then v_gap := v_g; v_best := v_c; end if;
        end loop;
      end loop;
      new.camera_time := v_best at time zone v_tz;
    end if;
  end if;
  select p.image_sha256 into v_prev from webcam_frames p
   where p.camera_code = new.camera_code and p.captured_at < new.captured_at order by p.captured_at desc limit 1;
  new.stale := false; new.stale_reason := null;
  if new.image_sha256 is not null and (new.image_sha256 = v_prev or exists (
       select 1 from webcam_frames p
        where p.camera_code = new.camera_code and p.image_sha256 = new.image_sha256
          and p.captured_at < new.captured_at and p.captured_at > new.captured_at - interval '12 hours')) then
    new.stale := true; new.stale_reason := 'repeat image';
  elsif new.camera_time is not null and abs(extract(epoch from v_ref - new.camera_time)) > 2700 then
    new.stale := true;
    new.stale_reason := 'camera clock ' || to_char(new.camera_time at time zone v_tz, 'HH24:MI');
  elsif new.source_time is not null and extract(epoch from v_ref - new.source_time) > 2700 then
    new.stale := true;
    new.stale_reason := 'source time ' || to_char(new.source_time at time zone v_tz, 'HH24:MI');
  end if;
  return new;
end $function$;

-- Re-judge the last 21 days with the new rules (16 good pictures back, 7 overnight repeats marked; tested rolled back 8 Dec).
update webcam_frames set camera_time_text = camera_time_text where captured_at > now() - interval '21 days';

-- C. Dornan's: SeeJH moved it off YouTube to its own server (8 Dec 2026, Phil: yes).
update webcam_cameras set image_url = 'https://cams.seejh.ai/still/dornans.jpg' where code = 'GT-DORNANS';
