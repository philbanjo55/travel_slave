#!/bin/bash
# usage: stepall.sh <run_id> [max] -> POST a LAB run to the local planner until every night is planned
: "${Q:?set Q to a script that runs one SQL statement and prints JSON}"
RUN=$1; MAX=${2:-60}
LANE=$(bash $Q "select config ->> 'lane' lane, config ->> 'publish' pub from replay_runs where id = $RUN" | jq -r '.[0] | .lane + "/" + (.pub // "null")')
if [ "$LANE" != "lab/false" ]; then echo "refusing: run $RUN is $LANE"; exit 1; fi
for i in $(seq 1 $MAX); do
  OUT=$(curl -s -m 300 -X POST http://127.0.0.1:8000/ -H 'Content-Type: application/json' -d "{\"run_id\": $RUN, \"kind\": \"mrmc\"}")
  ST=$(bash $Q "select s.night, s.status, s.note, (select nights from replay_runs where id = $RUN) nn from replay_run_state s where run_id = $RUN" | jq -c '.[0]')
  echo "step $i: $(echo $OUT | cut -c1-120) | $ST"
  if [ "$(echo $ST | jq -r '.status')" = "error" ]; then exit 2; fi
  if [ "$(echo $ST | jq -r '.night')" -ge "$(echo $ST | jq -r '.nn')" ]; then exit 0; fi
  # the scheduler's part between nights (lab run, status 'stopped', so the cron never touches it): move the run on to the state's night
  bash $Q "update replay_runs r set night = s.night, updated_at = now() from replay_run_state s where r.id = $RUN and s.run_id = r.id and s.night > r.night and r.config ->> 'lane' = 'lab' returning r.night" > /dev/null
done
