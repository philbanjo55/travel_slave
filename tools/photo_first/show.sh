#!/bin/bash
# usage: show.sh <run_id>  -> the pending night plan (local times) and the Monte Carlo candidates
: "${Q:?set Q to a script that runs one SQL statement and prints JSON}"
RUN=$1
bash $Q "select s.sets -> 'pending' p from replay_run_state s where run_id = $RUN" > ${SP:-.}/pend_$RUN.json
bash $Q "select to_char(to_timestamp((v ->> 'startMs')::bigint / 1000) at time zone 'America/Denver', 'Dy HH24:MI') at, st.name, ss.tier, st.duration_minutes dur, v ->> 'drive' drive from replay_run_state s cross join jsonb_array_elements(s.sets -> 'pending' -> 'visits') with ordinality x(v, o) join stops st on st.id = (v ->> 'id')::uuid left join solver_stop_settings ss on ss.stop_id = st.id where s.run_id = $RUN order by o" | jq -r '.[] | [.at, .name, .tier, .dur, .drive] | map(tostring) | @tsv'
jq -r '.[0].p | "chose: \(.mc.chose)  dropped: \(.mc.dropped)  polish: \(.pol)  pf: \(.pf)", (.mc.cands[] | "  \(.tag)\tj=\(.j)\tlv=\(.lv)\t\(.stops | join(" | "))")' ${SP:-.}/pend_$RUN.json
