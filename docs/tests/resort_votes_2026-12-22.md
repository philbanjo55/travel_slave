# T without the two resort cameras' votes (#54, 22 Dec 2026)

Why: on 3 Jan 2026 TetonCam showed the Grand out from 1:45 PM while GT-JHMR-SUMMIT and GT-JHMR-RENDEZVOUS (which do not
show the Grand) said hidden and outvoted it. Past winters, 1,041 hours with all three read: both resort cameras "out" with
TetonCam hidden 120, the other way 5.

Bench: 56 winter weeks, `nr0_now` (live config, truth_vote false) vs `nr1_off` (+ vfit false = odds, dawn look and truth
from KJAC + TetonCam). `replay_build` reads the camera look from `replay_hidden_vote` whatever vfit says, so nr1's 122
`earlyf` builds were made first by a temporary copy without that lookup (`tools/resort_votes/early_arm.py`).

Result (three independent checkers agree): a tie. GOD 2.54 / 2.55 (+0.02 +/- 0.05), S 2.79 / 2.89 (+0.11 +/- 0.07), good shots
9.96 / 10.05 (+0.09 +/- 0.16), all-GOD weeks 43 / 44, no rule break. nr1 is marked by its own rule and still does not win.

Odds, judged by TetonCam: past winters said 43% now / 34% without, out 40% (Brier .152 / .159). 30 Nov - 22 Dec 2026: said 26 / 21%,
out 16% (11% by the camera majority without them), Brier .077 / .074. At 60%+ (24 hours, 5 days) the peaks were out 22 of 24 by
TetonCam, 16 of 24 by the majority.

Limits: past winters have 3 cameras, live has ~13 voters, so this tests the learned odds, not today's vote. Two winters, 122 days.
Recommendation: leave T as is. T unchanged.
