-- bench_audit: "nailed again" reads the walk's own marks (stats.walk.marked) instead of the stored truth,
-- which is rounded to 2 decimals (0.598 stored as 0.6 raised false flags: Fossa on the Faroes, Teton Point in gS_nails_all).
-- Runs without walk marks keep the truth rule. Test tools only; T unchanged.
CREATE OR REPLACE FUNCTION public.bench_audit(p_name text, p_kind text DEFAULT 'mrmc'::text)
 RETURNS TABLE(chk text, level text, nights integer, weeks integer, eg text)
 LANGUAGE sql
 STABLE
 SET search_path TO 'public', 'extensions'
AS $function$
  with runs as (
    select r.id, r.start_date wk, r.trip_id, r.config, r.status, r.note, r.nights, coalesce(t.timezone, 'UTC') tz
      from replay_runs r join trips t on t.id = r.trip_id where r.config ->> 'name' = p_name),
  nights as (
    select r.wk, r.trip_id, r.config, r.tz, d.night, d.trip_date, d.visits, d.stats
      from runs r join replay_run_days d on d.run_id = r.id and d.kind = p_kind),
  v as (
    select n.wk, n.night, n.trip_date, n.tz, n.config, e.v ->> 'name' name, (e.v ->> 'stop_id')::uuid stop_id,
           (e.v ->> 'start')::timestamptz st, (e.v ->> 'end')::timestamptz en,
           coalesce((e.v ->> 'booked')::boolean, false) booked, (e.v ->> 'truth')::numeric truth
      from nights n cross join lateral jsonb_array_elements(coalesce(n.visits, '[]'::jsonb)) e(v)),
  vs as (
    select v.*, ss.tier, coalesce(ss.once, false) once, s.lat, s.lng,
           lag(v.en) over w prev_en, lag(v.stop_id) over w prev_stop, lag(v.booked) over w prev_booked, lag(v.name) over w prev_name
      from v left join stops s on s.id = v.stop_id left join solver_stop_settings ss on ss.stop_id = v.stop_id
    window w as (partition by v.wk, v.night order by v.st)),
  dm as materialized (
    select from_stop_id f, to_stop_id t, minutes m from solver_drive_matrix where trip_id = (select trip_id from runs limit 1)),
  marks as (
    -- the walk's own marks (stats.walk.marked): what the walk really called nailed, before any rounding of truth
    select n.wk, n.night, m ->> 'name' name, m ->> 'mark' mark
      from nights n cross join lateral jsonb_array_elements(coalesce(n.stats #> '{walk,marked}', '[]'::jsonb)) m),
  walked as (select distinct wk from nights where stats ? 'walk'),
  nail as (
    select a.wk, a.night, a.name from vs a
     where exists (select 1 from marks b where b.wk = a.wk and b.night < a.night and b.name = a.name and b.mark = 'nailed')
        or (a.wk not in (select wk from walked)
            and exists (select 1 from vs b where b.wk = a.wk and b.night < a.night and b.name = a.name and b.truth >= coalesce((a.config ->> 'walk_nail')::numeric, 0.9)))),
  gods as (
    select distinct s.name from stops s join days d on d.id = s.day_id join solver_stop_settings ss on ss.stop_id = s.id
     where d.trip_id = (select trip_id from runs limit 1) and ss.tier = 'GOD'),
  flags as (
    select 'unfinished_week' chk, 'rule' level, r.wk, null::int night, 'week ' || r.wk || ': ' || (select count(*) from nights n where n.wk = r.wk) || ' of ' || r.nights || ' nights planned (' || r.status || coalesce(': ' || r.note, '') || ')' eg
      from runs r where r.status not in ('done', 'held') or (r.status = 'done' and (select count(*) from nights n where n.wk = r.wk) < r.nights)
    union all
    select 'no_route' chk, 'rule' level, wk, night, 'week ' || wk || ' ' || trip_date || ': ' || coalesce(stats ->> 'why', stats ->> 'error') eg
      from nights where stats ? 'error'
    union all
    select 'overlap', 'rule', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' starts before ' || prev_name || ' ends'
      from vs where prev_en is not null and st < prev_en - interval '1 minute' and not (booked and prev_booked)
    union all
    select 'drive_too_short', 'rule', vs.wk, vs.night, 'week ' || vs.wk || ' ' || vs.trip_date || ': ' || vs.prev_name || ' -> ' || vs.name || ' needs ' || dm.m || ' min, plan leaves ' || round(extract(epoch from vs.st - vs.prev_en) / 60) || ' min'
      from vs join dm on dm.f = vs.prev_stop and dm.t = vs.stop_id
     where vs.prev_stop <> vs.stop_id and not (vs.booked and vs.prev_booked) and vs.st < vs.prev_en + make_interval(mins => dm.m - 2)
    union all
    select 'after_dark', 'rule', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' ends ' || to_char(en at time zone tz, 'HH12:MI AM')
      from vs where not booked and tier is not null and lat is not null and (sun_position(en, lat, lng)).altitude < -7
    union all
    select 'before_0345', 'rule', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' starts ' || to_char(st at time zone tz, 'HH12:MI AM')
      from vs where not booked and tier is not null and config -> 'dawn_before_min' is null and (st at time zone tz)::time < time '03:45'
    union all
    -- dawn_before_min (Faroes live T): free stops start no earlier than civil dawn less N min, in place of 03:45
    select 'before_dawn', 'rule', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' starts ' || to_char(st at time zone tz, 'HH12:MI AM') || ', over ' || (config ->> 'dawn_before_min') || ' min before first light'
      from vs where not booked and tier is not null and config -> 'dawn_before_min' is not null and lat is not null
       and (sun_position(st + make_interval(mins => (config ->> 'dawn_before_min')::int), lat, lng)).altitude < -7
    union all
    select 'gear_window', 'rule', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' ' || to_char(st at time zone tz, 'HH12:MI AM') || ' is outside the ski-rental window'
      from vs where config -> 'gear' -> 'stops' ? stop_id::text
       and (trip_date + (st at time zone tz)::time < ((config #>> '{gear,from,date}') || ' ' || (config #>> '{gear,from,time}'))::timestamp
         or trip_date + (en at time zone tz)::time > ((config #>> '{gear,to,date}') || ' ' || (config #>> '{gear,to,time}'))::timestamp)
    union all
    select case when a.once then 'once_again_after_nailed' else 'nailed_again' end, 'rule', a.wk, a.night,
           'week ' || a.wk || ' ' || a.trip_date || ': ' || a.name || ' planned again after it was nailed'
      from vs a where a.tier is not null and not a.booked
       and exists (select 1 from nail x where x.wk = a.wk and x.night = a.night and x.name = a.name)
       and not exists (select 1 from jsonb_array_elements(coalesce(a.config -> 'walk_events', '[]'::jsonb)) ev where ev ->> 'type' = 'mark' and ev ->> 'status' is null and ev -> 'stops' ? a.stop_id::text)
    union all
    select 'once_again_after_got', 'info', a.wk, a.night, 'week ' || a.wk || ' ' || a.trip_date || ': ' || a.name || ' (once only) planned again after a good shot'
      from vs a where a.once and not a.booked
       and exists (select 1 from vs b where b.wk = a.wk and b.night < a.night and b.name = a.name and b.truth >= 0.6)
       and not exists (select 1 from nail x where x.wk = a.wk and x.night = a.night and x.name = a.name)
    union all
    select 'twice_a_day', 'info', wk, night, 'week ' || wk || ' ' || trip_date || ': ' || name || ' twice, with other stops between'
      from (select wk, night, trip_date, name, count(*) c, bool_or(prev_name is distinct from name and rn > 1) apart
              from (select vs.*, row_number() over (partition by wk, night, name order by st) rn from vs where tier is not null and not booked) x
             group by 1, 2, 3, 4) y where c > 1 and apart
    union all
    select 'empty_day', 'info', n.wk, n.night, 'week ' || n.wk || ' ' || n.trip_date || ': no rated stop planned'
      from nights n where not (n.stats ? 'error') and not coalesce(n.config -> 'fixed_days' ? n.trip_date::text, false)
       and not exists (select 1 from vs where vs.wk = n.wk and vs.night = n.night and vs.tier is not null and not vs.booked)
    union all
    -- walk_events (mid-trip changes): a stop planned after it was set aside, before it was added, or after Phil marked it nailed
    select case ev ->> 'type' when 'aside' then 'planned_after_set_aside' when 'add' then 'planned_before_added' else 'planned_after_marked_nailed' end, 'rule', vs.wk, vs.night,
           'week ' || vs.wk || ' ' || vs.trip_date || ': ' || vs.name
      from vs cross join lateral jsonb_array_elements(coalesce(vs.config -> 'walk_events', '[]'::jsonb)) ev
     where not vs.booked and ev -> 'stops' ? vs.stop_id::text
       and ((ev ->> 'type' = 'aside' and vs.trip_date >= (ev ->> 'date')::date)
         or (ev ->> 'type' = 'add' and vs.trip_date < (ev ->> 'date')::date)
         or (ev ->> 'type' = 'mark' and ev ->> 'status' = 'nailed' and vs.trip_date >= (ev ->> 'date')::date))
    union all
    select 'god_never_planned', 'info', w.wk, null::int, 'week ' || w.wk || ': ' || g.name || ' is in no day of the week'
      from (select wk from runs where status = 'done') w cross join gods g
     where not exists (select 1 from vs where vs.wk = w.wk and vs.name = g.name)
  )
  select case when o.own then 'own_list_' || f.chk else f.chk end, case when o.own then 'info' else f.level end,
         count(*)::int, count(distinct f.wk)::int, min(f.eg)
    from flags f
    left join lateral (select true own from nights n where n.wk = f.wk and n.night = f.night
                        and coalesce(n.config -> 'own_days' ? n.trip_date::text, false)
                        and f.chk in ('overlap', 'drive_too_short', 'after_dark', 'before_0345', 'before_dawn', 'nailed_again', 'once_again_after_nailed', 'gear_window', 'twice_a_day', 'once_again_after_got')
                      limit 1) o on true
   group by 1, 2 order by 2 desc, 3 desc
$function$
