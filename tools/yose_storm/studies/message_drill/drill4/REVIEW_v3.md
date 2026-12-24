# Drill 4, reviewer v3 (round 4)

Checked: all 46 messages rebuild byte for byte from message.py (rebuild.py); 265 dates in the messages have the right
weekday and every "tomorrow (X)" is today + 1; counts, bars, stay / home dates agree with the JSON (facts.py). No wrong
fact, no wrong kind by the code's own rules. Everything below is about what the reader does.
Altered-JSON runs: alt.py, alt2.py, alt3.py, alt4.py (outputs quoted below); fuzz.py (missing / null fields).

## 1. Stored cases that could cause a wrong decision, worst first

1. AC_fly_home_first_away_day (FLY TOMORROW, 30 of 31). Whole message:
   "A storm with a clear morning after it looks likely in Yosemite Valley around Sat 26 Dec, while you are away. Nothing to do."
   Not emailed. He does nothing. Sat 26 Dec is not an away day (away = 27 Dec to 4 Jan); the only clash is the flight
   home on Sun 27 Dec. A fly call is hidden behind a sentence that is false on its face, and he is not told he could
   go if he flies home on the 26th after the morning. Fix: when only the flight home (or last night) touches the away
   days, send the full call, emailed, with the headline "FLY TOMORROW (Tue 22 Dec), but the flight home (Sun 27 Dec)
   is your first away day: your call"; keep "Nothing to do" only when the clear morning itself is inside the away days.

2. AA_fly_rain_high. Headline "Storm watch: FLY TOMORROW (Wed 20 Jan)." and line 6 "Odds: about 8 in 10 ... A storm
   this warm lowers that.", then line 8 "Rain risk high: ... 20 of 31 versions too warm for snow on the floor. Storms
   this warm gave real snow about 1 time in 3." Two odds in one message; the headline and subject carry no warning.
   He books and flies on what the message itself rates near a POSSIBLE (1 in 4). Fix: headline "FLY TOMORROW (Wed 20
   Jan), but a warm storm: rain risk high"; one odds line "Odds: about 1 in 3 for a storm this warm (not the usual
   8 in 10)"; subject tag [rain risk high].

3. AM_possible_park_closed. Line 2: "Book only what you can cancel: tomorrow's flight (for credit) and the AWD. Not
   the valley room. Check the park's page tonight: reopened = fly tomorrow and book the room then; still closed =
   cancel both." On a below-the-bar morning this is an order to book and a conditional order to fly; "If you go:",
   "Odds: about 1 in 4" and "If you pass: nothing to cancel" (all present in the open-park twin, case Z) are dropped.
   Fix: "If you go: book only what you can cancel ... reopened = your choice stands (odds about 1 in 4); still closed
   = cancel both. If you pass: nothing to cancel."

4. Z_possible_after_headsup. "If you are unsure: keep tomorrow's flight and the car until tomorrow's 7 AM message. If
   it firms up, you fly on it; if not, cancel both before the flight departs." (a) A flight that leaves before 7 AM
   Eastern cannot wait for that message. (b) Tomorrow's best message is "late, but a strong option ... Not a call",
   so "firms up" names nothing he will see. (c) Tomorrow's message then says the held flight "is for a later day:
   move it to today" (bug B4). Fix: "The flight you hold is tomorrow's. If it leaves before 7 AM Eastern, decide
   tonight after the 3:45 PM read. Otherwise: if tomorrow's message says 'late, but a strong option', take it;
   anything else, cancel flight and car before departure."

5. L_american_missing. Headline "Storm watch: possible storm. Below your bar: your call." while the forecast that
   makes fly calls was not read; last line "An afternoon read arrives by itself after 3:45 PM Eastern; it does not
   change the call." against line 2 "this could be a fly call. Ask Claude for a re-read later this morning." Subject
   hides it. Fix: headline "Storm watch: NOT a full read. Possible storm on the European forecast alone; the American
   was not read, so this could be a fly call: ask Claude for a re-read this morning."; drop the afternoon sentence on
   any half-read morning.

6. K_tracking (same in ZC). Headline and subject say "storm on track" / "on track, clear morning Mon 4 Mar"; line 3
   says "Extend the room through Tue 5 Mar (it was Mon 4 Mar), and fly home Wed 6 Mar or later." A reader who stops at
   "on track" leaves a day early. Fix: when keep > old stay, headline "Storm on track; extend the room to Tue 5 Mar
   and move the flight home to Wed 6 Mar or later", same in the subject.

7. W_fly_short_american. "... ask Claude for a re-read. Pay for the valley room ... once the re-read confirms."
   Nothing says what to do if it does not confirm (cancel flight and car), and the last line says the afternoon read
   "does not change the call". Fix: add "If the re-read drops below the bar, cancel both"; drop the afternoon sentence.

8. AJ_late_flytoday_park_closed. Only instruction: "Check the park's page before you leave for the airport: still
   closed = do not go." If it has reopened he has no travel plan (where to sleep tonight, room nights, car). Fix: add
   "Reopened = fly to Fresno today, sleep in Fresno, Mariposa or El Portal, room from tomorrow night through the
   night of Sat 23 Jan, AWD with chains."

9. Q_fly_park_closed. "Check the park's page tonight: reopened = fly tomorrow ..." under a notice, quoted in line 1,
   that already says closed until at least noon Fri 12 Feb, after the travel day and on the day the snow starts. He
   books a flight and car that the message's own first line rules out. Cancellable, so low.

10. AD_headsup_no_change_park_closed. Emailed only because the park closed, but the subject is "heads-up, no change".

11. AL_fly_other_counted_zero. "the European forecast was not read" and "3-day snow about 17 in (European)" in one
    message (the built JSON has counted 0).

## 2. Bugs in message.py, with the output (altered JSONs)

B1. away_line (151-154) and the tests at 166 / 233 / 266 / 289.
 - Boundary: case AC above (166 uses fly_home_from; a return on away[0] is enough to suppress a call).
 - A held flight is ignored. Heads-up on 17 Dec to fly 20 Dec, home 26 Dec (booked); on 18 Dec the storm slips a day:
   "A storm with a clear morning after it looks likely in Yosemite Valley around Sat 26 Dec, while you are away. Nothing to do."
   kind away, not emailed. He holds a flight and a car and is told nothing to do.

B2. Faded heads-up (370-382).
 - American forecast not read the morning after a heads-up (AF + ZB's degraded item):
   "The heads-up for snow starting Fri 15 Jan has faded. If you booked the flight, cancel it for credit, and release the car.
    Half a read: the American forecast could not be read. ... today may read LOWER than it really is: this could be a fly call. Ask Claude for a re-read later this morning."
   subject "the heads-up has faded: cancel the flight [half a read]". It cancels a flight on a morning it says it
   could not judge. The american_bad test (401) is only reached after this branch has returned.
 - UNDER THE BAR the morning after a heads-up, flight held for tomorrow, the last dry day (Y + heads-up row):
   "The heads-up for snow starting Thu 7 Jan did not firm up into a call: 26 of 50 European versions; the American forecast 16 of 31, under 6 in 10, under your bar, with the storm now too close to fly ahead of. If you booked the flight, cancel it ..."
   "too close to fly ahead of" is false: the same JSON without the heads-up row prints "Tomorrow is the last dry day".
 - A heads-up that was itself reported as "while you are away" still produces, next quiet morning, an emailed
   "The heads-up for snow starting Sun 27 Dec has faded. If you booked the flight, cancel it for credit, and release the car."

B3. Under way, traveller dropped (307, `rows[:3]`). From the fourth storm morning after a fly-today / light-weather
   option, the three newest rows are all plain under-way rows:
   "A storm is under way in Yosemite Valley: 47 of 50 European versions call a clear day with 5 in or more around Tue 22 Dec. Too late to get in ahead of it: nothing to do."
   kind late_under_way, not emailed. The man in the valley loses his updates just before the clear morning, when a
   move of the clear day matters most (the real Dec 2022 and Feb-Mar 2024 storms ran 4 to 5 days).

B4. Line 273. LATE strong the morning after POSSIBLE-after-HEADS-UP, where the held flight is today's:
   "The flight you hold from the heads-up is for a later day: move it to today, or cancel it for credit if you pass."
   It never compares the heads-up fly day with today.

B5. Line 225. POSSIBLE with a flight held for Thu 14 Jan (heads-up had snow from Fri 15 Jan):
   "If you are unsure: keep tomorrow's flight and the car until tomorrow's 7 AM message. ..."
   There is no "tomorrow's flight"; the held one lands as the snow starts. Should say move it to tomorrow or cancel.
   Same gap on a fly call: the FLY branch never mentions a flight held for another day.

B6. Quiet after POSSIBLE (or LATE) with a flight held from the heads-up (368-419; line 370 only looks at rows[0] ==
   HEADS-UP): "No storm worth chasing in the forecast. (Both forecasts read.)" kind quiet, not emailed. No cancel
   line on the morning the held flight departs.

B7. TRACKING (332-364) has no travel-day case. K read on 28 Feb (the fly day), today's forecast with the storm
   already under way: "Storm watch: storm on track. ..." The start of the snow is never compared with his arrival.
   Same morning with the storm gone: "Storm watch: today's forecast no longer shows the storm you were called for.
   The watch has nothing more to add: go by the sky and the park's page." No "if you have not left, do not fly".

B8. Line 244. Fly day moved from Sun 9 Mar to Wed 12 Mar: "The day to fly has moved one day later, to Wed 12 Mar
   (it was Sun 9 Mar)". "one day" is fixed text.

B9. Lines 157 and 238-243.
 - Same fly day but the clear morning two days later (return flight now too early): "No change: still a heads-up
   for snow starting Fri 15 Jan. ..." not emailed. Moved and no-change messages never give the home date.
 - Yesterday's morning missed, heads-up two days ago had another fly day: a plain "Storm watch: heads-up ... (1)
   book a flight to Fresno for Mon 10 Mar" with no word that it was Sun 9 Mar (yrow needs read == yesterday).

B10. POSSIBLE when the other forecast (33 of 50) starts the snow tomorrow (183-206, 226):
   "Warning: the European forecast (33 of 50) starts the snow tomorrow (Wed 13 Jan), your travel day.
    If you go: a flight to Fresno tomorrow (Wed 13 Jan) ...
    If you pass: nothing to cancel. Tomorrow is the last dry day, ..."
   Three lines that cannot all be true; "If you go" should say today.

B11. Lines 175 / 196. Short American read (25 of 31 if the missing all said no) plus the travel-day warning:
   headline "FLY, today if you can, tomorrow (Wed 20 Jan) at the latest." and "Do now: fly to Fresno TODAY ...";
   "subject to a re-read" and the cancellable fare are lost.

B12. Line 194 runs for every closed-park FLY / POSSIBLE, fly or not (case AM; also FLY verdict on the European alone
   with the park closed: "... Your call." then "Book only what you can cancel ... reopened = fly tomorrow ...").

B13. Lines 189 / 216. Other forecast level POSSIBLE but counted 0: "the American forecast backs it at 21 of 0" while
   the counts line says "the American forecast was not read".

B14. march() (158-161). 26 Feb 2027, stay through 3 Mar: "This overlaps your 3-7 March bookings (lodge, flight,
   Jeep): they no longer move for free." beside "Do now: book a flight ... the valley room ... through the night of
   Wed 3 Mar": no instruction what to do with them. 4 Mar 2027 (he is in the valley): "Do now: book a flight to
   Fresno for tomorrow (Fri 5 Mar) ...".

B15. half_read (110) on a LATE morning with the American not read: headline "late and weak ... below-the-bar bet"
   then "this could be a fly call. Ask Claude for a re-read later this morning." It cannot be a fly call (the snow
   starts tomorrow), and a same-day flight cannot wait for a late-morning re-read.

B16. blend() (58) raises if nbm.storm has a total but a null `starts` or `clear_likely`; the whole message, a fly
   call included, becomes the "could not be built" text. Other missing-field crashes are on fields the watcher
   always writes and end in the same safe text.

## 3. Mornings not among the cases that it would handle badly

- Travel-day morning after a fly call (B7): the commonest uncovered morning; K is day 2.
- Day 4+ of a storm for a traveller who went on a late option (B3).
- Decision morning after a heads-up that lands UNDER THE BAR, or with the American not read (B2).
- The morning after a POSSIBLE with a held flight: quiet (B6) or late strong (B4).
- A heads-up that slips into, or out of, the away days while a flight is held (B1).
- 25 Feb to 7 Mar 2027, around and during the booked March trip (B14).
- A traveller who went on a quiet note (G): day 2 prints "If you flew on it, carry on: the snow it described is
  still due." (not emailed); from day 3 nothing addresses him.

## 4. Verdict per kind

- fly: not ready. Blocker: warm storm (AA) has two odds and a bare FLY headline.
- fly_european_only: ready with the park open; closed shares the possible blocker.
- possible: not ready. Blocker: park-closed version reads as an order to book and fly (AM); next, the held-flight line (Z, B5).
- heads_up: ready.
- heads_up_no_change: ready with a small fix (re-send when the clear morning or home date moved; subject when the park is closed).
- heads_up_moved: ready with a small fix ("one day", home date).
- heads_up_faded: not ready. Blocker: cancels the flight on a morning the American forecast was not read (B2).
- late_fly_today: ready with small fixes (held flight that is today's, B4; closed park has no travel plan, AJ).
- late_light_weather: ready.
- late_under_way: not ready. Blocker: traveller dropped from the fourth storm morning (B3).
- tracking: not ready. Blocker: no travel-day check of the snow start (B7); headline hides the room extension (K).
- tracking_lost: not ready. Blocker: no word for a man who has not left yet (B7).
- away: not ready. Blocker: boundary day and held flight (AC, B1).
- quiet: ready, except the missed cancel after a POSSIBLE with a held flight (B6).
- quiet_note: ready.
