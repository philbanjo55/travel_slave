-- Storm watch scoreboard (Phil, 23 Dec 2026: "do all the improvements"; backlog Y52). Read only, test lane:
-- grades the storm watcher's logged calls against what the valley cameras saw. Nothing reads it but reports.
-- A camera day (Yosemite local date, pictures 9 AM - 3 PM of the four voting valley cameras):
--   clear  = the cliffs showed in at least 60% of the read pictures
--   stormy = they showed in under 40%
--   snow   = at least half the picture notes mention snow
--   prize-like = clear + snow, with a stormy or snowy-noted day in the two days before (first clear day after snow)
create or replace function yose_storm_camera_days(p_from date default '2026-12-01')
returns table(day date, frames int, clear_share numeric, snow_share numeric, clear boolean, stormy boolean, snow boolean)
language sql stable as $$
  select d, n, round(vis::numeric / n, 2), round(sn::numeric / n, 2), vis::numeric / n >= 0.6, vis::numeric / n < 0.4, sn::numeric / n >= 0.5
  from (select (captured_at at time zone 'America/Los_Angeles')::date d, count(*)::int n,
               count(*) filter (where hills_visible)::int vis, count(*) filter (where label_note ilike '%snow%')::int sn
        from webcam_frames
        where camera_code in ('YO-ELCAP', 'YO-FALLS', 'YO-HALFDOME', 'YO-SENTINEL') and label is not null and not coalesce(stale, false)
          and captured_at >= p_from and extract(hour from captured_at at time zone 'America/Los_Angeles') between 9 and 15
        group by 1) x
  where n >= 6
$$;

create or replace function yose_storm_scoreboard(p_from date default '2026-12-01')
returns jsonb language sql stable as $$
  with cam as (select * from yose_storm_camera_days(p_from)),
  prize as (
    select c.day from cam c
    where c.clear and c.snow
      and exists (select 1 from cam p where p.day between c.day - 2 and c.day - 1 and (p.stormy or not p.clear))
      and not exists (select 1 from cam p where p.day = c.day - 1 and p.clear and p.snow)),
  logs as (
    select (data->>'read')::date as read_day, data->>'verdict' as verdict,
           coalesce(data->'best'->'why'->>'clear_day_most_likely', data->'best'->'why'->>'clear_day', data->'best'->>'first_day')::date as clear_day,
           data->'best'->'why'->>'fly_on' as fly_on, split_part(message, ':', 1) as watcher, created_at,
           row_number() over (partition by (data->>'read')::date order by created_at desc) rn
    from app_logs where message like 'yose_storm_watch%' and message not like 'yose_storm_watch3_pm:%' and data ? 'read' and (data->>'read')::date >= p_from),
  daily as (select * from logs where rn = 1),
  calls as (
    select d.read_day, d.verdict, d.clear_day, d.fly_on, d.watcher,
           (select jsonb_agg(jsonb_build_object('day', c.day, 'clear_share', c.clear_share, 'snow_share', c.snow_share) order by c.day)
              from cam c where c.day between d.clear_day and d.clear_day + 1) as cameras_on_the_clear_day_and_next,
           exists (select 1 from prize p where p.day between d.clear_day - 1 and d.clear_day + 2) as prize_like_day_seen
    from daily d
    where d.verdict in ('FLY TOMORROW', 'POSSIBLE', 'HEADS-UP', 'LATE', 'TRACKING', 'GO', 'LIKELY') and d.clear_day is not null)
  select jsonb_build_object(
    'from', p_from,
    'watch_days', (select count(*) from daily),
    'verdicts', (select jsonb_object_agg(verdict, n) from (select verdict, count(*) n from daily group by 1) v),
    'calls', (select coalesce(jsonb_agg(to_jsonb(c) order by c.read_day), '[]'::jsonb) from calls c),
    'prize_like_days_on_camera', (select coalesce(jsonb_agg(jsonb_build_object('day', p.day,
         'called_before', (select jsonb_agg(jsonb_build_object('read', d.read_day, 'verdict', d.verdict) order by d.read_day)
                           from daily d where d.read_day < p.day and d.clear_day between p.day - 2 and p.day + 1
                             and d.verdict in ('FLY TOMORROW', 'POSSIBLE', 'HEADS-UP', 'LATE', 'GO', 'LIKELY'))) order by p.day), '[]'::jsonb) from prize p),
    'camera_days', (select jsonb_agg(to_jsonb(c) order by c.day) from cam c))
$$;
revoke all on function yose_storm_camera_days(date) from anon, authenticated;
revoke all on function yose_storm_scoreboard(date) from anon, authenticated;
