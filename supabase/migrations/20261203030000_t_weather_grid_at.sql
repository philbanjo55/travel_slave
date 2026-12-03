-- Weather grid, review fixes (3 Dec 2026, Phil: "Yes" to the 13 fixes): the reply also gives `at` = the middle of the
-- trip's rated stops (lat / lng), so the app can work out sunrise / sunset with the same sun maths as Sun & Moon
-- (finding R1-5: the 15-min light slots put sunset ~13 min late). Otherwise the same read as 20261203020000.
create or replace function public.t_weather_grid(p_trip uuid, p_from date default null, p_days int default 3)
returns jsonb language plpgsql stable security definer set search_path to 'public' as $$
declare v_tz text; v_from date; d date; v_sky jsonb; v_b record; v_lead int; v_fc text[]; v_models text[];
        v_days jsonb := '[]'::jsonb; v_slots jsonb; v_m int; v_stops jsonb; v_to date; v_first date; v_last date; v_at jsonb;
begin
  select coalesce(t.timezone, 'UTC') into v_tz from trips t where t.id = p_trip;
  if v_tz is null then return null; end if;
  -- the trip's own days only: from today (or the first day, before the trip), never past the last day
  select min(dd.date), max(dd.date) into v_first, v_last from days dd where dd.trip_id = p_trip;
  v_from := coalesce(p_from, greatest((now() at time zone v_tz)::date, v_first));
  if v_last is not null and v_from > v_last then v_from := v_last; end if;
  v_to := v_from + greatest(1, least(p_days, 7)) - 1;
  if v_last is not null and v_to > v_last then v_to := v_last; end if;
  select array_agg(distinct 'fc:' || (round((s.lat * 4)::numeric) / 4) || ',' || (round((s.lng * 4)::numeric) / 4)) into v_fc
    from solver_stop_inputs i join scout_vantages vv on vv.id = i.star_vantage_id join scout_subjects s on s.id = vv.subject_id
   where i.trip_id = p_trip and i.tier is not null and s.lat is not null;

  for d in select generate_series(v_from, v_to, interval '1 day')::date loop
    v_sky := t_day_sky(p_trip, d);
    if v_sky is null or v_sky ->> 'build' is null then
      v_days := v_days || jsonb_build_object('date', d, 'slots', '[]'::jsonb);
      continue;
    end if;
    select b.id, b.kind, b.lead, b.created_at, b.members into v_b from replay_builds b where b.id = (v_sky ->> 'build')::uuid;
    -- the build's sources in its own order (replay_build: alphabetical among the models that had a forecast and were
    -- not a repeat of another that day); kept only when the count matches the build's members
    v_lead := v_b.lead % 10;
    select x.models into v_models from replay_build_models x where x.build_id = v_b.id;   -- recorded when the build was made
    if v_models is null then
    select array_agg(model order by model) into v_models from (
      select w.model from replay_wx_day w
       where w.point_key = any(v_fc) and w.day between d - 1 and d + 1
         and (case when v_lead = 1 then w.model not like '%@%' else w.model like '%@' || v_lead end)
         and exists (select 1 from unnest(w.dr) x where x is not null)
         and not exists (select 1 from replay_model_dups x where x.point_key = w.point_key and x.model = w.model and x.day = d)
       group by w.model having count(distinct w.point_key) = cardinality(v_fc)) x;
    end if;
    if coalesce(cardinality(v_models), 0) <> v_b.members then v_models := null; end if;
    v_models := (select array_agg(split_part(m, '@', 1) order by o) from unnest(v_models) with ordinality u(m, o));

    -- per slot: each source's own chance (the same slot rule as t_day_sky: the plan's build, else the newest earlier
    -- live build of the day that holds the slot); 'out' is t_day_sky's own number for that slot
    with cand as (
      select b.id, b.created_at, b.lead from replay_builds b join replay_days rd on rd.id = b.replay_day_id
       where rd.trip_id = p_trip and rd.replay_date = d
         and b.kind in ('forecast', 'morning', 'morningf', 'early', 'earlyf', 'now', 'nowf')
         and (b.id = v_b.id or (b.created_at < v_b.created_at and b.members = v_b.members))
    ), sl as (
      select distinct on (t) t, m from (
        select c.t0 + c.offs[i] * interval '15 minutes' t, cand.id = v_b.id own, cand.created_at ca, cand.id bid,
               (select array_agg(round(100 * (1 - c.h[i][j] / 250.0))::int order by j) from generate_series(1, array_length(c.h, 2)) j) m
          from cand
          join replay_scores_c c on c.build_id = cand.id and c.stop_id = (v_sky ->> 'stop')::uuid and c.h is not null
          cross join lateral generate_subscripts(c.offs, 1) i) z
       order by t, own desc, ca desc, bid
    )
    select jsonb_agg(jsonb_build_object('t', s.t, 'out', (x ->> 'out')::int, 'm', to_jsonb(s.m)) order by s.t), max(cardinality(s.m))
      into v_slots, v_m
      from sl s join jsonb_array_elements(v_sky -> 'slots') x on (x ->> 't')::timestamptz = s.t;

    v_days := v_days || jsonb_build_object('date', d, 'build', v_b.id, 'kind', v_b.kind, 'made', v_b.created_at,
                                           'of', v_m, 'models', to_jsonb(v_models), 'slots', coalesce(v_slots, '[]'::jsonb));
  end loop;

  -- rated places on the trip's days, once each (repeat visits share their shot), with the light on the starred shot
  -- per 15 min from 6 deg below the horizon: {date: {t0, s}}, s one letter a slot: f front, s side, b backlit,
  -- h in shadow, t sun high, d no direction, n no sun
  select coalesce(jsonb_agg(jsonb_build_object('id', z.stop_id, 'name', z.name, 'tier', z.tier, 'cloud_ok', z.cloud_ok,
                                               'light', z.light) order by z.name), '[]'::jsonb)
    into v_stops
    from (
      select distinct on (lower(s.name)) i.stop_id, s.name, i.tier, (coalesce(ss.needs_peaks, true) = false) cloud_ok,
             (select jsonb_object_agg(q.local_date, jsonb_build_object('t0', q.t0, 's', q.s)) from (
                select c.local_date, min(c.slot_at) t0,
                       string_agg(case c.light when 'front' then 'f' when 'side' then 's' when 'backlit' then 'b'
                                               when 'in shadow' then 'h' when 'top' then 't' when 'no direction' then 'd'
                                               else 'n' end, '' order by c.slot_at) s
                  from solver_light_cache c
                 where c.vantage_id = i.star_vantage_id and c.local_date between v_from and v_to and c.sun_alt > -6
                 group by c.local_date) q) light
        from solver_stop_inputs i join stops s on s.id = i.stop_id
        left join solver_stop_settings ss on ss.stop_id = i.stop_id
       where i.trip_id = p_trip and i.tier is not null and s.day_id is not null and i.star_vantage_id is not null
       order by lower(s.name), i.stop_id) z;

  select case when count(*) > 0 then jsonb_build_object('lat', round(avg(s.lat)::numeric, 5), 'lng', round(avg(s.lng)::numeric, 5)) end
    into v_at
    from solver_stop_inputs i join stops s on s.id = i.stop_id
   where i.trip_id = p_trip and i.tier is not null and s.day_id is not null and s.lat is not null and s.lng is not null;

  return jsonb_build_object('trip', p_trip, 'tz', v_tz, 'at', v_at, 'from', v_from, 'to', v_to, 'first', v_first, 'last', v_last, 'days', v_days, 'stops', v_stops);
end $$;
revoke all on function public.t_weather_grid(uuid, date, int) from public;
grant execute on function public.t_weather_grid(uuid, date, int) to anon, authenticated;
