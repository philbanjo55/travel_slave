# Storm watcher: five independent reviews (23 Dec 2026)

Phil, 23 Dec: "do 5 indemendent searches on how good the tests are/how good the wathcer is, and what we need to do to investigate". Five reviewers, each with a different angle, none seeing the others' work; each recomputed the headline numbers with their own code. Their files: `tools/yose_storm/studies/reviews/`. Nothing in the watcher was changed by the reviews except the afternoon task's time (a fault in something built the same day).

## Scores

| Reviewer | Angle | Trust a FLY TOMORROW call | How complete are the tests |
|---|---|---|---|
| 1 | statistics, test validity | 7 / 10 | 6 / 10 |
| 2 | meteorology, how others do it | 7 / 10 | 5 / 10 |
| 3 | every prize day in 10 winters | 7 / 10 | 6 / 10 |
| 4 | operations, end to end | 6.5 / 10 (the call about 8, the trip around it unproven) | 4.5 / 10 |
| 5 | the test suite and the code | 7 / 10 from the American forecast, 4 / 10 from the European alone | 5 / 10 |

## What all five found solid

- Every reviewer reproduced the headline: 8 strong calls, 8 strict prizes, all in before the snow, no false strong call. They are 8 separate storms in 7 winters; the 8 prize days stand on the valley station's own snow and the cameras.
- The watcher's code does what was tested: an independent rebuild sharing no code agrees on every stored day (levels, counts, storm start, dates, the day-old shift).
- The forecast adds a lot over luck: a random 6-day stay gets the prize 14% of the time; flying before every forecast wet spell 20%; with 6 in 10 versions 80%; with 9 in 10, 8 of 8.
- "Dry in the forecast" is a fair stand-in for "the cliffs are visible" (cameras showed the cliffs on 97-99% of such days), and the clearing is timed within a day in 32 of 33 storms.
- The 9 in 10 bar sits in a natural gap: 8 in 10 adds one trip, a miss.

## What is weak (where two or more reviewers agree, most serious first)

1. **"8 of 8" is a small sample, not a rate.** Honest expectation: about 8 in 10 on paper (range 7 to 9.5), about 7 in 10 with park closures. Another 8 of 8 from the next eight calls is about a 1 in 4 chance. Only 4 of the 8 come from the forecast the watcher reads today; 3 of the 8 cleared the bar by one version; no unseen data is left to test this rule on.
2. **A strong call from the European forecast alone has no track record.** All 8 came from the American one. The European reached 9 in 10 on 11 stored days but never on a decision morning. The two can disagree widely (on the three recent FLY mornings the European stood at 37, 11 and 45 of 51). The first live storm (20 Dec 2026) was exactly this pattern: European 47 of 50, American 3 of 31.
3. **It catches about 1 clear-with-fresh-snow day in 5** (8 of 36-38 in 10 winters), and none in the two snowiest winters (2019, 2023). Why the rest were missed: forecast under the 5 in bar (12), storm trains with no dry day to get in (5), agreed too late (4), never agreed (2), April (2), not seen at all (1). Twelve more were called but only as LATE.
4. **"LATE" is sometimes wrong, because rain or a flurry counts as "the storm has started".** Dec 2022 (15 in): 31 of 31 versions, labelled LATE; the real snow came three dry days later. Phil's rule is about snow, not rain.
5. **The 20-22 Dec 2026 miss was not a storm that came up in one morning** (corrects the scoreboard). Both forecasts had the storm three days out (45 of 50 and 22 of 31 versions with half an inch of water or more). What moved was about 1 C: the middle snow reading went from 2.7 to 5.4 in, across the 5 in bar, and the count jumped from 2 to 32. Six of ten POSSIBLE calls and three of eight FLY calls would drop under their bar if the forecast were 1 C warmer; the forecasts' own temperature error is 1.4 C at 3 days.
6. **The call lives on one morning, and a half-failed read can sound like a quiet day.** If the American forecast is unreadable on the three recent FLY mornings they read POSSIBLE, POSSIBLE and none, and the message would say "No storm worth chasing" plus one line. Reading yesterday's run instead keeps only half of the 8.
7. **Nothing tells Phil if the watcher stops.** One scheduled task, push only. A dead watcher and a quiet day may look the same. A missed morning cannot be made up: the next morning reads LATE.
8. **POSSIBLE is weaker than quoted:** about 1 in 4 with the park open (2 of 8 that never became a strong call), 4 or 5 of 8-9 on paper.
9. **The tests of the live script catch about half of deliberately planted bugs** (58 of 127; 81% with the reviewer's added tests). The replay, the strongest check, has no pass/fail. The download is not tested at all (a units slip would read as a quiet day). The two forecasts were never tested together.
10. **Faults found in the live script and its message** (none changes a level on any stored day): the 25-minute limit does not stop a hanging run; the morning after a call the verdict still reads LATE; `clear_day` is the first day of a two-day window and was a snow day on 3 of 4 stored FLY mornings (the right fields are `clear_day_most_likely` and `stay_through`); the same storm can be listed twice; the afternoon read carries its own verdict word, which reads as a downgrade; the afternoon task fired before the European run exists (fixed: now 20:37 UTC).
11. **Nothing between the message and the photograph has been tested:** flights at a day's notice, the car and chains, the room, remote work from the lodge (wifi in rooms is unconfirmed; the valley has lost power for days in storms), the low road (rockfall), getting home (Fresno morning fog in December and January).

## Investigations, ranked (what, how long, what would change the plan)

1. **Replay the Weather Service's own blended forecast (the National Blend of Models)** at the valley for about 250 mornings: public archive from 2020, snow, snow level and sky cover to 11 days. About 2 days. It held the Dec 2026 storm steadily (5-7 in on five straight mornings) and read 36 in before Feb 2026 (30 fell; the watcher read 20). If it flags half the missed 5 in+ prizes earlier, it becomes a second trigger and the closure reading.
2. **More winters of the big forecasts** (the TIGGE archive: European 50 versions from 2006, American 21 versions 2007-2016; needs a free research account): about 17 more winters, perhaps 10-15 more strong calls, and the first test of European-only calls. 1-2 days. If strong calls come in under about 75%, or European-only calls do badly, the rule changes (require the American at 6 in 10, or raise the bar).
3. **Snow start, not rain start,** for the timing test, on the 20-winter record: 1 day. Used beside the present test it gives 9 trips, 9 prizes on the big forecasts (adds Dec 2022). And show the count at plus and minus 1 C on every call (half a day).
4. **A "drive in during the storm" fallback** for 9 in 10 calls that come LATE: it adds 16 trips and 12 prizes in 10 winters (the biggest lever), but 15 of the 16 drive in after snow has fallen and 4 arrive with the park or roads shut. Needs the chain-control and closure history of Highway 140 for those days: 2-3 days.
5. **A long-storm rule** (arrive at a lull, stay 7-10 days): Feb 2019 alone had three prize days in one two-week spell. 1 day.
6. **An operations dry run in January:** price and time a real next-day trip; read the fare rule on the booking screen; Turo hosts and chains; lodge rooms at a day's notice and wifi in the rooms; push a replayed FLY TOMORROW to the phone; switch the task off one morning and see whether anything says so. Half a day of Phil's time plus mine.
7. **Harden the tests:** make the replay fail loudly, add two-forecast tests, a recorded real download as a fixture, the independent rebuild run nightly. 1 day.
8. Small ones: April forecasts (2 of 38 prize days fall there); grade 22 Dec 2025 from the cameras; look at the 8 prize mornings by eye; when the two forecasts disagree on the start, which was right.

## Proposed changes now (Phil decides; none applied except the afternoon time)

- Fix the faults in the script and message (item 10), and make a missing forecast lead the message with a re-read, instead of sounding quiet.
- A daily heartbeat he actually receives, and email as a second channel for calls.
- Say which forecast leads each call, label a European-only strong call "no track record", show the other forecast's storm start, and how far the count is above the bar.
- Quote the odds honestly: FLY TOMORROW "8 of 8 in the record; expect about 8 in 10 on paper, 7 in 10 with park closures"; POSSIBLE "about 1 in 4 with the park open".
- No change to the bar, the amounts or the scales: no reviewer found a better setting.

## Applied 23 Dec 2026, evening (Phil: "Do everything")

Live watcher: commit `8fd43ec6` of the work branch, pinned in both scheduled tasks (they fetch that commit, not the branch head). `tools/yose_storm/test_all.sh` passes: replay (now pass / fail), 36 fault tests, 13 feature tests, 21 two-forecast tests, and `oracle.py`, the reviewer's independent rebuild, agreeing on every stored day (506 days with both forecasts, 959 American, 506 European).

- Time limit: a `Deadline` that no retry loop can swallow; a hung host now ends the run as ERROR (tested: 2.0 s on a 2 s limit).
- The mornings after a call: verdict TRACKING, with the forecast's own level kept beside it.
- `clear_day_window` (two days) and `clear_day_most_likely` replace `clear_day`; `spare_day` added; the storm total covers the last snow day.
- Every call: `led_by`, `track_record` (American-led = the tested case; European alone = no track record), `strong_bar` / `above_strong_bar`, `if_1c_warmer` / `if_1c_colder`, the other forecast's own level, storm start and wet-tomorrow share; warnings `timing_conflict` and `temperature_edge`.
- One entry per storm in `calls`.
- A forecast missing, a day old, short, or with a tenth of the other's water: `degraded` + `reread_advised`; the task re-reads twice 20 minutes apart and then leads the message with it.
- The download refuses a field that belongs to another run (a stale file under today's name).
- Afternoon: verdict word is AFTERNOON READ only; a missing or failed morning read is said loudly (the afternoon task is the daily check that the morning watch ran); moved to 20:37 UTC, after the European midday run lands.
- Odds wording: FLY TOMORROW "8 of 8 in the record; expect about 8 in 10, 7 in 10 with park closures"; POSSIBLE "about 1 in 4 with the park open".
- Morning task recreated with email as a second channel (it needs "Scheduled task emails" switched on in Settings).

Not done: a second, independent runner (the two tasks share one scheduler); no model set on the tasks.
