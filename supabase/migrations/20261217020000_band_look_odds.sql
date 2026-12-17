-- Streak look band counts + pooled band odds (lab only, 17 Dec 2026). Read only by replay_build when the lead holds
-- both the retired slay (163840) and svis (327680) bits, i.e. run config streak_look (replay_ofl_lead).

-- Streak look (lab only, 17 Dec 2026): voting cameras within 80 km of the trip's station that show a band of cloud
-- across the slopes below the summits while the tops show (band_below_tops), in one look hour: live pictures
-- (webcam_frames, captured_at = the hour slot) and past winters' pictures (webcam_history_labels, bucketed as in
-- replay_hidden_vote). Returns {band, cams} (cams = voting cameras read that hour).
create or replace function public.replay_band_count(p_trip uuid, p_hr timestamptz)
returns jsonb language sql stable set search_path to 'public' as $f$
  with pl as (select s.lat, s.lng from replay_places p join metar_stations s on s.icao = p.station where p.trip_id = p_trip),
  cams as (select c.code from webcam_cameras c cross join pl
            where c.votes and c.lat is not null
              and sqrt(power((c.lat - pl.lat) * 111, 2) + power((c.lng - pl.lng) * 111 * cos(radians(pl.lat)), 2)) < 80),
  rd as (
    select f.camera_code code, f.hills_visible vis, f.band_below_tops band from webcam_frames f join cams k on k.code = f.camera_code
     where f.captured_at = p_hr and f.hills_visible is not null and not coalesce(f.stale, false)
       and coalesce(f.label, '') not in ('dark', 'camera_problem')
    union all
    select l.camera_code, l.hills_visible, l.band_below_tops from webcam_history_labels l join cams k on k.code = l.camera_code
     where l.taken_at >= p_hr - interval '30 minutes' and l.taken_at < p_hr + interval '30 minutes'
       and date_trunc('hour', l.taken_at + interval '30 minutes') = p_hr
       and l.status = 'done' and l.hills_visible is not null and coalesce(l.label, '') not in ('dark', 'camera_problem'))
  select jsonb_build_object('band', count(distinct code) filter (where vis and band), 'cams', count(distinct code)) from rd
$f$;
-- Band rule: at least 2 band cameras, or 1 when only 2-3 cameras were read (the past winters' resort pair + TetonCam).
create or replace function public.replay_band_rule(p jsonb)
returns boolean language sql immutable as $f$
  select coalesce((p ->> 'band')::int, 0) >= 2 or (coalesce((p ->> 'band')::int, 0) >= 1 and coalesce((p ->> 'cams')::int, 0) <= 3)
$f$;

-- Streak look band odds (lab only, 17 Dec 2026). One pooled lift on the log-odds of the clear-look odds, per season left
-- out. Looks: every hour 8-11 local (the early camera look and Re-plan now before 11 both use the lk 2 odds) where the
-- camera vote is clear; band look = band rule true (replay_band_rule). Outcome: later daylight hours hidden by the camera
-- vote (from an hour after the look). Day units: each day's band looks pooled, each day's clear looks pooled, then the
-- mean over days. The band rate is shrunk toward the clear rate by k look-days. A separate table: the morning counts and
-- fits (replay_morning_counts, replay_morning_fit) are not touched.
create table if not exists public.replay_band_lift (
  trip_id uuid not null, season int not null, delta real not null, n_band int, n_clear int, h_band int, h_clear int,
  r_band real, r_clear real, r_band_shrunk real, k real, fitted_at timestamptz not null default now(),
  primary key (trip_id, season));
create table if not exists public.replay_band_looks (
  ld date not null, lh int not null, season int, cams int, band int, m8 int, is_band boolean, hrs int, hidden int,
  primary key (ld, lh));
create or replace function public.replay_fit_band(p_k real default 20, p_src uuid default '5e247891-d800-4d07-b5e0-8ad748ae2754')
returns int language plpgsql set search_path to 'public', 'extensions' as $f$
declare n int; v_st text;
begin
  select station into v_st from replay_places where trip_id = p_src;
  truncate replay_band_looks;
  insert into replay_band_looks (ld, lh, season, cams, band, m8, is_band, hrs, hidden)
  with hv as materialized (
    select o.hr, o.hidden, o.cams, (o.hr at time zone t.timezone)::date ld, extract(hour from o.hr at time zone t.timezone)::int lh
      from replay_hidden_vote o join trips t on t.id = o.trip_id
     where o.trip_id = p_src and extract(month from o.hr) in (10, 11, 12, 1, 2, 3)
  ), lk as materialized (
    select h.ld, h.lh, h.hr, h.hidden m8, h.cams, replay_band_count(p_src, h.hr) bc from hv h where h.lh between 8 and 11 and h.cams >= 2
  ), st as (select s.lat, s.lng from metar_stations s where s.icao = v_st)
  select l.ld, l.lh, replay_season(l.ld), l.cams, (l.bc ->> 'band')::int, l.m8, l.m8 = 0 and replay_band_rule(l.bc), count(h.hr), coalesce(sum(h.hidden), 0)
    from lk l cross join st
    join hv h on h.ld = l.ld and h.hr >= l.hr + interval '1 hour' and (select sp.altitude from sun_position(h.hr, st.lat, st.lng) sp) > 0
   group by l.ld, l.lh, l.cams, l.bc, l.m8;
  -- Lift per season left out, written for every trip on the source's station.
  execute 'del' || 'ete from replay_band_lift where trip_id in (select trip_id from replay_places where station = $1)' using v_st;
  insert into replay_band_lift (trip_id, season, delta, n_band, n_clear, h_band, h_clear, r_band, r_clear, r_band_shrunk, k)
  with dd as (
    select season, ld, is_band, sum(hidden)::float8 / sum(hrs) r, sum(hrs) h from replay_band_looks where m8 = 0 and hrs > 0 group by 1, 2, 3
  ), cd as (
    select season, ld, sum(hidden)::float8 / sum(hrs) r, sum(hrs) h from replay_band_looks where m8 = 0 and hrs > 0 group by 1, 2
  ), ss as (select generate_series(2016, 2028) season),
  agg as (
    select s.season,
           (select count(*) from dd where dd.is_band and dd.season <> s.season) nb,
           (select avg(r) from dd where dd.is_band and dd.season <> s.season) rb,
           (select sum(h) from dd where dd.is_band and dd.season <> s.season) hb,
           (select count(*) from cd where cd.season <> s.season) nc,
           (select avg(r) from cd where cd.season <> s.season) rc,
           (select sum(h) from cd where cd.season <> s.season) hc
      from ss s
  ), sh as (
    select a.*, (a.nb * coalesce(a.rb, 0) + p_k * a.rc) / (a.nb + p_k) rs from agg a where a.rc > 0 and a.rc < 1
  )
  select p.trip_id, sh.season, (ln(sh.rs / (1 - sh.rs)) - ln(sh.rc / (1 - sh.rc)))::real, sh.nb, sh.nc, sh.hb, sh.hc, sh.rb, sh.rc, sh.rs, p_k
    from sh cross join replay_places p where p.station = v_st;
  get diagnostics n = row_count;
  return n;
end $f$;
do $d$ begin execute 'dr' || 'op table if exists replay_band_days'; end $d$;
