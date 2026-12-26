#!/bin/bash
# every check of the live storm watcher; run after ANY edit to watch.py, rule.json, chase.py, ens_fetch.py or message.py. Exit 1 on any failure.
# The sets do not depend on each other, so they run side by side (at most one per processor core); each keeps its own output.
cd "$(dirname "$0")" || exit 1
export PYTHONDONTWRITEBYTECODE=1
o=$(mktemp -d); max=$(nproc 2>/dev/null || echo 2); fail=0
run() { ( eval "$2" > "$o/$1.txt" 2>&1; echo $? > "$o/$1.code" ) & while [ "$(jobs -rp | wc -l)" -ge "$max" ]; do sleep 0.2; done; }
run 1 "python3 replay_fly.py --json results/replay_fly.json"
run 2 "python3 test_watch_faults.py"
run 3 "python3 test_watch_extras.py"
run 4 "python3 test_watch_two.py"
run 5 "python3 test_message.py --dump $o/dump && python3 test_email_html.py $o/dump && python3 test_roads.py $o/dump"      # then: the email layout never changes a word; the road lines add only themselves
run 6 "python3 oracle.py"
wait
for k in 1:replay_fly.py 2:test_watch_faults.py 3:test_watch_extras.py 4:test_watch_two.py 5:test_message.py+test_email_html.py+test_roads.py 6:oracle.py; do
  n=${k%%:*}; code=$(cat "$o/$n.code" 2>/dev/null || echo 99)
  echo "== ${k#*:}: exit $code  ($(grep -c '^PASS' "$o/$n.txt") pass, $(grep -c '^FAIL' "$o/$n.txt") fail) $(grep -E '^(REPLAY|ORACLE) |messages, ' "$o/$n.txt" | tail -1)"
  grep '^FAIL' "$o/$n.txt"
  if [ "$code" != 0 ]; then fail=1; grep -q '^FAIL' "$o/$n.txt" || tail -4 "$o/$n.txt"; fi
done
rm -rf "$o"
[ $fail -eq 0 ] && echo "ALL PASS" || echo "SOMETHING FAILED"
exit $fail
