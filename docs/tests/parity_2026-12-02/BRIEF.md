# Parity check of the TEST app (read only)

Goal (Phil, 30 Nov 2026): "every place the same thing shows must be fed by the
same source". Wherever one fact (a stop's weather, its chance, a day's number,
a time, a drive time, a rating / setting, a shot mark, a count, which T plan,
today / the clock, photos and shots, a saved offline copy) appears in more than
one place in the TEST app, it must come from ONE source, so the two places can
never disagree. For weather and chance the source must be T's own 7 forecast
sources (T's newest build), never a single model.

You are one of two independent reviewers. Do your own work; do not look for or
read another reviewer's output under scratchpad/parity/ other than your own
folder.

## Where things are

- App code = the TEST app as shipped: /home/user/travel_slave/src (branch
  ccr-dba965ff-afy6cz; `OPTION3_UI` / `IS_TEST_APP` paths are the ones that
  show). Read-only: do NOT edit, commit, push or branch anything.
- Project notes: /home/user/travel_slave/CLAUDE.md (long; skim the parts on the
  TEST app, Option 3 look, stop card, day number, weather).
- Live database definitions (RPCs the app calls: t_day_sky, t_stop_curve,
  t_week_audit, planner_t_refresh_status, solver_stop_curve, trip_sun_plan,
  claude_spend_summary...) and the edge function `solver-actions`
  (supabase/functions/solver-actions/index.ts in the repo = deployed).
  Read a function's live source with:
  `bash /tmp/claude-0/-home-user-travel-slave/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/speed/q.sh "select pg_get_functiondef('public.t_day_sky'::regproc)"`
  READ ONLY: only SELECT statements. Never write, update, insert, delete.
- Real screens from the latest emulator tour (run 19, robot / Teton Live
  trip): /tmp/claude-0/-home-user/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/sense/after19/{a,b,proof}
  (PNG/JPG screenshots + any text dumps). Use them to see what Phil sees and
  to find concrete disagreements between two screens.

## What to produce

In your folder (given in your prompt) write `parity.json` (a list) and a short
`parity.md` summary. One entry per FACT that shows in 2+ places:

{
 "id": "P-..", "fact": "plain words, e.g. 'a stop's chance the peaks are out'",
 "places": [{"where": "screen / component (file:line)", "source": "what feeds it, down to the table / RPC / field / function", "shown_as": "how it reads"}],
 "same_source": true | false,
 "mismatch": "if false: how the two can disagree, with a concrete example from the screenshots or live data when you can find one",
 "single_model": true | false   (weather / chance fed by one model instead of T's 7),
 "severity": "high (Phil sees two different answers to one question) | medium (can differ in some states: offline, stale cache, mid re-plan, other time zone) | low (wording only)",
 "fix_idea": "one line: which source both should read"
}

Cover at least these families: weather (temp, cloud, rain, wind, words,
hourly strip, day weather), chance / verdict word, day number and week tiles,
times (stop times, T's times, best window, sunrise/sunset, now line, 'leave
by'), drive times and overlaps, ratings and settings (tier, light, fog, fine
under cloud, starred shot), shot marks (nailed / go back / missed), counts
("N changes", "x to shoot", stops in / out), which T plan a screen uses
(evening / morning / camera / re-plan / week draft), today and the clock
(trip zone vs phone zone), camera pictures and their times/readings (trip
page, stop page hero, Feeds, Planner strip), photos and shots on repeat visits,
and what the phone's saved (offline) copy shows vs the live one.

Be concrete: cite file:line for every place, and prefer facts you checked
(code you read, a screenshot, a live query) over guesses; mark guesses as
such. Plain words. When done, reply with a 10-line summary: how many facts,
how many not same-source, the top 5 mismatches.
