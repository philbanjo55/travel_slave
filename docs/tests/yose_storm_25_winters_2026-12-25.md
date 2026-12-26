# The fly rule on past winters, second forecast (25 Dec 2026, Y62)

Phil: "do the more tests", "we gotta find a way to get the past winters faster". Data: ECMWF 20-year reforecasts (10 versions, 1.5 degree) from the public WeatherBench 2 bucket, 6,020 runs, starts 1996-2021, fetched in 5 minutes (branch `claude/ecrefc-data`, workflow `ecrefc-fetch`). About 21 winters gradable (Nov 1999 on). Study, choices written before any trip was run, and three independent checks: `tools/yose_storm/studies/european_reforecast/`.

| How many versions agreed | Trips | Prize on paper | 90% range |
|---|---|---|---|
| 9-10 of 10 (strong) | 8 | 7 | 53-99% |
| 6-8 of 10 (possible) | 24 | 19 (21 when the camera pictures are counted) | 61-91% |
| 3-5 of 10, no call | 28 | 15 | |
| 0-2 of 10, no call | 160 | 30 | a random trip of the same length: 16% |

**What holds**
- The rule works on a second forecast: when it calls, the trip usually pays; with 0-2 of 10 it is close to a random trip.
- Strong is NOT shown to be better than possible here (+9 points, 90% range -16 to +33).
- It is very selective: strong calls caught 8 of 61 good storms, 6+ of 10 caught 24.
- No reason to change the live rule.

**Limits**
- 8 strong trips; under the 10 set beforehand as the least that says something. The number of strong calls moves with the snow scale and grid cell (4 to 19); the pay rate stays 82-100%.
- Same winters the rule was built on: only the forecast is new. It says nothing direct about the American 31-version count.
- One strong prize (Feb 2000) came from a later storm in the extra days: on the storm called, 6 of 8. One miss (Mar 2011): the roads were shut.
- Paper prizes ignore closures: with the park known open (Nov 2010 on) strong 2 of 3, possible 8 of 11.

**Checks (three, blind to each other)**
- A rebuilt it from raw data: same trips, same results. Found: 30 (not 27) of 32 storms paid at a 9+ count; the "random trip" yardstick in RESULTS.md point 3 was mismatched (16%, not 18-22%).
- B graded all 32 trips from station files and pictures: paper grades agree 32 of 32; pictures turn two possible misses (24 Nov 2016, 24 Nov 2019) into shot mornings; strong 5 of 7 prizes seen in pictures. "In before the snow 5 of 8" is 8 of 8 for the storm that mattered. The station's March 2011 snow looks dated a day early.
- C looked for look-ahead, date slips and double counting: none that changes a headline. RESULTS.md is left as the study wrote it; this page is the corrected reading.

## One trip a winter: take "possible" calls earlier than mid-February? (25 Dec 2026, Phil: "can't we see a way to hit all of them"; "didn't it say the lesser options")

Three independent counts (scripts in `checks/onetrip/`). Winters with the shot, one trip a winter:

| Record | Possible from 15 Feb (agreed plan) | Possible from 1 Jan |
|---|---|---|
| European, 20 winters, on paper | 10 | 15 (14 by pictures) |
| American 5 versions, 21 winters, closures counted | 11 | 13 |
| American 21/31 versions (what makes the calls), 10 winters, closures counted | 5 (7 best case) | 5 (7 best case) |

- The first two sets are the same storms: about 27 separate winters in all. Best estimate over them, closures and the March fallback counted: +2.5 to +3.2 winters of 27 (about 1 in 8 to 10), all from 5 winters before 2017. Not proven.
- Going early used the trip before a strong call in 3 of 20 winters; all 3 early trips paid. One loss in the 5-version set (2012).
- A possible call is about 8 in 10 on paper, 4 to 6 in 10 with cameras and closures. 1 January is a convenience, not a finding.
- Closures hit 2 of 7 strong trips in recent winters: a room inside and spare days matter. Never fly while the park is shut.
- The live watcher already calls when EITHER forecast agrees; a 5 in 10 bar adds nothing.
- **Lead, untested:** strong "late, but fly today" calls taken all season: +5 / -0 on the old sets, +1 / -1 on the recent one (strong late record there 2 of 4). One of about 15 variants tried: needs its own test.
