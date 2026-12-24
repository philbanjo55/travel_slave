#!/bin/bash
# Every result of this study. Run from this folder: PYTHONDONTWRITEBYTECODE=1 bash run_all.sh
# Needs ./wb2data (git archive origin/claude/wb2-data tools/yose_storm/wb2 | tar -x -C wb2data) and, for the
# 2016-2017 and Jan-Mar 2023 months, ./tfill (python3 tfill_fetch.py --threads 48).
set -e
export PYTHONDONTWRITEBYTECODE=1
python3 s0_reproduce.py > out_s0_reproduce.txt
python3 s1_check.py > out_s1_check.txt
python3 s1_load.py > out_s1_load.txt
python3 s2_analysis.py --tag main > out_s2_main.txt
python3 s2_analysis.py --tag sens_as_fetched_no_temperature_fill --no-tfill --brief > out_s2_sens.txt
python3 s2_analysis.py --tag sens_remaining_temperature_gaps_filled_from_12h_away --fill12 --brief >> out_s2_sens.txt
python3 s2_analysis.py --tag sens_stored_runs_without_the_control_member --drop-control --brief >> out_s2_sens.txt
python3 s2_analysis.py --tag sens_wb2_cut_at_hour_234_like_the_stored_files --cut234 --brief >> out_s2_sens.txt
for s in 0.725 0.791 0.857 1.0; do
  python3 s2_analysis.py --tag sens_scale_$s --scale $s --brief >> out_s2_sens.txt
done
python3 s3_diag.py > out_s3_diag.txt
python3 s9_report.py
