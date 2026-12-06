# What each fix changed on screen, and how the emulator proves it

App code: branch `claude/sense-fixes` (head 6c69387). Backend already live: RPCs `t_day_drives`, `t_week_audit` (with `why` / `gear_to`), `claude_spend_summary` (Eastern month), `trail_routes.climb_m` recomputed, `solver-actions` redeployed (camera distance from stops on a day only, `feeds` returns camera lat/lng and a daylight saved picture).
Trip for the tours: Teton Live `7e57bed0-0000-4000-8000-000000000003`, days Fri 27 Nov - Thu 3 Dec 2026. The run happens on Tue 1 Dec (trip time = America/Denver), so Fri-Mon are FINISHED days, Tue is today, Wed/Thu ahead. Exact times of day will differ from the 30 Nov evening run: write checks that hold whatever the hour (or branch on before / after a stop's time).

## Labels that changed (old -> new); existing e2e checks that read the old ones must be updated
- Day bar: "T's day: N out of 10" -> "This day: ..." (day matches T) or "T's day: ..." ; "Your order N" -> "Your own list N out of 10"; tile "same" -> "matches T"; "Done, this time has passed" / "Done · this time has passed" -> "Done"
- New labels: "This day is over", "Before sunrise", "After sunset", "Ends after sunset", "Fine in cloud" (unchanged), "<name> has not happened yet" / "Not happened yet: Tue 1 Dec at 7:15 AM. Hold it again after.", "How did <name> go?", "Needs the rental gear (back Wed 12:40 PM): ...", "Left out for bigger shots: ...", "Not in T's week: ...", "Day weather. ..." (Details)
- Day header: the stored title is gone; it is the full date + the day's photo stops ("Tuesday 1 December" / "Cunningham Cabin · Teton Point Turnout · ...")
- Re-plan bar: trip time is its own line ("8:08 PM there"), a11y label unchanged
- Stop page: 'SOURCES' -> 'Compare models'; "Typical light only…" -> "No forecast yet · typical light"; Smoothness line only after tapping "About ›"; "Edit vantages" -> "Edit shots"; compact card "Low" / "Rain" -> "Low cloud" / "Rain chance"; star row gone on T trips (o3-wx-stars -> skip); day strip starts today (o3-day-cards needs >= 2 cards: fails on the trip's last day only); kept: 'Looking ', 'You: ', 'At your ', 'T goes ', 'First sun on', a11y "Walk to shot T8", "Shot N of M", "You · ±N m · X to "
- Stop page T card: big "NN% CHANCE" + verdict pill (fine-in-cloud: "Fine in cloud" pill, no verdict); best window "10:45 AM – 11:30 AM · best of the day, peaks out in 1 of 6 forecasts"; chart label "GOOD BET · 70%"; long stay: "At your 6:25 AM – 10:30 AM: best around 8:00 AM, inside your stay"; dark: "At your 7:15 AM: before sunrise"; past visit: "This visit is over" + "You marked it: ..." / "Not marked"; best day tile "Tue 1 · best"
- Signal pill "SIGNAL OK / WEAK SIGNAL / NO SIGNAL" -> "Phone signal / Weak phone signal / No phone signal"; boxed "STOP" -> "your stop time"; "BACK TO STOP" -> "Back to stop time"; "Walk to T8" -> "Walk to the shot"; subject "main" -> "the subject"; "facing SW · 12.9 km" -> "Mount Moran SW · 12.9 km away"; wind "2 mph SW"
- Cameras: "no clock" and "pulled ..." are gone; chip "time unknown" / "night there · 8 h 55 min old" / "● live · 4 min old" / "picture 35 min old"; band "3 cameras · time unknown ›" etc.; Feeds badges "Live" (fresh own time only), "Night", "Stuck", "Behind", "Time unknown", "Not answering", "Loading", "Paused"; Feeds subtitle "<km> km from your nearest stop · <source>"; peaks line "Peaks hidden, cloud covering the peaks"
- Menu alert: "Every day at 11:15 PM your time (9:15 PM there), after T's evening plan." (title "Daily plan alert" unchanged)
- Old Planner: brief "LATEST BRIEF · TUE 1 DEC" or "LATEST BRIEF · TODAY · ..."; "ALL DAYS · OUT OF 10"; rows "Mon 30 Nov / Day over / OVER"; badges "FORECAST" / "TYPICAL LIGHT" (no "OUTLOOK"); day chips "Tue / 1 Dec / 3/10"; plan chips "...N/10"; "Day: 3/10 · 109 min driving"; finished day: "Day over", "This day is over."; Map chips "Mon 30 Nov"; Setup "16 places rated ..." + "Each row is one visit: ..."; Overview "GOD 3 places · 2 to shoot · 1 nailed"; Subjects "Best: Thu, Toss-up" / "T's best day: Thu 3 Dec at ..." / two-letter weekday heads
- Stops page: lengths "2 visits: 30-45 min" style; never "Best:" on a nailed card
- Trips list: "DEC 29, 2026 — JAN 4, 2027"; "App code: built in." (never "?")

## Per-item proof (screen -> must / must not)
T1 every day's rows in clock order on the trip page; overlapping rows show "Overlaps <name>". Check Sat 28 Nov and Mon 30 Nov rows' times are non-decreasing.
T2 day header = date + stop list, no stale title ("Taggart Lake sunrise" must not show on Tue).
T3/T3b a day that matches T has no "than yours" / "your order"; a day that differs says "T'S PLAN" and "your own list".
T4 no "Week from today" and no "is lower than yours because" anywhere on the trip page.
T5 Tue: day number = average of the shown card %s (within rounding), word matches the number's band.
T5b Tue Jenny Lake card shows "NN% CHANCE".
T6 no hint text "Day <n>:" anywhere; better-day chips name a weekday that is not a past day.
T7/T11 Fri-Mon (finished): bar "This day is over."; no "%" / "CHANCE" / "Re-plan" / "Why" / "than yours" on those days; each past stop shows a mark or "Done".
T8 trip page shows at most one weather-age line.
T9 plan check line shows a weekday ("Plan check · Sun 9:13 PM" style).
T10/X7 Details: no "UNVERIFIED", "VERIFIED", "PREVIEW", "LIVE ·", "golden", "fog stops", star rows; has "Day weather" with "say peaks".
T12 hold a stop later today or tomorrow: "has not happened yet", no Nailed/Missed buttons; hold a past stop: "How did <name> go?", nothing pre-lit.
T13 Swan Lake (fine in cloud): card and stop page both show the same % + "Fine in cloud", no verdict word.
T15 no drive line longer than the gap without the amber "... min between stops" wording.
T16 none of: "your order", " same", "T (BL)", "T covers", "1 golden", "UNVERIFIED", "PREVIEW", "HIGH ·", "Clear-day hold" on the trip page.
T17 Phil's rows that end after sunset show "Ends after sunset".
T18 stop names not cut on cards; "there" not on a line by itself under the time inside the bar text; nothing under the nav buttons (cut-off check).
T19 finished days' tiles all read done (no number); trips list shows "2026 — JAN 4, 2027" (both years); no "APP CODE: ?".
T20 Tell T sheet examples name a stop that is on that day.
T21 menu: "9:15 PM there" (or "9:15 PM your time"), no 24-hour times.
T22 menu spend line (no screen proof; SQL checked).
X3 day bar / Accept details: a place needing gear after its return says "Needs the rental gear"; otherwise "Left out for bigger shots" or "Not in T's week".
S1 stop page with More opened: no "EXCELLENT", "shootable", star row.
S2 Willow Flats Mon: no "Low 0%"; no "RAIN 99%" next to "none expected".
S3/S4 Cunningham Tue: stop page % = trip card %; no "not scored yet"; no "best light, 0 of 6 models".
S5 a past visit page: "This visit is over"; no "best day" on a past date tile.
S6 "T goes ..." line, when outside the best window, ends with a reason ("fits T's route that day" / "fine in cloud" / "its best hour goes to").
S7 North of Kelly Mon page: no "Dec 1", no "PREVIEW" / "LIVE ·".
S8 Oxbow Bend (Mon 10:59 AM): "From" is not North of Kelly.
S9 Moulton barns (long stay): "inside your stay" or a stay-range "At your ... – ...".
S10 Cunningham stop page Sun & Moon opens on 7:15 AM ("your stop time").
S11/X6 stop page and Feeds: none of "no clock", "pulled", "covering_hills", "touching_tops"; at night Moran not "Live"; TetonCam not "2.5 km".
S12 Shane Cabins note: no "[B]", "MOVABLE", "OVERCAST-PROOF".
S13 sun lines name the subject ("the Grand", "the subject", a peak name), never "main:".
S14 one source count in the headline; no "15 SOURCES"; "Compare models".
S15 day strip starts at today; no "Long sh" cut words; chart labels not stacked (visual: read the screenshot).
S16 "km away" wording; no "facing ".
S17 Swan Lake page: "210 ft up" (or 208), not "110 ft".
S18 wind has "mph"; no "VISIBILITY —".
S21 none of "SIGNAL OK", "[STOP]", "MOVABLE", "GAP:", "VANTAGE A", "Walk to T", "Smoothness:" (before About), "min from inn".
X1 Jenny Lake Tue page: chart present, no "Typical light only", no "not scored yet".
X2 Snake River: Stops page "Best: <weekday>" = Subjects tab best weekday = stop page "· best" tile day; never a past day.
X4 old Planner: no "OUTLOOK", "DAY 4", "good shots", "D4", no "Use this plan" on an OVER day, brief not a finished day.
X5 Overview GOD / S counts = Stops page GOD / S totals; no "13".
X8 Stops page: Oxbow card not "1h 10m", Cunningham not "55 min".
