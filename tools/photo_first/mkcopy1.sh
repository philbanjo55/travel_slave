#!/bin/bash
# usage: mkcopy.sh <name> '<extra json>'  -> prints new run id. A lab copy of live run 14428 at night 1 (state of night 2: smoke test of the re-plan steps) (evening of 5 Dec), status 'stopped' so no cron touches it.
: "${Q:?set Q to a script that runs one SQL statement and prints JSON}"
SP=${SP:-.}
NAME=$1; EXTRA=${2:-'{}'}
STATE=$(jq -c '.[0].row_to_json.state' $SP/state_14428_night2.json)
SEEN=$(jq -c '{seen: .[0].row_to_json.sets.seen}' $SP/state_14428_night2.json)
CFG=$(jq -c '.[] | .row_to_json | select(.id == 14428) | .config' $SP/runs_live.json)
bash $Q "with r as (insert into replay_runs (trip_id, start_date, trip_dates, nights, night, config, status, note)
  select '7e57bed0-0000-4000-8000-000000000003', date '2026-12-04', array['2026-12-04','2026-12-05','2026-12-06','2026-12-07','2026-12-08','2026-12-09','2026-12-10']::date[], 7, 1,
    (('$CFG'::jsonb - 'publish') || '$EXTRA'::jsonb) || jsonb_build_object('publish', false, 'lane', 'lab', 'as_app', true, 'local', true, 'copy_of', 14428, 'name', '$NAME', 'lab_asof', '2026-12-05T23:59:00Z'),
    'stopped', 'photo_first test: lab copy of run 14428 at night 1 (state of night 2: smoke test of the re-plan steps)' returning id)
  insert into replay_run_state (run_id, kind, night, state, sets, status, updated_at)
  select id, 'mrmc', 1, '$STATE'::jsonb, '$SEEN'::jsonb, 'idle', now() from r returning run_id" | jq -r '.[0].run_id'
