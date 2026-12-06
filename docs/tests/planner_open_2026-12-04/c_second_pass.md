# C, second pass (independent): Accept order on time-locked days, the doubled last day, T's own plans

Investigation only. Nothing applied, deployed or committed. Writes only inside rolled-back blocks on the robot trip.
I did not read `c_last_day_accept.md` or `c_fixed_apply_plan.sql`.

## 1. Plain words

- **Problem A (Accept, every trip incl. the real one):** after "Use T's plan" the "Back at Mountain Modern Motel" row can land in the middle of the day, with T's stops coming after it. You can see it on Teton Live now: Sun 6 Dec has the motel at 2:40 PM, then Teton Point 3:30 PM and Cunningham 4:30 PM. Why: Accept only keeps the motel row at the end when it is the day's last row, and dinners now come after it. Fix: always put the motel row after T's last stop and before the dinner.
- **Problem B (practice trips only):** at 3:30 AM and 12:30 PM Jackson time the twice-daily practice-trip reset puts the real trip's stops back, but the stops Accept added stay. That gives a place twice on one day, and stops listed after "JAC — Depart". This caused the doubled last day on the robot trip (2 Dec). It will hit Teton Live today at 12:30 PM Jackson time (19:30 UTC). Fix: when the reset puts the real trip's stops back, it also sets aside the extra copies Accept added.
- **T's own plans are fine:** since 30 Nov, 1 of 667 T plans had a place twice in a day (robot trip, 30 Nov 05:22 UTC). None since.

## 2. Evidence

### Q1, Accept order and times (`solver_apply_week` -> `solver_apply_plan`)

**Teton Live live data, apply `9fd4beb7` (4 Dec 12:20:48 UTC, run `8f6fc0fa`), day 3 = Sun 6 Dec, after the apply (= stops now):**

| pos | time | row |
|---|---|---|
| 0 | 6:37 AM | Mountain Modern Motel — Depart |
| 1 | 7:00 AM | North of Kelly |
| 2 | 7:45 AM | Glacier View Turnout |
| 3 | 8:45 AM | Jenny Lake (390 min, ends 3:15 PM) |
| 4 | **2:40 PM** | **Back at Mountain Modern Motel** (unchanged from before: it was pos 3 at 2:40 PM) |
| 5 | 3:30 PM | Teton Point Turnout (T) |
| 6 | 4:30 PM | Cunningham Cabin (T) |
| 7 | 8:15 PM | Dinner — FIGS (time-locked) |

So the motel row sits before two planned stops, both by position and by time. It also starts 35 min before Jenny Lake ends. The other days' motel rows were retimed correctly (day 2 5:58 -> 5:46 PM, day 4 6:11 -> 5:08 PM, day 5 6:00 -> 6:01 PM, day 6 5:15 -> 1:23 PM). Last day (10 Dec): JAC — Depart stays last (pos 6). No planned stop comes after it.

**Reproduced on the robot trip, rolled back** (`solver_apply_week(robot, true)` in a DO block ending in `raise`; full output in the session scratchpad `c2/test1.out`): day 3 (6 Dec) after Accept = Depart 6:31, Jenny Lake 7:00, North of Kelly 2:00 PM, **Back at motel 2:40 PM (p3)**, Blacktail 2:45, Teton Point 3:45, Glacier View 4:30, Dinner FIGS 8:15. The preview's own `clashes` listed it (North of Kelly -> motel 13 min late, motel -> Blacktail 16 min late).

**JAC — Depart via Accept alone:** I scanned every `solver_applies.after` on all trips for a row placed after the JAC — Depart row of its day. Only 3 cases, all on 27 Nov (robot trip: North of Kelly / Glacier View at 3:15-4:00 PM). Those came from T planning past the flight, fixed 30 Nov (`dayLast`). None since. Since 30 Nov the stop listed after JAC — Depart comes from Problem B, not from Accept.

### Q2, the robot trip's last day (3 Dec) with Snake River Overlook and Glacier View twice

- **T's plan did NOT have them twice.** Every robot T rank-1 plan for 3 Dec made 2 Dec 19:00-22:30 UTC lists each place once, e.g. run `148eae0e` (the Accept's "T: whole week", 19:29:27): 8:30 Snake River, 10:30 Glacier View, 11:30 Teton Point, 12:15 Cunningham. Run `2fc042f1` (19:38 week draft) is the same.
- **The day's own list did**, after two steps:
  1. Accept `69f9c9b0` at **19:29:27 UTC**. Day 7 after it: Check Out (p0), Snake River **f6a9f603** (p1, an old unlinked Accept entry), Glacier View **1713f0f1** (p2, unlinked), Teton Point 5d4bd558 (p3), Cunningham 6ee692be (p4, unlinked), JAC — Depart (p5). The real-trip twins Snake River **e36b9452** and Glacier View **ee24a606** were set aside (day null).
  2. Cron `training-sync` at **19:30:00 UTC** (`app_logs`: robot trip moved 7, stops 6). `training_sync` puts every linked twin back to the real trip's day, position and time: e36b9452 -> p1 7:05 AM, 5d4bd558 -> p2 8:55 AM, ee24a606 -> p3 2:05 PM, JAC — Depart -> p4. It also restores their tier. The unlinked Accept entries stay where Accept put them. The result is Snake River at p1 twice, Glacier View twice, and Cunningham 6ee692be at p4, tied with JAC — Depart. That row sorts after the flight by (position, id), which is the "new entry after JAC — Depart" note in CLAUDE.md. The app sorts by time, so the screen order looked right.
  3. The next `training_sync` row at 19:30:50 UTC was `e2e_prepare` (its only other caller). It sets aside unlinked stops first. Every later apply's `before` (21:55, 23:19, 3 Dec 00:16 ...) shows day 7 back to the 5 real-trip rows. So on the robot trip the doubles lived about 50 s, long enough for an emulator screen.
- **Reproduced, rolled back** (Accept, then `training_sync`, on the robot trip; `c2/test1.out`). After the sync, day 7 = Snake River e36b, Teton Point 5d4b (p2) + Cunningham (new, p2), Teton Point 92d1 (p3) + Glacier View ee24 (p3), **JAC — Depart p4 + Glacier View ba32667b p4**, Shane cb8b0c73 **p5**. Teton Point and Glacier View are both twice, and two planned stops sort after the flight. Day 3 then has Teton Point and Glacier View at p5 / p6, after Dinner FIGS (p4). Day 2 has Snake River twice. Day 5 has Cunningham and Shane inside Taggart & Bradley's 400 min.
- **Teton Live will do this today.** Read-only prediction of the 19:30 UTC sync from today's stops + `training_copy_map`: day 7 Teton Point twice (4cba33f0 + 8603a497) and Glacier View twice, with 77ce03df at p5 after JAC — Depart (p4). Day 3 has Teton Point and Cunningham at p5 / p6 after Dinner FIGS. Day 2 has Snake River twice (a5c7b34f + 7afbc16f). Day 5 has Snake River + North of Kelly inside Taggart & Bradley. Days 6 and 7 get an extra Chapel. Day 1 (today) goes back to the real trip's list mid-day. The last time this happened was 1 Dec: the 01:40 Accept, then the 10:30 sync moved 11. That is the same leftover the 4 Dec set-aside of 17 entries cleaned up (#4).

### Q3, T's own rank-1 plans since 30 Nov

667 T rank-1 plans (`stats.planner = 'T'`, `created_at >= 30 Nov`), grouped by trip, day and place name (bookings excluded):

| trip | plans | with a place twice in a day |
|---|---|---|
| real Grand Teton | 53 | 0 |
| Faroe Islands 2027 | 98 | 0 |
| Faroes Live | 54 | 0 |
| Teton Live | 103 | 0 |
| robot | 359 | **1** |

The one: run `30b071aa` (robot, 30 Nov 05:22 UTC, week draft) had Cunningham Cabin twice on 2 Dec (7:15 AM entry ef7d16fe, 11:30 AM entry 38cba7e0). `t_checks` flagged it (`twice_in_a_day`, 8 times until 30 Nov 11:23). Teton Live's similar flag (Teton Point twice on 1 Dec, 30 Nov 00:23-01:23) came from a plan made before 30 Nov. No flag and no case since 30 Nov 11:23 UTC. Not traced further. I suspect (unproven) that the two entries were seen as different subjects at that moment.

## 3. Root cause

**A, `solver_apply_plan`** (live definition = `supabase/migrations/20261201030000_accept_sleep_row_time.sql`):
- Line 84, CTE `ends`: `last_id` is the day's last row by position *before* the apply.
- Line 97, CTE `keyed`: only that row is keyed `100000` (end of day). Every other staying row is keyed by its old `time_label`.
- Since 29 Nov a time-locked dinner follows the motel row on every day but the first and last, so the dinner is `last_id`. The motel row is then keyed by its old time (2:40 PM = 880), and any T visit starting later (3:30 PM = 930) sorts after it.
- The 1 Dec retime (lines 139 / 148 / 154, `maxfree`) only retimes the motel row when it ends up as the last non-booking row. Here it does not, so it keeps 2:40 PM.
- Real trip: the same layout (31 Dec motel 2:40 PM before Dinner FIGS) triggers on any T plan with a stop starting after 2:40 PM that day. Any day whose motel row was already pulled earlier by a first Accept (Teton Live 9 Dec now reads 1:23 PM) triggers on a second Accept with afternoon stops.

**B, `training_sync`** (live definition = `supabase/migrations/20261130020000_practice_settings_follow.sql`):
- Lines 96-103 put each linked twin back on the real trip's day, position and time, and the settings upsert restores its tier.
- Entries that Accept placed or re-used, which have no link, are left on their days. Lines 172-179 only set aside Accept entries of a place that is gone from the real trip.
- CLAUDE.md described this as intended ("an accepted plan on a training copy lasts until then. Any new entries the apply created stay on"). The side effect is doubles plus position ties with the real trip's rows, including JAC — Depart.
- The robot trip hides it, because `e2e_prepare` sets aside unlinked stops first. Teton Live has no such step.
- Does not affect the real trip: it is a main trip, and `training_sync` only writes copies.

## 4. Smallest fixes, tested (rolled back)

**A, `solver_apply_plan`**, CTEs `ends` / `keyed` only:

```sql
-- ends: also find the day's last row that is not a booking
(select s.id from _ap2_stop s where s.day_id = t.day_id and not s.time_locked
  order by s.position desc, s.id desc limit 1) free_id
-- sleep_id = free_id when it is not the first row and has no tier (the motel row); sleep_pos = its position
-- keyed:
case when st.id = e.first_id then -1
     when st.id = e.sleep_id then 99999                                        -- after every planned visit
     when e.sleep_id is not null and st.position > e.sleep_pos then 100000 + st.position  -- dinners keep their order behind it
     when st.id = e.last_id then 100000
     else <as before> end
```

The existing `maxfree` retime then gives the motel row "T's last stop + its length + the drive". A rated last row, the first row, and days without a motel row (the last day) keep today's rules.

**B, `training_sync`**: after the existing set-aside, add:

```sql
update stops t set day_id = null, updated_at = now()
 where t.trip_id = p_trip and t.day_id is not null
   and not (t.id = any(coalesce(v_tid, '{}')))
   and exists (select 1 from unnest(v_tid) x(tid) join stops l on l.id = x.tid where l.name = t.name);
```

The existing next line already nulls the tier of day-less copy stops. Nothing is deleted. This is the same rule `e2e_prepare` uses on the robot trip, limited to repeats of a real-trip place.

**Test (one rolled-back query, robot trip):** I created renamed copies `solver_apply_plan_c2test` / `solver_apply_week_c2test` / `training_sync_c2test`, so the live functions were not touched. I ran the Accept and then the sync, and raised. Afterwards `pg_proc` held no `%c2test%` function. Results (session scratchpad `c2/test2.out`; sources `c2/fix_apply_plan.sql`, `c2/fix_training_sync.sql`, `c2/week_c2test.sql`):
- Accept: day 3 = ... North of Kelly 2:00, Blacktail 2:45, Teton Point 3:45, Glacier View 4:30, **Back at motel 5:34 PM (p6)**, Dinner FIGS 8:15. `clashes` went from 2 to `null`. Days 1, 2, 4-7 are identical to the unfixed Accept: same rows, positions and times (only new-entry ids differ).
- Sync: set_aside 11. Every day is now exactly the real trip's list: no place twice, JAC — Depart last, nothing after Dinner FIGS.

**What Phil would see:**
- A: after "Use T's plan" the motel row reads after T's last stop (e.g. Sun 5:34 PM instead of 2:40 PM before two stops).
- B: on Teton Live, when the twice-daily reset undoes an Accept, the day goes cleanly back to the real trip's list instead of a mix with doubles. His Accept is still undone at 3:30 AM / 12:30 PM Jackson time. That is the existing design. Keeping Accepts on practice trips instead is his call, not part of this fix.

## 5. Risk, and the real trip (29 Dec - 4 Jan)

- **A matters for the real trip.** Accept writes the real trip while it is live. Its layout is the same as Teton Live's (motel then dinner on days 2-6; 31 Dec motel 2:40 PM). T's current real-trip draft for 31 Dec (Jenny 7:15, Teton Park Road 2:30 PM) is 10 min short of triggering it. Any 31 Dec plan with a stop after 2:40 PM, or a second Accept on a day whose motel row was already pulled earlier, triggers it.
- Risk of fix A: small. It changes only the sort key of one unrated row per day and the dinners behind it. The rolled-back test changed nothing but that row.
- Not covered by fix A: a day where the last non-booking row is a rated stop, or where several unrated rows end the day. Neither occurs on the Teton trips today.
- **B does not touch the real trip.** Risk: an unlinked stop Phil added by hand on a practice trip with the same name as a real-trip place would be set aside at the next sync. Nothing is deleted, and the real trip is the ground truth for practice copies anyway.
- Urgency: without B, Teton Live gets the doubles at 19:30 UTC today (12:30 PM Jackson), mid Day 1 of Phil's rehearsal.

**Proven:** A on Teton Live data and on the robot trip (rolled back). B's mechanism on the robot trip: the 2 Dec 19:29 / 19:30 sequence from `solver_applies` + `app_logs`, and a rolled-back reproduction. Both fixes in a rolled-back run. T's plans never doubled a place after 30 Nov 05:22 UTC.

**Suspected / not proven:**
- That the 2 Dec emulator screen was taken in the 19:30:00-19:30:50 window. The data fits, but I did not see the screenshot.
- Which 3 of the 7 stops the 19:30:00 sync moved on other days.
- The cause of the single 30 Nov T double.
- The Teton Live 19:30 UTC prediction is computed from today's rows, not run.
