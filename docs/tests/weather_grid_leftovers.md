# Weather grid leftovers (review 2, 3 Dec 2026): Phil's decisions

Findings from `scratchpad/wgrid/review2.json`, checked in `verify2.json`. Phil decides each one; the fixes are built together on `claude/weather-grid-2`, emulator-tested, then shipped.

| Id | Finding | Decision |
|---|---|---|
| N2-3 | Offline saved copy older than today says "This trip's days are over." mid-trip | Fix (Phil, 3 Dec ~3:50 PM ET): say "Saved weather is from <day> · nothing saved for today"; "days are over" only after the trip's last day |
| N2-4 | Today's partly-over third shows the best of all its hours, past ones included | Fix (Phil, 3 Dec): on today, a partly-over third counts only the hours still ahead |
| N2-5 | Story rows + info lines take ~40% of the first screen and repeat above the day view | Fix (Phil, 3 Dec): story rows on the grid only; the day view opens on its hours |
| N2-6 | Sun line is for the trip's middle point | Leave (Phil, 3 Dec: "Ok" after seeing 30 Dec: every Teton stop within 1 min of the line) |
| N2-7 | Fine-in-cloud names cut to one line | Fix (Phil, 3 Dec): small cloud mark beside the tier letter in place of the "Fine in cloud" line, name gets two lines like every row; row height and number cells unchanged |
| N2-8 | No-forecast trip shows the "best slot · tap for hours" key and "typical light" | Fix (Phil, 3 Dec): key hidden until a day has a forecast; days say "No forecast yet" |
| N2-9 | Faroes Live Fri 4 Dec build flat 53 all day, 4 sources | Not a bug (checked 3 Dec ~5 PM ET): the copy filter's 20:45 UTC build has all 8 sources; every source forecasts 95-100% cloud 08-16 UTC, so every hour sits in the same cloud bin and gets the same learned odds (flat 56). Told Phil; nothing to build |
