# Moulton barns with a 9 AM start: protect_long_big (lab only), 1 Dec 2026

Switch (solver-replay-lab run config): `protect_long_big: true` (+ `protect_big_days`, default 1). A long GOD / S place
(>= 90 min, not once-only) whose remaining days that can hold it (winOn) are down to `protect_big_days` joins the
protected outings (outing-day search + fitsLater); not offered as an extra outing candidate; `stats.protect_big` lists
it per night. Off = same code path (protBig empty, longs unchanged, no stats key). Live `solver-replay` untouched.

Baselines on the current live config, lab code before the change (12 edge weeks, split_mc false):

| config | GOD | S | A | good | places | all-GOD weeks | barns weeks (good) | Jenny weeks | rule breaks |
|---|---|---|---|---|---|---|---|---|---|
| pb0_plain | 2.17 | 2.75 | 2.42 | 8.92 | 13.08 | 7 | 12 (7) | 12 | 0 |
| pb0_sleep (leave after 9) | 1.92 | 2.75 | 2.17 | 7.83 | 11.58 | 4 | 5 (4) | 12 | 0 |

Queued 1 Dec ~20:57 UTC on the new lab code (sha ea7da4a0): `pb1_sleep` (on), `pb1_plain` (on), `pbx_sleep`
(off, identity check vs pb0_sleep), `pb2_sleep` (on, protect_big_days 2). Results: pending.
Read with `bench_board`, `bench_ladder('pb0_sleep','pb1_sleep')`, `bench_diff_nights('pb0_sleep','pbx_sleep')`,
`bench_audit('pb1_sleep')`.
