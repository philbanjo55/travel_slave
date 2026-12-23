# Storm chase: getting in before the storm, 23 Dec 2026

Phil, 23 Dec: "we have to def arrive a day before the storm how TF am I supposed to get there otherwise". Every earlier test assumed travel on the storm's last day (the day before the first clear day). This note is the first look at the real constraint. Nothing on the live watcher was changed.

First cut `tools/yose_storm/before_storm.py`; three independent checkers (their code in `tools/yose_storm/checks_before_storm/`). Numbers are the 23 GO trips of the big forecasts (about 10 winters), GO called 2-7 days ahead.

## What all three agree on

- **GO at 9 in 10 often comes too late to get in first.** A full day to travel before the storm: 8 of 23 counting any wet day as the storm (rain included), 12 of 23 counting only snow that settled on the valley floor. The snow starts the next day (fly the morning of GO) for 4-5 more. Already snowing or starting that day: 7 to 10.
- **The late ones are the short-notice GOs.** First seen 2-3 days ahead: a full day for 0-1 of 8 (5 prizes of 8). First seen 4+ days ahead: a full day for 8-11 of 15 (15 prizes of 15).
- **Every trip that got in first was a prize** (8 of 8, or 12 of 12).
- **The watcher's present advice, arrive the day before the first clear day, means driving in snow.** All 23 of those days had 1 in+ of new snow on the floor, 21 had 3 in+; median 6 in falling that day.
- **Being in first costs days.** In the day before the snow and out after the clear day is about 5 nights (3 to 11), not 2.
- The first cut's "13 of 23 from get-ready" had hindsight in it (it only counted get-readys that later became a GO, and bridged gaps): 11 of 23 with unbroken mornings.

## Where they differ

- **Checker B (tested earlier triggers):** make the trigger the get-ready level (6 in 10 at 5 in+ with a dry day after, first clear day 3-8 days ahead) and act on the morning the forecast puts the first snow the day after tomorrow with tomorrow dry. Big forecasts: 15 trips (1.6 a winter), all 15 in before the snow, 12 strict prizes, none "nothing", about 5 nights. Rule A under the same limit: 7 trips, 7 prizes. Resampling winters: +0.5 prizes a winter (0.2 to 0.9). 5-version set at its nearest level (3 of 5): 38 trips, 23 prizes, 3 nothing: plan on about 6 in 10.
- **Checker C (red team):** do not move the trigger. Travelling on every get-ready spell with no forecast gate: 33 trips for 24 prizes (73%), 3 nothing, about one more flight a winter at 1 in 3, and it gets him in ahead on only 3-4 more of the 23 storms. Choice is to skip, or drive in under chain rules, on short-notice GOs.
- These are different rules (B gates on the forecast storm start, C does not), so the numbers do not contradict; the recommendations do. B's rule rests on one checker and 15 trips and has not had the full kit (plan first, gauntlet, three checkers).

## Not in the data

- No road, chain-control or closure record. Snow amounts stand in for road conditions.
- Being in before a big storm has its own risk: the park has closed during some of these storms (from memory: the valley around 6-10 Jan 2017 for flooding, the park from 25 Feb 2023 for about three weeks). To verify.
- Staying 5 nights changes the room plan: valley lodging refunds only 7+ days before arrival.

## Open with Phil

How many nights he can do. The before-the-storm plan is about 5 nights against 2.
