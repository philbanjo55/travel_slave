#!/bin/bash
# reruns the whole study (about 4 minutes, 4 cores). Reads ../ecr_data (new forecasts) and ./proj (a copy of tools/yose_storm from origin/claude/yose-storm)
set -e
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1 ARRIVE_CACHE="$PWD/cache/arrive"; mkdir -p cache/arrive
python3 -I parse.py
python3 proj/tools/yose_storm/arrive.py main > out_s0_main.txt; python3 proj/tools/yose_storm/arrive.py grid > out_s0_grid.txt
diff <(grep "  last" out_s0_grid.txt) <(grep "  last" proj/tools/yose_storm/results/arrive_grid.txt) && echo "step 0 reproduced"
python3 inv.py > out_inv.txt; python3 s1_explore.py > out_s1_explore.txt 2>/dev/null; python3 s1_explore2.py > out_s1_explore2.txt
python3 s1_scale.py > out_s1_scale.txt; python3 s2_main.py > out_s2_main.txt; python3 s3_agree.py > out_s3_agree.txt
python3 s4_sens.py > out_s4_sens.txt; python3 s5_sampling.py > out_s5_sampling.txt; python3 s6_extra.py > out_s6_extra.txt
python3 s9_report.py > /dev/null; echo done
