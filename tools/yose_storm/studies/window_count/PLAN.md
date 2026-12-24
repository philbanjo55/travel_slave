# Window count study: plan, written before any variant was run (24 Dec 2026)

Backtest only. Nothing live is touched; no file outside this folder is edited.

## Step 0 (gate)
`s0_reproduce.py` must give, with arrive.py's own `trips()` AND with this folder's harness (same trips, trip for trip):
A0 = 9 in 10, clear day 3-8 days ahead, policy `last`: 8 trips / 8 strict prizes (big sets); B = 6 in 10: 15 / 12, 9 with
the park open. If not: stop and report.

## What is reused by import (nothing re-implemented)
truth: `chase.py` via `ab.TR['strict']`, `ab.outcome`; per-version test: `ab.hit`; forecast files and scales: `arrive.load`
(= `ab.load`, `ab.SCALE`); travel timing, the busy / merge logic, grading, the stay: `arrive.simulate(policy='last')`,
`arrive.fstart`, `arrive.fdry`, `arrive.grade`, `arrive.stay`, `arrive.in_first_floor`; closures: `closures.closed`,
`closures.prize_days` logic (truth/closures.csv). Only `arrive.fires` (the trigger) is swapped.

## Finding before the runs
The stored rule does NOT count "exactly that day". `arrive.fires` calls `ab.share` with `trip=2`: a version counts if it
calls a prize day on the target day OR the day after (the live watcher's `clear_day_window`). So the brief's window (a)
IS A0 / B. The exact-day count is run as an extra variant, for reference.

## Variants (all fixed here; all reported)
Windows (days relative to the target day L, L = 3..8 days ahead): exact {L}; stored {L, L+1}; pm1 {L-1, L, L+1};
plus2 {L, L+1, L+2}; wide4 {L-1 .. L+2}; any38 = any day 3-8 ahead; any39 = any day 3-9 ahead. A window is cut at
report day 9 (the stored forecasts end there); a version is counted only if it covers every day of the window.
Shares 9, 8, 7, 6 in 10. With 5 versions arrive.fires' own mapping: 0.9 -> 5 of 5, 0.8 and 0.7 -> 4 of 5, 0.6 -> 3 of 5.
- Aimed clear day: the target day L with the highest window share; ties broken by the stored 2-day share (the day most
  versions clear on), then the earliest. Travel timing is read for that L exactly as arrive does. Stay: through L + 1,
  then arrive.stay's up to 3 more days. For any38 / any39 the share is the same for every L, so the aimed day is the L
  with the highest stored 2-day share among the L whose timing works.
- Idea 2: need 4 in and 3 in on EVERY window at 9 and 8 in 10 (not only on a "best" window: no picking on the test).
- Idea 3 on windows stored, pm1, any39: `twice` = today's run and yesterday's run both at the bar for the same calendar
  days; `twice_y6` = today at the bar, yesterday at 6 in 10; `pool` = today's and yesterday's versions counted together;
  `twice_or9` / `pool_or9` = fly if today is at 9 in 10, or if the lower bar is confirmed (so A0's trips cannot be lost).
  Yesterday's run reads the same calendar days one lead later; a day that is its day 10 is left out. With a pooled 10
  versions on the reforecast the plain share is used (9, 8, 7, 6 of 10).
- Idea 4 (`s4_refc11.py`): 11-version reforecast on Wednesdays, same per-version test and scale (0.740: same model).
- Idea 5: every variant on big (all, winters to 2021, winters from 2022) and on the 5-version reforecast.

## Reading rules
- Prize = arrive.stay's outcome 'prize' (strict). Park open = some strict prize day of the stay with the park open.
- Catch count = truth strict prize mornings (3-9 days after a usable start day) that fall inside some trip's stay.
- A difference of one or two trips between variants is not a result. Results on fewer than 10 trips are marked.
- No variant is tuned after seeing the outcome; anything added after the first look is listed as "added after".

## Added after the first look (not part of the plan above; marked as such in RESULTS.md)
- `any38m` / `any39m`: the any-day window with the target tied to the day most versions clear on. Reason: the literal
  version let the travel timing attach to a weak system two days out while the versions agreed on a different storm a
  week out (24 Feb 2024, 23 Mar 2023, 16 Jan 2018). Reported beside the literal rows.
- `s2_diag.py`: how the versions that do not call a prize split (under 5 in / clear on another day / not dry).
- `s3_confirm.py`: the kept / lost read-out of idea 3 (from the planned variants; no new variant).
- `s4_refc11.py` part D: the 5-version reforecast beside the 21-version operational forecast on the same mornings
  (Jan 2017 - Dec 2019), after A0's three storms of those winters turned out to read 4, 3 and 3 of 5 there.
- The four "new trip" lists at the end of RESULTS.md were picked after seeing the results (illustration only).
