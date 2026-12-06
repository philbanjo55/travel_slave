#!/bin/bash
# usage: step.sh <run_id> [max steps]  -> POSTs the run to the LOCAL lab planner until its night plan is saved (stage night) or the night moves on. Lab runs only.
: "${Q:?set Q to a script that runs one SQL statement and prints JSON}"
RUN=$1; MAX=${2:-12}
LANE=$(bash $Q "select config ->> 'lane' lane, config ->> 'publish' pub from replay_runs where id = $RUN" | jq -r '.[0] | .lane + "/" + (.pub // "null")')
if [ "$LANE" != "lab/false" ]; then echo "refusing: run $RUN is $LANE"; exit 1; fi
for i in $(seq 1 $MAX); do
  OUT=$(curl -s -m 300 -X POST http://127.0.0.1:8000/ -H 'Content-Type: application/json' -d "{\"run_id\": $RUN, \"kind\": \"mrmc\"}")
  ST=$(bash $Q "select s.night, s.status, s.note, s.sets -> 'pending' ->> 'stage' stage, (select night from replay_runs where id = $RUN) rn from replay_run_state s where run_id = $RUN" | jq -c '.[0]')
  echo "step $i: $(echo $OUT | cut -c1-200) | $ST"
  STAGE=$(echo $ST | jq -r '.stage'); STATUS=$(echo $ST | jq -r '.status'); NIGHT=$(echo $ST | jq -r '.night'); RN=$(echo $ST | jq -r '.rn')
  if [ "$STATUS" = "error" ]; then exit 2; fi
  if [ "$STAGE" = "night" ] && [ "${STOP_AT:-night}" = "night" ]; then exit 0; fi
  if [ "$NIGHT" != "$RN" ]; then exit 0; fi
done
