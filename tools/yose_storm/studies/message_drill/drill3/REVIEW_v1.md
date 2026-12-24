# Drill 3, reviewer v1: the storm-watch messages read as their reader would

Method: read message.py, all 33 case JSONs and all 33 messages. Scripts in this folder: `digest.py` (rebuilds each
message from message.py and prints the JSON facts beside it), `facts.py` (every date, weekday and "N of M" in each
message traced to the JSON, weekdays computed), `edge.py` / `edge2.py` (message.py run on altered JSONs for mornings
that are not among the 33). Nothing was sent anywhere.

Facts in short: all 33 messages rebuild byte for byte from message.py; every weekday is right; every date and every
"N of M" count is in the JSON (the only values not in the JSON are constants written into the code, listed under Bugs
14); the kind matches the verdict and the earlier rows in all 33. The problems are in what the words lead him to do.

## Per case

- A_fly_2024-02-27: ok. Small: "Warning: near the rain / snow line" sits beside "Rain risk low"; "only 27 of 31" does not say that is under the bar.
- B_possible_halfread_2023-02-19: ok. Small: "Tomorrow's read may firm up" hides that tomorrow can only bring a same-day flight; flat "Closure risk low" beside a long snowy spell.
- C_late_flytoday_possible_2026-12-19: risky. European-only 32 of 50 (American 2 of 31, blend 4.6 in) carries "3 times in 4" odds and no European-only caveat; subject same as the strong case.
- D_late_flytoday_strong_2022-12-07: ok. Small: "at the gate" reads as the airport gate; "European forecast was not read" said twice.
- E_late_dusting_2022-12-08: unclear. "Would be a fly call" and blend "says fly tomorrow" against "Odds: thin" and "real snow 1 time in 3"; JSON says "one storm", message "one prize".
- F2_underway_after_flytoday_2026-12-20: risky. A traveller driving in today reads "Too late... nothing to do"; stay moved Tue 22 to Wed 23 unflagged; no flight home, park or closure line.
- F_underway_2026-12-20: ok.
- G2_quiet_notes_next_day_2025-03-04: ok at home. Second sentence is opaque and gives nothing to someone who travelled on yesterday's note.
- G_quiet_both_notes_2025-03-03: facts ok. The two notes imply different stays (8-14 days vs clear Fri 7 Mar); no stay or return dates; 4.8 in is under his 5 in bar, unsaid.
- H_quiet_blend_2026-12-18: facts ok. Emailed on a 4.4 in blend alone; does not say the ensembles show nothing (American 2 of 31) or that it is under 5 in.
- I_quiet_2024-02-23: "No storm worth chasing" while 15 of 31 American and a 14 in blend show the storm that became FLY four days later. WATCHING is invisible.
- J_headsup_2025-03-07: facts ok. "Do now" is line 4; no return date for the flight or the boss; subject names Wed 12 Mar, the flight to book is Sun 9 Mar.
- K_tracking_2024-02-29: risky. "Keep the room through Mon 4 Mar, as planned" though today's JSON has the window Mon 4-Tue 5, stay through Tue 5, home Wed 6.
- L_american_missing_2024-02-27: right action (re-read) on line 2. "Odds: about 1 in 4" contradicts "this could be a fly call" and "no track record".
- M_fly_late_season_2027-03-24: ok. Small: blend failure not mentioned; melt warning on line 10 while the odds still say 8 in 10.
- N1_headsup_built_2027-01-10: ok. Small: no return date; "do not book yet" beside "Hold a refundable room in El Portal".
- N2_headsup_no_change_2027-01-11: ok.
- O_headsup_moved_2025-03-08: facts ok. "Snow now... Tue 11 Mar" reads earlier than yesterday's Wed 12, yet the fly day moves later; 27 of 31 (one short of a fly call) unsaid.
- P_headsup_faded_2024-02-23: cancel advice right. Says "faded" without the 15 of 31 American and 14 in blend for snow from Thu 29 Feb (FLY four days later).
- Q2_fly_park_unread_2027-02-10: decision right. "Check it before you go" should be before booking; Closure risk HIGH and the Winter Storm Warning are on line 9, not in the subject.
- Q_fly_park_closed_2027-02-10: risky. Headline and subject still FLY TOMORROW; park shut until at least noon Fri 12 Feb, the snow day; nothing says what to do if still closed tonight.
- R2_fly_before_away_stay_overlaps_2026-12-24: ok (rightly held back). "While you are away" confuses, the travel day is 25 Dec; a full fly call is not emailed.
- R_fly_while_away_2026-12-27: ok.
- S_season_over_2027-04-20: ok. The switch-off request is not emailed and not in the subject.
- U_fly_timing_conflict_2027-01-19: worst. Line 2 "fly today", line 3 "Do now: ... tomorrow", line 5 "Snow starts Thu 21 Jan"; subject silent.
- V_late_rain_2027-01-26: unclear. "Late, but only by rain" beside "Rain risk low"; "Odds: thin" against 29 of 31, 40 of 50 and "would be a fly call".
- W_fly_short_american_2027-02-02: ok. Small: "re-read before you pay for the room", then "Do now: ... book the valley room".
- X_fly_european_only_2027-02-16: headline opens with capital FLY TOMORROW for a non-call; "Tomorrow's read may firm up" misleads (tomorrow is the last dry day).
- Y_under_bar_2027-01-05: "No storm worth chasing" while 26 of 50 European and 16 of 31 American have a storm from Thu 7 Jan, tomorrow the last dry day.
- ZA_quiet_european_missing_2027-01-08: ok. Subject says "half a read" twice.
- ZB_quiet_american_missing_2027-01-08: right action, emailed. Opens "No storm worth chasing", ends "This is not an all-clear"; subject says "half a read" twice.
- ZC_tracking_park_closed_2024-02-29: headline "on track" with the park closed; quotes "guests in the park may remain" then says ask the desk; "If the park closes" though closed.
- Z_possible_after_headsup_2027-01-12: "keep the flight and car one more day... then cancel" never says his heads-up flight is tomorrow or when he decides.

## 1. Messages that could cause a wrong decision, worst first

1. **U (fly, the other forecast starts the snow tomorrow).** At fault, three lines that disagree:
   "Warning: the European forecast (45 of 50) starts the snow tomorrow (Wed 20 Jan), your travel day. To be sure of
   being in before it, fly today." / "Do now: get on a flight to Fresno tomorrow (Wed 20 Jan), ..." / "Snow starts
   Thu 21 Jan." Wrong decision: he follows "Do now" and lands on a day 90% of the European versions have wet (it is at
   its own 9-in-10 bar), or cannot tell which day. Fix: one instruction. Headline "Storm watch: FLY, today if you
   can, tomorrow (Wed 20 Jan) at the latest." Then "Do now: fly today if you can: sleep in Fresno, Mariposa or El
   Portal, drive in by Highway 140 tomorrow morning, be at the park entrance by late morning; valley room from
   tomorrow night through the night of Sun 24 Jan. If you cannot, take the first flight tomorrow and expect snow on
   the drive in." And "Snow starts Wed 20 Jan (European) or Thu 21 Jan (American)." Subject gets "[snow may start
   tomorrow]". Which day wins is the owner's rule; the message must state one.
2. **Q (fly, park closed).** At fault: "Storm watch: FLY TOMORROW (Thu 11 Feb)." and "If the park reopens before the
   snow: get on a flight to Fresno tomorrow (Thu 11 Feb), book the valley room ..." The park's own words are "until at
   least noon Fri 12 Feb", the day the snow starts and the day after the flight, so the condition cannot be met in
   time; "check the park's page again tonight" has no "and then". Wrong decision: flies to a closed park (headline,
   subject, "Odds: about 8 in 10", "Enter by Highway 140" all still say go). Fix: headline "Storm watch: FLY TOMORROW
   called (Thu 11 Feb), but the park is closed (...). Do not fly unless it reopens." Then "Now: book the flight on a
   fare you can cancel for credit and a refundable AWD; no valley room. Check the park's page tonight: open = fly
   tomorrow and book the room through the night of Mon 15 Feb; still closed = cancel" (or "fly and wait in El Portal"
   if that is the rule: it must say which). Odds line "about 8 in 10 if you get in". Subject starts with "PARK
   CLOSED".
3. **F2 (storm under way the morning after a fly-today option).** At fault: "Too late to get in ahead of it: nothing
   to do." then "If you travelled on the earlier option: clear morning most likely Tue 22 Dec; stay through Wed 23
   Dec." He is in Fresno or El Portal about to drive in; line 1 reads as "you missed it". Yesterday's message said
   stay through Tue 22 Dec, fly home Wed 23 Dec; today's JSON says stay through Wed 23, home Thu 24, and the message
   neither says "one night more" nor names the flight home. No park or closure line at all. Wrong decision: turns
   back, or leaves before the fallback morning. Fix (when `went`): lead with "If you flew yesterday: carry on, be at
   the park entrance by late morning. Clear morning most likely Tue 22 Dec (could be Wed 23 Dec). Keep the room
   through the night of Wed 23 Dec, one night more than yesterday's message; fly home Thu 24 Dec or later." + park
   line + closure line, then "If you stayed home: too late to get in ahead of it, nothing to do." Subject "storm under
   way; if you flew, stay through Wed 23 Dec".
4. **K and ZC (tracking).** At fault: "Keep the room through Mon 4 Mar, as planned. If Mon 4 Mar comes up cloudy, the
   next morning is the fallback." Today's JSON has the clear window Mon 4 - Tue 5 Mar, stay_through Tue 5, fly home
   Wed 6; the call told him "fly home Tue 5 Mar or later", so the fallback morning is his flight-home day and nothing
   says move the flight. Wrong decision: leaves before the clear morning. Fix: use the later of the earlier call's and
   today's stay_through, and always name the flight home: "Clear morning Mon 4 Mar, fallback Tue 5 Mar. Keep the room
   through the night of Tue 5 Mar and move the flight home to Wed 6 Mar or later."
5. **C (late, fly today, possible grade, European only).** At fault: "Storm watch: late, but a flight TODAY still gets
   you in." with "Odds: the prize followed about 3 times in 4 across strong and possible bets together ... Expect less
   at this strength." This is 32 of 50 European with the American at 2 of 31, the blend at 4.6 in, and 15 of 50 if 1 C
   warmer; an on-time possible is told "about 1 in 4" and a European-only fly call "Odds: unknown". Wrong decision:
   flies today on the weakest bet in the set. Fix: after the Strength line add "This comes from the European forecast
   alone (American 2 of 31), which has no track record."; Odds "unknown for a European-only signal; an on-time possible
   storm pays about 1 in 4."; headline for the possible grade "Storm watch: late and below your bar. A flight TODAY
   would still get you in: your choice."; grade in the subject.
6. **Z (possible after a heads-up), and the pass line in B, L, X.** At fault: "If you pass: keep the flight and car
   one more day in case tomorrow firms up, then cancel." His heads-up flight is tomorrow (Wed 13 Jan), the last dry
   day, so tomorrow's read can only be "late, fly today". He is not told the flight is tomorrow, that he decides at
   tomorrow's 7 AM message, or to cancel before departure. If the heads-up flight was booked for another day
   (message.py never compares), he keeps a flight that lands on the snow day. Fix: "If you pass: keep tomorrow's
   flight (Wed 13 Jan) until tomorrow's 7 AM message. If that one is as strong as a fly call, take it; if not, cancel
   before departure." When the booked day differs: "The flight you booked at the heads-up is for Thu 14 Jan, the day
   the snow now starts: move it to tomorrow or cancel it." With no heads-up (B, L, X): "If you pass: nothing to cancel.
   Tomorrow is the last dry day: a firmer read tomorrow would mean flying the same day."
7. **X (fly tomorrow by the European forecast alone).** At fault: "Storm watch: FLY TOMORROW by the European forecast
   alone (Wed 17 Feb)." The capital words are his trigger and come first. Fix: "Storm watch: possible storm, NOT a fly
   call. Only the European forecast says fly tomorrow (Wed 17 Feb); it has no track record. Your call."
8. **Y, I, P (quiet with a storm just under the bar).** At fault: "No storm worth chasing in the forecast. (Both
   forecasts read.)" Y: both forecasts at 52% for a storm in two days, tomorrow the last dry day, 3-day snow 23 in. I
   and P: 15 of 31 American and a 14 in blend for the storm that became FLY TOMORROW four days later. Relaxing when he
   should not, and P says "faded" with no word that something is behind it. Fix: one line for UNDER THE BAR and
   WATCHING: "No call. Under the bar: 26 of 50 European and 16 of 31 American versions have a storm starting Thu 7 Jan
   (clear morning around Sun 10 Jan). Nothing to do; if it firms up, tomorrow's message would be a fly-today option."
   I: "No call. Watching: 15 of 31 American versions have a storm with a clear morning around Sat 2 Mar. Nothing to
   do." P: the same line after the cancel sentence.
9. **E and V (late only by a dusting / rain).** At fault: "Odds: thin. Counting mornings like this as on time added
   one prize in ten winters, and two misses in four on a longer record." beside "Without that light weather this would
   be a fly call." (and in E the blend's "also says fly tomorrow"; in V "Rain risk low." under a headline about rain).
   He cannot tell whether this is nearly a fly call or nearly nothing. Fix: "Odds: not well known. Mornings like this
   are rare: one in ten winters on the main record, and 2 of 4 paid on the longer one." V headline: "Storm watch: rain
   today and tomorrow, real snow from Thu 28 Jan. By the rule this is late; flying tomorrow (Wed 27 Jan) still gets
   you in ahead of the snow. Information, not a call." and "Rain risk for the storm itself: low."

## 2. Bugs in message.py

1. build, FLY branch, lines 166-167 with 179 and 182: the "fly today" warning and "Do now: ... tomorrow" are both
   printed, and "Snow starts" gives only the calling forecast's day. Case U.
2. Lines 160, 178, 186, 194 with park_lines line 108: with the park closed the headline, the odds and "Enter by
   Highway 140" are unchanged; the action hangs on "If the park reopens before the snow" with no instruction for
   tonight. Case Q. The same park line says "check the park's page again tonight" on a fly-TODAY message (edge.py c).
3. Under-way block, lines 258-269: never calls lead(), so park closed / unread is dropped even for a traveller
   (edge2.py x: F2 with the park closed prints nothing about it) and the subject has no "[park closed]"; line 261
   gives no "carry on", no "one night more", no flight home (F2); line 260 looks only for LATE options, not a POSSIBLE
   or a quiet note he may have travelled on; line 262 says cancel the heads-up flight without checking which storm it
   was for (edge2.py d2 prints "cancel it for credit" and then "Behind it, a heads-up ... Book a flight for that
   day"); the subject is always "storm under way", even with that booking instruction inside.
4. TRACKING, lines 287-289: `keep` uses the earlier call's stay_through and the aim only, never today's
   W['stay_through'] / W['fly_home_from'], and no line names the flight home, also not after "Extend the room"
   (K; edge.py f). Line 281 compares with the first call's clear day every morning, so "has moved (it was ...)"
   repeats daily. Line 290 prints "If the park closes, ask the front desk..." when park == 'closed' (ZC). No away check
   in this block: the mornings after R2 / R would email "on track... Keep the room..." (edge.py e).
5. Lines 139 and 319: subject "no storm, but only half a read [half a read]". Cases ZA, ZB.
6. Lines 204-206: the no-change heads-up returns before lead(): with the American forecast missing or the park closed
   it prints one line, no half-read or park sentence, not emailed (edge.py i).
7. flight_day, line 126: `today < G` lets the fly day be tomorrow inside a HEADS-UP: "The fly-or-not call would come
   on the morning of Fri 7 Mar, to fly Sat 8 Mar" printed on Fri 7 Mar (edge.py g), and the next-day form is "No
   change", not emailed, on the decision morning itself (edge.py v).
8. Line 186: "Odds: about 8 in 10 (8 of 8 in a small record)" for every `fly`, including a European-led call with the
   American only at POSSIBLE (edge.py b; line 158 treats that as a full fly call, and the 8 of 8 is the American-led
   record), rain risk some / high (edge.py a prints it beside "real snow about 1 time in 3"), park closed (Q),
   closure risk HIGH (Q2), late season (M: the JSON says snow lasted to the next morning on 3 of 9 late-March days).
9. Line 188: a European-only POSSIBLE prints "Odds: about 1 in 4 with the park open." after "no track record" (L; the
   JSON's track_record there says no record at this level).
10. Line 193: the pass line. For POSSIBLE and European-only FLY tomorrow is always the last dry day; heads_up_rows
    (lines 114-119) never compares the booked fly day with tomorrow (Z; edge.py k).
11. LATE fly-today, lines 226-241: no European-only caveat (C; edge.py t prints "as strong as a fly call, one day
    late" for a European-only 47 of 50); "Expect less at this strength" is not what the JSON's own record says
    (by subtraction from its figures, possible grade alone 4 of 4 and 15 of 19); line 236 repeats the half-read
    fact (D).
12. Line 254: the odds sentence is fixed text. The JSON says "added one storm in ten winters", the code "one prize".
    Cases E, V.
13. risks, lines 72-76: "Rain risk low." is printed under "late, but only by rain" (V) and under "Warning: near the
    rain / snow line" (A). "Closure risk low." is flat though the JSON note says snow closures came with no notice 5
    times of 6 (B, 19 Feb 2023 with a 9 in reading, looks like the run-up to the Feb 2023 storm that note names).
14. Numbers in the code that are in no JSON, so no morning can check them: "about 1 in 4 with the park open" (188),
    "About half of these go on to a fly call" (217), "about 6 times in 10" / "a bit over half the time" (310), "real
    snow about 1 time in 3" (73), "Expect less at this strength" (239).
15. blend, lines 45-46: no line at all when the blend is missing or failed (M, N1, Q, Q2, U, V, W, X, Z): he cannot
    tell "not read" from "nothing to say". Line 50: "no storm of 3 in or more ... It reads lower." stays on line 7 of
    a FLY message (edge.py h). Line 56: on a real FLY the blend's own "also says fly tomorrow" is never shown.
16. Quiet, lines 294-300: "faded" looks only at yesterday's row; with no row yesterday he is never told to cancel
    (edge.py j2). It says cancel even when the same storm is still at 26 of 50 (edge.py j), where the possible message
    says "keep one more day"; a long-spell or blend note is dropped that morning.
17. Line 315: one sentence for none, WATCHING and UNDER THE BAR (I, Y).
18. away, line 156: the test is fly day to stay_through, not the flight home: a call whose "fly home" is Sun 27 Dec
    goes out as a normal FLY (edge.py l). The away line (148) does not say it was a fly call. `--away` has no default
    (line 334): if the task leaves it out, a full FLY message goes out inside the away window (edge.py u).
19. Line 181: the March line fires only 1 Jan - 24 Feb; a call on 25 Feb - 7 Mar says nothing about the lodge booked
    3-7 Mar (edge.py s: fly Tue 2 Mar, stay through Sat 6 Mar).
20. Line 138: the season-over line is added to any kind, so a FLY message can end "this watch should be switched off"
    (edge.py r).
21. main, lines 339-343: `limit 8` runs before the one-row-per-morning step, so re-reads shrink the history; "the
    newest row of each morning" is the afternoon read if that is logged under the same name, so "yesterday" may not
    be the message he got. To confirm against the real log.
22. Line 111: "check it before you go" is printed to a man already inside (edge2.py y) and should say "before you
    book" on a fly message (Q2).
23. inches, lines 23-25: 4.96 prints "5.0", followed by "It reads lower."

## 3. Wording changes, most valuable first

1. U, Q, F2, K, C, Z, X: the replacements in section 1.
2. "No storm worth chasing in the forecast." on WATCHING / UNDER THE BAR -> the one-line count in section 1 item 8.
3. "Odds: thin. Counting mornings like this as on time added one prize in ten winters, and two misses in four on a
   longer record." -> "Odds: not well known. Mornings like this are rare: one in ten winters on the main record, and
   2 of 4 paid on the longer one."
4. "be at the gate by late morning" / "a flight today was at the gate before any snow" -> "be at the park entrance by
   late morning" / "a flight today reached the park entrance before any snow".
5. "Your March bookings (lodge 3-7 Mar, flight, Jeep) move for free only until Wed 24 Feb." -> "If this trip gets the
   shot you can drop the March trip (lodge 3-7 Mar, flight, Jeep): free to move until Wed 24 Feb. Nothing to do
   today." And put it last, not on line 3.
6. "Warning: near the rain / snow line. If 1 C warmer, only 27 of 31 versions would call it." -> "Warning: close to
   the rain / snow line. If 1 C warmer this drops to 27 of 31, one under the fly bar." Drop "Rain risk low." when
   this warning is printed.
7. "No storm worth chasing in the forecast." before "This is not an all-clear." (ZB) -> "Not an all-clear: the
   American forecast could not be read. The European forecast shows no storm. Ask Claude for a re-read later this
   morning."
8. "Storm watch: on track." with the park closed (ZC) -> "Storm watch: the storm is on track; the park is closed
   (...)." Use the park's own words when they answer the question ("guests in the park may remain") and drop "ask the
   front desk".
9. Heads-up: add the return to the "Do now" line: "(1) book a flight to Fresno for Sun 9 Mar, home Sun 16 Mar or
   later, on a fare you can cancel for credit". Put "Do now" straight after the headline. Subject "heads-up: book a
   flight for Sun 9 Mar".
10. "Storm watch: heads-up update. Snow now looks set to start Tue 11 Mar, so the day to fly has moved to Mon 10 Mar
    (it was Sun 9 Mar)." -> "Storm watch: heads-up update, stronger (27 of 31 American, one short of a fly call). The
    American forecast now starts the snow Tue 11 Mar (it was Mon 10 Mar), so the day to fly moves to Mon 10 Mar (it
    was Sun 9 Mar). The fly-or-not call would come tomorrow morning."
11. "Its readings of this size paid a bit over half the time." -> "A blend reading this size was followed by a clear
    morning with fresh snow a bit over half the time. It is under your 5 in bar, and the two forecasts show nothing
    (American 2 of 31)." Subject "no fly call; blend shows 4.4 in from Sun 20 Dec".
12. "Yesterday's note has run its course: its travel day was today, and the snow it described is now a day closer.
    Nothing to do." -> "Yesterday's note: it is now too late to get in ahead of that snow. Nothing to do."
13. "Snow: about 13 in on this reading, which runs low." -> "Snow: about 13 in forecast; these forecasts usually read
    low."
14. "Rain risk some: about 1.2 C at snow level" -> "Rain risk some: the storm is warm (about 1.2 C on the valley
    floor)" (say what the temperature is of).
15. "A long snowy spell is building: the stay could run past Mon 4 Mar." -> add "Book a flight home you can move."
16. "Closure risk low." -> "Closure risk: no sign yet (snow closures have come with no notice)."
17. Away line -> "Storm watch: a fly call (30 of 31 American), but its clear morning, around Tue 29 Dec, falls while
    you are away (27 Dec - 4 Jan). Nothing to do." and email it.
18. Say "The Weather Service blend could not be read." when it is missing.

## 4. Kinds of morning not among the 33 that message.py would handle badly

Each was run through message.py on an altered JSON (edge.py, edge2.py); the quotes are what it printed.

- FLY TOMORROW with rain risk some / high: "Odds: about 8 in 10 ..." and three lines later "Rain risk high: ...
  Storms this warm gave real snow about 1 time in 3."
- FLY TOMORROW led by the European forecast with the American at POSSIBLE: a full "FLY TOMORROW ... Do now ... Odds:
  about 8 in 10 (8 of 8 in a small record)", the American-led record.
- FLY TOMORROW when the blend sees no storm: "Weather Service blend: no storm of 3 in or more on the valley floor
  (largest three days 2.1 in). It reads lower." on line 7, nothing else changed.
- Late, fly today, park closed: "check the park's page again tonight" for a flight that leaves today.
- Late, fly today, strong grade from the European alone: "Strength: 47 of 50 European versions, as strong as a fly
  call, one day late." with no caveat.
- Storm under way with a heads-up behind it and a heads-up in the rows: "If you booked the flight at the heads-up,
  cancel it for credit, and release the car." then "Behind it, a heads-up ... Book a flight for that day"; subject
  "storm under way".
- Storm under way the morning after a POSSIBLE he may have travelled on: "Too late to get in ahead of it: nothing to
  do.", not emailed. Same for someone who went on a quiet note (G then G2).
- Tracking after a call that was held back for the away dates: "Storm watch: on track. ... Keep the room through ...,
  as planned.", emailed.
- Tracking with the clear morning moved later: "Extend the room through Wed 6 Mar." and no word on the flight home;
  repeated every morning against the first call.
- Heads-up where the other forecast would fly tomorrow: "The fly-or-not call would come on the morning of Fri 7 Mar,
  to fly Sat 8 Mar" on Fri 7 Mar with "Do now: book a flight to Fresno for Sat 8 Mar"; the day after, "No change",
  not emailed, with a flight booked for the next day and no instruction.
- Heads-up, second morning, American forecast missing or park closed: "No change: still a heads-up ...", nothing else.
- Heads-up for a second storm the morning after a heads-up for a first: a fresh "Do now: book a flight" and nothing
  about the first flight.
- Heads-up that slips just under 5 in 10: "has faded. If you booked the flight, cancel it for credit" then "A weaker
  signal remains ... (26 of 50 European versions)". With no row for yesterday: "No storm worth chasing in the
  forecast." and the flight is never mentioned.
- POSSIBLE or FLY after a heads-up whose flight is for another day: no "move the flight" line.
- FLY whose flight home is the first away day: "fly home Sun 27 Dec or later", and "the stay could run past Sat 26
  Dec".
- FLY on 25 Feb - 7 Mar 2027: no word about the lodge booked 3-7 Mar.
- A call on a season-over morning: the FLY message ends "The storm season is over: this watch should be switched off."
- Task forgets `--away`: a full FLY TOMORROW message inside the away window.
- Park page unread on a tracking morning: "check it before you go."

## 5. Verdict per kind

- fly (A, M, Q2, W): ready with small fixes. With the other forecast starting the snow tomorrow (U): not ready. With
  the park closed (Q): not ready.
- fly_european_only (X): ready with small fixes (headline, pass line).
- possible (B, L, Z): ready with small fixes (pass line, odds line for a European-only possible).
- heads_up (J, N1): ready with small fixes. heads_up_no_change (N2): ready with small fixes (keep the park and
  half-read lines). heads_up_moved (O): ready with small fixes.
- heads_up_faded (P): ready with small fixes (name what is behind it).
- late_fly_today: strong, American-led (D) ready with small fixes; possible grade or European-led (C): not ready.
- late_light_weather (E, V): not ready (odds sentence, rain wording).
- late_under_way: plain (F) ready; after he may have travelled (F2) not ready; with a heads-up behind it not ready.
- tracking (K, ZC): not ready (room and flight home ignore today's read; park-closed wording).
- quiet (S, ZA, ZB, G2): ready with small fixes. Quiet on WATCHING / UNDER THE BAR (I, Y): not ready, one line
  missing.
- quiet_note (G, H): ready with small fixes.
- away (R, R2): ready with small fixes (say it was a fly call, email it, hold back the tracking mornings).
