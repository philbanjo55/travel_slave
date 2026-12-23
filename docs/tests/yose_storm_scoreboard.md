# Storm watch scoreboard (backlog Y52)

Phil, 23 Dec 2026: "do all the improvements". Every call the watcher logs is graded against what the valley cameras saw; the station's inches are added when the record catches up (it runs about two months behind). Read only.

How to read it: `STORM_Q=<sql helper> python3 tools/yose_storm/score.py [from-date]` (SQL function `yose_storm_scoreboard`, migration `20261223200000`). A camera day is the four voting valley cameras, 9 AM - 3 PM: clear = cliffs in 60%+ of the pictures, stormy = under 40%, snow = at least half the picture notes mention snow. A prize-like day = clear + snow right after a stormy day.

## First live case: the storm of 20-21 Dec 2026

| Morning | Watcher (replayed on the forecast of that morning) | Cameras that day |
|---|---|---|
| Thu 17 Dec | WATCHING | clear |
| Fri 18 Dec | WATCHING: 2 of 50 European and 2 of 31 American versions called 5 in+ | clear |
| Sat 19 Dec | LATE: 32 of 50 European (American 2 of 31), snow to start Sun 20 | clear |
| Sun 20 Dec | LATE: 47 of 50 European (American 3 of 31), storm under way, clear day Tue 22, about 6 in | clear until dark |
| Mon 21 Dec | none | **stormy** (cliffs in 7% of pictures, snow noted in 96%) |
| Tue 22 Dec | WATCHING (next system) | **clear with snow** (cliffs in 93%, snow noted in 89%): a prize-like day |

Grade: **a prize-like day the be-in-first rule did not catch.** The count went from 2 versions in 50 to 32 in 50 in one morning, with the snow starting the next day: no dry day to get in after any call. Corrected by a reviewer (23 Dec): the storm itself was not a surprise. Both forecasts had it three days out (45 of 50 and 22 of 31 versions with half an inch of water or more on 17 Dec); what moved was about 1 C, which took the middle snow reading from 2.7 to 5.4 in, across the 5 in bar. The Weather Service's blended forecast held it at 5-7 in for five mornings. The older plan (arrive on the storm's last day) would have had a GO on Sun 20 Dec for Tue 22 Dec and, on the cameras, a hit. The American forecast never saw it (3 of 31 at most): the two forecasts can disagree completely. Inches on the floor: not in the record yet.

## Running table

```
Storm watch scoreboard from 2026-12-08

Mornings read: 2. Levels: {'WATCHING': 2}

Calls (heads-up or stronger) and what the cameras saw on the day aimed at and the next:
  none yet

Clear days with snow right after a storm, on camera, and whether the watcher had called them:
  2026-12-22: no call logged before it

Camera days (9 AM - 3 PM, four valley cameras): day, pictures, cliffs visible, snow noted
  2026-12-09   28  100%   46%  clear
  2026-12-10   28  100%   43%  clear
  2026-12-11   28  100%   46%  clear
  2026-12-12   28   89%   25%  clear
  2026-12-13   27  100%   37%  clear
  2026-12-14   28  100%   39%  clear
  2026-12-15   25  100%   32%  clear
  2026-12-16   28  100%   28%  clear
  2026-12-17   28  100%   32%  clear
  2026-12-18   28  100%   25%  clear
  2026-12-19   28  100%   14%  clear
  2026-12-20   28  100%   32%  clear
  2026-12-21   28    7%   96%  stormy + snow
  2026-12-22   28   93%   89%  clear + snow
  2026-12-23   11  100%   45%  clear
```
