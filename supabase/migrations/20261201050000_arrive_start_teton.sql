-- Arrival day drives start at the airport (Phil, 30 Nov 2026: "Ok, test, prove"). Run config arrive_start: a day that
-- opens with a booked arrival that has a pin (JAC - Arrive + Rental) starts its route there, not at the motel.
-- Proof on the test lane (arr_edge vs g2_plain, 4 past weeks, 28 nights): day 1's first drive 9-15 min shorter, the first
-- stop 15 min earlier in 2 weeks, same stops and points; 1 later night differs (a grey flight day, knock-on).
-- On for the three Teton trips and their running live T runs. Undo: config - 'arrive_start'.
update planner_t_trips set config = config || '{"arrive_start": true}'::jsonb
 where trip_id in ('5e247891-d800-4d07-b5e0-8ad748ae2754', '7e57bed0-0000-4000-8000-000000000003', '7e57bed0-0000-4000-8000-000000000004');
update replay_runs set config = config || '{"arrive_start": true}'::jsonb, updated_at = now()
 where trip_id in ('5e247891-d800-4d07-b5e0-8ad748ae2754', '7e57bed0-0000-4000-8000-000000000003', '7e57bed0-0000-4000-8000-000000000004')
   and status in ('queued', 'running') and coalesce((config ->> 'live')::boolean, false)
   and config ->> 'lane' is null and coalesce((config ->> 'publish')::boolean, false);
