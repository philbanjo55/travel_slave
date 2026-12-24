#!/bin/bash
# every check of the live storm watcher; run after ANY edit to watch.py, rule.json, chase.py or ens_fetch.py. Exit 1 on any failure.
cd "$(dirname "$0")" || exit 1
export PYTHONDONTWRITEBYTECODE=1
fail=0
for t in "replay_fly.py --json results/replay_fly.json" test_watch_faults.py test_watch_extras.py test_watch_two.py test_message.py oracle.py; do
  out=$(python3 $t 2>&1); code=$?
  echo "== $t: exit $code  ($(echo "$out" | grep -c '^PASS') pass, $(echo "$out" | grep -c '^FAIL') fail) $(echo "$out" | grep -E '^(REPLAY|ORACLE) ' | tail -1)"
  echo "$out" | grep '^FAIL'
  [ $code -ne 0 ] && fail=1
done
[ $fail -eq 0 ] && echo "ALL PASS" || echo "SOMETHING FAILED"
exit $fail
