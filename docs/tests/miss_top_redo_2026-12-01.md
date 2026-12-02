# Redo of the miss-a-top-stop test (1 Dec 2026)

Open-list item 6 (tracker `teton-miss-top-redo`; Phil, 1 Dec ~7 PM ET: "Yes start it"). The first try (gauntlet `g2`, `miss_one`, 30 Nov) was void: its miss was picked by a hash of the week, fell on hidden days or the last days, and the miss night stored no truth.

## Set-up
- Lab run config `miss_good` (solver-replay-lab sha 3ab9e439): in each walked week, the FIRST visit T plans to a GOD / S place that the truth says was a good shot (>= 0.6), on a night with 2+ trip days after it, is missed: not shot, not seen, not ticked (Missed it). `stats.miss_good` {name, truth, date, night}; `sets.miss_done` so it happens once a week.
- Bench `miss_good1`: 56 winter weeks, live config BN (with `protect_long_big`), `split_mc` false, base `pw1_plain` (same config, no miss).

## Result (56 of 56 weeks done, 0 rule breaks, 2 info lines)
- A miss happened in 50 weeks (the other 6 had no good GOD / S visit with 2+ days left).
- Missed places: Snake River Overlook 17, Glacier View 13, Cunningham Cabin 9, Moulton barns 4, Teton Point 3, Jenny Lake 2, Shane Cabins 2.
- **T planned the missed place again in 49 of 50 weeks**: the very next day in 46, 2 / 4 / 5 days later once each.
- **The retry was a good shot in 44 of 50** (the other 5 retries met grey weather: truth 0.06-0.49).
- The one week with no retry: 2025-12-21, Jenny Lake missed on Tue (night 2). Wed (clear) went to Blacktail / Teton Point / Cunningham / Shane, Thu to Emily's Pond + the Moulton barns (GOD, protected on its last day), Fri was the ski-return day; so the missed Jenny Lake lost its last ski days to a GOD place and a C outing.
- Cost against the same weeks without a miss (`bench_ladder('pw1_plain','miss_good1')`): GOD -0.66, S -0.57, A -0.48 good shots a week, all-GOD weeks -22: mostly the missed shot itself, plus what the retry pushed out (224 of 392 nights differ). Not a planner score: the miss is forced.

## missed_first (Phil, 1 Dec ~9 PM ET: "Go.") — tested, does not help

Lab run config `missed_first` (+ `missed_min` 0.3; branch `claude/missed-s-first` 3b65535, lab deployed): a visited-and-missed GOD / S place of 90+ min gets a fair day ahead of lower-tier outings (outing-day search + Monte Carlo filter); off = identical (60,000 random cases in `tools/missed_first/outing_search_test.ts`).

Why Jenny Lake lost in week 2025-12-21 (helper's read): (1) the outing-day search never gave it a day (a lower outing earlier in the list always found room, so the tier leave-out cost never applied); (2) the Monte Carlo ladder chose Emily's Pond + the Moulton barns, by GOD-first (the barns, GOD, never visited, can't share a day with Jenny Lake); (3) the next morning's camera re-plan dropped the barns for roadside places and kept Emily's Pond.

56 winter weeks each, 0 rule breaks:
- With the planted miss (`mfirst_miss` vs `miss_good1`): missed place planned again 49 -> 45 of 50 weeks, good shot on the retry 44 -> 40; GOD -0.13 +/- 0.05 a week, all-GOD weeks 18 -> 13, A +0.21. The 5 weeks with no retry: Jenny Lake 2025-12-21 (still) and four Moulton barns misses on night 4 that were never planned again.
- Normal weeks (`mfirst_plain` vs `pw1_plain`): GOD -0.04 +/- 0.03, A +0.07, good shots +0.09, all-GOD weeks 40 -> 38.
- Verdict: worse on the GOD scoreboard, does not fix the one week. Not for T. Open ideas (not built): the camera / dawn re-plans keep the GOD place a night pick was made for; let the outing search leave out a lower outing that sits earlier in its list.
