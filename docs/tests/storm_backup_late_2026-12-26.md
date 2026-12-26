# Storm watch backup alert came late (found 26 Dec 2026)

The backup job on GitHub is set for 8:37 AM ET; GitHub started it at 2:39, 2:26 and 1:20 PM ET on 24, 25 and 26 Dec. The database's own clock (12:40 and 13:10 UTC, function `storm-backup-dispatch`) starts it on time but did so only when the main watch was missing: on a call day it logged `row_present` and left the second alert to GitHub.

Phil: "first fix why it fired late"; then "Yes" to the update on `master`.
- `storm-backup-dispatch`: `SECOND_CHANNEL` on (FLY TOMORROW, POSSIBLE), quiet for a call whose trip runs into `AWAY` (27 Dec - 4 Jan); a missing main watch still starts it. 70 tests pass, deployed = repo.
- `yose-storm-backup.yml` on `master` (72d4760d): quiet for calls into the time away, one alert a day (a later run adds a comment), no trip dates in the public alert, alerts also when it cannot tell whether the main watch ran. Live run 51990371946: read POSSIBLE, no alert.
- `AWAY` stands in three places: the morning task's `--away`, the function, the workflow. Change all three together.
- Issue #14: the line with the dates taken out (GitHub keeps the earlier text under "edited").

**Same day, Phil: "Always send them, not just bc I'm on the trip I don't wanna add unnecessary complexity".** The travel dates are gone everywhere: the morning task's and the lookups task's `--away`, `AWAY` in the function and in the workflow. Every storm email goes out, also while he travels. Do not add travel dates back.
