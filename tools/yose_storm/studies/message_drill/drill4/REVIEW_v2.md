# Drill 4, reviewer v2: the storm-watch messages read as their reader would

Method: all 46 messages rebuilt with a copy of `message.py` (46 of 46 identical to `messages/`); weekdays, "tomorrow (...)"
dates, fly day = tomorrow, storm start, stay / home arithmetic and bar arithmetic checked by code (`check.py`: 0 problems);
every number read against the JSON by eye (`facts.txt`); then 49 altered mornings run through `message.build()`
(`p1.py` .. `p6.py`, outputs in `probes_out.txt`). Nothing was sent anywhere.

Facts: no wrong number, date, weekday or count in any of the 46. Three statements are wrong against the JSON
(AC, C, M: below). Kinds: every case gets the kind its JSON and earlier rows ask for.

## 1. Messages that could cause a wrong decision (worst first)

1. **AC_fly_home_first_away_day** (and the whole `away` kind). A 30 of 31 fly call is replaced by a line that is not emailed.
   - At fault: "A storm with a clear morning after it looks likely in Yosemite Valley around Sat 26 Dec, while you are away. Nothing to do."
   - Why: he is not away on Sat 26 Dec (away starts Sun 27 Dec). Fly Tue 22 Dec, clear morning Sat 26 Dec; only "fly home
     Sun 27 Dec or later" touches the away days. That is his call, and the message makes it for him with an untrue sentence.
   - Fix: when the fly day and the most likely clear morning are both before the away days, send the normal message with the
     head "FLY TOMORROW (Tue 22 Dec), but it runs into your away days: clear morning most likely Sat 26 Dec, flight home
     Sun 27 Dec at the earliest. Your call." and email it. Keep the short line only when the clear morning itself is inside
     the away days, and word it "inside the days you are away (27 Dec - 4 Jan)".
2. **AM_possible_park_closed**. A below-the-bar possible reads as an order.
   - At fault: "Book only what you can cancel: tomorrow's flight (for credit) and the AWD. Not the valley room. Check the park's
     page tonight: reopened = fly tomorrow and book the room then; still closed = cancel both."
   - Why: it is the fly-call sentence (line 194 serves fly and not-fly alike). On the same level with the park open (Z) the line
     starts "If you go:". Here "reopened = fly tomorrow" tells him to fly on a 1 in 4, and the Odds line is dropped (line 214).
   - Fix: for a not-fly morning: "If you go: book only what you can cancel (tomorrow's flight for credit, the AWD), not the
     valley room, and check the park's page tonight: still closed = cancel both." Keep "Odds: about 1 in 4".
3. **AA_fly_rain_high**. The head and the odds say go; line 9 says 1 in 3.
   - At fault: "Odds: about 8 in 10 (all 8 past calls like this paid, but 8 is few); about 7 in 10 counting park closures. A storm
     this warm lowers that." against "Rain risk high: ... 20 of 31 versions too warm for snow on the floor. Storms this warm gave
     real snow about 1 time in 3."
   - Why: he cannot tell whether the odds are 8 in 10 or 1 in 3, the head and the subject carry no warning, and "Do now"
     has him pay for the valley room. "real totals in cold storms run about double" sits two lines above "2.4 C".
   - Fix: with rain risk high: head "FLY TOMORROW (Wed 20 Jan), rain risk high"; the rain line second; "Odds: about 1 in 3 for
     storms this warm (the 8 in 10 record is for cold storms)"; room on a rate he can cancel; no "run about double" line.
4. **X_fly_european_only** and **AH_late_strong_european_only**. The suspect-read line hides which forecast looks wrong.
   - At fault: "Suspect read: the two forecasts disagree wildly on total water, so one may be misread. The level could be wrong
     either way: ask Claude for a re-read before acting."
   - Why: the JSON says "the American forecast reads 0 mm of water over the next 9 days against 90 mm in the other". The
     American makes the fly calls; if it was misread, X is a real fly call and tomorrow is the last dry day. "before acting"
     lets a reader who means to pass skip the re-read. The American-missing line (L) says "this could be a fly call"; this one does not.
   - Fix: "Suspect read: the American forecast, which makes the fly calls, shows 0 mm of water against 90 mm in the European,
     so it was probably misread and this may be a real fly call. Ask Claude for a re-read this morning, even if you mean to pass."
5. **AJ_late_flytoday_park_closed**. Says a flight gets him in, says the park is closed, and gives no travel instructions.
   - At fault: "a flight TODAY still gets you in. Not a call: your choice. The park is closed right now (closed until further
     notice)." then only "Check the park's page before you leave for the airport: still closed = do not go."
   - Why: if the page shows it reopened at 9 AM he has no "fly to Fresno, where to sleep, AWD, do not pay for the room yet".
   - Fix: "If it has reopened when you leave for the airport and you go: fly to Fresno today, sleep in Fresno, Mariposa or El
     Portal, be at the entrance by late morning tomorrow, AWD with chains; book the valley room only once you are through the
     gate. Still closed = do not go." Drop "still gets you in" from the head while the park is closed.
6. **Z_possible_after_headsup**. Promises a message that cannot come.
   - At fault: "If you are unsure: keep tomorrow's flight and the car until tomorrow's 7 AM message. If it firms up, you fly on
     it; if not, cancel both before the flight departs."
   - Why: tomorrow is the last dry day, so the best tomorrow can say is "late, but a strong option ... Not a call: your choice"
     (run P2). He waits for "firm", reads "Not a call" and cancels a 30 of 31. A flight that leaves before 7 AM Eastern is
     gone before the message arrives.
   - Fix: "If you are unsure: keep the flight you hold for Wed 13 Jan and the car. The most tomorrow's 7 AM message can say is
     'late, strong option to fly today': if it says that, fly on that flight; if not, cancel both before it departs. If it
     leaves before 7 AM Eastern, decide tonight."
7. **W_fly_short_american**. Two lines contradict each other and the failed re-read has no instruction.
   - At fault: "FLY TOMORROW (Wed 3 Feb), subject to a re-read" ... last line "An afternoon read arrives by itself after
     3:45 PM Eastern; it does not change the call."
   - Fix: in a subject-to-a-re-read message replace the last line with "If the re-read puts it under the bar, or none comes by
     this evening, cancel the flight and the car."
8. **U_fly_timing_conflict**. The fallback cannot be done.
   - At fault: "If you cannot, take the first flight tomorrow and be at the park entrance by late morning."
   - Why: no first flight from the East Coast puts him at a Yosemite gate by late morning Pacific (not checked against
     schedules: no network). He needs to know tomorrow's flight is a bet on the American timing.
   - Fix: "If you cannot, take the first flight tomorrow: you reach the entrance in the afternoon, when the European forecast
     already has snow falling. Carry chains; if Highway 140 shuts you wait in El Portal."
9. **K_tracking** and **ZC_tracking_park_closed**. The head and subject say nothing changed; line 3 has him extend the room.
   - At fault: "Storm watch: storm on track." / subject "on track, clear morning Mon 4 Mar", then "Extend the room through
     Tue 5 Mar (it was Mon 4 Mar), and fly home Wed 6 Mar or later."
   - Fix: when the stay grows: "Storm watch: storm on track; keep the room one more night (through Tue 5 Mar) and move the
     flight home to Wed 6 Mar or later." Subject: "on track; room one more night, through Tue 5 Mar".
10. **C_late_flytoday_possible** (and every weak late option). A fixed sentence contradicts the watcher's own record.
    - At fault: "Odds: well under the 3 in 4 of the stronger late bets".
    - Why: `fly_today.tested` says 3 in 4 is for "strong and possible grades together (6 of 8 ..., 23 of 28 ...; at the strong
      grade alone 2 of 4 and 8 of 9)". That leaves 4 of 4 and 15 of 19 at the possible grade: not worse.
    - Fix: "Odds: late bets of both grades paid about 3 times in 4 in a small record; this one is the weaker grade" (keep the
      European-alone clause).
11. **G2_quiet_notes_next_day**. The traveller on yesterday's note gets one sentence, and it is not taken from the data.
    - At fault: "If you flew on it, carry on: the snow it described is still due."
    - Why: line 417 prints it whatever today's forecast shows (run P7: both forecasts empty, same sentence). No clear morning,
      no stay length, and nothing at all from the second morning on (run P90).
    - Fix: build it from today's blend: "If you are flying on it today: the blend still has snow from Wed 5 Mar and clear
      around Fri 7 Mar." or, when today's blend has no storm, "today's forecast no longer shows that snow".
12. **B_possible_halfread**, **E_late_dusting**. "Its own timing also says fly tomorrow." reads as a second voice saying FLY in
    a message whose head says "your call" / "no fly call". Fix: "On its own timing tomorrow is also the last dry day."
13. **AB_fly_european_led**. Subject is word for word the tested American call; "the American forecast backs it at 21 of 31"
    (it is 7 short of its own fly bar); "Odds: untested" while the JSON's `track_record` says "close to the tested case;
    expect about 8 in 10". Fix: subject "FLY TOMORROW (Wed 20 Jan), European-led"; "the American forecast is at 21 of 31,
    7 short of its own fly bar"; make the Odds line and `track_record` say the same thing.
14. **L_american_missing**. The body says "this could be a fly call"; the subject says only "possible storm, your call ...
    [half a read]". Fix: subject "possible storm, MAY BE A FLY CALL: American forecast not read".
15. **AD_headsup_no_change_park_closed**. Emailed because the park closed, under the subject "heads-up, no change". Fix:
    "heads-up, no change; the park is closed right now".
16. **M_fly_late_season**. "After mid-March the snow may not last to the morning." The JSON says gone "by the next morning"
    after a prize day (3 of 9 still 2 in+ deep the following morning). Fix: "After mid-March the snow is usually gone by the
    following morning: there is no second morning."

## 2. Bugs in message.py (line or function, and the run that shows it)

B1. Lines 370-382: the heads-up "fades" on a morning the American forecast was not read (it made the heads-up). Run P1
(N1 heads-up yesterday, ZB's JSON today):
```
The heads-up for snow starting Fri 15 Jan has faded. If you booked the flight, cancel it for credit, and release the car.
Half a read: the American forecast could not be read. Every tested fly call came from the American forecast, so today may read LOWER than it really is: this could be a fly call. Ask Claude for a re-read later this morning.
subject: Storm watch: the heads-up has faded: cancel the flight [half a read]
```
Same with a suspect read (P1b). The faded branch runs before the `american_bad` test (line 401). Fix: on a re-read
morning say "No update on the heads-up: the American forecast was not read. Keep the flight; ask Claude for a re-read."

B2. Line 366 on: a verdict the code does not know is treated as a quiet day. P34b (Z's JSON, verdict spelt "Possible",
heads-up row yesterday):
```
The heads-up for snow starting Thu 14 Jan has faded. If you booked the flight, cancel it for credit, and release the car.
A weaker signal remains for snow starting Thu 14 Jan (21 of 31 American versions): nothing to act on yet.
```
P34 (A's JSON, verdict "FLY-TOMORROW"): "No fly call today and nothing you need to do. For information: ..." Fix: any
verdict outside the eight known ones raises, so `main()` sends the "could not be built, not an all-clear" message.

B3. Line 370 looks only at the newest row: no cancel line after a POSSIBLE or LATE morning on which he kept the heads-up
flight. P3 (rows POSSIBLE 12 Jan with "keep tomorrow's flight ...", HEADS-UP 11 Jan; today verdict none):
```
No storm worth chasing in the forecast. (Both forecasts read.)
kind quiet | email False | subject Storm watch: no storm
```
His flight departs that day. P3b (UNDER THE BAR) the same. Fix: use `held_flight(rows, ...)` in the quiet branch.

B4. `held_flight()` returns yes / no, never the day, so every sentence about the held flight guesses it:
- line 273, P2 (the morning after Z; the flight he holds is for today): "The flight you hold from the heads-up is for a later
  day: move it to today, or cancel it for credit if you pass."
- line 225, P5b (heads-up said book Thu 14 Jan; today POSSIBLE to fly Wed 13 Jan): "If you are unsure: keep tomorrow's
  flight and the car until tomorrow's 7 AM message." (his flight is Thursday's, the day the snow starts). P3d: the same
  sentence when the flight he kept is for today.
- lines 165-228, P5 (heads-up said book Thu 14 Jan; today FLY TOMORROW Wed 13 Jan): no line about the held flight at all;
  "Do now: book a flight to Fresno for tomorrow (Wed 13 Jan) ..." He can end up flying a day late on the flight he has.
- line 248-257, P3c (13 Jan HEADS-UP for a slipped storm; he kept a flight for today): plain "book a flight to Fresno for
  Fri 15 Jan", nothing about today's flight.
Fix: return the day from the newest HEADS-UP row (`flight_day(row['why'], row['read'])`) and print "the flight you hold
for <day>: move it to <day> / cancel it".

B5. Lines 151-154, 166, 233: the away line never mentions a flight held from a heads-up and is never emailed. P14d
(heads-up yesterday: book Sun 20 Dec, home Fri 25 Dec; today the storm is two days later):
```
A storm with a clear morning after it looks likely in Yosemite Valley around Sat 26 Dec, while you are away. Nothing to do.
kind away | email False
```
P14c the same on a FLY TOMORROW morning. Fix: add "If you hold a flight from the heads-up, cancel it for credit, and
release the car" when `held_flight` is true, and email it then.

B6. Lines 174-199: a fly call on a read flagged unreliable keeps the unconditional booking line. P80 (suspect read):
```
Storm watch: FLY TOMORROW (Wed 20 Jan).
Suspect read: ... The level could be wrong either way: ask Claude for a re-read before acting.
Do now: book a flight to Fresno for tomorrow (Wed 20 Jan), the valley room from tomorrow night through the night of Sun 24 Jan, and an AWD with chains.
```
P81 (American run a day old): "Half a read: the American forecast is a day old. The call rests on an older run." then the
same "Do now". P8 (short American run and the European starts snow tomorrow): the "today if you can" branch (lines 175,
195) wins over the re-read branch, so "if they all said no, this would be 25 of 31, under the fly bar" is followed by
"Do now: fly to Fresno TODAY if you can ... Valley room from tomorrow night ...". Fix: any fly call with `hr` set uses the
subject-to-a-re-read head and the cancellable "Do now".

B7. Lines 401-404 (`american_bad`) say the European shows nothing whatever it shows. P10 (Y's JSON: European 26 of 50,
snow in two days; American not read) and P10b (neither forecast read) both print:
```
No all-clear today: the American forecast, which makes the fly calls, could not be read. The European forecast shows no storm worth chasing. Ask Claude for a re-read later this morning.
```
Fix: say what the European shows ("26 of 50 for snow from Thu 7 Jan"), or "was not read either".

B8. Lines 406-409 return before the half-read line. P10d (UNDER THE BAR, American 22 of 31 arrived): the body has no
half-read sentence, only "[half a read]" in the subject. And P10c (verdict none, American short): "No storm worth chasing
in the forecast." followed by "... this could be a fly call. Ask Claude for a re-read later this morning.", not emailed.
Fix: one rule for quiet days with a short American run (say it once, plainly, and email it or drop the claim).

B9. Line 307, `rows[:3]`: the traveller who flew on a fly-today option is dropped after three mornings. P11 (fourth
morning, still snowing, clear morning still ahead): "A storm is under way ... Too late to get in ahead of it: nothing to
do.", not emailed, no room or flight-home line. P11b: on the second morning it still says "If you travelled on
yesterday's option". Fix: search all rows back to the first quiet one; say "on the fly-today option of <day>".

B10. Lines 288-305: late-by-dusting or by-rain the morning after a fly-today option has no line for the one who flew (P12:
D yesterday, E today: only "no fly call ... If you go: a flight to Fresno tomorrow").

B11. Lines 372-373, P4 (Y's JSON, heads-up yesterday): "... under your bar, with the storm now too close to fly ahead of. If
you booked the flight, cancel it ..." The snow starts in two days and tomorrow, the day of his flight, is the last dry
day (the same JSON without the row says so). Fix: "It stayed under your bar on the decision morning: cancel ...".

B12. Line 244: "moved one day" is fixed text. P6b (two days): "The day to fly has moved one day later, to Sat 16 Jan (it
was Thu 14 Jan)". The moved message also omits the new flight-home day (P26: clear morning two days later, no "home").

B13. Line 251, P60 (heads-up 10 Jan, quiet 11 Jan, the same heads-up back 12 Jan): "This is a different storm from the
earlier heads-up: if you hold a flight from that one, move it to this day." It is the same storm; he was told to cancel
yesterday.

B14. Lines 183-226 with a POSSIBLE whose other forecast starts the snow tomorrow (P9): "Warning: the European forecast
(33 of 50) starts the snow tomorrow (Wed 13 Jan), your travel day." then "If you go: a flight to Fresno tomorrow
(Wed 13 Jan)" and "If you pass: ... Tomorrow is the last dry day".

B15. `blend()` line 58: a blend storm without a date crashes the whole message. P31 (A's JSON, `nbm.storm.clear_likely`
null): `TypeError`, so a FLY TOMORROW morning goes out as "the message could not be built". Fix: build the blend line in
its own try and print "Weather Service blend: not read today." on failure.

B16. Lines 284-285 and 417: fixed claims not taken from the JSON (items 10 and 11 above).

## 3. Wording changes, most valuable first

Only those that change a decision; all quoted with their replacement in section 1 (items 1-16). In order of value:
the away line (1), the closed-park line for a possible (2), rain-high odds (3), the suspect-read line (4), "If it firms
up" (6), the afternoon-read line under a re-read (7), "storm on track" when the room is extended (9).

## 4. Kinds of morning not among the cases that message.py would handle badly

- He is in the valley on his 3-7 March 2027 trip. Every kind assumes he is at home. P16 (FLY TOMORROW on Thu 4 Mar):
  "Do now: book a flight to Fresno for tomorrow (Fri 5 Mar), the valley room from tomorrow night ..." with, at line 10,
  "This overlaps your 3-7 March bookings (lodge, flight, Jeep): they no longer move for free." It should say "you are
  there: keep the room through <day>".
- A heads-up from the European while the American (5 in 10 or more) has the snow two days off (P15: American 17 of 31,
  snow from Sun 9 Mar). `flight_day` line 129 needs `today + 1 < G`, so the message books Tue 11 Mar and never says the
  American starts the snow on the 9th.
- LATE with the storm starting tomorrow and no `fly_today` block (P17): prints "A storm is under way in Yosemite Valley".
- The mornings after he goes on a note (spell or blend): nothing after the first morning (P90); no TRACKING exists for it.
- TRACKING once the storm drops out (P13): "The watch has nothing more to add: go by the sky and the park's page." No
  reminder of the room and flight-home days first given (they are in `earlier_call`).
- TRACKING for someone who did not go (fly call on hold for a closed park, failed re-read): "Storm on track ... Keep the
  room" with no "if you are at home: nothing to do".
- A heads-up that was never shown because it fell in the away days, then fades (P19b): "The heads-up for snow starting
  Tue 29 Dec has faded. If you booked the flight, cancel it", emailed, about a heads-up he never saw.
- A heads-up, then no rows for three mornings, then quiet on the day of the flight (P18): the 3-day limit at line 368
  gives "No storm worth chasing", no cancel line.
- TRACKING when today's strongest call is a later clear day within 3 days of the one he was called for (P52): "the clear
  morning has moved to Thu 7 Mar (it was Mon 4 Mar)" while the first dry day is still 4 Mar. Depends on what the watcher
  puts in `best` while tracking.

## 5. Verdict per kind

| kind | verdict | the one thing that blocks it |
|---|---|---|
| fly | not ready | a fly call on a suspect, day-old or rain-high read still gets the plain head, "Do now ... valley room" and "8 in 10" (AA, B6); next: no word on a heads-up flight held for another day (B4) |
| fly_european_only | ready | once the suspect-read line names the American forecast (item 4) |
| possible | not ready | the closed-park line is an order to book and fly (AM); next: "If it firms up" (Z) |
| heads_up | ready | small: B13, and the kept flight in P3c |
| heads_up_no_change | ready | subject when it is emailed for a closed park (AD) |
| heads_up_moved | ready | "one day" fixed text (B12) |
| heads_up_faded | not ready | says "cancel the flight" when the American forecast was not read or the verdict is unknown (B1, B2), and stays silent after a POSSIBLE / LATE morning (B3) |
| late_fly_today | not ready | closed park leaves no travel instructions (AJ); next: "for a later day" (B4), the weak-odds sentence (item 10) |
| late_light_weather | ready | small: no line for the fly-today traveller (B10) |
| late_under_way | not ready | the traveller is dropped after three mornings (B9) |
| tracking | ready | head and subject must carry the extra night (K, ZC) |
| tracking_lost | ready | add the room and flight-home days first given |
| quiet | not ready | no cancel line for a kept flight (B3); "European shows no storm" printed blind (B7) |
| quiet_note | ready for the reader at home | the traveller who goes on it gets nothing from the second morning (G2, P90) |
| away | not ready | untrue "while you are away", a fly call hidden when only the flight home touches the away days, held flight never cancelled, never emailed (AC, B5) |
| error fallback | ready | make unknown verdicts reach it (B2) |
