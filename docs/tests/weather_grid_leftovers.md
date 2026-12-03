# Weather grid leftovers (review 2, 3 Dec 2026): Phil's decisions

Findings from `scratchpad/wgrid/review2.json`, checked in `verify2.json`. Phil decides each one; the fixes are built together on `claude/weather-grid-2`, emulator-tested, then shipped.

| Id | Finding | Decision |
|---|---|---|
| N2-3 | Offline saved copy older than today says "This trip's days are over." mid-trip | Fix (Phil, 3 Dec ~3:50 PM ET): say "Saved weather is from <day> · nothing saved for today"; "days are over" only after the trip's last day |
