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
# the email layout must never change a word of the message
d=$(mktemp -d); python3 test_message.py --dump "$d" >/dev/null 2>&1; out=$(python3 test_email_html.py "$d" 2>&1); code=$?; rm -rf "$d"
echo "== test_email_html.py: exit $code  ($(echo "$out" | tail -1))"; echo "$out" | grep '^FAIL'
[ $code -ne 0 ] && fail=1
[ $fail -eq 0 ] && echo "ALL PASS" || echo "SOMETHING FAILED"
exit $fail
