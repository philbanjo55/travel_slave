# Drill 5, reviewer v3

Dry test. Nothing sent, no network, database or git. Only BRIEF.md, message.py, cases/ and messages/ were read.
Scripts and inputs are in this folder: `rebuild.py` (rebuild + weekdays), `facts.py` (facts), `alt.py` / `alt2.py`
(30 altered cases, saved as `alt_NN.json`), `cli_*.json` (inputs for the command-line checks).

## What was run

- Rebuild: 57 of the 58 stored cases rebuilt through `message.build()` are identical to `messages/` (text, kind,
  email flag, subject, word count). The 58th, AP, raises inside `build()` by design.
- The brief says 59 mornings. `cases/` and `messages/` each hold 58.
- Weekdays: every "Wed 20 Jan"-style date in all 57 messages and subjects checked against the calendar. None wrong.
- Facts by code (`facts.py`): fly day is tomorrow, snow starts the day after, home = stay + 1, clear day inside its
  window, counts and bar arithmetic match the JSON, every "tomorrow (date)" and "would fly (date)" is tomorrow, no
  non-away message for a trip that overlaps the away days. None wrong.
- 30 altered cases through `message.build()`. Number 28 was built badly by me (two rows with the same date) and
  shows nothing new.
- Seven runs of the command line (`python3 message.py ...`) on AP and on broken input files. These go through
  `main()`, not counted in the 30.

Not known to me: what the email flag does. I assumed email = no means the message may not reach his phone. If
every message is pushed regardless, findings 2 and 3 below shrink to a quiet subject line.

## The ten blockers

1. Fly, warm storm (AA): CLEARED. "Storm watch: FLY TOMORROW (Wed 20 Jan), a warm storm." and "Odds: lower than
   the usual 8 in 10 for a fly call, because the storm is warm (see the warning above)." The same hole is still open
   when the European forecast leads (finding 4).
2. Fly on an unreliable read: W and AV CLEARED ("on a fare you can cancel for credit ... Pay for the valley room ...
   once the re-read confirms; if it does not, cancel the flight and the car."). X and AH NOT in the letter: both are
   now non-calls and say "ask Claude for a re-read before you decide", but their "If you go:" line still lists the
   valley room with no cancel wording.
3. Possible, park closed (AM): CLEARED. "Storm watch: possible storm. Below your bar: your call. The park is closed
   right now", "If you pass: nothing to cancel.", "Odds: about 1 in 4, before counting park closures."
4. Heads-up faded (AN), unknown verdict (AP): CLEARED. AN: "No all-clear today ... The heads-up for snow starting
   Fri 15 Jan stands until a full read: keep any flight you booked." AP through the command line: "Storm watch: the
   message could not be built (verdict: FLY TODAY; ValueError: unknown verdict 'FLY TODAY'). This is not an
   all-clear: ask Claude to read today's storm watch." The stored messages/AP file holds only "could not be built".
5. Late, storm under way (AS, F2): CLEARED for the two cases ("If you travelled on the late option of Tue 19 Jan:
   ... keep the room through Tue 26 Jan"), email yes. NOT for the rule: the follow breaks in three ways (finding 2),
   and AS says "moves the window a day" for a three-day move.
6. Tracking: K, ZC, AU CLEARED ("Storm watch: storm on track; one more night needed."; subject "on track, keep the
   room through Tue 5 Mar"; AU "Travel day: the forecast now has the storm starting today."). AK NOT: head "the clear
   morning has moved to Mon 4 Mar (it was Sat 2 Mar)", subject "clear morning moved to Mon 4 Mar"; the two extra
   nights are only in line 3.
7. Away (AC, R, R2): CLEARED. AC is a real call: "Storm watch: FLY TOMORROW (Tue 22 Dec)" ... "Fly home Sun 27
   Dec or later." R and R2 hold no flight in their rows, so the stored cases do not test the cancel; alt 08 and 10
   do: "Cancel the flight and car you hold from the heads-up.", email yes.
8. Quiet (ZB, AO, AY, I, Y): CLEARED. ZB: "No all-clear today: the American forecast ... could not be read." AY:
   "If you passed on yesterday's possible storm and still hold a flight or car from the heads-up, cancel them now."
   The stored AO is a missing read, not a short one (same text as ZB); alt 04 gives the short one: "is short (20 of
   31 versions)". Hole in finding 3.
9. Late fly-today (C, D, AX, AJ, AI): CLEARED. C: "Odds: unknown for the European forecast alone. The record (about
   3 in 4) is for bets the American forecast led." AJ: "Check the park's page before you leave for the airport: still
   closed = do not go. If it has reopened and you go: fly to Fresno today ..."
10. Possible (Z, AQ, L, B): CLEARED. Z: "If you pass: cancel the flight and car you hold from the heads-up before
    the flight departs." AQ: "Warning: the European forecast (45 of 50) starts the snow tomorrow (Wed 13 Jan), your
    travel day." L: "Storm watch: possible storm on half a read: it could be a fly call."

## Problems, worst first

1. Tracking on the travel day says "Go." when it should not (alt 14, 15, 21; message.py line 400).
   - Park closed (the morning after an ON HOLD call whose rule was "still closed = cancel both"):
     "Travel day: snow still starts Thu 29 Feb. Go." and only then "The park is closed right now (closed until
     further notice)."
   - After a POSSIBLE, and after a European-only "not a fly call": the same "Go."
   - Fix: when the park is closed print "Park still closed: do not fly; cancel the flight and car" in place of the
     travel-day line; print "Go." only when the earlier call was a real fly call (level FLY TOMORROW, not
     European-only); otherwise "If you are going: snow still starts ...".
2. A traveller on a late option is dropped.
   - alt 02 (AS with one quiet row among the earlier mornings): "A storm is under way ... Too late to get in ahead
     of it: nothing to do.", email no. The loop at line 343 stops at the first row that is not LATE.
   - alt 03 (quiet on the fourth morning after the option): "No storm worth chasing in the forecast.", email no.
     Line 416 looks back three rows only.
   - AT as stored: the traveller line is there but email is no.
   - alt 26 (American missing the morning after): no traveller line at all.
   - alt 25 (quiet the morning after a possible, no heads-up): "No storm worth chasing", email no, nothing for the
     person flying today on it.
   - Fix: search all earlier rows (skipping quiet ones) for a late option whose stay has not ended; email yes
     whenever a traveller line is printed; on a quiet morning after a possible add "If you are going on yesterday's
     possible storm: it has dropped out of the forecast".
3. A cancel line that is sent with email no, or contradicted.
   - alt 06 (kept flight after a possible, today under the bar): first line "cancel them now", kind quiet, email
     no, subject "nothing to act on (a storm under your bar)".
   - alt 07 (same, today a blend note): "cancel them now" followed by "No fly call today and nothing you need to
     do.", email no.
   - Fix: email yes and "cancel the held flight" in the subject whenever the kept-flight line is printed; change the
     note's opening to "No fly call today."
4. Warm storm led by the European forecast still reads as a plain call (alt 01): head "FLY TOMORROW (Wed 20 Jan),
   led by the European forecast.", "Odds: ... expect about 8 in 10 on paper". Line 241 lowers the odds only when the
   American forecast leads. Fix: apply the warm head, subject and odds line whichever forecast leads.
5. His March trip (3-7 Mar) is handled only on fly and possible mornings.
   - alt 12 (storm under way on 5 Mar, clear day Sun 7 Mar, his day home): "Too late to get in ahead of it:
     nothing to do.", email no.
   - alt 13: "fly to Fresno today" to someone in the valley. alt 27: heads-up says book a flight to Fresno.
   - alt 11 (possible): "Below your bar: your call." then "stay for this one. Extend the room", no pass line.
   - Fix: on 3-7 Mar, under-way and late mornings say "You are in the valley: clear morning most likely X; extend
     the room through Y", email yes; on a possible say "If you want it: extend ...".
6. AC and alt 22, the trip that ends on the first away day: "Fly home Sun 27 Dec or later", "(could be Sun 27
   Dec)", "the stay could run past Sat 26 Dec. Book a flight home you can move." Nothing says there is no spare
   day. alt 23, heads-up: "home Sun 27 Dec or later". Fix: when the day home is the first away day, write "Fly home
   Sun 27 Dec, the day your time away starts: no spare day" and drop the long-spell line.
7. AK (blocker 6): put the extra nights in the head and subject when the clear morning moves later.
8. AS and F2 wording: "Today's read moves the window a day: keep the room through Tue 26 Jan (it was Sat 23 Jan)".
   It is three days, and the line compares with the option morning, so it repeats every morning as "today's" move.
   Fix: "The window is now N days later than on <option day>".
9. X and AH (blocker 2): add "book only what you can cancel until the re-read" to "If you go:" on a suspect read.
10. Smaller.
    - AQ and alt 20: subject "would fly Wed 13 Jan" while the body says "fly to Fresno TODAY if you can".
    - alt 17 (heads-up drops under the bar with the storm four days off): "with the storm now too close to fly
      ahead of". Not true that morning.
    - alt 05 (under-the-bar storm led by a short American read): "What was read shows no storm worth chasing."
      The American forecast itself shows it (11 of 20).
    - alt 19: "move it to the day above" under a line that names both today and tomorrow.
    - AU: subject "on track, keep the room ..." on the morning the snow moved onto the travel day.
    - alt 09: a held flight is not cancelled when the heads-up's snow start is 3 or more days from today's
      ("Nothing to do."). Needs missed mornings to happen.
11. From reading the code, not run: when the earlier rows cannot be read from the database (line 499-500), rows
    become empty with a note on stderr only. A heads-up-faded morning would then read as an ordinary quiet one, with
    no cancel and email no. Fix: add a line "Earlier mornings could not be read: if you hold a flight or are
    travelling, ask Claude."

## Bugs, exact output

- OUT.json holding a JSON list: `AttributeError: 'list' object has no attribute 'get'` raised inside the except
  block at line 503. Traceback, exit 1, no message.
- OUT.json cut short: `json.decoder.JSONDecodeError: Unterminated string starting at: line 1 column 486`.
  `load_out` (line 484) is outside the try. Traceback, exit 1, no message.
- The word VERDICT inside a JSON string with no trailing VERDICT line: `load_out` cuts the text there, then
  `json.decoder.JSONDecodeError: Unterminated string starting at: line 1 column 2036`. Exit 1, no message.
- `--away 2026-12-27` (one date): `IndexError: list index out of range` at line 489. Exit 1, no message.
- A --rows file that is not a list of rows: handled, "could not be built (verdict: FLY TOMORROW; AttributeError
  ...). This is not an all-clear".
- `build()` itself raises on an unknown verdict or a missing key (alt 30: `KeyError: 'stay_through'`). Only
  `main()` adds the "not an all-clear" text, so any caller that imports `build()` needs its own catch.

## The 30 altered cases

| # | Change | Result |
|---|---|---|
| 01 | AB + rain risk high | finding 4 |
| 02 | AS, one earlier row quiet | finding 2 |
| 03 | AT moved to the 4th morning after the option | finding 2 |
| 04 | AO with a short American read | correct |
| 05 | Y led by a short American read | finding 10 |
| 06 | AY rows, today under the bar | finding 3 |
| 07 | AY rows, today a blend note | finding 3 |
| 08 | R2 + heads-up flight held | correct, cancel line, email yes |
| 09 | R2 + heads-up whose snow start is 3 days off | finding 10 |
| 10 | N2 moved so today's heads-up runs into away | correct, cancel line |
| 11 | AR as a possible | finding 5 |
| 12 | AG moved to 5 Mar 2027 | finding 5 |
| 13 | AI moved to 4 Mar 2027 | finding 5 |
| 14 | AU, snow still tomorrow, park closed | finding 1 |
| 15 | AU, snow still tomorrow, earlier call a possible | finding 1 |
| 16 | K moved to 22 Dec 2026 | correct: "That runs into the days you are away" |
| 17 | N2 as under the bar | finding 10 |
| 18 | U + park closed | consistent |
| 19 | U + held flight | finding 10 |
| 20 | AQ + held flight | subject, finding 10 |
| 21 | AU, earlier call European-led | finding 1 |
| 22 | AC, clear day could be 27 Dec | finding 6 |
| 23 | N1 moved so the day home is 27 Dec | finding 6 |
| 24 | W + rain risk high | correct: cancellable booking and lowered odds |
| 25 | AY without the heads-up row | finding 2 |
| 26 | AT with the American forecast missing | finding 2 |
| 27 | N1 moved to 5 Mar 2027 | finding 5 |
| 28 | F2 with an extra row (built badly) | nothing new |
| 29 | K with an empty earlier call | builds; "as planned" with no plan on record |
| 30 | A without stay_through | raises KeyError; main() would send the fallback |

## Verdict

Not yet. An ordinary fly call is right, and every fact and weekday checks, but on the follow-on mornings the words can
still send him the wrong way. Fix first the travel-day "Go." line (finding 1), then the dropped traveller (finding 2).
