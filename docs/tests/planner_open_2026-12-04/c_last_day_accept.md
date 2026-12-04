# Open item C: Accept on the last day, a stop after 'JAC — Depart', places twice (4 Dec 2026)

Investigation only. Nothing applied, deployed or committed. Every write was on the robot trip
(`7e57bed0-...0004`) inside a block that ends in an exception (rolled back).

## 1. Summary

- Accept itself is not what put a stop after the flight or the same place on the last day twice. The cause is the
  practice trips' twice-daily sync (10:30 / 19:30 UTC): it puts the real trip's stops back on their days and positions but
  leaves the stops an Accept added. The day ends up holding both copies, out of order. Your real trip never gets this sync.
- T's own plans did not have the places twice. No T plan made since 30 Nov has the same place twice on one day.
- I found a second bug, and it is live on Teton Live right now. After an Accept, 'Back at Mountain Modern Motel' can stay
  at its old time with stops after it. Sun 6 Dec shows: Jenny Lake, then back at the motel at 2:40 PM, then Teton Point
  at 3:30 PM and Cunningham at 4:30 PM. This one can happen on the real trip: 31 Dec is set up the same way.
- Fix 1 (the motel row, small, tested): an Accept keeps the 'back at the motel' row after the day's last stop and
  moves its time to match. Fix 2 (the practice sync, your call): the sync also sets aside the extra stops an Accept added,
  the way the emulator's reset already does.

## 2. Evidence

### 2a. The finding was a sync artefact (robot trip, 2 Dec)

`solver_applies` 2 Dec 19:29:27 UTC (run 148eae0e) wrote day 7 in good order:

| pos | time | stop | entry |
|---|---|---|---|
| 0 | 8:00 AM | Check Out | linked |
| 1 | 8:30 AM | Snake River Overlook | f6a9f603, made by an Accept |
| 2 | 10:30 AM | Glacier View Turnout | 1713f0f1, made by an Accept |
| 3 | 11:30 AM | Teton Point Turnout | linked |
| 4 | 12:15 PM | Cunningham Cabin | 6ee692be, made by an Accept |
| 5 | 3:05 PM | JAC — Depart | linked, time-locked |

The linked Snake River (e36b9452) and Glacier View (ee24a606) entries were set aside.

33 s later, at 19:30:00 UTC, the cron `training_sync` ran (`app_logs`: robot trip `moved 7, stops 6`). It moved the
linked stops back to the real trip's layout: Snake River pos 1 at 7:05, Teton Point pos 2 at 8:55, Glacier View pos 3
at 2:05 PM, Depart pos 4. It left the Accept-made rows where they were. Day 7 then held:
- Snake River and Glacier View twice each.
- Cunningham at pos 4, tied with Depart at pos 4. With position then id order, Depart (346d70bf) comes before Cunningham
  (6ee692be), so Cunningham is stored after the flight.

The emulator's own reset (`e2e_prepare`) sets aside Accept-made entries before it syncs. The cron sync does not, so the
bad state shows only between a test's Accept and the next reset.

**Reproduced (rolled back, `scratchpad/c_last/repro1.sql`, today's robot plans):** Accept (`solver_apply_week(robot, true)`),
then `training_sync(robot)`. Day 7 after the sync:

```
0 6:15 AM Check Out | 1 7:05 Snake River | 2 8:55 Teton Point | 2 10:30 Cunningham (Accept-made) | 3 11:30 Teton Point (Accept-made)
| 3 2:05 PM Glacier View | 4 3:05 PM JAC — Depart | 4 12:15 PM Glacier View (Accept-made) | 5 1:30 PM Shane Cabins (Accept-made)
```

- Rows out of time order by stored position: 5, on days 2, 3, 5 and 7. On day 7, two rows sit after Depart.
- The same place twice on a day: Teton Point x2 and Glacier View x2 on day 7, Snake River x2 on day 2.
- A second Accept straight after the sync puts every day back in order. The scramble lasts from the sync to the next
  Accept or the next round's roll.

### 2b. Accept's own ordering on the last day is fine

`solver_apply_plan` (live definition, `scratchpad/c_last/solver_apply_plan.sql`, lines 77-101) keys each row as follows:
- The day's first row by position gets -1.
- The day's last row by position gets 100000.
- Other rows that stay are ordered by their time label.
- T's visits are ordered by their start time.

On a last day whose last row is 'JAC — Depart', Depart stays last. All 38 robot applies since 30 Nov have day 7 in
time order with Depart last (`solver_applies.after`). On a day already scrambled by the sync, the Accept's
`aside_unplanned` sets the extra rows aside and puts the day back in order (scenario B in 4).

### 2c. "T's last-day plan held Snake River and Glacier View twice": not T

- Rank-1 T day plans with one place twice on a day, made since 30 Nov 11:31 UTC:
  - Teton Live: 0 of 88.
  - Robot trip and real trip together: 0 of 354.
  - Last-day (3 Dec) plans from 1-3 Dec: 0 of 152 (robot) and 0 of 22 (Teton Live).
- The last repeats in T's own plans were 29-30 Nov, the newest at 05:22 UTC 30 Nov. They were always two different
  entries of the place, not back to back. Example: Teton Live 3 Dec plan, 29 Nov: Snake River Overlook 07:15 [a5c7b34f]
  and 10:30 [0cf937e5].
- The doubles were in the day's own list (rank 0, 'your day'). Every Teton Live plan for 3 Dec made 2-3 Dec shows
  Snake River Overlook at 7:05 [c648570d, linked] and at 9:45 [7afbc16f, Accept-made].
- Can T plan a place twice? Yes, by design, and only if the place has two or more entries anywhere in the trip.
  `solver-replay/index.ts` makes every rated entry a node (lines 704, 861-869). Entries of one subject share a `group`.
  A second visit is worth only its gain over the first (`gain`, line 948). Each Accept-made entry adds a node.
  `t_checks` check 7 marks a repeat that is not back to back as `info`. `t_check_log` has 29 `twice_in_a_day` rows, all
  29-30 Nov, none since.

### 2d. Live now: the motel row before the last stops (Teton Live, Accept 4 Dec 12:20:48 UTC)

T's Sun 6 Dec plan: North of Kelly 07:00, Glacier View 07:45, Jenny Lake 08:45 (390 min, ends 3:15 PM), Teton Point
15:30, Cunningham 16:30. After the Accept, day 3 is:

```
0 6:37 AM Depart | 1 7:00 North of Kelly | 2 7:45 Glacier View | 3 8:45 Jenny Lake | 4 2:40 PM Back at Mountain Modern Motel
| 5 3:30 PM Teton Point | 6 4:30 PM Cunningham | 7 8:15 PM Dinner — FIGS (time-locked)
```

- The sort key puts the motel row at its old time (2:40 PM), ahead of the 3:30 and 4:30 visits.
- The 1 Dec fix (`20261201030000`) moves the time of the 'last row that is not time-locked' (`maxfree`). Here that row
  is Cunningham, not the motel row, so the motel row keeps 2:40 PM.
- The preview reports this only as a clash (`late_min`). `accept_check` treats clashes as `info`, and its out-of-order
  test sees nothing because the times do increase down the list.
- The robot trip shows the same thing today. Its 6 Dec plan gives North of Kelly 2:00 PM, then back at the motel
  2:40 PM, then Blacktail 2:45 PM (clashes of 13 and 16 min).

The rest of Teton Live is in order today, with no place twice on a day. The next cron sync (today 19:30 UTC) is expected
to scramble it as in 2a. This is suspected, not run: I made no writes on Teton Live.

## 3. Root cause

1. **Sync artefact (points 1 and 2 of the finding).** `training_sync` updates the linked copy stops' `day_id`,
   `position` and `time_label` to the real trip's values (`update stops t set name, position, day_id ...`, then
   `time_label ...`). Entries an Accept added have no twin in `training_copy_map`, so they keep their old day, position
   and time. The day then holds both copies, with tied or crossed positions. The day's list (rank 0) then has each place
   twice.
2. **Motel row (new, live).** In `solver_apply_plan`, a row that stays keeps its old time as its sort key. Only the
   day's first and last rows by position are pinned. On a day with a dinner booked after the motel row, the dinner is
   the pinned last row. The motel row sorts by its stale time and can land between visits. The motel row's time is then
   not moved either, because it is not the last row that is not time-locked.

## 4. Proposed fixes and tests

**Fix 1 (recommend). `solver_apply_plan`, sort key only.** The day's last free row that has only bookings after it (the
'Back at ...' row) sorts just after every planned visit. Bookings after it (dinners, the flight) keep their order at the
end.

```sql
  ), staying2 as (
    select st.*, max(st.rn) over (partition by st.day_id) nrows,
           max(st.rn) filter (where not st.time_locked) over (partition by st.day_id) last_free_rn
      from staying st
  ), keyed as (
    select ..., case when st.id = e.first_id then -1
                     when st.rn > st.last_free_rn then 100000 + st.rn          -- dinners / flight after it
                     when st.rn = st.last_free_rn and st.last_free_rn < st.nrows then 99999   -- back at the inn
                     when st.id = e.last_id then 100000
                     else <as now> end k
      from staying2 st join ends e on e.day_id = st.day_id
```

The full function is in `scratchpad/c_last/fixed_apply_plan.sql`; the diff against the live one is 12 lines.

Tested rolled back on the robot trip (`scratchpad/c_last/test_fix.sql`, result `test_fix.out`). The test built the
same whole-week plan Accept builds and ran the old and new versions side by side:
- **A: today's state.** 6 of 7 days are identical. On 6 Dec the old order is '2:00 North of Kelly | 2:40 PM Back at
  motel | 2:45 Blacktail | 3:45 Teton Point | 4:30 Glacier View'. The new order is '... 4:30 Glacier View | 5:34 PM Back
  at Mountain Modern Motel | 8:15 PM Dinner'. Clashes go from 2 to 0.
- **B: after an old-code Accept and then the sync.** Same result: 6 days identical, 6 Dec fixed, no clashes.
- **C: a second Accept right after a new-code Accept** changes 0 stops.

What you would see: after Accept, 'Back at Mountain Modern Motel' sits after the day's last stop with a time that
matches the drive back. There is no extra row in the middle of the afternoon. T is unchanged: this only touches the
Accept write.

**Fix 2 (your call: how a practice trip behaves). `training_sync`.** Before syncing, set aside the stops an Accept
added (day off the trip, rating cleared, never deleted), as `e2e_prepare` already does for the robot trip. Tested rolled
back (`scratchpad/c_last/test_sync.sql`): Accept, then the set-aside and the sync. Result: 11 entries set aside, 0 rows
out of order, 0 places twice, 0 position ties. The current sync gave 5 rows out of order and 3 doubles.

What you would see: at 3:30 AM / 12:30 PM Jackson time, a practice trip goes back fully to the real trip's day list.
Today it goes back halfway and keeps the extra stops. The other way would be for the sync to leave the days alone once a
practice trip has been accepted. That is a bigger change and goes against "the real trip is the ground truth".

**Optional checks.**
- `accept_check`: make a clash into the 'Back at ...' row, or a planned visit after it, a problem rather than info.
- `t_checks`: add 'stored order out of time order' and 'same place twice in the day list' for practice trips.

## 5. Risk, and Phil's real last day (Mon 4 Jan, flight 4:19 PM)

**Last day.** Neither the stop-after-Depart nor the doubles can happen on the real trip:
- The real trip has no sync.
- Its day 7 is Check Out, Snake River, Teton Point, Glacier View, JAC — Depart (time-locked, last by position), so an
  Accept keeps Depart last.
- If a hand edit ever put a stop after Depart, T still ends the day at the flight (`dayLast`, solver-replay
  `index.ts:344`).

**Days 2-6 (dinner days).** The motel-row bug can hit the real trip whenever T plans a stop later than the motel row's
current time and you press Accept:
- 31 Dec is the closest case: 'Back at Mountain Modern Motel' at 2:40 PM, with dinner at FIGS after it. The practice
  trips show T putting stops at 2:45-4:30 PM on that day.
- On the real trip, Accept writes only while the trip is live, so this matters from 29 Dec.

**Risk of fix 1.**
- It changes only the order and time of the day's last free row before bookings.
- Days with no booking after the motel row (day 1) and the last day (nothing free after the planned stops) are
  unchanged.
- In tests A, B and C, 6 of 7 days were byte-identical.
- Today's passed stops count as time-locked, so on a day in progress the key applies only while the motel row is still
  ahead.

**Proved vs suspected.**
- Proved: the cause of the 2 Dec finding (the sync), by reconstruction from `solver_applies` and `app_logs` and by a
  rolled-back repro.
- Proved: T plans had no doubles since 30 Nov.
- Proved: the motel-row bug is on Teton Live now and on the robot trip.
- Proved: both fixes work, rolled back.
- Suspected, not run: that tonight's 19:30 UTC sync scrambles Teton Live again (same mechanism; not run there, no writes
  allowed).
