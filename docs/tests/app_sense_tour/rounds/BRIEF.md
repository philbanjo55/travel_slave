# Walk-through fixes: shared brief (read all of it first)

Phil (the owner, a photographer, not a programmer) read 50 findings from a screen-by-screen walk through his TEST app
(React Native / Expo, TypeScript, `src/`). He said: fix them, prove each on the emulator, nothing goes to his phone
until proven. You are one of three helpers, each with its own git worktree and its own list. I (the main session)
merge the three, run the emulator and report to Phil.

## Evidence (read what your items cite before changing code)
- The 50 items, with what was seen and the intended fix: `/home/user/travel_slave/docs/tests/app_sense_tour/combined_findings.py`
- The four independent reviewers' reports, with exact quotes from the screens: `/home/user/travel_slave/docs/tests/app_sense_tour/{A_trip_pages,B_stop_pages_1,C_stop_pages_2,D_last_screens}.md`
- The screenshots themselves (JPG, read them with the Read tool) and every screen's text:
  `/tmp/claude-0/-home-user/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/tour/deep/{A_trip_pages,B_stop_pages_1,C_stop_pages_2,D_leg2}/` (each has `_screen_texts.txt`).
  They were taken on trip "Teton Live" (`7e57bed0-0000-4000-8000-000000000003`) on Mon 30 Nov 2026 about 8 PM Jackson time; trip days Fri 27 Nov - Thu 3 Dec.
- Project notes: `/home/user/travel_slave/CLAUDE.md` (long; search it for the feature you are touching rather than reading it all).

## Rules
1. Work ONLY in your own worktree (path in your task). Commit there, on your branch, as often as you like. NEVER push. NEVER touch `/home/user/travel_slave` (the main checkout) or another helper's worktree.
2. Edit only the files your task lists as yours. If a fix truly needs a file owned by another helper, do NOT edit it: describe the exact change needed in your final report. Shared helper `src/services/bestDay.ts` (`bestDayAhead`) is there for everyone to import; only helper A may edit it.
3. The database is live and shared. You may READ it (script below). Do NOT write to it, do NOT apply migrations, do NOT deploy edge functions. If a fix needs a database function or an edge function changed, write the migration file (`supabase/migrations/2026120110xxxx_<name>.sql`, A uses 101xxx, B 102xxx, C 103xxx) or edit the function's code in your worktree, and say so in your report: I apply / deploy after review.
   - Read SQL: `/tmp/claude-0/-home-user-travel-slave/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/speed/q.sh "<one select>"` (returns JSON). Avoid the words `drop` and `delete from` in SQL text.
   - Never DELETE from `stops`. Never change the planner "T" itself: no edits to `supabase/functions/solver-replay*`, `planner_t_trips`, `replay_*` functions, or how T plans. These fixes are about what the APP SHOWS.
4. Phil's standing rules for the app: no long text on screen; plain words (no codes, no jargon, no internal names); times shown in the TRIP's time zone via the existing helpers (`clockAt`, `dateAt`, `useTripClock` in `src/services/planner.ts` / `tripClock.ts`), never `new Date()` formatted in phone time; keep the app's existing look (`src/theme.ts`).
5. One number called CHANCE. Phil decided (30 Nov): every stop shows ONE chance = the chance the peaks are out at that time, from T's own weather sources (`visit.peaks` on T's plans; where a visit has none, the day's sky from RPC `t_day_sky` via `fetchDaySky` / `skyAt` in `src/services/planner.ts`). The four words follow that number (`verdictOf` in `plannerWords.ts`: Good bet 70+, Toss-up 40-69, Long shot 10-39, Skip under 10). A "fine in cloud" stop shows the same number plus a "Fine in cloud" badge and no verdict word. Any screen that shows a different number or word for the same stop at the same time is a bug. Helper A makes the plan loaders carry this one number as `visit.p_good` (see A's task); B and C: read `p_good` / the hint as today and do not invent another source.
6. A day or a visit that is over is history: it shows what was there and what Phil marked, and nothing to act on (no advice, no "best day", no chance words as if still ahead).
7. Keep accessibility labels the emulator tests rely on unless your item requires a change; when you change or add a visible text or label, LIST old -> new in your report (the test script must be updated).
8. Type check before every commit: `npx tsc --noEmit -p . 2>&1 | grep "^src/"` must print nothing (errors under `tools/` and `supabase/` are old and not yours).
9. Where logic is pure (no React), add a small test like `tools/day_number/day_ten_test.ts` and run it (`npx tsx <file>` or `npx ts-node`; see how that file says to run it).
10. Root cause first. Several items say "find out why": use the read-only SQL and the code to find the real cause and fix THAT; do not paper over it. If the cause is data on the practice trip (not code), say so and propose the data fix; do not write data.
11. Do not "fix" by deleting a feature unless your task says so.

## Final report (your last message; it is all I see)
For EACH item id on your list: status (fixed / partly / not fixed / not a bug), the root cause in one or two plain sentences, what you changed (files), what the screen now says (old text -> new text), and how the emulator can PROVE it (which screen, what text must / must not be there). Then: migrations or function edits waiting for me, changes you need in files you do not own, anything you are unsure about, and your branch's last commit id. Plain words, no padding.
