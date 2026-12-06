# (a) N7-3: the camera-look build forgets the dawn look for the 8 AM hour

Investigation only, 4 Dec 2026. Nothing committed, applied or deployed. The only writes were two
rebuild tests on the robot trip's replay days, each rolled back, with test functions that existed only
for that session (`pg_temp`). After the tests: 0 new builds, 0 functions left behind.

## 1. Plain-words summary

- **What Phil sees:** at ~8:56 AM Jackson time T re-plans with the cameras. After that, any stop
  running during the 8 AM hour shows a *higher* chance than before, even when every camera says the
  peaks are hidden. Example from 2 Dec: Cunningham at 8:40 went from 6% to 20%, while all cameras read
  hidden.
- **Why:** the dawn look (~7:05) adjusts the odds from 8:00 onwards. The camera look (8:50) throws
  that away and adjusts only from 9:00. So for 8:00 to 8:45 the camera plan falls back to the raw
  forecast. Neither look's information is used for that hour.
- **Fix:** let the camera look adjust its own hour too, from 8:00, as Re-plan now already does. This
  is a one-line change in the database build. Over 7 mornings it made the 8 AM odds much closer to
  what the cameras saw (error score 0.23 → 0.07). Nothing outside 8:00-8:45 changes.
- **Effect on plans:** mostly what Phil sees. It shows on stops under way at 8:50, on the stop chart
  and on the weather grid. The only way it reaches T's choices is through those under-way stops (the
  value already "banked" for that place, and the risk sum), and that effect is small. I could not run
  a full re-plan without writing live data. Needs Phil's OK: it changes T's builds.

## 2. Evidence

### The code (live `replay_build(bigint,text,integer,timestamptz)`, read 4 Dec)

- `v_after interval := case when p_kind in ('now','nowf','depart','departf') then interval '0' else interval '1 hour' end;`
  For the camera look (`early` / `earlyf`), the odds are adjusted only from one hour after the look.
- The look conditioning is used only when `a.hr >= v_look + v_after`, where
  `hr = date_trunc('hour', slot) + 1 h` (the forecast's hour-end). Otherwise the build falls through
  to the plain fit (`v_fit`), i.e. the forecast odds.
- Each look build loads **one** look's fit and **one** observation (`v_m8`). The camera build uses
  look 2 (`v_flk` = lk 2 + 10 with vfit) and the camera majority at `replay_early_at`. It has no
  memory of the dawn (lk 0) answer.
- Times (`replay_look_at` / `replay_early_at`, Teton Live, America/Denver):
  - Dawn look 06:59-07:08, so it adjusts slots from 08:00 onward.
  - Camera look always 08:50 (`date_trunc('hour', look + 82 min) + 50 min`), so it adjusts slots from
    09:00 onward.
  - The gap is exactly the four slots **08:00, 08:15, 08:30, 08:45**.
  - Real trip 29 Dec - 4 Jan: dawn look 07:25 and camera look 08:50, so the same 08:00-08:45 gap.
    That hour is just after sunrise (~07:55) there.
- In solver-replay `index.ts:2911-2954` the camera step keeps every visit begun before
  `atMs = replay_early_at` (08:50) and scores the kept visits on the new build (`eSc`). It publishes
  them with `peaks` / `p_good` from that build (`publish('early', ...)`, `index.ts:3047`). Kept visits
  enter `extend()` (`index.ts:1166-1176`) through `total` and `groupBest`.

### The stored live builds, Teton Live (mean hidden chance over members, `replay_scores_c.h`, per slot, local time)

`h` is only stored for builds of the last two days, so stored values exist for 30 Nov - 3 Dec.

| day | lead | 07:xx dawn / camera | 08:00-08:45 dawn build | 08:00-08:45 camera build | 09:00 dawn / camera |
|---|---|---|---|---|---|
| 30 Nov | 7061 | 0.74 / 0.74 | **0.92** | **0.74** (plain) | 0.93 / 0.95 |
| 1 Dec | 335551381 | 0.67 / 0.67 | **0.92** | **0.70** (plain) | 0.85 / 0.24 |
| 2 Dec | 335551381 | 0.80 / 0.80 | **0.94** | **0.80** (plain) | 0.94 / 0.96 |
| 3 Dec | 335551381 | 0.73 / 0.73 | 0.76 (dawn had no answer then) | 0.76 | 0.73 / 0.94 |

Build ids:
- 2 Dec: morningf `2fc69d62` (14:20 UTC), earlyf `9106a86f` (15:56 UTC). These are the builds behind
  the 6% → 20% Cunningham case: visit `634eb4a3`, peaks 0.06 in plan `9ac09ee9` → 0.20 in
  `ba0f3058`, as fact-checked in `verify_after7.json`.
- 1 Dec: `5266b752` / `1403d9fb`. 30 Nov: `eed29a29` / `bfd4c2f2`. 3 Dec: `75923445` / `3d463f93`.

### How often a T visit sits in the gap (published `solver_runs` step 'early', Teton Live, 26 Nov - 3 Dec)

At the 08:56 camera re-plan, a T visit overlapping 08:00-08:45 was under way and kept on **7 of 8
mornings**. 27 Nov had no route.

| day | kept visit | change in the published plan |
|---|---|---|
| 26 Nov | Moulton 07:30-08:15 and Snake River 08:45-09:15 | Moulton p_good 0.67 → 0.50 |
| 28 Nov | Teton Point 08:45-09:15 | 0.33 → 0.17 |
| 29 Nov | Snake River 08:45-09:15 | |
| 30 Nov | Snake River 07:30-08:15 | |
| 1 Dec | Cunningham 07:15-08:15 | |
| 2 Dec | Moulton barns 08:00-12:15 | |
| 3 Dec | Cunningham 08:30-09:15 | peaks 0.27 → 0.24 |

The dawn look said "hidden" on 6 of the 7 mornings it answered. On those mornings the camera build
made the 8 AM hour look **more hopeful** than the dawn build did, by 0.14-0.22 in hidden chance.

## 3. Root cause

`replay_build` applies a look's conditioning only from `look + v_after`, and `v_after` is one hour
for the camera look. The camera build re-conditions from 09:00 and carries nothing from the dawn
look. So for 08:00-08:45 it reverts to plain forecast odds. Those slots are already past at 08:56,
but visits under way then are kept and scored on that hour.

The same build feeds:
- the published plan's `peaks` / `p_good` for the under-way stop (the card's CHANCE);
- the stop chart and the weather grid, which read the shown plan's build through `t_day_sky`;
- T's own sum for the kept visit (`total`, `groupBest`).

**Proved:** the code path, the stored values above, the 6% → 20% case.
**Not proved:** whether any route T chose would differ. The kept visit is fixed, so its inflated
value is the same in every candidate route. It can only move T's choice through
- `groupBest` (a later visit to the same subject that day gains less), and
- the risk term (mean + 0.5 × CVaR of the worst versions is not additive).

In the 7 plans above, no later visit that day was to the same subject as the kept one, so only the
risk term could matter. I estimate that as small, but I could not test it: a re-plan needs the
build stored, which would be a live write.

## 4. Proposed smallest fix, and the test

**Fix (one line in `replay_build`):**

```sql
-- was
v_after interval := case when p_kind in ('now', 'nowf', 'depart', 'departf') then interval '0' else interval '1 hour' end;
-- proposed
v_after interval := case when p_kind in ('now', 'nowf', 'depart', 'departf', 'early', 'earlyf') then interval '0' else interval '1 hour' end;
```

With this, the camera look's majority (the 8 AM hour's own pictures) adjusts the odds from 08:00 on,
the same rule Re-plan now (`now` / `nowf`) already uses. The gap closes exactly, because the camera
look is always at :50 and the dawn look's reach also starts at the 08:00 slot. A later camera look
replaces the dawn answer with fresher information instead of falling back to none. The fading
branch (`v_fade`, off live) uses the same `v_after`, so it follows too.

**Test 1** (rolled back, robot trip replay days 311016 = 2 Dec and 311019 = 3 Dec, lead 335551381):
- I made a control copy (unchanged) and a fixed copy of `replay_build` as `pg_temp` functions, built
  `earlyf` with each in one transaction, and ended it with an exception.
- Fixed vs control: the values differ **only in slots 08:00, 08:15, 08:30 and 08:45**, in 23 of 24
  stops. The 24th has no hidden-peak term.
- 2 Dec hidden 0.80 → 0.96. 3 Dec 0.76 → 0.95. Every other slot is identical.
- Control vs the stored build differed only at 16:00-17:15. That comes from data changed since
  (sunset edge / rain update) and is unrelated.

**Test 2** (rolled back, robot days 27 Nov - 3 Dec):
- I rebuilt the dawn build, the camera build as now, and the fixed camera build. Each used that day's
  live lead + 81920 so that `h` is stored; nothing else changes with that bit.
- I scored the 08:00-08:45 hidden chance against the camera majority for the 8 AM hour
  (`replay_hidden_vote`, 10-13 cameras).

| day | dawn build | camera build now | camera build fixed | cameras said |
|---|---|---|---|---|
| 27 Nov | 0.80 | 0.66 | 0.83 | hidden |
| 28 Nov | 0.53 | 0.35 | 0.55 | hidden |
| 29 Nov | 0.50 | 0.33 | 0.56 | hidden |
| 30 Nov | 0.92 | 0.75 | 0.95 | hidden |
| 1 Dec | 0.92 | 0.70 | **0.27** | **clear** (the split morning) |
| 2 Dec | 0.94 | 0.80 | 0.96 | hidden |
| 3 Dec | 0.93* | 0.76 | 0.95 | hidden |
| **Error score (Brier, 7 mornings)** | 0.195 | 0.234 | **0.071** | |

\* Rebuilt now with the dawn report that arrived late. Live on 3 Dec the dawn look had no answer (0.76).

The fix beats both the current camera build and the dawn build, including the 1 Dec split morning,
where the dawn look said hidden and the 8 AM cameras were mostly clear.

**Caveats:**
- The look-2 odds were fitted for "an hour after the look". Using them for the look's own hour is a
  mild stretch. Persistence is stronger within the hour, so if anything the fit is cautious. Re-plan
  now already does this.
- 7 mornings is a small sample.
- Not tested: the effect on routes. The fix touches only the four past slots, so it can change a plan
  only through kept visits (see 3).

**Optional before going live, if Phil wants proof that routes don't get worse:**
- Put the change behind lead bit **20480**, the one free bit (`p_lead % 40960 >= 20480`). That also
  needs the bit added in `replay_live_lead_base` and in solver-replay's `SUN` sum.
- Then run a bench pair on the lab lane: `bench_start` with the switch vs `lv2_56`, on the winter
  weeks.
- The one-liner is smaller and needs no planner code change.

**What Phil would see change:**
- After the ~8:56 AM camera re-plan, a stop under way in the 8 AM hour keeps (or sharpens) the
  morning's chance instead of jumping back toward the forecast. On 2 Dec, Cunningham would stay at
  about 4-6% when the cameras said hidden, not jump to 20%.
- The stop chart's 8 AM hour and the weather grid's 8 AM cells stop jumping back up after the camera
  re-plan.
- Nothing changes after 9:00 or on any other step.

## 5. Risk, and the real trip

**Risk:**
- Low. The change only touches four already-past slots of the camera-look build, live and bench.
- A re-run of an old bench config with `early` could differ slightly, through kept visits only.
- No app change, no data change. Undo = the same line back.

**Real trip 29 Dec - 4 Jan:**
- The gap is the same 08:00-08:45, which there is the first hour after sunrise. The sunrise
  GOD / S stops (Snake River, Oxbow, the barns) are the ones most often under way at 8:50.
- It would show Phil a wrong (usually too hopeful) chance for the stop he is standing at, just after
  the camera re-plan, on most mornings.
- Worth fixing before 29 Dec. It is T, so it waits for Phil's yes.
