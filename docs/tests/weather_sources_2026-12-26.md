# Which weather sources have been right (26 Dec 2026)

Phil: "wondering which weather sources have been more correct". Total cloud against the peaks-out record (`replay_hidden_vote`, cameras for this December), Dec and Jan days, 8 AM - 4 PM, forecasts 1-3 days ahead. Two past winters (124 days) and this December (26 days). Own run plus three independent checkers; all agree.

| Source | Clear days that were good (winters) | Cloudy days that were not good | Rank |
|---|---|---|---|
| UK | 96% | 74% | 0.76 |
| German | 94% | 74% | 0.70 |
| Canadian | 76% | 100% (rarely says it) | 0.68 |
| French | 93% | 71% | 0.60 |
| European | 88% | 73% | 0.58 |
| US (GFS) | 90% | 69% | 0.56 |
| Average of six | 96% | 83% | 0.72 |

- UK and German best, US weakest, Canadian too rosy. No subset beats the average of all on a winter it was not picked on.
- This December: too few good days (about 3 of 25) to rank the sources.
- Hours like Tue 29 Dec (Canadian clear, US overcast, rest mixed): out 61% in the winters (42 days), 29% this December (9 days).
- Not graded: HRRR (no record here).
- Side finding: backlog #68 (Canadian odds dropped at 3, 4, 6 days ahead).

## #68 fix (live 27 Dec 2026 01:05 UTC, Phil: "Fix it now", version BU)
`replay_build` line for `v_fit`: a source with 3 or 4 of the 5 cloud groups keeps its record, the missing group takes the nearest one's odds (before: dropped, crude rule 0 / 100%).
- Odds error (Brier, `tools/trip_odds/fill_bins_eval.py`), winters / December: 3 days ahead 0.166 -> 0.162 / 0.134 -> 0.115; 4 days 0.166 -> 0.159 / 0.168 -> 0.124; 6 days 0.196 -> 0.191 / 0.212 -> 0.150. 1, 2, 5, 7 days ahead: live season unchanged.
- Rolled-back builds: real trip, Teton Live, Faroes Live, Yosemite training. Only the Canadian values (and a source with no record of its own, which borrows the others' average) change; same-day builds identical to the old function run side by side.
- Not done: week bench and gauntlet (bench paused, database 3,410 MB > 3,000).
- Undo: run `docs/tests/replay_build_before_20261227.sql`, version back to BT.
