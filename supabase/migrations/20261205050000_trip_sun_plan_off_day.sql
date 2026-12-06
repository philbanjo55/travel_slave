-- trip_sun_plan for stops on no day (5 Dec 2026, "Wanted, not today" review F1).
-- A rated stop that "Use T's plan" took off its day (day_id null, tier kept) opened a stop page with "+ Add Sun & Moon
-- vantage" in place of its shots and 3D: stop_meta joined days, so stops on no day were left out. Now a RATED stop on no
-- day (solver_stop_settings.tier not null) is listed too, with date null (the TEST app draws it on the trip's today),
-- its zone as for any stop and the offset for the trip's today. Stops on a day: output unchanged. Unrated stops on no
-- day (Phil's own set-asides, "Idea: ..." stops) stay out.
-- Undo: docs/tests/trip_sun_plan_before_20261205.sql (the live definition before this file).

CREATE OR REPLACE FUNCTION public.trip_sun_plan(p_trip_id uuid)
 RETURNS jsonb
 LANGUAGE sql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
  with pairs as (
    select p.stop_id, p.position, st.day_id,
           v.id as vantage_id, v.code, v.name as vantage_name,
           v.lat as vlat, v.lng as vlng,
           s.id as subject_id, s.name as subject_name, s.lat as slat, s.lng as slng,
           coalesce(v.elevation_m, pv.ground_m, 0) + 1.6 as v_obs,
           coalesce(s.height_m, ps.ground_m, 0) + 2     as s_obs,
           v.terrain_profile_id as vp_id, s.terrain_profile_id as sp_id,
           ph.id as photo_id, ph.storage_url as photo_url,
           coalesce(v.shot_name, s.name) as shot_name,
           case when v.framed_at is not null then jsonb_build_object(
             'heading', v.frame_heading_deg, 'pitch', v.frame_pitch_deg, 'lens', v.frame_lens,
             'orient', v.frame_orient, 'at', v.framed_at, 'photo', v.frame_photo, 'eye', v.frame_eye_m, 'crop', v.frame_crop) end as framing,
           case when v.framed_at is not null then v.frame_more end as framing_more,
           case when v.ideal_sun_az is not null then jsonb_build_object('az', v.ideal_sun_az, 'alt', v.ideal_sun_alt, 'at', v.ideal_at) end as ideal,
           coalesce(ss.star_vantage_id = v.id, false) as starred
      from public.stop_sun_pairs p
      join public.stops st on st.id = p.stop_id and st.trip_id = p_trip_id
      join public.scout_vantages v on v.id = p.vantage_id
      join public.scout_subjects s on s.id = v.subject_id
      left join public.terrain_profiles pv on pv.id = v.terrain_profile_id
      left join public.terrain_profiles ps on ps.id = s.terrain_profile_id
      left join public.stop_photos ph on ph.id = v.photo_id
      left join public.solver_stop_settings ss on ss.stop_id = p.stop_id
     where v.lat is not null and v.lng is not null and s.lat is not null and s.lng is not null
  ),
  stop_meta as (
    -- x.date is the stop's day; a rated stop on no day (off = true: the TEST app's "Wanted, not today") has no date and
    -- its offset is worked out for the trip's today. Stops on a day: unchanged.
    select x.stop_id, x.date, x.tz,
           round((extract(epoch from ((coalesce(x.date, (now() at time zone x.tz)::date) + time '12:00') at time zone 'UTC'))
                - extract(epoch from ((coalesce(x.date, (now() at time zone x.tz)::date) + time '12:00') at time zone x.tz))) / 60)::int as utc_offset_min
      from (
        (select distinct on (pr.stop_id) pr.stop_id, d.date,
               coalesce((select n.name from pg_timezone_names n where n.name = coalesce(wf.tz, t.timezone)), 'UTC') as tz,
               false as off
          from pairs pr
          join public.days d on d.id = pr.day_id
          join public.trips t on t.id = d.trip_id
          left join lateral (
            select f.raw->'provenance'->>'timezone' as tz
              from public.weather_forecasts f
             where f.stop_id = pr.stop_id and f.raw->'provenance'->>'timezone' is not null
             order by f.fetched_at desc
             limit 1) wf on true)
        union all
        (select distinct on (pr.stop_id) pr.stop_id, null::date,
               coalesce((select n.name from pg_timezone_names n where n.name = coalesce(wf.tz, t.timezone)), 'UTC') as tz,
               true as off
          from pairs pr
          join public.trips t on t.id = p_trip_id
          join public.solver_stop_settings so on so.stop_id = pr.stop_id and so.tier is not null
          left join lateral (
            select f.raw->'provenance'->>'timezone' as tz
              from public.weather_forecasts f
             where f.stop_id = pr.stop_id and f.raw->'provenance'->>'timezone' is not null
             order by f.fetched_at desc
             limit 1) wf on true
         where pr.day_id is null)
      ) x
     where x.date is not null or x.off
  ),
  pair_json as (
    select pr.stop_id, pr.position, pr.code,
           jsonb_build_object(
             'vantage_id', pr.vantage_id, 'code', pr.code, 'vantage_name', pr.vantage_name,
             'subject_id', pr.subject_id, 'subject_name', pr.subject_name,
             'v', jsonb_build_object('lat', pr.vlat, 'lng', pr.vlng),
             's', jsonb_build_object('lat', pr.slat, 'lng', pr.slng),
             'bearing', case when public.geo_distance_m(pr.vlat, pr.vlng, pr.slat, pr.slng) >= 20
                             then round(public.geo_bearing(pr.vlat, pr.vlng, pr.slat, pr.slng)::numeric, 2) end,
             'dist_m', round(public.geo_distance_m(pr.vlat, pr.vlng, pr.slat, pr.slng)::numeric),
             'v_sky', (select jsonb_agg(round(h::numeric, 2) order by i)
                         from unnest(public.skyline_cached(pr.vp_id, pr.v_obs)) with ordinality u(h, i)),
             's_sky', (select jsonb_agg(round(h::numeric, 2) order by i)
                         from unnest(public.skyline_cached(pr.sp_id, pr.s_obs)) with ordinality u(h, i)),
             'photo_id', pr.photo_id, 'photo_url', pr.photo_url,
             'shot_name', pr.shot_name,
             'framing', pr.framing,
             'framing_more', pr.framing_more,
             'ideal', pr.ideal,
             'starred', pr.starred
           ) as j
      from pairs pr
  )
  select jsonb_build_object(
           'trip_id', p_trip_id,
           'generated_at', now(),
           'stops', coalesce((
             select jsonb_object_agg(m.stop_id, jsonb_build_object(
                      'date', m.date, 'tz', m.tz, 'utc_offset_min', m.utc_offset_min,
                      'pairs', (select jsonb_agg(pj.j order by pj.position, pj.code, pj.j->>'subject_name')
                                  from pair_json pj where pj.stop_id = m.stop_id)))
               from stop_meta m), '{}'::jsonb));
$function$;
