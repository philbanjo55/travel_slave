# Week tiles said "no plan" after the roll (Teton Live, 4 Dec 2026)

## 1. Plain words

- What Phil saw: after Teton Live started its new week, every day tile said "no plan", but Friday's bar showed T's plan.
- Why: the phone opens the trip from its saved copy first, and that copy still had last week's dates (27 Nov - 3 Dec).
  The week of plans was read for those old dates, and the app kept that read for a minute without checking the dates
  had changed. So every new date (4-10 Dec) had no plan in it. The day bar reads its own day, so it was right.
- The same stale read made the top line say "T planned 5 h ago" (should be 47 min) and end in a bare "· forecast".
- Fix (app only, 3 lines): the saved week read is reused only for the same trip dates. A Re-plan fixed it on his phone
  because a Re-plan always reads the week fresh.
- "Ends after sunset" is not a broken rule: T plans to dark (5:18 PM) on purpose; the warning only names it.

## 2. Evidence

Server (Teton Live `7e57bed0-...0003`, `solver_runs`, `stats.kind='day'`, T runs):
- 07:05:11-07:05:22 UTC: evening plan for 4 Dec (`772c1d33`, step night) + week drafts 5-10 Dec (light only).
- 11:31:14-11:31:21 UTC: week drafts 5-10 Dec on the forecast (`21caf78d`, `74fa409c`, `477d47f1`, `7ac74ac9`, `aa5bad51`, `84e1759e`).
- 12:18:59 UTC: `c55643d3` step now (Phil's Re-plan), 12:19:42-49 new drafts 5-10 Dec.
- So at 12:18 UTC the server had a T plan for every day 4-10 Dec. The newest 150 day runs the app reads (`fetchDayRuns`)
  also hold the old round's dates 29 Nov - 3 Dec.

Phone (`app_logs`, TEST package, non-emulator rows):
- Phil's last trip load before the roll: 3 Dec 17:05:31 UTC ("Photo cache complete", which follows `cacheFullTrip`).
  So the trip saved on his phone had the old dates 27 Nov - 3 Dec.
- 4 Dec 12:17:50 launch (old update), 12:17:56 launch (update 01a23f81 = sweep 2), 12:18:10 trip load done,
  12:18:59 his Re-plan.

Code (work branch `ccr-dba965ff-afy6cz`, 403b775):
- `src/store/tripStore.ts:128-133` loadTrip shows the saved trip first (`getCachedFullTrip`), then `fetchFullTrip` (141).
- `src/components/planner/DayPlannerHints.tsx:173-223` `useDayPlanner`: effect deps `[tripId, date, reads]`; it calls
  `tripWeek(tripId, daysRef.current, fresh)` (199). The first run uses the saved trip (old dates, Day 1 = 27 Nov); when
  the fresh trip arrives the open date becomes 4 Dec and it runs again.
- `src/services/plannerWeek.ts:56-64` `tripWeek`: one cache entry per trip id for 60 s, whatever `days` it is given.
- `src/services/plannerWeek.ts:20-23` `fetchTWeek` keeps only runs whose date is in the `days` it was given
  (`dayNo.has(date)`), so a read made with the old days holds 29 Nov - 3 Dec only.
- `src/components/planner/Option3.tsx:168-169, 216` a tile whose date has no `best` in the week reads "no plan".
- `src/screens/TripScreen.tsx:335-339` "T planned ..." = newest run among the open day's run and the week's runs;
  `:354-361` `forecastTo` = last week day ahead on a forecast; none ahead -> `Option3.tsx:106` falls back to the bare word
  'forecast'.
- `onPlanLanded` (DayPlannerHints 167) sets `fresh`, so the next `tripWeek` skips the cache: why Re-plan healed it.

Every symptom matches the stale week and nothing else:
- tiles 4-8 Dec "no plan" (no new date in the week),
- day bar right (it reads its own date with `fetchDayRuns`, not the week),
- "T planned 5 h ago": newest run = 4 Dec 07:05 evening plan; the week's 11:31 drafts were not in it (else "47 min ago"),
- "T's forecast 47 min old" is the separate forecast age (11:31 refresh), so that part was right,
- "· forecast" with nothing after it: `forecastTo` null because the stale week had no day >= 4 Dec.

Reproduction (pure code, scratchpad, real `plannerWeek.ts` with stubbed network; fixture = the run times above):
`/tmp/claude-0/-home-user-travel-slave/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/tiles/test.ts`
(build: `npx esbuild test.ts --bundle --platform=node --format=esm --outfile=t.mjs --alias:react=./stub_rn.js --alias:react-native=./stub_rn.js --alias:@react-navigation/native=./stub_rn.js && node t.mjs`)

```
current code -> 2026-12-04:no plan 2026-12-05:no plan 2026-12-06:no plan 2026-12-07:no plan 2026-12-08:no plan
current code newest T run in week: 2026-12-03T19:55:01Z
fixed copy  -> 2026-12-04:planned ... 2026-12-08:planned
fixed copy newest T run in week: 2026-12-04T11:31:25Z
after Re-plan (fresh read): planned in both
ALL PASS
```

## 3. Root cause

`tripWeek`'s one-minute shared copy is keyed by trip id only. After a practice roll, the first read is made with the
phone's saved trip (last round's dates) and filtered to those dates; the second read a second later, with the fresh
trip's dates, gets that same copy back. Nothing reads the week again until the page loses / regains focus after a
minute, the app comes back to the front after a minute, or a Re-plan lands.

Proved: the code path and the reproduction; the server had every plan; Phil's saved trip predates the roll.
Suspected (not seen on his phone): the order of the two reads. The bug needs the first read (saved trip) to reach
`tripWeek` before the fresh trip renders (`daysRef.current` is read at call time). With the saved trip on screen first
and three network calls before `tripWeek` on both reads, that order is the likely one; it is a race, so it will not
happen every time.

Not the cause: `useTWeek` (deps `days.length`, same length 7 both rounds) is not used anywhere in `src/`. The day
plan saved on the phone (`saveDayPlanner`) is keyed by date, so 4 Dec had no old copy.

## 4. Proposed smallest fix

`src/services/plannerWeek.ts` `tripWeek`: remember the trip dates with the cache entry and reuse it only for the same
dates:

```ts
const cache = new Map<string, { at: number; p: Promise<TWeek>; dates: string }>();
export function tripWeek(tripId: string, days: any[], fresh = false): Promise<TWeek> {
  const hit = cache.get(tripId);
  const dates = days.map((d: any) => d?.date).filter(Boolean).join(',');
  if (!fresh && hit && hit.dates === dates && Date.now() - hit.at < 60_000) return hit.p;
  const p = fetchTWeek(tripId, days);
  cache.set(tripId, { at: Date.now(), p, dates });
  ...
```

Tested: scratch copy above (current code fails as on the phone, fixed copy shows every day planned and the newest run
11:31). Not run on the emulator; not changed on the work branch. Emulator check to add: start the app on the robot trip
with a saved trip copy whose dates are a week older (or shift the saved copy's dates before launch), then read the tiles.

Optional, same item: `Option3.tsx:106` drop the bare 'forecast' when `forecastTo` is null (show nothing, or
"forecast for today"), so a missing week can never leave a dangling word.

What Phil would see: right after a roll (and any time the dates change) the tiles show T's numbers at once, the top line
says when T last planned the week ("47 min ago") and "forecast reaches ..." instead of a bare "forecast".

"T's plan ends after sunset: Teton Point Turnout to 5:00 PM (sunset 4:45 PM, dark 5:18 PM)": not a contradiction.
T's rule is done by civil dusk (Phil chose "Dusk" on 2 Dec after the sunset / glow test); 5:00 PM is 18 min before dark.
The line was worded this way on purpose in round 15 (R3-4) and names both times. If Phil finds it alarming, the
option is to warn only when a visit ends after dark (his call; display only, T unchanged).

## 5. Risk, real trip

- Risk of the fix: tiny. A trip whose dates change makes one more read of the week (two small queries); same dates =
  same sharing as now.
- Real trip (29 Dec - 4 Jan): its dates do not roll, so this exact case does not happen there. It could happen if the
  trip's dates are edited or a day is added while the app holds a saved copy, and it happens on Teton Live after every
  roll (every 7 days) until the fix ships.
