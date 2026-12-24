# Drill 4, reviewer v1: storm-watch messages read as their reader would

Method. Rebuilt all 46 messages with message.py (copy in this folder, `rebuild.py`): all 46 are byte-identical to
messages/*.txt, footer included. Checked 266 weekday + date strings and every "tomorrow (...)" with code (`wd.py`):
none wrong. Read every message against its JSON and earlier rows: no wrong number, count, forecast name or kind.
Two oddities only: AL prints "the European forecast was not read" and, six lines later, "3-day snow about 17 in
(European)" (a built case, counted = 0); J's JSON holds two American counts (22 of 31 in `calls`, 21 of 31 in
`other_forecast`; the message uses 21). Then ran about 45 altered JSONs through build() (`m1.py` .. `m6.py`) and a
drop-one-field fuzz (`fuzz.py`). Outputs quoted below are exact.

## 1. Messages among the 46 that could cause a wrong decision, worst first

1. **AM_possible_park_closed** (possible storm, park closed). Line 1 says "Below your bar: your call." Line 2 is an
   order: "Book only what you can cancel: tomorrow's flight (for credit) and the AWD. Not the valley room. Check the
   park's page tonight: reopened = fly tomorrow and book the room then; still closed = cancel both." The open-park
   version says "If you go: ..."; this one drops the "if", and it also drops "Odds: about 1 in 4" (line 214,
   `if closed: pass`) and the "If you pass" line. A tired reader books and, if the park reopens, flies on a 21-of-31
   storm. Fix: "If you go anyway: book only what you can cancel (tomorrow's flight for credit, the AWD), not the
   valley room. Check the park's page tonight: still closed = cancel both; reopened = it is still only a possible
   storm, your call." Keep the odds line.
2. **AC_fly_home_first_away_day** (30 of 31, fly Tue 22 Dec, clear morning Sat 26 Dec, home Sun 27 Dec). The whole
   message is "A storm with a clear morning after it looks likely in Yosemite Valley around Sat 26 Dec, while you are
   away. Nothing to do.", not emailed. 26 Dec is not a day he is away; the only clash is the flight home on the first
   away day. A full fly call is reduced to "nothing to do" with a reason that is untrue, and he never gets the choice
   of flying home on the 26th after the morning. Fix: when the clear morning is before the away window and only the
   flight home touches it, send the fly message, emailed, with a second line "This trip ends against your days away:
   the clear morning is Sat 26 Dec and you would have to fly home that same day (away from Sun 27 Dec). Your call."
   If the rule really is "suppress", at least say "the trip would run into your days away (from Sun 27 Dec)".
3. **AA_fly_rain_high**. Headline and Do-now are a plain "FLY TOMORROW ... book a flight ... the valley room". Line 6
   says "Odds: about 8 in 10 ... A storm this warm lowers that." Line 8 says "20 of 31 versions too warm for snow on
   the floor. Storms this warm gave real snow about 1 time in 3." Two odds in one message, and the one that matters
   is eighth. He books a paid room on what the message itself calls a 1-in-3 storm. Fix: headline "FLY TOMORROW
   (Wed 20 Jan), but a warm storm: rain risk high."; one odds line "Odds: about 1 in 3 for a storm this warm (a cold
   call like this pays about 8 in 10)"; Do-now on things he can cancel.
4. **Z_possible_after_headsup**. He holds a flight for tomorrow from the heads-up. The only line about it is the
   second to last: "If you are unsure: keep tomorrow's flight and the car until tomorrow's 7 AM message. If it firms
   up, you fly on it; if not, cancel both before the flight departs." Line 2 meanwhile tells him "If you go: a flight
   to Fresno tomorrow", which he already has. Nothing says what to do if he simply passes, and a flight that leaves
   before the 7 AM message cannot wait for it. Fix: make it line 2: "You hold a flight for tomorrow (Wed 13 Jan) from
   the heads-up: keep it and the car until tomorrow's 7 AM message; fly on it only if that message says a flight that
   day still gets you in, else cancel both before it departs. If it leaves before 7:30 AM Eastern, move it to a later
   flight that day." (See bug B4: the line is also wrong when the held flight is for another day.)
5. **K_tracking, ZC_tracking_park_closed**. Headline "Storm watch: storm on track." and subject "on track, clear
   morning Mon 4 Mar", but line 3 is an action: "Extend the room through Tue 5 Mar (it was Mon 4 Mar), and fly home
   Wed 6 Mar or later." Someone who stops at "on track" flies home Tue 5 Mar, the morning the message says the clear
   morning "could be". Fix: headline and subject "on track; stay one more night: room through Tue 5 Mar, fly home
   Wed 6 Mar or later".
6. **U_fly_timing_conflict**. "If you cannot, take the first flight tomorrow and be at the park entrance by late
   morning." From the East Coast a same-day flight reaches Fresno around midday at best, so the entrance is an
   afternoon arrival (my judgement of flight times; not checked, no network). The sentence promises something he
   cannot do, on the day one forecast (45 of 50) has snow. Fix: "If you cannot, take the first flight tomorrow: you
   will reach the entrance in the afternoon, when the European forecast already has snow. Carry chains and check
   Highway 140 before driving up."
7. **G2_quiet_notes_next_day**. "Yesterday's note: its day to fly was today, so it is closed for anyone at home."
   At 7 AM the day to fly IS today, so "closed" contradicts yesterday's "would mean flying tomorrow (Tue 4 Mar)".
   "If you flew on it, carry on: the snow it described is still due" is printed without looking at today's data
   (bug B14). Fix: "Yesterday's note: its day to fly is today. Today's blend still shows about 3.9 in from Wed 5 Mar,
   clear around Fri 7 Mar" (or "no longer shows it").
8. **F2_underway_after_flytoday**. "Keep the room one more night, through Wed 23 Dec (it was Tue 22 Dec)" while the
   same line says the clear morning is still Tue 22 Dec and the JSON has 0 versions clear only the day after: an
   extra night with no reason given. Low cost, but he cannot tell why. Say why, or do not ask.

The other 37 (A, AB, AD, AE, AF, AG, AH, AI, AJ, AK, AL, B, C, D, E, F, G, H, I, J, L, M, N1, N2, O, P, Q, Q2, R,
R2, S, V, W, X, Y, ZA, ZB): the tired reader does what the data supports, and the first thing to do is in the first
three lines.

## 2. Bugs in message.py, with the altered JSON and the exact output

**B1. A heads-up "fades" because the American forecast was not read (lines 368-382 run before line 401).**
AF's heads-up row + ZB's read (verdict none, American missing):
```
The heads-up for snow starting Fri 15 Jan has faded. If you booked the flight, cancel it for credit, and release the car.
Half a read: the American forecast could not be read. Every tested fly call came from the American forecast, so today may read LOWER than it really is: this could be a fly call. Ask Claude for a re-read later this morning.
--- heads_up_faded | email yes | Storm watch: the heads-up has faded: cancel the flight [half a read]
```
He cancels a flight on a morning the watch cannot see the storm. Should be: "No update on your heads-up: the American
forecast could not be read. Keep the flight; ask Claude for a re-read."

**B2. The quiet branches for a half-read American forecast are out of order (lines 386-419).**
(a) H + American missing: the note branch (line 386) wins over "NOT an all-clear" (line 401):
```
No fly call today and nothing you need to do. For information:
Half a read: the American forecast could not be read. ... this could be a fly call. Ask Claude for a re-read later this morning.
The Weather Service blend shows about 4.4 in ...
--- quiet_note | email no | Storm watch: no fly call; blend shows 4.4 in from Sun 20 Dec [half a read]
```
(b) verdict none, American short (20 of 31): `american_bad` covers only missing / a day old:
```
No storm worth chasing in the forecast.
Half a read: the American forecast is short (20 of 31 versions). ... this could be a fly call. Ask Claude for a re-read later this morning.
--- quiet | email no | Storm watch: no storm [half a read]
```
Both say "nothing" and "could be a fly call" in one message, and neither is emailed.

**B3. An unknown verdict word falls through to the all-clear (lines 366-419 have no `verdict in QUIET` test).**
A's JSON (28 of 31) with verdict "FLY TODAY" or "Fly tomorrow":
```
No fly call today and nothing you need to do. For information:
A long snowy spell is building: 29 of 31 American versions give 8 in or more ...
```
Any new or misspelt level becomes "nothing to do". It should raise, so main() prints "the message could not be built
... This is not an all-clear".

**B4. The held-flight lines assume which day the flight is for (lines 225 and 273; held_flight() returns yes/no).**
(a) Z with the heads-up flight a day later (heads-up said fly Thu 14 Jan; today's possible storm says fly Wed 13 Jan):
```
If you are unsure: keep tomorrow's flight and the car until tomorrow's 7 AM message. If it firms up, you fly on it; if not, cancel both before the flight departs.
```
He has no flight tomorrow; his flight is for the day the snow starts.
(b) The morning after Z, firmed up to a strong late option (the case Z promises): 
```
The flight you hold from the heads-up is for a later day: move it to today, or cancel it for credit if you pass.
```
The flight he holds is for today.

**B5. The fly branch never looks at a held flight (lines 165-228).** AA (fly Wed 20 Jan) the morning after a heads-up
that had him book Thu 21 Jan: the message is identical to AA, "Do now: book a flight to Fresno for tomorrow
(Wed 20 Jan) ...", with no "move the flight you hold from Thu 21 Jan". Kept as it is, that flight lands on the first
snow day. Same gap with the park closed: AM + the heads-up row prints nothing about the held flight (line 224,
`not closed`).

**B6. No cancel reminder when a quiet morning follows the possible storm (line 370 looks only at rows[0] = HEADS-UP).**
Rows = [Z's POSSIBLE, the heads-up]; today (Wed 13 Jan, the day of the held flight):
```
Nothing to act on. A storm is forecast from Thu 14 Jan, but only about half the versions give 5 in and a clear morning (26 of 50 European versions; the American forecast 16 of 31, under 6 in 10): under your bar.
--- quiet | email no
```
and, with verdict none: "No storm worth chasing in the forecast. (Both forecasts read.)", email no. "Nothing to act
on" on the morning his flight departs. Use held_flight(rows, ...) here, as the under-way branch does.

**B7. The traveller's line after a fly-today option is lost or wrong (lines 307-316).**
(a) `rows[:3]`: on the fourth morning after the option (D's option of 7 Dec, read 11 Dec, the day before the clear
morning) the traveller gets
```
A storm is under way in Yosemite Valley: 29 of 31 American versions call a clear day with 5 in or more around Tue 13 Dec. Too late to get in ahead of it: nothing to do.
--- late_under_way | email no
```
(b) on mornings 2 and 3 it still says "If you travelled on yesterday's option" and repeats "one more night".
(c) someone who went on a possible storm (his call) gets the same "nothing to do" from the first morning, if the
watcher only tracks FLY TOMORROW calls.

**B8. No traveller line at all in the other verdicts the morning after a fly-today option.** This pair is in the
record: D (7 Dec 2022, strong option, fly today) then E (8 Dec). E with D as yesterday's row is unchanged:
```
Storm watch: no fly call, because a dusting falls today and tomorrow, before you could arrive. ... If you go: a flight to Fresno tomorrow (Fri 9 Dec) ...
```
He is in Fresno about to drive in. And AI's option followed by verdict none: "No storm worth chasing in the forecast.
(Both forecasts read.)", email no.

**B9. Tracking says "on track" on evidence that is not about snow (lines 344-357).** K with no call left in today's
read (best empty):
```
Storm watch: storm on track.
Clear morning most likely Mon 4 Mar: 19 of 31 American versions have it dry.
Extend the room through Tue 5 Mar (it was Mon 4 Mar), and fly home Wed 6 Mar or later.
```
A dry-day count alone gives "on track" and an extended stay when the storm he flew for is no longer called.

**B10. Tracking has no travel-morning branch (lines 346-351, 357).** K's read moved to the travel day (Wed 28 Feb),
storm gone:
```
Storm watch: today's forecast no longer shows the storm you were called for. The watch has nothing more to add: go by the sky and the park's page.
Closure risk WATCH: 3-day snow about 17 in (European). If the park closes, ask the front desk whether guests may stay.
```
He has not left home; nothing says whether to board. With the storm already under way that morning it prints
"storm on track" and never says the snow has started (tracking never states the snow start).

**B11. "the storm now too close to fly ahead of" when tomorrow is still dry (line 373).** Y's read on 12 Jan (snow
from Thu 14 Jan) after the heads-up:
```
The heads-up for snow starting Thu 14 Jan did not firm up into a call: 26 of 50 European versions; the American forecast 16 of 31, under 6 in 10, under your bar, with the storm now too close to fly ahead of. If you booked the flight, cancel it for credit, and release the car.
```
Tomorrow is the last dry day and his flight is for tomorrow; Y itself says "the most tomorrow's message can offer is
a same-day flight". Cancel may still be right, but the reason given is false, and it is the opposite advice to Z's
"keep it until tomorrow's 7 AM message" for a storm two versions stronger.

**B12. "Closure risk low." while the park is closed (risks(), lines 85-88).** B with the park closed:
```
Storm watch: possible storm. Below your bar: your call. The park is closed right now (closed until further notice).
...
Closure risk low. Rain risk low.
```
Same in D with the park closed.

**B13. A fly call on a day-old American run is a plain fly call (lines 104-106, 172).** AA with the American run a
day old:
```
Storm watch: FLY TOMORROW (Wed 20 Jan).
Half a read: the American forecast is a day old. The call rests on an older run.
Do now: book a flight to Fresno for tomorrow (Wed 20 Jan), the valley room from tomorrow night through the night of Sun 24 Jan, and an AWD with chains.
```
A short run (W) gets "subject to a re-read" and a cancellable booking; an old run pays for the room.

**B14. "the snow it described is still due" is not checked (lines 416-417).** G2 with no storm left in either
forecast or the blend:
```
No storm worth chasing in the forecast. (Both forecasts read.)
Yesterday's note: its day to fly was today, so it is closed for anyone at home. If you flew on it, carry on: the snow it described is still due.
```

**B15. The away sentence gives the clear morning as the reason even when it is outside the window (line 153, with
166 / 233).** AC (above), and a heads-up read 31 Dec whose only clash is the flight day, Mon 4 Jan:
```
A storm with a clear morning after it looks likely in Yosemite Valley around Fri 8 Jan, while you are away. Nothing to do.
```
He is home on 8 Jan.

**B16. Smaller.** Line 244 prints "moved one day later" for any move (N2 moved to Sat 16 Jan: "has moved one day
later, to Sat 16 Jan (it was Thu 14 Jan)"). Line 251 prints "This is a different storm from the earlier heads-up"
when the same storm's heads-up returns the day after it faded. Line 129 drops the earlier forecast's flight day when
it falls in the away window and then says nothing about that forecast's earlier snow (heads-up read 1 Jan: "Snow
looks set to start Wed 6 Jan", book Tue 5 Jan, while the American forecast, 21 of 31, starts it Mon 4 Jan). A
possible storm with the other forecast (45 of 50) starting the snow tomorrow prints the Warning and then "If you go:
a flight to Fresno tomorrow" and "Tomorrow is the last dry day". march() on an overlap (fly call read 1 Mar 2027)
adds only "This overlaps your 3-7 March bookings ...: they no longer move for free." under a Do-now that has him book
a second flight and room.

Fuzz: dropping or nulling a field never produced a wrong message silently; required fields raise and main() prints the
"could not be built ... not an all-clear" fallback. The only soft failures are "about None C" style text when
rain_risk or closure_risk.level is null.

## 3. Verdict per kind

- fly: not ready. Blocker: a warm-storm call (AA) reads as a plain 8-in-10 call. Next: held flight from a heads-up (B5).
- fly_european_only: ready.
- possible: not ready. Blocker: the park-closed version (AM) is an instruction to book and "reopened = fly tomorrow".
- heads_up: ready.
- heads_up_no_change: ready.
- heads_up_moved: ready once "one day" is computed (B16).
- heads_up_faded: not ready. Blocker: it says cancel when the American forecast was not read (B1).
- late_fly_today: ready for someone at home; the held-flight line needs the flight's real day (B4b).
- late_light_weather: ready for someone at home; nothing for a traveller (B8).
- late_under_way: not ready. Blocker: the traveller's line disappears on the fourth morning (B7).
- tracking: not ready. Blocker: "storm on track" over a line that tells him to extend the room, and with no call left (K, B9).
- tracking_lost: not ready. Blocker: no words for the morning he has not yet left (B10).
- quiet: not ready. Blocker: a short American read and an unknown verdict both come out as an un-emailed all-clear (B2b, B3).
- quiet_note: ready, once the American-missing check runs first (B2a) and the next-day line is checked against the data (B14).
- away: not ready. Blocker: AC, a fly call whose only clash is the flight home becomes "nothing to do" with a false reason.
