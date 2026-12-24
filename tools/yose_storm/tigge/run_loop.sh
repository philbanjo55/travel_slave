#!/bin/bash
# Keep the fetch moving: every 5 minutes collect what finished and submit what the queue cap (2) allows.
# Stops by itself when all 35 months are written or after the given hours (default 24). A request that failed 3 times is left alone
# (see `status`); months are held back until the one-day test, if there is one, has been written with every row.
# Usage: nohup ./run_loop.sh 48 > run_loop.log 2>&1 &
cd "$(dirname "$0")"
end=$((SECONDS + ${1:-24} * 3600))
while [ $SECONDS -lt $end ]; do
  echo "== $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  python3 tigge_fetch.py collect | tail -1
  python3 tigge_fetch.py submit | grep -v 'queue:'
  python3 - <<'P' && { echo ALL DONE; break; }
import json, sys
st = json.load(open('state.json'))
ms = [k for k in st['months'] if not k.startswith('test_')]
sys.exit(0 if ms and all(st['months'][k].get('done') for k in ms) else 1)
P
  sleep ${LOOP_SLEEP:-300}
done
