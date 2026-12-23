# Storm watcher: the five improvements, results (23 Dec 2026)

Phil, 23 Dec: "do all the improvements too". Each was studied on past storms, then all four studies were re-done by three independent checkers who recomputed the numbers with their own code and did not see each other's work. Where they agree is reported here. Nothing in the live watcher was changed by this work; the changes proposed at the end wait for Phil.

Study files: `tools/yose_storm/studies/` (closures, rain_snow, afternoon_read, grid_point). Scoreboard: `yose_storm_scoreboard.md`.

## Y52 Scoreboard: live

Every logged call is graded against the valley cameras. First graded storm, 20-21 Dec 2026: Tue 22 Dec was a clear day with snow on the cameras. The be-in-first rule could not have caught it (2 of 50 versions on Friday, 32 of 50 on Saturday with snow the next day); the older arrive-on-the-last-storm-day plan would have. The American forecast never saw it.

## Y53 Afternoon second read: no rule; at most a line of information

49 afternoon (12 UTC) American runs fetched for the 10 call mornings and the near-misses. All three checkers recomputed the counts and got the same.

| Morning | Morning level, count of 31 | Afternoon count | Outcome (paper) |
|---|---|---|---|
| 22 Jan 2021 | POSSIBLE 19 | 17 | prize (park closed) |
| 10 Dec 2021 | FLY 30 | 30 | prize |
| 6 Dec 2022 | POSSIBLE 21 | 21 | prize |
| 19 Feb 2023 | POSSIBLE 23 | 24 | miss |
| 2 Mar 2023 | POSSIBLE 19 | 29 | prize (park closed) |
| 26 Mar 2023 | POSSIBLE 20 | 21 | miss |
| 27 Feb 2024 | FLY 28 | 30 | prize |
| 9 Mar 2025 | POSSIBLE 26 | 27 | prize |
| 10 Mar 2025 | FLY 29 | 28 (said "too late": wrong) | prize |
| 13 Feb 2026 | FLY 29 | 23 | prize |

- As a veto it only loses: the 4 FLY calls were 4 prizes; an afternoon bar of 8-9 in 10 drops 13 Feb 2026, a prize. The two misses read 24 and 21 in the afternoon, level with the prizes.
- The count for the same clear day moves by about 5 versions (standard deviation) between the morning and afternoon runs. "Cleared the bar by one version" is inside that noise, and the wobble did not predict outcomes.
- The one time the afternoon run said the storm would start a day early, it was wrong.
- Possible upgrades seen once each (not rules): a POSSIBLE raised to 29 of 31 in the afternoon (2 Mar 2023, a prize on paper, park closed); a near-miss morning raised over the bar (4 Nov 2022: 17 to 24, a prize, in first).
- Ten calls, one forecast system: not enough to adopt or reject a rule.

## Y54 Rain or snow on the valley floor: leave the snow reading; add a rain-risk line; fix a bad stretch in the truth

- **Bad data found:** the valley station file holds another site's reports on 2-14 Jan 2024 (minimums to -25 C, 24 in on the ground while Hetch Hetchy had 0-7 in). No other stretch in the record has the signature. Dropped in `chase.load_station` (tests and fits only; the live watcher does not read the station). Every trip result is unchanged (15 / 12, 8 / 8).
- **The scales stay.** Refitting without those rows gives 0.663 (American, now 0.725) and 0.791 (European, now 0.907). All three checkers: keep the present ones. The refit is inside the fit's own noise (0.64-0.74 and 0.55-0.91 resampling winters); it drops two POSSIBLE calls that were prizes and no miss; FLY TOMORROW calls are identical at any American scale from 0.63 to 0.80; and the 5 in bar and the 6 / 9 in 10 levels were tuned with the present scale.
- **The snow curve** gives about 0.6 of the real snow in cold storms and about twice too much in warm ones. Refitting it does not improve trips (it turns two misses into strong calls), and no other field in the public files (700 hPa or 2 m temperature, the model's freezing level) separates rain from snow better than what is used now.
- **A rain-risk line is worth showing, as information:** storms first called with the storm's 850 hPa temperature over +1.5 C gave 3 in+ in 12 of 34 (5-version record), against 20 of 31 under 0 C. It would not have caught the 26 Mar 2023 miss (a cold storm), and none of the 15 tested trips was that warm, so it is no veto.
- Every strong call in the test came from the American forecast; the European never reached 9 in 10 in its three stored winters.

## Y55 The American forecast's grid point: keep it

79 run-days fetched with all four corner points. No corner and no blend beats the stored point (37.5N 119.5W): skill for 3 in+ and 5 in+ within 0.01 of each other; with the truth fixed the stored point is the best. The corner most like the valley on paper (38.0N 120.0W) changes 5-6 of the 10 call mornings and turns two strong prize calls into lesser ones.

## Y56 When the park closes

Closures and near-closures, November-April, since 2010 (`studies/closures/closures_full.csv`, 23 rows with sources; the facts marked * were read on the park's own pages by the checkers):

| When | What | Cause | People inside | Notice |
|---|---|---|---|---|
| 20-24 Mar 2011 | every road shut (not a formal closure) * | 3.5 ft of snow, no power | hundreds escorted or evacuated out | none |
| 6-10 Jan 2017 | valley closed * | flood | sent out | hours to a day |
| 6-8 Apr 2018 | valley closed * | flood | asked to leave by 5 PM, reservations cancelled | about a day |
| 5-6 Feb 2019 | every road shut (not formal) | snow, fallen trees | told to stay indoors | none |
| 19-31 Jan 2021 | whole park | wind damage | not confirmed (lodging shut for COVID) | none |
| 25 Feb - 17 Mar 2023 | whole park | record snow | not confirmed | none |
| 1-3 Mar 2024 | whole park | blizzard warning | sent out by noon, refunded | 10-20 hours |
| 19-20 Feb 2026 | whole park | snow load, trees, avalanche risk | guests with a room allowed to stay; Valley Lodge and Ahwahnee open | none |

- Snow and wind closures came with no notice 5 times of 6. Flood closures gave hours to days.
- All four formal whole-park weather closures are 2021 or later: the park closes more readily than it used to.
- On fallen snow, "24 in or more on the valley floor in 3 days" marks 4 of 5 snow closures with 3 false alarms, but it trips on the closure day itself: it describes, it does not warn.
- **The watcher's present closure line never fires.** It is keyed to 24 in in the watcher's own forecast, and that reading never reached 24 in in about 10 winters (it read 8-9 in before the 47 in storm of Feb 2023). A bar of about 15-18 in on the watcher's own reading would have flagged Feb 2019, Feb 2023 (late), Mar 2024 and Feb 2026, with 3-4 false alarms; untested as a rule.
- Two of the tested calls (22 Jan 2021, 2 Mar 2023) were made while the park was already closed: a plain "is the park closed this morning" check removes them.
- Highway 140 was the last road open or the first to reopen most times; its weak point is rockfall, not snow. Rental terms on chains vary; the park requires them to be carried.
- A room inside wins when guests are kept (2026) or the roads are shut around them (2011, 2019), and is worth nothing when the park empties (2024, floods). A refundable room in El Portal is the fallback for that case.

## Proposed changes to the watcher (none applied; Phil decides)

1. **Closure line that works:** a "closure risk" line on every heads-up, possible and fly call, set by Weather Service warnings, a bar of about 16 in on the watcher's own 3-day snow, and whether the park is closed that morning (a call while the park is closed says so first). Say that snow closures usually come with no notice, and what happened to lodge guests in 2024 and 2026.
2. **Rain-risk line:** the storm's temperature and the share of versions too warm for snow on the floor, as information.
3. **Afternoon line (optional):** on a call morning, a second read after 12:30 PM Eastern showing the afternoon count, labelled "moves about 5 versions either way"; never a cancel.
4. **No change** to the scales, the snow curve or the grid point.
5. For the SOP (Y57): what to do with a storm that comes up too fast for the be-in-first plan, like 20-22 Dec 2026.

## Went live 23 Dec 2026, evening (Phil: "do all 3")

- **Closure-risk line** (`closure_risk`: LOW / WATCH / HIGH from Weather Service warnings and a 16 in bar on the watcher's own 3-day snow; the morning task also reads the park's page and says first if the park is closed). Replayed on the forecast alone since Nov 2020: WATCH on 13 of 959 mornings, in 4 spells: Jan 2021 (park already closed), Dec 2021 (stayed open: the one false alarm), Feb 2023 (closure), Feb 2026 (closure). Mar 2024 read 15.8 in, just under; a Blizzard Warning makes it HIGH.
- **Rain-risk line** (`why.rain_risk`): the storm's temperature at snow level and how many versions run warmer than +1.5 C. On 26 Mar 2023 it reads -0.8 C with no warm version, as the study found.
- **Afternoon read** (`watch.py --afternoon`, the 12 UTC runs of both forecasts; scheduled task "Yosemite storm watch (afternoon read)", trig_01Pc2huAxDpzibwPkGEq3qBh, 17:47 UTC = 12:47 PM ET): only on a day whose morning read was FLY TOMORROW, POSSIBLE or UNDER THE BAR; information only. Its counts equal the study's on all ten past call mornings; the live read of both forecasts' 12 UTC runs works (50 + 31 versions, about a minute).
- Tests: `test_watch_extras.py` (12), `test_watch_faults.py` (33), `replay_fly.py` unchanged (8,706 of 8,706; 2,717 of 2,718).

## Would it have caught the last storms? (Phil, 23 Dec; `recent_storms.py`, `results/recent_storms.txt`)

The live watcher's own code, fed both forecasts as it is live, on every morning since Nov 2023, against every clear day with fresh snow in the record (the station to Oct 2026, then the cameras):

| Clear day with fresh snow | Snow | Watcher | Why |
|---|---|---|---|
| Thu 4 Jan 2024 | 6 in | not caught | small storm: never half the versions at 5 in |
| Sun 7 Jan 2024 | 6 in | not caught | small storm: a heads-up a week ahead, never firmed up |
| Thu 8 Feb 2024 | 5 in | not caught | small storm |
| Wed 21 Feb 2024 | 3 in | not caught | small storm |
| **Mon 4 Mar 2024** | 7 in | **FLY TOMORROW on 27 Feb** (3 days of heads-up first) | caught |
| Sat 6 Apr 2024 | 7 in | not caught | April: outside the watch season stored |
| **Sat 15 Mar 2025** | 12 in | **POSSIBLE 9 Mar, FLY TOMORROW 10 Mar** (4 days of heads-up) | caught |
| **Fri 20 Feb 2026** | 30 in | **FLY TOMORROW on 13 Feb** (2 days of heads-up) | caught |
| Tue 22 Dec 2026 (cameras) | not in the record yet | not catchable | went from 2 versions in 50 to 32 in 50 in one morning, snow the next day |

3 of 9 caught: the three biggest storms, each with a strong call and days of warning. The six it did not catch: four small storms (3-6 in) under the 5 in bar, one in April, and one that came up too fast for the be-in-first rule. Calls with no prize in the period: one POSSIBLE (22 Dec 2025), no FLY TOMORROW.
