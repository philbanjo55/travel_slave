# solver-replay-lab: the test lane

A second copy of the planner (Phil, 18 Nov 2026: "build the lane and put ideal light on it"). Runs whose
config has `lane: 'lab'` are sent here by `replay_run_tick` (`replay_fn_url`); every other run, the live T
runs included, keeps going to `solver-replay`, which nobody touches for an experiment.

- Deploy experiments here freely (`supabase functions deploy solver-replay-lab ...`); keep this folder = deployed.
- A lab run never reaches the app: it is not a publish run in the database (config `publish` false, so no
  "the trip's T run" lookup can pick it), `as_app: true` makes it plan like the live T run in memory (Phil's
  ticks and notes), `publish()` writes nothing and one-pass starts no rest-of-trip draft from it, and this
  function refuses any run without `lane: 'lab'`.
- Live experiments: a row in `planner_lab` (trip, name, extra switches). Cron `planner-lab-follow` (every
  10 min) copies the trip's live T run at a night boundary (T's own state) as `lab_<name>`, plans 10 min after T.
- Bench: any replay run with `lane: 'lab'` in its config.
- A winner moves into `solver-replay` once, after a bench run shows its switch-off plans are identical.

Today's lab code = `solver-replay` (a42bf90e) + the ideal-light bits (`ideal` 655360, `ideal_strong` 1310720) + the lab guards.

`outing_search.ts` (2 Dec 2026): the every-place planner's outing-day search, moved out of `index.ts` so it can be
tested alone (`deno run --no-lock tools/missed_first/outing_search_test.ts`: with `missed_first` off it gives the old
inline search's answer, call for call, on 60,000 random cases). Run config `missed_first` (+ `missed_min`, default 0.3):
a long GOD / S place visited and missed gets a day ahead of lower-tier outings on the days it has a fair chance;
`stats.missed_first` per night. Lab only, not in `solver-replay`.

`photo_first`, `sunrise_start`, `mc_dedupe` (6 Dec 2026, lab only, off by default; `docs/tests/photo_first_2026-12-06.md`,
`tools/photo_first/`): the Monte Carlo's later days counted every stop entry of a place in full (`mc_dedupe` fixes it);
no stop before sunrise except a GOD / S photo place (`sunrise_start`); tomorrow built around the photo places, long
ones included, with lower outings only in free daylight on a good photo day (`photo_first`, `stats.photo_first`).
Lab fixtures for reproducing a live night: `lab_asof` (read only builds made up to that time), `lab_set`
({stop_id: {dur, tier, shot_status, shot_value}} input overrides), `lab_dbg` (polish shortlist and the photo-first
decision in the pending state). All three are read only for runs with `lane: 'lab'`.
