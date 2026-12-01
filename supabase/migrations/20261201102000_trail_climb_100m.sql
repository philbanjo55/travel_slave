-- Walk-through item S17 (1 Dec 2026): Swan Lake's card said "3.2 mi loop · 110 ft up" while Phil's note has NPS 300 ft
-- and AllTrails 209 ft. Cause: the climb (20261126010000_trail_info) smoothed each GPX track with an elevation median
-- over 400 m before counting rises over 3 m. On rolling ground that flattens real hills: Swan Lake's own file goes from
-- 2,065 m to 2,098 m (108 ft between its low and high point), so a loop must climb at least 108 ft, and its rollers more.
-- Seven loops came out below their own low-to-high range (impossible for a loop), e.g. Kopakonan 79 ft vs 225 ft,
-- Taggart Lake Loop 363 vs 389, Fossa Waterfall 0 vs 65.
-- Now: a 100 m median (still takes out the GPS jitter: the raw sum of rises is 384 ft on Swan Lake) and the same 3 m
-- rule. Swan Lake 109 -> 208 ft (AllTrails 209), Taggart 363 -> 426, Kopakonan 79 -> 203. Checked by a read-only query
-- against an independent Python version on every route (same numbers). The 100-point profile is left as it was.

create or replace function public.trail_climb_m(p_geom jsonb, p_win_m float8 default 100, p_thr_m float8 default 3)
returns numeric language plpgsql immutable set search_path = public as $$
declare
  c jsonb := p_geom -> 'coordinates';
  n int := coalesce(jsonb_array_length(c), 0);
  d float8[] := array[]::float8[];
  e float8[] := array[]::float8[];
  s float8[] := array[]::float8[];
  i int; lo int := 1; hi int := 1;
  la1 float8; la2 float8; ln1 float8; ln2 float8;
  base float8; up float8 := 0;
begin
  if n < 2 or jsonb_array_length(c -> 0) < 3 then return null; end if;
  for i in 1 .. n loop
    e := e || (c -> (i - 1) ->> 2)::float8;
    if i = 1 then d := d || 0::float8;
    else
      la1 := radians((c -> (i - 2) ->> 1)::float8); la2 := radians((c -> (i - 1) ->> 1)::float8);
      ln1 := radians((c -> (i - 2) ->> 0)::float8); ln2 := radians((c -> (i - 1) ->> 0)::float8);
      d := d || (d[i - 1] + 2 * 6371000 * asin(sqrt(power(sin((la2 - la1) / 2), 2) + cos(la1) * cos(la2) * power(sin((ln2 - ln1) / 2), 2))));
    end if;
  end loop;
  -- the median of every point within half the window either side, along the track
  for i in 1 .. n loop
    while d[lo] < d[i] - p_win_m / 2 loop lo := lo + 1; end loop;
    while hi < n and d[hi + 1] <= d[i] + p_win_m / 2 loop hi := hi + 1; end loop;
    s := s || (select percentile_cont(0.5) within group (order by x) from unnest(e[lo:hi]) x);
  end loop;
  -- rises of more than p_thr_m over the lowest point since the last counted rise
  base := s[1];
  for i in 1 .. n loop
    if s[i] > base + p_thr_m then up := up + (s[i] - base); base := s[i];
    elsif s[i] < base then base := s[i];
    end if;
  end loop;
  return round(up::numeric, 1);
end $$;

update public.trail_routes set climb_m = public.trail_climb_m(geom) where geom is not null and public.trail_climb_m(geom) is not null;
