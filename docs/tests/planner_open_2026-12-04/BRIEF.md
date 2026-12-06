# Shared brief (4 Dec 2026) — investigation only

Repo: /home/user/travel_slave (work branch ccr-dba965ff-afy6cz = Phil's TEST app). Do NOT commit, push, deploy,
apply migrations, or change live configs (planner_t_trips, live replay_runs, solver-replay). Do not touch Phil's real
trip (5e247891-...). Never DELETE stops rows.

SQL (Supabase Management API, works here):
  bash /tmp/claude-0/-home-user-travel-slave/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/speed/q.sh "<sql>"
Use reads. Writes only inside a block that ends in an exception (rolled back), and only on the robot trip
7e57bed0-0000-4000-8000-000000000004 or the test bed 7e57bed0-0000-4000-8000-000000000001.

Trips: Teton Live 7e57bed0-0000-4000-8000-000000000003 (practice, rolled to Day 1 = Fri 4 Dec 2026 at 07:05 UTC,
America/Denver), robot trip ...0004 (same dates). Live T runs = replay_runs config->>'name' 'app_T'; rest-of-trip drafts
'draft_T'. Published plans: solver_runs (stats.planner 'T', stats.step night|morning|early|now|week) + solver_plans
(rank 0 'your day', rank 1 T's plan).

Code: planner = supabase/functions/solver-replay/index.ts (deployed = repo); lab copy supabase/functions/solver-replay-lab.
A local copy can be served for dry runs: tools/bench_local/worker.ts (see CLAUDE.md "Local bench runner"; deno via
`npm i -g deno@2`). App = src/ (TripScreen, components/planner/Option3.tsx, services/planner*.ts).
CLAUDE.md (long) has the history: search it for the terms in your task rather than reading it all.

Report: write docs/tests/planner_open_2026-12-04/<your file>.md with
  1. Plain-words summary (<= 5 short lines, no jargon) — what Phil sees / what goes wrong, why, proposed fix.
  2. Evidence (ids, times in UTC, query results, file:line).
  3. Root cause.
  4. Proposed smallest fix + how you tested it (dry run / rolled back / local), and what Phil would see change.
  5. Risk, and whether it matters for the real trip 29 Dec - 4 Jan.
Say clearly what you proved vs what you suspect. Final message: the summary + the file path.
