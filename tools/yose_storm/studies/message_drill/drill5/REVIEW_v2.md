# Drill 5, reviewer v2: are the round-4 blockers cleared?

Dry test. Only `BRIEF.md`, `message.py`, `cases/`, `messages/` were read. Everything I wrote is in this folder:
`rebuild.py` (rebuild + compare), `facts.py` (dates, weekdays, counts), `alter.py` + `altered/` + `altered_output.txt`
(30 altered JSONs through `message.build()`), `rebuilt/` (the 58 messages as rebuilt).

Counts: the brief says 59 mornings; the folder holds 58 cases and 58 messages.

## 1. The ten blockers

| # | Kind | Verdict | Line that shows it |
|---|------|---------|--------------------|
| 1 | fly, warm storm (AA) | CLEARED for AA | Head "FLY TOMORROW (Wed 20 Jan), a warm storm."; "Odds: lower than the usual 8 in 10 for a fly call, because the storm is warm (see the warning above)." Subject ends ", warm storm". Not cleared for the same storm led by the European forecast: see problem 4. |
| 2 | fly on an unreliable read | W, AV CLEARED; X, AH PARTLY | W / AV: "book a flight ... on a fare you can cancel for credit ... Pay for the valley room ... once the re-read confirms; if it does not, cancel the flight and the car." X / AH only say "ask Claude for a re-read before you decide"; their booking line is still plain: X "If you go: a flight to Fresno tomorrow (Wed 17 Feb), the valley room from tomorrow night ...", AH "If you go: fly to Fresno today ... valley room from tomorrow night ...". No cancellable wording there. |
| 3 | possible, park closed (AM) | CLEARED | "possible storm. Below your bar: your call. The park is closed right now"; "Odds: about 1 in 4, before counting park closures."; "If you pass: nothing to cancel. ..." |
| 4 | heads-up faded (AN), unknown verdict (AP) | CLEARED for that morning | AN: "No all-clear today ... The heads-up for snow starting Fri 15 Jan stands until a full read: keep any flight you booked." AP through `main()`: "the message could not be built (verdict: FLY TODAY; ...). This is not an all-clear". The stored `messages/AP_unknown_verdict.txt` holds only "could not be built" (4 words): not what the code prints. The morning AFTER AN is broken: problem 2. |
| 5 | late, storm under way (AS, F2) | CLEARED for AS and F2 as stored | AS: "If you travelled on the late option of Tue 19 Jan: ... keep the room through Tue 26 Jan (it was Sat 23 Jan), and fly home Wed 27 Jan or later." Not for the whole storm in two other orders of mornings: problem 3. |
| 6 | tracking (K, ZC, AK, AU) | K, ZC, AU CLEARED; AK NOT in head / subject | K / ZC / AU head "storm on track; one more night needed.", subject "on track, keep the room through Tue 5 Mar". AU: "Travel day: the forecast now has the storm starting today. If you have not left, you may be driving in through snow". AK head "the clear morning has moved to Mon 4 Mar (it was Sat 2 Mar).", subject "clear morning moved to Mon 4 Mar": the two extra nights are only in line 3. |
| 7 | away (AC, R, R2) | CLEARED | AC: "FLY TOMORROW (Tue 22 Dec)" with "Fly home Sun 27 Dec". Held flight (R / R2 hold none, so tested with altered 01, 21, 27): "Cancel the flight and car you hold from the heads-up.", email yes, subject "...; cancel the held flight". |
| 8 | quiet (ZB, AO, AY, I, Y) | CLEARED | ZB / AO: "No all-clear today: the American forecast, which makes the fly calls, could not be read." AY: "If you passed on yesterday's possible storm and still hold a flight or car from the heads-up, cancel them now." AO's data is the same as ZB (0 of 31, "missing"); the short read was checked with altered 17: "is short (24 of 31 versions)". |
| 9 | late fly-today (C, D, AX, AJ, AI) | CLEARED | D / AX / AI: "Odds: a clear morning with fresh snow followed about 3 times in 4 on late bets like this, strong or not (a small record; closures not counted)." C: "Odds: unknown for the European forecast alone." AJ: "still closed = do not go. If it has reopened and you go: fly to Fresno today, sleep in Fresno, Mariposa or El Portal, enter by Highway 140 tomorrow morning ..." |
| 10 | possible (Z, AQ, L, B) | CLEARED | Z: "If you pass: cancel the flight and car you hold from the heads-up before the flight departs." AQ: "Warning: the European forecast (45 of 50) starts the snow tomorrow (Wed 13 Jan), your travel day." L: "possible storm on half a read: it could be a fly call." |

## 2. Rebuild and fact check (by code)

- 57 of 58 rebuilt byte for byte (body, kind, email flag, subject, word count). The one difference is AP: stored body
  "could not be built", `main()` prints the full 28-word text.
- Weekdays, dates and "N of M" counts: every one in the 58 messages and subjects traces to the JSON. 0 wrong.
  (The checker was tested with a planted wrong weekday and count; it caught both.)
- For every FLY TOMORROW / POSSIBLE case the JSON has fly day = tomorrow, snow = the day after, home = stay + 1.
- Two wrong statements found by reading with the JSON beside them:
  - AS: "Today's read moves the window a day: keep the room through Tue 26 Jan (it was Sat 23 Jan)". That is 3 days.
    The words "a day" are fixed text (message.py line 352).
  - AW: "Weather Service blend: no storm of 3 in or more on the valley floor (largest three days 12 in). It reads lower."
    The blend has a 12 in storm with no dates; the line denies it and gives 12 in in the same breath (line 55-57).

## 3. Real problems, worst first

1. **Tracking on the travel day says "Go." while the park is closed** (altered 09: AU with snow still tomorrow, park closed).
   Output: "Travel day: snow still starts Thu 29 Feb. Go." and the next line "The park is closed right now (closed until
   further notice). ..." This is the morning after an ON HOLD call (Q) that said "still closed = cancel both".
   Fix: when closed, replace "Go." with "The park is still closed: do not fly; cancel the flight and car" (line 400).
2. **Missed cancel after a "no all-clear" morning** (altered 03: heads-up, next morning American missing, next morning a
   full quiet read). Output, whole message: "No storm worth chasing in the forecast. (Both forecasts read.)", email no,
   subject "no storm". The day before he was told "keep any flight you booked". Same cause, altered 04 (the third
   morning is POSSIBLE): "If you pass: nothing to cancel." Cause: the quiet branch looks only at `rows[0]`, and
   `held_flight()` stops at any quiet row, including a not-all-clear one. Fix: skip quiet rows that were not a full read
   (log a flag in the row), in both places. Related: a heads-up row 4 days old is ignored (altered 05, three missed
   mornings then quiet: no cancel line); the away message drops the cancel when the heads-up start was 3 days off (altered 02).
3. **Traveller on a late option is dropped** in two orders of mornings:
   - altered 06 (under way three mornings, then the verdict turns quiet): "No storm worth chasing in the forecast.",
     email no. The fly-today row is searched only in `rows[:3]` (line 416).
   - altered 07 (one quiet row between under-way mornings): "Too late to get in ahead of it: nothing to do.", email no.
     The search stops at the first row that is not LATE (line 344).
   - AT as stored: the traveller's line is there, but email no and subject "Storm watch: no storm", and it gives no
     plan, only "Ask Claude for a read on it."
   Fix: look back 9 rows for a fly-today / early-weather row whatever lies between; when found, email yes, subject
   "if you flew: ...", and repeat that row's room and flight-home dates.
4. **European-led fly call on a warm storm reads as 8 in 10** (altered 12: AB + AA's rain risk). Head "FLY TOMORROW
   (Wed 20 Jan), led by the European forecast.", subject "..., European-led", and "Odds: close to the tested case ...
   expect about 8 in 10 on paper". The warm odds line exists only for American-led calls (line 241). Also the head and
   subject lose "warm storm" on a today-if-you-can call (13) and a subject-to-a-re-read call (14); their odds line is right.
5. **Tracking after a POSSIBLE says "Go."** (altered 10): "Travel day: snow still starts Thu 29 Feb. Go." A possible
   is his choice. Fix: "If you are going: snow still starts ..., you are ahead of it."
6. **Shaky fly call + park closed loses the re-read** (altered 11: W, park closed): "reopened = fly tomorrow and book
   the room then; still closed = cancel both." Fix: "reopened and the re-read confirms = fly tomorrow".
7. **AC: the trip has no spare day and the message says the opposite.** "Fly home Sun 27 Dec or later." and "the stay
   could run past Sat 26 Dec. Book a flight home you can move." He cannot stay past 27 Dec. Fix: when the flight home
   falls on the first away day, say "Fly home Sun 27 Dec, no later (your time away): no spare day if the clear morning slips."
8. **X and AH heads read as settled on a suspect read.** X: "possible storm, not a fly call"; AH: "late and weak ...
   Not a call", while the American forecast reads 0 mm (misread). Fix: head "... on a suspect read: re-read first",
   and cancellable wording in the If-you-go line (blocker 2).
9. Smaller: AQ subject "would fly Wed 13 Jan" while the body says fly TODAY; AK head and subject without the extra
   nights; AR head and subject "FLY TOMORROW (Fri 5 Mar)" for a man already in the valley; a POSSIBLE while he is in
   the valley says "stay for this one" with no pass line (altered 16); a heads-up says nothing when the other
   forecast (5 in 10 or more) would fly tomorrow (altered 22; may not be a morning the watcher can produce).

## 4. Bugs, exact output

- `main()` does not catch a failure outside `build()`. With an OUT file that is not JSON (the watcher died and printed
  a traceback): `json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)`, no message JSON printed.
  Same for a missing `--rows` file (`FileNotFoundError: ... 'nope.json'`) and a malformed `--away` date
  (`ValueError: Invalid isoformat string: '27-12-2026'`). `import watch` is also outside the `try`. Fix: wrap all of
  `main()` so every failure ends in the "could not be built ... not an all-clear" message.
- A crash inside `build()` is handled: altered 26 (fly call without `stay_through`) through `main()` gives "Storm
  watch: the message could not be built (verdict: FLY TOMORROW; KeyError: 'stay_through'). This is not an all-clear:
  ask Claude to read today's storm watch."
- No other crash in the 30 altered JSONs.

## 5. What held up under alteration

Away with a held flight (01, 21, 27), possible + closed + held flight (15), traveller under way with the park closed
(08), tracking with the storm dropped out on the travel day (25), under way two days after a possible with a held
flight (23), a short or day-old American read on a quiet or under-the-bar day (17, 28), European-only fly with the
American missing (19), late option on a short American read (20), the extra night running into the away days (18).

## 6. Verdict

Not safe to put live yet. Fix first: the travel-day line that says "Go." with the park closed (problem 1), then the
missed cancel after a no-all-clear morning (problem 2).
