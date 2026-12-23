# Held-out exam for the storm chase rule: written down BEFORE the data is fetched (23 Dec 2026, ~03:10 UTC)

Phil, 22 Dec 2026: "Run independent checks on this entire thing. Like I said a lot is riding on this."

The GO rule was chosen after looking at its results on all three forecast sets. This is an exam on a forecast archive
that had no part in that: NOAA's operational GEFS v11 (21 versions, 1 degree grid, a different and older forecast system
than the reforecast), 00 UTC runs, Jan-Mar 2017 and Nov-Mar of winters 2017-18, 2018-19, 2019-20 (`gefs11/`).
The truth for most of these winters was already used with the 5-version reforecast (same storms, different forecasts);
Jan-Mar 2020 is new on both sides.

Frozen before fetching:
- Rule: GO = share of versions calling a prize day (need 5 in, dry day, `chase.member_hit`) >= 0.9, i.e. 19 of 21.
  LIKELY = share >= 0.6 at 5 in. Trip simulator exactly as `policy.py`: book the 2-day trip whose first day is 3-6 days
  ahead, one trip at a time, no check two days before (and separately with it, bail 0.5).
- Truth, snow ratio table, dryness thresholds: unchanged from `chase.py` at commit 11d78c45.
- Wet-bias scale for this set: `chase.fit_scale` on all its start days (one number, frequency matching, does not see
  the rule's outcomes). Reported also with the scale fitted on Jan-Mar 2017 + winter 2018 only.
- Pass: with at least 5 GO trips, prize rate >= 70% and "nothing" <= 10%. Between 55% and 70%: the headline "about 8 in
  10" is cut to what this exam shows pooled with the rest. Under 55% or nothing > 20%: the rule is not trusted as is.
- Whatever comes out is reported to Phil as is.
