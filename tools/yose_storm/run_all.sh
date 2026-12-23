#!/bin/bash
# Every result of the storm-chase test, into results/*.json and results/*.txt. Run from tools/yose_storm.
set -e
mkdir -p results
python3 storm_shape.py > results/storm_shape.txt
python3 tune.py reforecast --json results/tune_reforecast.json > results/tune_reforecast.txt
python3 tune.py gefs --json results/tune_gefs.json > results/tune_gefs.txt
for w in train test all; do
  python3 exam.py reforecast $w --json results/exam_reforecast_$w.json > results/exam_reforecast_$w.txt
  python3 exam.py gefs $w --json results/exam_gefs_$w.json > results/exam_gefs_$w.txt
  python3 policy.py reforecast $w --json results/policy_reforecast_$w.json > results/policy_reforecast_$w.txt
  python3 policy.py gefs $w --json results/policy_gefs_$w.json > results/policy_gefs_$w.txt
done
python3 exam.py ecmwf all --json results/exam_ecmwf_all.json > results/exam_ecmwf_all.txt
python3 exam.py both all --json results/exam_both_all.json > results/exam_both_all.txt
python3 policy.py ecmwf all --json results/policy_ecmwf_all.json > results/policy_ecmwf_all.txt
python3 policy.py both all --json results/policy_both_all.json > results/policy_both_all.txt
python3 reliab.py --json results/reliab.json > results/reliab.txt
TRIP=3 python3 policy.py reforecast all --json results/policy_reforecast_all_trip3.json > results/policy_reforecast_all_trip3.txt
TRIP=3 python3 policy.py gefs all --json results/policy_gefs_all_trip3.json > results/policy_gefs_all_trip3.txt
echo done
