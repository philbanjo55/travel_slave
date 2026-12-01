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
(off, identity check vs pb0_sleep), `pb2_sleep` (on, protect_big_days 2).
Read with `bench_board`, `bench_ladder('pb0_sleep','pb1_sleep')`, `bench_diff_nights('pb0_sleep','pbx_sleep')`,
`bench_audit('pb1_sleep')`.

## First result (1 Dec ~21:25 UTC): the switch as built does NOT fix it

| config | GOD | S | A | good | places | all-GOD weeks | barns weeks (good) | Jenny weeks (good) | TPR / Emily weeks | rule breaks |
|---|---|---|---|---|---|---|---|---|---|---|
| pb0_sleep (off) | 1.92 | 2.75 | 2.17 | 7.83 | 11.58 | 4 | 5 (4) | 12 (7) | 4 / 7 | 0 |
| pb1_sleep (on) | 1.92 | 2.58 | 2.33 | 8.08 | 12.58 | 4 | 5 (4) | 12 (5) | 11 / 12 | 0 |

`bench_ladder('pb0_sleep','pb1_sleep')`: GOD 0.00, S -0.17 +/- 0.11, A +0.17 +/- 0.11, C +0.25 +/- 0.13, good +0.25 +/- 0.18,
1 week better / 2 worse, 16 of 84 nights changed. pb1_plain (11 of 12 weeks done at the time): barns 11 of 11.

Why: on night 4 of all 11 weeks where it fired, `stats.protect_big` shows the barns protected but given NO day
(`day: null`). The outing-day search (`dfs`) only leaves a place out when no day has room for it; it never leaves a
lower-tier outing out to make room. On the barns' last full day Teton Park Road (A, 165 min) + Emily's Pond (C, 170)
fill the day, so the barns (245) are the one left out despite the higher tier penalty, and the fallback plan takes
TPR + Emily. Side effect: TPR / Emily now get planned in 11-12 weeks (they were pulled into the protected search).

Next fix (not built): with the switch on, let the search also try leaving out any outing (penalty 10 x (1 + tier
weight) with tier_first), so a GOD place outranks a lower-tier outing for its last day; rerun pb1_sleep / pb1_plain.
