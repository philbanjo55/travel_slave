# Streak look (band below the tops), lab only, 17 Dec 2026

Third camera-look state for T: peaks out, but a cloud band lies across the slopes below the summits (m8 = 2).
Nothing in live T changed. Phil's OK needed before any of it goes into T.

## Built
- `webcam_frames.band_below_tops`, `webcam_history_labels.band_below_tops` (boolean, null = not read). Backfilled once
  from the existing notes, text only (edge function `band-read`, Opus 5.5 effort low, structured output, deleted after
  the run): frames 2,429 read / 202 band, history 2,197 / 37 band, $2.28 (fn 'band-read' in claude_usage).
- `replay_band_count(trip, hour)` / `replay_band_rule`: band = 2+ voting cameras say band, or 1 when only 2-3 cameras
  are read (past winters have 3 history cameras).
- `replay_fit_band(k 20)` -> `replay_band_lift` (pooled, leave one season out, band rate shrunk toward the clear-look
  rate by 20 days; delta on log-odds: 2023 0.00, 2024 0.21, 2025 0.17, 2026 0.29) and `replay_band_looks`.
  The morning counts / fit tables are untouched (md5 identical before / after).
- `replay_build`: lead with both retired bits slay + svis (+491520) = streak look; m8 2 odds per model =
  expit(logit(m8 0 odds) + delta). `replay_ofl_lead`: run config `streak_look` adds it. solver-replay-lab: `STK` in SUN
  (deployed, sha = repo). Live solver-replay, planner_t_trips and live runs untouched.
- webcam-archive prompt + schema field `band_below_tops`: written on this branch, NOT deployed.

## Identity proofs
- Rolled-back builds old vs new replay_build: Teton Live earlyf / morningf / nowf / forecast / departf / truth, robot
  trip earlyf / nowf, bench earlyf / forecast: all identical.
- replay_ofl_lead + replay_live_lead_base over 19,947 configs: md5 identical. planner_t_trips md5 identical.
- replay_hidden_counts / hidden_fit / morning_counts / morning_fit md5 identical.
- Bench: on-arm builds equal off-arm builds except earlyf on the 4 band days (2025-01-18, 2026-01-10, 2026-11-25/26).

## Tests
- Band-day builds (10 trip-days, earlyf + nowf at 3 hours): switch fired in 15 of 40 (never at the early look on
  Teton Live: bands come at 9-12). Brier on later hours, fired builds: camera majority 0.163 -> 0.157, valley cameras
  0.194 -> 0.184; p hidden +1 to 3 points.
- Bench, 9 weeks holding a band-look day (set `streak9`), `stk9_on` vs `stk9_off`: GOD 0, S 0, A +0.11, good +0.22
  +/- 0.15, 2 better / 0 worse, 22 of 63 nights changed (noise: some changed nights fall before any band day; off vs
  ofl05 differs on 17 of 63). The other 67 weeks of winter + oct + nov have no band look: identical by construction.
- bench_audit stk9_on: no rule break. Gauntlet `stk_*` (24 scenarios x 3 edge band weeks): 0 rule breaks, 0 notes
  broken, 0 no-route; vs oc5_*: GOD 0 in all, good +0.07 average (12 better / 11 worse).
