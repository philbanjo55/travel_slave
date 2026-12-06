# Photo first, sunrise start, and the Monte Carlo double count (6 Dec 2026)

Lab lane only (`supabase/functions/solver-replay-lab`, branch `claude/photo-first`). Nothing here is deployed,
nothing in live T (`solver-replay`, `planner_t_trips`, live runs) was changed. Scripts and fixtures:
`tools/photo_first/` (set `Q` to a one-statement SQL runner; the planner runs locally,
`deno run -A --no-lock --node-modules-dir=none supabase/functions/solver-replay-lab/index.ts`).

## The plan Phil saw

Teton Live, evening plan for Sun 6 Dec (run 14428, made 03:45 UTC): Emily's Pond Levee (C) 6:45-9:45 AM (sunrise
7:41), North of Kelly 10:15, North of Kelly again 12:45, Teton Point 1:45, Cunningham 3:30, Glacier View 4:45.
Week draft 14728: Taggart & Bradley Mon, Moulton barns Tue, Swan Lake Wed, Jenny Lake in no day.

## Reproduction

A lab copy of run 14428's state at night 2 (`mkcopy.sh`, builds pinned with lab config `lab_asof`, inputs as they
were with `lab_set`: Jenny Lake 390 min, Snake River Overlook not yet marked) and of the week draft (`mkdraft.sh`).
With every new switch off the new code gives the live record exactly: same six visits, same seven candidates with
the same scores to three decimals, same pick, same polish gain (hash of visits + candidates + polish: live =
lab), and the five-day draft equals draft 14728 visit for visit (hash equal). Checked again on the final code.

## Causes

(a) + (c) **Double count in the Monte Carlo's later days.** The stand-in that fills the later days works out each
option's gain before it fills a day and never looks again, so every stop entry of one place is credited in full
(Snake River Overlook has 4 rated entries, Glacier View 4, Teton Point 3). The record shows GOD value 52.9 for the
Emily's Pond day and 45.4 for another: the three GOD places can give 30 at most. A day that visits the GOD places
tomorrow gets them once (27.9 for "no outing"); a day that skips them gets them several times later. The tier
ladder compares GOD value first, so Emily's Pond (52.9) beat Jenny Lake (36.5 GOD, the highest S value, 32.8).
With only that fixed (`mc_dedupe`), GOD is 25.7-26.0 for all seven candidates and Jenny Lake wins on S
(17.5 vs 13.3): no Emily's Pond. The same code is in live `solver-replay`, so every bench result so far ran with it.

(b) **The barns are nobody's job until their last day.** They are not once-only, so they are not in the outing-day
search; `protect_long_big` adds them only when ONE day is left that can hold them (in draft 14728 that happens on
the night that plans Tue 8 Dec, the record's only `protect_big` entry). Before that no candidate contains them,
and the polish's shortlist (7 slots, ranked by unweighted value) on 6 Dec was: Teton Point, Emily's Pond, Jenny
Lake, North of Kelly, North of Kelly, Cunningham, Glacier View. No barns, no Snake River.

(c) Jenny Lake lost Sunday to (a); Monday then went to Taggart & Bradley and Tuesday to the barns' last day.

(d) **Before sunrise.** Config `dawn_before_min: 25` opens the day for every free stop 25 min before civil dawn
(6:45 AM), and a visit is worth its best moment over the whole stay, so a 170-min outing starting an hour before
sunrise loses nothing.

(e) **North of Kelly twice.** The shortlist above holds both stop entries of North of Kelly and no GOD place, so
the exact search filled the day from what it had (the second visit counts only its improvement, and waits).

## Switches (all off by default; off = identical plans, proven above)

- `mc_dedupe`: the stand-in takes a place's gain when it is placed, so a place counts once.
- `sunrise_start` (+ `sunrise_early_min`): no free stop starts before sunrise, except a GOD / S photo place (not a
  once-only outing), which keeps today's early window; a visit's value counts only moments from its earliest
  allowed start. Bookings, begun visits and places a note gives a time keep theirs.
- `photo_first` (needs `tier_first`; includes `mc_dedupe`; `photo_min` 0.5, `photo_hopeless` 0.25,
  `photo_polish_cands`, `photo_fill_tol` 0.25, `photo_strict` off): see the comment in `index.ts`. In short: long
  GOD / S photo places are in the outing-day search from the start with tier-weighted gains and lowest tier left
  out first (B before C); on a good photo day lower outings are neither required, nor candidates, nor free
  choices, and join only by the fill step in free daylight; candidates are polished before they are compared; the
  stand-in gives a long place one later day; the shortlist is ranked by tier x what is still to gain, one entry
  a place; the margin at A / B / C is 15% of one shot. A re-plan judges the day again on its own look.

## 6 Dec with the switches (Jenny Lake at today's 300 min)

| | Sunday 6 Dec | rest of the week (draft) |
|---|---|---|
| off (300 min) | Jenny Lake 8:15, North of Kelly, Cunningham, Teton Point, Glacier View | Taggart Mon, barns Tue 9:45, Teton Park Road Wed; Swan Lake and Emily's Pond in no day |
| `photo_first` + `sunrise_start` | Shane Cabins 7:15, Jenny Lake 8:45-1:45, Glacier View 2:00, Teton Point 2:45, Snake River 3:30, Cunningham 4:30 | barns Mon 12:45, Swan + Teton Park Road + Emily's Pond Tue, Taggart & Bradley (B) in no day |
| + `photo_strict` | Shane Cabins 7:15, barns 9:00-1:05, Teton Point 1:30, Snake River 2:15, Cunningham 3:30, Glacier View 4:45 | Jenny Lake Mon 12:00, Teton Park Road + Swan Tue, Emily's Pond Wed, Taggart & Bradley in no day |

Without `photo_strict` the ladder calls barns-Sunday and barns-Monday a tie on GOD (26.879 vs 26.874: every
forecast version has a clear moment at the barns on both days) and Jenny Lake on Sunday wins on S (18.0 vs 17.3).
Which of the two Phil wants is his call. In both the draft assumes Sunday's shots were got.

Also run: the 5 Dec night through its dawn and camera re-plans, split and unsplit, off and on: no error, split =
unsplit; with the switches the night plan no longer has North of Kelly twice 3 h apart.

## Not done / not proven

- **No bench.** `bench_start('pfb0_off' / 'pfb1_on', ...)` on the 12 edge weeks was queued and never started: the
  scheduler pauses the bench while the database is over 2 GB (2,185 MB on 6 Dec). The 24 runs are `stopped`. So
  there are no board / ladder / audit numbers, and none of the day-sense counts (before-sunrise starts, barns on
  hopeless days, long waits, B/C outings on clear days) for the switches. To run: free space or get Phil's OK, set
  the runs back to `queued` (6 pilots) / `held`, start `tools/bench_local/worker.ts` with `SERVE_FN=solver-replay-lab`.
- The walk / bench path, Tell T notes, windows, `missed_first`, `clear_hold`, `week_exact` with the new switches:
  type-checked only.
- Edge CPU: each candidate is now polished (an exact search) before scoring; not measured against the 2 s limit.
- Not covered by these switches: mid-day waits of 60+ min as such, stops ending after sunset (dusk rule, Phil's
  2 Dec choice), forecasts 4-6 days out reading rosier than day-ahead (build odds, not this function).
- The lab copy lacks live's pending-aside fix (748cdcc) and `early_rest`; port before any lab deploy that follows T.
