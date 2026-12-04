# (a) second pass: does the camera look keep what the dawn look learned? (4 Dec 2026)

Independent check (did not read `a_camera_look_odds.md`). Investigation only: nothing committed, deployed,
applied or stored; every test build was made inside a block that ends in an exception (rolled back), on the
robot trip's replay days.

## 1. Plain words

- At about 8:50 AM T re-plans on the cameras. For the hour **8:00-8:59 AM** that new plan forgets both looks
  (the dawn one and the camera one) and goes back to the plain forecast. From 9:00 AM it uses the cameras.
- So the stop Phil is at around 8-9 AM (or just finished) gets a number from the plain forecast: on 5 of the 7
  days checked the cameras said "hidden" and the plain forecast made that stop look better than either look;
  T's card even moved its "best moment" back to 8:00 / 8:30, a time already gone (2 Dec barns, 3 Dec Cunningham).
- It barely changes what T plans next (new stops start after 8:50), but it changes the chance shown on the
  stop under way, the stop chart and the weather grid for that hour.
- Smallest fix: let the camera look count from its own hour (8:00), as Re-plan now already does: one word in
  `replay_build`. On the real trip this hour is the sunrise golden hour (sunrise 7:54 AM), so it matters there more.

## 2. Evidence

### 2.1 Where the start of re-conditioning is set (`replay_build(bigint,text,integer,timestamptz)`, the only overload; dump `scratchpad/a2/replay_build.sql`)

- Line 24: `v_after := case when p_kind in ('now','nowf','depart','departf') then interval '0' else interval '1 hour' end`.
- Lines 167-171, the look time per kind: `morning*` = `replay_look_at` (30 min before sunrise), `early*` =
  `replay_early_at` (lk 2), `midday*` = local noon (lk 1), `predawn*` = look - 90 min (lk 3), `now*` / `depart*` =
  `p_look` (now: lk 2 before 11:00 local else lk 1; depart: the nearest fitted look by time, lines 31-39).
- Lines 274-277: a slot gets the look's odds only `when ... v_m8 is not null and a.hr >= v_look + v_after`, where
  `a.hr` = the slot's hour **+ 1 h** (`slots.hr = date_trunc('hour', slot_at) + 1 hour`). Otherwise it falls through
  to the plain hidden-peak fit (`v_fit`, line ~290) / crude rule. Each build reads ONE look (its own `v_m8`,
  `v_mfit`); nothing carries the dawn look into the `early` build.
- Resulting conditioned slots (Teton Live, Nov-Dec; real trip identical, checked `replay_look_at` / `replay_early_at`
  for 30 Dec - 4 Jan: look 7:25 AM, camera look 8:50 AM MST):

| build | look (MST) | slots conditioned | slots on plain forecast odds |
|---|---|---|---|
| morning / morningf | ~7:00-7:25 | from 8:00 | before 8:00 (incl. the sunrise hour) |
| early / earlyf | 8:50 (15:50 UTC every day) | from **9:00** | **before 9:00 -> 8:00-8:59 loses the dawn odds** |
| now / nowf | the tap | from the hour holding the tap | earlier hours (begun visits) |
| depart / departf | 15 min before leaving | from the hour holding it | earlier hours |
| midday (bench only) | 12:00 | from 13:00 | - |

- The fit (`replay_fit_morning_vote`) learns only from vote hours `>= look + 1 h` (`h.hr >= l.look + interval '1 hour'`),
  so the 1-hour rule mirrors the training; the side effect is the gap above.

### 2.2 Measured: peaks-hidden chance per slot, Teton Live live builds (`replay_scores_c.h`, mean over members and stops)

Live T run `app_T` 9947 (lead 7061 on 30 Nov, 335551381 from 1 Dec). h is stored only for builds of days >= 30 Nov.
Camera vote (`replay_hidden_vote`, the 8:00 hour) in the last column.

| day | 7:15-7:45 m / e | **8:00-8:45 m / e** | 9:00+ m / e | cameras 8:00 | cameras 9-11 |
|---|---|---|---|---|---|
| 30 Nov | 0.74 / 0.74 | **0.92 / 0.74** | 0.93 / 0.95 | hidden | hidden |
| 1 Dec | 0.67 / 0.67 | **0.92 / 0.70** | 0.85 / 0.24 | clear (12 cams) | hidden |
| 2 Dec | 0.80 / 0.80 | **0.94 / 0.80** | 0.94 / 0.96 | hidden | hidden |
| 3 Dec | 0.73 / 0.73 | **0.76 / 0.76** | 0.73 / 0.94 | hidden | hidden |

m = morningf build, e = earlyf build. In e the 8:00-8:45 values equal the plain-forecast level of the hour (7:15-7:45
is plain in both). 3 Dec: the dawn look itself had no answer (no KJAC row for 6:00 MST, `station_obs_hourly`
13:00 UTC missing), so m is plain there too.

27-29 Nov (no stored h) rebuilt in a rolled-back block on the robot trip's days 310990-310992 (lead +81920 only to keep
h): 8:00-8:45 m / e = 0.80 / 0.66, 0.53 / 0.35, 0.50 / 0.33; cameras hidden all three mornings.

### 2.3 Visits under way (or just done) at the camera re-plan, published plans (`solver_runs` step morning vs early, rank 1)

| day | visit (MST) | dawn plan | camera plan | cameras |
|---|---|---|---|---|
| 26 Nov | Moulton Barn + Pink House 7:30-8:15 (done) | chance 0.80 | **0.65** | clear |
| 28 Nov | Teton Point 8:45-9:15 (under way) | best 9:00, 0.59 | **best 8:45**, 0.47 | hidden |
| 29 Nov | Shane Cabins 7:15-8:15 (done) | 0.59 | **0.67** | hidden |
| 29 Nov | Snake River Overlook 8:45-9:15 (under way) | 0.49 | **0.60** | hidden |
| 30 Nov | Snake River Overlook 7:30-8:15 (done) | best 7:45, 0.11 | best 8:00, 0.12 | hidden |
| 2 Dec | Moulton barns 8:00-12:15 (under way) | best 12:00, peaks 0.19, chance 0.23 | **best 8:00**, peaks 0.20, chance 0.30 | hidden |
| 3 Dec | Cunningham Cabin 8:30-9:15 (under way) | best 9:00, 0.29 | **best 8:30**, peaks 0.24, chance 0.26 | hidden |

A visit's number is its best moment over the whole visit (`W` = per-member max over its slots,
`solver-replay/index.ts` ~1085; `peak` ~1109; `chance` ~1430), so a plain-odds slot inside the window wins when the
camera look marks the rest down. Kept visits are rescored on the early build (`planDay(..., eSc, ..., { visits: before, atMs })`,
index.ts ~2930). `t_stop_curve` / `t_day_sky` read the shown plan's own build (`v_kinds` for step 'early' = early builds),
so the stop chart and the weather grid show the same plain 8:00-8:45 hour after 8:50 AM.

### 2.4 Score of the 8:00-8:45 slots against the cameras' 8:00 hour (7 days, 27 Nov - 3 Dec, Brier, lower = better)

| odds for 8:00-8:45 | Brier |
|---|---|
| plain forecast (today's early build) | 0.235 |
| dawn look kept (= morning build) | 0.204 |
| camera look from its own hour (fix B) | 0.072 |

Caveat: the camera look at 8:50 reads the 8:00 hour's own pictures (`t_truth(trip, date_trunc('hour', look))`), the
same pictures as the vote it is scored against, so fix B's score is partly by construction. That is still the
information T has at 8:50; it is not a forecast skill claim. 1 Dec is the one split morning (cameras clear at 8, hidden
9-11): keeping the dawn odds would have said 92% hidden for an hour the cameras saw clear.

## 3. Root cause

`replay_build` re-conditions from `v_look + v_after` with `v_after` = 1 h for every look kind except now / depart,
and each build carries only its own look. The camera look (8:50 AM) therefore starts at the 9:00 slot, and the 8:00-8:59
slots, which the dawn build had re-conditioned, fall back to the plain forecast in the build that replaces it.
(Already noted in CLAUDE.md as server finding N7-3; this confirms it with numbers.)

## 4. Smallest fix and test

**Fix B (recommended):** `v_after = 0` for `early` / `earlyf` too (line 24: add them to the list). The camera odds then
cover the slots from the hour of the camera look (8:00) on, exactly as Re-plan now already does with the same lk 2 fit.
Slots before 8:00 are unchanged (plain in every build, as today).

Alternative A (tested, not recommended): keep the dawn look's odds (lk 0 fit + dawn vote) for slots between the dawn
look + 1 h and the camera look + 1 h. Reproduces the morning numbers exactly in the gap (checked: a = m on 1 and 2 Dec),
but ignores the newer, direct evidence (1 Dec).

Tests (all rolled back, `pg_temp` copies of the live function, robot trip days, nothing stored; scripts
`/tmp/claude-0/-home-user/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/a2/` `mk.py`, `test1.sql`-`test3.sql`):
- Control rebuilds with the live function reproduce the stored Teton Live early builds slot for slot (1-3 Dec) and the
  published visit values (2 Dec barns 0.34 best 8:00 peaks 0.20; 3 Dec Cunningham 0.31 best 8:30 peaks 0.24; 29 Nov 0.52 / 0.56).
- Fix B changes ONLY the 8:00-8:45 slots; 7:xx and 9:00+ identical to the live early build on all 7 days.
- Fix B, 8:00-8:45 hidden: 27 Nov 0.83, 28 Nov 0.55, 29 Nov 0.56, 30 Nov 0.95, 1 Dec 0.27, 2 Dec 0.96, 3 Dec 0.95.
- Visits with fix B (value / best moment / peaks out): 2 Dec barns 0.26 / 12:00 / 0.16 (live 0.34 / 8:00 / 0.20);
  3 Dec Cunningham 0.15 / 9:00 / 0.06 (live 0.31 / 8:30 / 0.24); 29 Nov Snake River 0.41 / 9:00 / 0.44 (live 0.52 / 8:45 / 0.67);
  28 Nov Teton Point 0.38 / 9:00 (live 0.44 / 8:45); done visits move back to about the dawn plan's numbers.

What Phil would see change: after the 8:50 camera re-plan, the stop he is at keeps a number in line with the cameras
(lower on hidden mornings, higher on clear ones) and its "best moment" no longer jumps back to a time that has passed;
the stop chart / weather grid lose the plain-forecast step at 8:00-9:00.

Not done: running the planner on fix B. New stops after the camera look start at >= 8:50 (`start.t = max(..., atMs)`,
index.ts ~1201), so their slots are identical; the plan can only change through the same-place repeat rule (a later
visit of the same place group counts only its gain over the kept visit). None of the camera plans checked had a later
visit of an under-way visit's place, so I expect no plan change on these days (suspected, not run).

## 5. Risk, real trip

- Risk: low. One word, only `early*` builds, only the 8:00-8:59 slots, used by T for kept visits and the card numbers.
  But `replay_build` is T's build (live and bench), so it needs Phil's OK first (rule of 30 Nov). There is no free
  `lead` bit left to put it behind a switch (int; copyfix + light_tb fill the top bits); a bench A/B would need a lab
  copy of the function. Given new stops start after 8:50, a bench run should show ~identical plans.
- The fit was learned on hours >= 1 h after the look, so applying it to the look's own hour is an extrapolation (as
  Re-plan now already does); persistence is stronger closer to the look, so if anything the odds are too mild.
- Real trip 29 Dec - 4 Jan (`trip_T` config has `early` + `morning_fresh`): same times (dawn look 7:25, camera look 8:50),
  but sunrise is 7:54 AM, so the gap hour 8:00-8:59 is the sunrise golden hour: the sunrise stop's card and best moment
  will be rescored on the plain forecast at 8:50 every morning of 30 Dec - 4 Jan unless fixed.

## Proven vs suspected

- Proven: the 1-hour offset (code), the slots it leaves plain (stored builds 30 Nov - 3 Dec, rebuilds 27-29 Nov), that
  the camera plan's numbers for under-way / done visits come from those plain slots (rebuilds reproduce published
  values), and that fix B changes only those slots.
- Suspected: no change to which stops T plans (not run through the planner); the better Brier of fix B partly reflects
  that it reads the same pictures it is scored on; 7 days only, one split morning.
- Side findings (not fixed): the dawn look never touches the sunrise hour itself (7:00-7:59 plain in every build);
  on 3 Dec the dawn look had no answer (KJAC 6:00 MST report missing); the fit labels a vote hour by its start while
  the build checks the slot hour + 1 h (a 1-hour label offset between training and use, effect not measured).
