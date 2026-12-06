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

Also done after round 1: `pbx_sleep` (switch off, round-1 code) vs `pb0_sleep` (code before the change):
`bench_diff_nights` = 84 nights, 0 changed (barns / Jenny / outings counts identical). `pb2_sleep` (round 1 +
`protect_big_days` 2, 11 weeks): barns 4 of 11, so the 2-day variant did not help either; same cause.

## Written up, not built: Jenny Lake never "fits" after 9 AM, so it is forced every day until shot

The outing-day search and the "room later" check (`fitsLater`) measure each day with `winOn` = 80% of the minutes from
the day's start to civil dusk, less 45. In late December civil dusk at Jackson is about 5:20 PM, so:

- from civil dawn (~7:15 AM): about 0.8 x 605 - 45 = 440 min, Jenny Lake (390 min) fits;
- from 9 AM (`leave_after` note): about 0.8 x 500 - 45 = 355 min, Jenny Lake fits on NO day.

The route search itself has no such cap (9:00 + 390 min ends 3:30 PM, before dark), so Jenny can still be planned.
What breaks is the room check: Jenny is an S once-only outing, so `fitsLater` keeps it on the list of outings that
must fit later, and it never can. Every candidate day without Jenny fails the check; only "outing Jenny Lake"
candidates pass. So from the first ski day T plans Jenny every day until it is got, however hopeless the forecast.
`pb0_sleep`, per week (night: J = Jenny planned, then the truth at the visit): in 6 of 12 weeks Jenny went on 3 nights
running (2024-12-13: 0.06, 0.03, 0.09; 2024-12-23: 0.06, 0.04, 0.05; 2026-01-02: 0.28, 0.08, 0.02), with 5-7
Monte Carlo candidates dropped by the room check each of those nights. Those are the full days the barns
needed.

Possible fixes (Phil's call, not built):
1. In the room check, an outing that fits on no day left is not counted (it cannot be helped by holding room), so the
   Monte Carlo chooses the day normally; the beam still plans Jenny when it fits on the clock.
2. Or measure outing days the way the route search does (start to dusk minus drive time), not 80% less 45: this is the
   proof-step `cap_frac` / `cap_minus` setting, so it would need a per-trip tune and a re-check (CLAUDE.md: 70% cost
   Jenny weeks).
3. Or, when a note shortens every day so a once-only outing fits nowhere, say so in the plan (a Tell T answer: "Jenny
   Lake needs about 6.5 h; after 9 AM no day has room") and let Phil pick the day.

## Round 2 (deployed to solver-replay-lab 1 Dec ~21:05 UTC, sha b42a545b = repo; before it the lab was ea7da4a0 = round 1)

With `protect_long_big` on, the outing-day search may also leave out any outing at its penalty (10 x (1 + tier
weight) with tier_first), so a protected GOD place outranks lower-tier outings for its last day. Off = unchanged.

| config | GOD | S | A | good | places | all-GOD weeks | barns weeks (good) | Jenny weeks (good) | TPR / Emily weeks | rule breaks |
|---|---|---|---|---|---|---|---|---|---|---|
| pb0_sleep (off) | 1.92 | 2.75 | 2.17 | 7.83 | 11.58 | 4 | 5 (4) | 12 (7) | 4 / 7 | 0 |
| pb3_sleep (on) | 2.08 | 2.67 | 2.25 | 8.00 | 12.33 | 6 | 12 (6) | 12 (5) | 4 / 6 | 0 |
| pb0_plain (off) | 2.17 | 2.75 | 2.42 | 8.92 | 13.08 | 7 | 12 (7) | 12 (6) | 6 / 7 | 0 |
| pb3_plain (on) | 2.17 | 2.50 | 2.42 | 8.92 | 13.75 | 7 | 12 (7) | 11 (4) | 11 / 11 | 0 |

`bench_ladder` per week, on minus off:
- sleep-in: GOD +0.17 +/- 0.11, S -0.08 +/- 0.15, A +0.08 +/- 0.15, good +0.17 +/- 0.11, places +0.75, all-GOD weeks
  +2, 4 weeks better / 0 worse, 15 of 84 nights changed. The barns are planned in every week.
- plain: GOD 0.00, S -0.25 +/- 0.13, C +0.25 +/- 0.13, good 0.00 +/- 0.21, places +0.67, 1 better / 3 worse, 15 of 84
  nights changed. `bench_audit`: no rule rows on either (pb3_plain: info only, a place twice a day on 6 nights).

Why plain costs S: the protection fired on night 4 of 8 plain weeks for barns that had already been visited but
MISSED earlier (walk mode: a hidden visit stays wanted). It gave the last full ski day (2 Jan) to a barns retry; those
retries gained no barns good shot (7 weeks both), and Jenny Lake's good shot was lost in 2 weeks. So the rule helps
when the barns were never planned (sleep-in) and costs when it forces a retry of a missed GOD place regardless of the
forecast.

Status 1 Dec ~21:15 UTC: paused at the owner's request to discuss the cause. Not tested: a variant that protects only a
place not yet visited this trip, and the 56 winter weeks.

## Owner's decision (1 Dec 2026, ~5 PM ET)

Phil: "GOD wins over lower ski outings", and "if a GOD tier was visited and missed, that GOD should take priority over
an S tier that was not visited". So round 2 (retries of a missed GOD place included) is the wanted behaviour; the
"not yet visited" variant is not built.

## 56 winter weeks (queued 1 Dec ~22:10 UTC, lab code b42a545b, today's live config, `split_mc` false, bench kit)

`pw0_plain` (off) vs `pw1_plain` (on); `pw0_sleep` (off, 9 AM leave-after) vs `pw1_sleep` (on). 2 pilot weeks each,
then the gate releases the rest (6 runs at a time). Read with
`bench_board(array['pw0_plain','pw1_plain','pw0_sleep','pw1_sleep'])`, `bench_ladder('pw0_plain','pw1_plain')`,
`bench_ladder('pw0_sleep','pw1_sleep')`, `bench_audit('pw1_plain')`, `bench_audit('pw1_sleep')`, and the barns /
outings count script (scratchpad `barns.sh`, query below).

### Results (1 Dec 2026, 23:10 UTC; 56 of 56 weeks each, 0 rule breaks in every run)

Good shots a week by rating (`bench_board`):

| run | GOD | S | A | B | C | good shots | places | all-GOD weeks |
|---|---|---|---|---|---|---|---|---|
| pw0_plain (off) | 2.55 | 3.00 | 2.93 | 0.39 | 1.55 | 10.43 | 14.05 | 40 |
| pw1_plain (on)  | 2.55 | 2.91 | 3.00 | 0.41 | 1.73 | 10.61 | 14.32 | 40 |
| pw0_sleep (off) | 2.23 | 2.95 | 2.48 | 0.13 | 1.21 | 9.00 | 12.25 | 22 |
| pw1_sleep (on)  | 2.32 | 2.91 | 2.50 | 0.09 | 1.18 | 9.00 | 12.68 | 27 |

Paired change on -> off (`bench_ladder`, per week):
- Leave after 9 AM: GOD +0.09 +/- 0.04, S -0.04 +/- 0.05, good shots 0.00 +/- 0.07, all-GOD weeks 22 -> 27, 12 weeks better / 3 worse, 66 of 392 nights differ.
- Normal start: GOD 0.00, S -0.09 +/- 0.05, A +0.07, C +0.18 +/- 0.06, good shots +0.18 +/- 0.09, 5 better / 6 worse, 45 nights differ.

Weeks with each place planned (good shot):
- Moulton barns: sleep-in 33 (22) -> 56 (27); normal start 56 (40) both.
- Jenny Lake: sleep-in 56 (42) -> 56 (37); normal start 56 (34) -> 48 (29).

Why Jenny Lake drops 8 weeks with a normal start: in each of those weeks the barns were missed (peaks hidden) on the
first nights, and on night 4 (Jenny Lake's last ski day) the rule puts the missed barns back on that day with a short
outing, so Jenny Lake goes unplanned. This is the owner's rule ("a missed GOD comes before a lower place not yet
visited"; Jenny Lake is A). On those 8 nights the barns came out good once (2025-12-09, 0.76) and Jenny Lake would
have been good twice (2025-01-02 0.69, 2025-12-09 0.78); the other days were grey for both.
