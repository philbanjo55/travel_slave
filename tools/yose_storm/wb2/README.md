# ECMWF 50-member ensemble for past winters, from WeatherBench 2

`wb2_fetch.py` reads the ECMWF ensemble (the TIGGE copy Google keeps in the public WeatherBench 2 bucket,
`https://storage.googleapis.com/weatherbench2/datasets/ifs_ens/`) at the 0.25 degree grid point by Yosemite Valley
(37.75 N, 119.50 W, the same point `ens_fetch.py` picks) and writes the storm-watch CSV:
`init,member,kind,hour,value` (gzip), one file per month, 00 UTC runs only, Nov-Mar only.

- `p` = precipitation in mm over the 6 hours ending at `hour`, hours 24..240 (`--p-from 6` gives 6..240)
- `t` = 850 hPa temperature in K at `hour`, 24..228 every 12 h
- `member` = ECMWF perturbed member 1..50. **There is no member 0**: the control run is not in this archive
  (the open-data files in `ecmwf/` have 0..50).

Two stores: `2018-2022` is complete; `2016-2024` has about 1 chunk in 5 missing and is used only outside
2018-2022 (`--store auto`, the default, does that). No key, no login.

## Run one month by hand

    pip install numpy numcodecs
    python3 wb2_fetch.py month 2019-02 --out out --threads 16

writes `out/2019-02.csv.gz` and `out/2019-02.report.json`. Finished runs are kept in `out/.cache/`, so a
stopped job carries on where it was (tested: killed after 3 runs, restarted, the 3 came from the cache).
If requests keep failing the month exits 2 and writes no CSV; run it again.
`python3 wb2_fetch.py run 2019-02-01` fetches one run and prints its report.

On GitHub: put this folder at `tools/yose_storm/wb2/` and `wb2-fetch.yml` at `.github/workflows/` on branch
`claude/wb2-data`; a push that changes `todo.json` starts one job per month (8 at a time) and commits the
results to `tools/yose_storm/wb2/out/`. Months already in `out/` are skipped. The manual trigger works only
if the workflow file is also on the default branch.

## How it reads so little

A chunk is one run x one lead x the whole globe x 50 members (130-300 MB). It is compressed in 512 KB blocks,
so the script asks for the block index (one small request) and then only the block holding the grid point for
each member: 2,805 requests and about 780 MB per run instead of about 10 GB.

## Gaps in the 2016-2024 store

In 18 sampled runs 79% of the 6-hour precipitation chunks were there (523 of 666). A missing one is rebuilt
from any stored sum that has it as its only unknown: the running total at both ends, running totals further
apart, or a 24-hour total minus the three known 6-hour amounts. That brought 142 of the 143 missing back
(99.8% complete); on the complete store, hiding chunks and rebuilding them gave the same values to 0.00001 mm.
A missing temperature lead (62 of 324, 19%) is left out and listed in the report; a temperature 6 hours away
was always there but is not written.

## Validation against the stored open data (`ecmwf/`)

Fair overlap: runs from 29 Feb 2024 (first day the stored files are on the 0.25 degree grid) to 31 Dec 2024.
Eight runs compared (29 Feb, 1 Mar, 22 Mar, 20 Nov, 22 Nov, 28 Nov, 12 Dec, 23 Dec 2024), members 1-50:

- Same members in the same order: for each WeatherBench member the best-fitting stored member is the same
  number, 50 of 50, in all 7 wet runs (precipitation) and all 8 runs (temperature).
- Values are close, not identical. Precipitation: mean difference 0.16 mm per 6 hours (bias -0.03 mm), 50%
  equal to the cent, 89% within 0.5 mm, 99.3% within 2 mm, largest 5.0 mm. Temperature: mean difference
  0.18 K, WeatherBench 0.14 K warmer, 96% within 0.5 K, largest 0.78 K.
- Each member's 10-day total: correlation 0.998, mean difference 2.8 mm on 93 mm, -1.1% overall
  (per run between -4% and +3%).
- Members over a threshold (10 to 127 mm, days 2-5 and the whole run): 53 of 5,600 answers differ (0.9%).
  Worst case: 29 Feb 2024, days 2-5 at 127 mm, 32 members here against 41 stored.
- The grid point is right: at the 8 neighbouring points the difference is 2.5 to 29 times larger.

Before 29 Feb 2024 the stored files are on the 0.4 degree grid (a different point): differences there are
3 times larger (0.6-0.7 mm, 0.5-0.7 K). That is the grid, not the archive.

Details: `validate_out.txt`, `validate_more.txt`, `out_validate/validation.json`.

## Limits

- 50 members, no control run; 00 UTC only in this script (12 UTC runs are in the store).
- Not byte-identical to the open data (see above): member counts near a threshold can differ by a few.
- The 2016-2024 store's temperature gaps stay gaps; its last run is 31 Dec 2024.
- About 0.8 GB of transfer per run; speed is set by the number of connections, not bandwidth.
- GitHub runner speed has not been measured; the timings are from the session container.
- TIGGE terms: research and education use, credit ECMWF.

## Files

`wb2_fetch.py` the fetcher · `wb2-fetch.yml` the workflow · `todo.json` the 38 months ·
`validate.py`, `validate_more.py` comparison with the stored files · `storms.py` storm summary ·
`timing.py` · `survey.py` what is missing in the gappy store · `test_rebuild.py`, `test_failure.py` ·
`check_yaml.py` · `out/2019-02.*` a real month (28 runs).
