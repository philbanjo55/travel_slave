# T (BL) vs perfect knowledge, 29 Nov 2026

Phil asked (29 Nov): replay past days and score T against a planner that knew the weather.
Perfect knowledge = bench kind `hs3` (3 days planned on what really happened, no every-place rule).
T = `tfF56` / `tfF_nov` (BL: GOD first + ladder + 7-day forecast, walk mode). Same trip settings, same weeks.

| | weeks | GOD good / week | S | A | places | both GODs |
|---|---|---|---|---|---|---|
| Perfect knowledge, winters (`hsBL56`) | 56 | 1.86 | 2.96 | 3.95 | 13.5 | 48 |
| T BL, winters (`tfF56`) | 56 | 1.80 | 2.88 | 3.84 | 13.7 | 45 |
| T old (`tfA56`) | 56 | 1.71 | 2.71 | 3.88 | 14.1 | 40 |
| Perfect knowledge, Nov 2026 (`hsBL_nov`) | 10 | 1.90 | 3.40 | 4.90 | 15.1 | 9 |
| T BL, Nov 2026 (`tfF_nov`) | 10 | 1.80 | 3.00 | 4.30 | 14.5 | 9 |

T gets ~97% of the GOD and S shots perfect knowledge gets in the winters; November: 95% of GOD, 88% of S (both GODs
9 of 10 weeks for both). The last November week died 4 times on the edge CPU limit and was finished on the local runner.
GOD / S shots perfect knowledge got and T missed: 16 in 66 weeks. GOD misses (4, winters) are all the Moulton barns:
T went on a day the peaks turned out hidden (0.06-0.3), the hindsight planner picked a clear one. S misses: Shane Cabins 4,
Teton Point 3, Glacier View 1, Teton Park Road 3 (Nov).

Caveat found while scoring: the past-winter score builds were made 4-12 Nov and never scored Teton Park Road (rated S on
20 Nov), so no winter week planned it, perfect knowledge included. Pairs above are still like for like. Fixed by
`20261129340000_light_cache_follows_pins.sql` (real-trip setting changes retire old bench builds); baselines to rerun
after `tfG56` finishes.

## Rerun on today's stops and pins (Teton Park Road included), and the Jenny Lake fixes

Old score builds retired (`20261129340000`), 55 matched winter weeks (one tfI56 week still retrying):

| | GOD good / week | S | A | places | both GODs | A outing missed while a B/C one done | Jenny planned |
|---|---|---|---|---|---|---|---|
| Perfect knowledge (`hsBL2_56`) | 1.85 | 3.80 | 4.40 | 15.2 | 47 | 4 | 49 |
| T today (`tfF2_56`) | 1.78 | 3.65 | 4.20 | 15.2 | 43 | 9 | 46 |
| + tier_protect (`tfH56`) | 1.78 | 3.67 | 4.22 | 15.1 | 43 | 8 | 46 |
| + tier_protect + tier_tol_shot 0.15 (`tfI56`) | 1.76 | 3.65 | 4.24 | 15.1 | 42 | 7 | 46 |

Teton Park Road (S) is now planned every week. Jenny Lake: 46 of 55 weeks in every T version; even perfect knowledge
plans it only 49: with Teton Park Road (S) on the ski days, the A outing is what gives first, which is the GOD / S first
rule. Neither fix plans Jenny more often (they only drop some B outings), and tier_tol_shot costs a little GOD:
both stay off (lab switches only).
