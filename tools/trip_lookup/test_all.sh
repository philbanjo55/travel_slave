#!/bin/bash
# Every check of the trip lookups (flight lists, fly dates, the lookups email). Exit 1 on any failure.
# Needs tools/yose_storm beside this folder (the fly dates come from the storm watch's own message builder).
here="$(cd "$(dirname "$0")" && pwd)"; fail=0
tmp=$(mktemp -d); cp "$here/flights_block.py" "$here/test_flights_block.sh" "$tmp/"; tar xzf "$here/flights_test_data.tgz" -C "$tmp"
out=$(cd "$tmp" && bash test_flights_block.sh 2>&1); code=$?
echo "== flights_block: exit $code ($(echo "$out" | grep -c '^PASS') pass, $(echo "$out" | grep -c '^FAIL') fail)"; echo "$out" | grep '^FAIL'; [ $code -ne 0 ] && fail=1
out=$(python3 "$here/test_lookups.py" "$tmp" 2>&1); code=$?
echo "== fly dates + lookups email: exit $code ($(echo "$out" | grep -c '^PASS') pass, $(echo "$out" | grep -c '^FAIL') fail)"; echo "$out" | grep '^FAIL'; [ $code -ne 0 ] && fail=1
rm -rf "$tmp"
[ $fail -eq 0 ] && echo "ALL PASS" || echo "SOMETHING FAILED"
exit $fail
