# App walk-through: what is left (parked 2 Dec 2026)

Phil, 2 Dec 2026: once round 5 shipped with no regression, the walk-through
pauses; items 2-5 of the open list go first; this list comes back later as a
repeat sweep. A regression from a shipped round is still fixed at once.

Shipped to the TEST app: rounds 1-5 (rollback points b430191, 1cca2f9,
47107b2, dfba3de). Evidence for every round (briefs, reviews, fact-checks) is
in `rounds/`: `review_afterN.json` = the Nth independent review,
`verify_afterN.json` = my check of every claim against screens / code / live
data (CONFIRMED / WRONG / UNPROVEN / DATA, regression or pre-existing).

When the sweep comes back: start from this list, run a fresh independent
review on a new emulator tour (`sense_tour_deep`, `sense_tour_deep2`),
fact-check every claim, then Phil decides fix / leave per item.

## A. Partly fixed (app)

| id | what is still wrong | where |
|---|---|---|
| R4-1 / N7-4 | A stop T drops today fades, but nothing says where it went; once its time has passed it only reads 'Done' | `src/services/dayOrder.ts` (dayChanges), Details |
| R3-2 | Today's card (under way) speaks only for the forecast while every camera says the peaks are hidden | `ShootCard3`, camera look |
| R3-3 / N5-8 | T's moves shown with no reason (Wed: North of Kelly dropped, Shane to a lower chance, ~1.5 h idle). T gives none: needs a reason from the planner or a plain 'T gave no reason' | planner output + Details |
| R3-3 | North of Kelly moved off its best day: Phil said leave it | - |

## B. Parked new findings (all pre-existing on 47107b2, on the phone today)

| id | what | likely fix |
|---|---|---|
| N8-1 | Under-way stop's big number is the chance at its start (3 h gone), not the rest of the stay | show the best of what is left of the stay |
| N8-2 | Drive line 'the stops overlap by 3h 25m' when a 40-min stop sits inside another's stay | `dayOrder.ts` driveBetween / driveWords: overlap = min(endA, endB) - startB, or 'inside the X stay' |
| N8-5 | A moved stop's end time = T's start + your length (matches neither plan) | use T's end, or your start + length |
| N8-4 | Stop page's 'best day' names a day T leaves the stop out | pick the best day among days T plans it, or say T leaves it out |
| N8-3 | Planner and Feeds describe the same camera picture in different words (times now agree, fixed in solver-actions) | one wording helper for both |
| N8-6 | Tell T examples ignore the day ('dinner at 7' on a day with a booked dinner at 7) | build examples from the day's rows |

## C. Unproven / data (recheck on the next sweep)

T13 fine-in-cloud stop 5% vs its page Toss-up; T5b Jenny Lake no chance;
NEW-6 'Use T's plan' when T scores below your list; N7-8 Thu Shane no
temperature; S17 Swan Lake climb given three ways (data); R4-3 / S18 shot
names (data: look-alike Moulton names, 'beach ahot', 't a mouton').

## D. Planner side (server; nothing changes without Phil's OK)

1. DONE 3 Dec (applied). Re-plan before dawn routes to 'tomorrow on' (`planner_t_replan_one`;
   fix written as `supabase/migrations/20261202140000_replan_before_dawn.sql`,
   NOT applied; dry test on the robot trip, then ask Phil).
2. N7-3: the camera-look build loses the dawn conditioning before 9 AM.
3. The camera look chains no rest-of-trip draft (later days wait for the
   10:30 refresh).
4. Seen on the robot trip: after an Accept on the last day a new entry got a
   position after the time-locked 'JAC — Depart'; T's last-day plan held Snake
   River and Glacier View twice.

## E. Not a problem (checked, wrong claims)

N6-4 (robot label), N6-5 (T's legs add up), N7-10, N5-5.
