#!/bin/bash
# usage: mkdraft.sh <name> '<extra json>' -> a lab copy of the week draft draft_T 14728 (made 04:23 UTC 6 Dec), status 'stopped', local only.
: "${Q:?set Q to a script that runs one SQL statement and prints JSON}"
SP=${SP:-.}
NAME=$1; EXTRA=${2:-'{}'}
CFG=$(jq -c '.[] | .row_to_json | select(.id == 14728) | .config' $SP/runs_live.json)
bash $Q "with r as (insert into replay_runs (trip_id, start_date, trip_dates, nights, night, config, status, note)
  select '7e57bed0-0000-4000-8000-000000000003', date '2026-12-06', array['2026-12-06','2026-12-07','2026-12-08','2026-12-09','2026-12-10']::date[], 5, 0,
    (('$CFG'::jsonb - 'publish') || '$EXTRA'::jsonb) || jsonb_build_object('publish', false, 'lane', 'lab', 'as_app', true, 'local', true, 'chain', false, 'chain_nights', false, 'copy_of', 14728, 'name', '$NAME', 'lab_asof', '2026-12-06T04:23:00Z'),
    'stopped', 'photo_first test: lab copy of week draft 14728' returning id)
  insert into replay_run_state (run_id, kind, night, state, sets, status, updated_at)
  select id, 'mrmc', 0, '{}'::jsonb, '{\"seen\": []}'::jsonb, 'idle', now() from r returning run_id" | jq -r '.[0].run_id'
