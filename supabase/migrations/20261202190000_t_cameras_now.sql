-- Parity Q-11 (Phil, 2 Dec 2026: fix): "Cameras now: peaks hidden / clear" on the trip page counted up to 12 cameras
-- within 50 km of the trip (solver-actions frames), a stop page the 3 nearest, and T itself votes with its own rule
-- (t_truth 'a': every voting camera within 80 km of the trip's airport with a reading that hour, plus the airport; a tie
-- = hidden; Phil's own sky report that hour above the cameras). The trip page now shows T's own vote. t_truth reads
-- webcam_frames / replay_places, which the app's key cannot read (no policy), so: a read-only display RPC giving T's
-- vote for this hour, else the hour before (this hour's pictures are taken at :37 and read a minute later), when at
-- least 2 cameras read. Display only: T, its plans and its truth are unchanged.
-- Returns t_truth's answer plus hr (the hour slot read), or null when fewer than 2 cameras read in either hour.
create or replace function public.t_cameras_now(p_trip uuid)
returns jsonb
language sql stable security definer
set search_path = public
as $$
  select x.r || jsonb_build_object('hr', x.hr)
    from (select h.hr, h.k, t_truth(p_trip, h.hr, null::double precision, null::double precision) r
            from (values (date_trunc('hour', now()), 0), (date_trunc('hour', now()) - interval '1 hour', 1)) h(hr, k)) x
   where coalesce((x.r->>'cams')::int, 0) >= 2
   order by x.k
   limit 1
$$;
grant execute on function public.t_cameras_now(uuid) to anon, authenticated;
