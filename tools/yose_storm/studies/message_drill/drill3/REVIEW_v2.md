# Drill 3, reviewer v2: the storm-watch messages read as their reader would

Dry test. Read: `message.py`, `cases/*.json`, `messages/*.txt`. Wrote only in this folder
(`check.py`, `nums.py`, `dump.py`, `exp.py`, `exp3.py` are my checking scripts).

## How it was checked

- Rebuilt all 33 messages with `message.build()` from each case's JSON, rows, park and away: all 33 are
  identical to the stored `messages/*.txt` (text, kind, email flag, subject).
- Weekdays: every "Www D Mon" in every message computed with code against the case's year: all right.
- Every "N of M" and every "about N in" traced back to a number in that case's JSON: all found. Dates
  (fly day, snow start, clear morning, stay through, fly home, call morning) checked field by field by eye.
- Kind against the JSON verdict and the earlier rows: all 33 right.
- Not checkable from these files: the fixed record figures in the code ("1 in 4", "3 times in 4", "7 times in
  10", "1 time in 12", "1 time in 3", "one prize in ten winters, two misses in four", "about half go on to a
  fly call", "a bit over half the time", "about 6 times in 10"). Only "8 of 8 / 8 in 10 / 7 in 10" is backed
  by a JSON field (`track_record`).

**So: no wrong fact and no wrong kind in the 33. Every problem below is in the words, the order, what is
left out, or the subject line.**

## Per case

Decision = what a tired person would do. "First 3" = is the first thing he must do in the first three lines.

| Case | Decision after reading | Does the data support it | Problems |
|---|---|---|---|
| A fly | Books flight Wed 28 Feb, room to Mon 4 Mar, car | Yes (28 of 31, at the bar) | "Warning ... only 27 of 31" sounds like reassurance, not a warning. "near the rain / snow line" then "Rain risk low". Three snow figures (13, 18, 17 in). First 3: yes |
| B possible, European missing | Passes, or goes: his call | Either | "Odds 1 in 4" beside "blend's own timing also says fly tomorrow" (quoted as 6 in 10 on a quiet day). "Tomorrow's read may firm up": tomorrow is the travel day. Subject "(fly Mon 20 Feb)" reads as an order |
| C late, fly today, possible grade | May fly today on "3 times in 4" | No: European only (32 of 50), American 2 of 31, blend 4.6 in, 15 of 50 if 1 C warmer | No "European alone, no track record" line (the POSSIBLE kind has it). Odds line is the American-led record. Subject same as the strong case D |
| D late, fly today, strong | Flies today or passes | Either (31 of 31) | "at the gate" could be the airport gate. "European forecast not read" said twice. Action detail is line 5 |
| E late by a dusting | Most likely passes | Either | "Would be a fly call" + "blend says fly tomorrow" + "Odds: thin" + rain risk "1 time in 3" pull four ways. The odds sentence cannot be parsed. Rain risk is the last line |
| F under way | Nothing | Yes | ok |
| F2 under way, flew yesterday | Stays | Yes | Line 1 is for the man at home ("nothing to do"); his line is second. "Stay through Wed 23 Dec" is one night more than yesterday's "through Tue 22 Dec / fly home Wed 23 Dec" and does not say so; no fly-home day. "the earlier option" is vague |
| G quiet, both notes | Reads it as a tip; may weigh flying tomorrow | No (WATCHING: 9 of 31 and 6 of 51 at 5 in) | "paid" undefined; "a bit over half the time" reads better than a POSSIBLE's "1 in 4". Clear "around Fri 7 Mar" against "stays ran about 8 days, up to 14". No stay dates. Emailed |
| G2 quiet, day after the notes | Nothing | Yes if at home. If he flew on the note: reads as "the storm is off" | "No storm worth chasing" + "run its course" while snow is still due tomorrow (18 of 31 still give 8 in+) |
| H quiet, blend note | As G | No (2 of 31, 2 of 50) | The two forecasts' counts are not shown. Emailed for a 4.4 in blend-only reading |
| I quiet | Relaxes | Mostly: nothing to do yet | "No storm worth chasing in the forecast" while 15 of 31 and a 14 in blend storm sit 6-8 days out (it became case A's fly call four days later) |
| J heads-up | Books cancellable flight Sun 9 Mar, car, tells boss | Yes | Headline and subject say "snow from Wed 12 Mar"; the plan is on Mon 10 Mar. Call morning "Sat 8 Mar" is tomorrow and does not say so. "about 31 in on the valley floor" then "Closure risk low". "Do now" is line 4 |
| K tracking | Stays, aims at Mon 4 Mar | Yes | ok ("Aim at" and "have it dry" are slightly odd; no fly-home day) |
| L possible, American missing | Asks for a re-read | Yes | "no track record" then "Odds: about 1 in 4". Subject hides "this could be a fly call". "Tomorrow's read may firm up" |
| M fly, late season | Books | Yes | Odds "8 in 10" unqualified although the JSON says late-March snow is usually gone by next morning; that line is 10th of 11. Blend failed and the message does not say so |
| N1 heads-up | Books cancellable flight Thu 14 Jan, car, tells boss | Yes | "Hold a refundable room in El Portal" sits against "(3) ... do not book yet" |
| N2 heads-up, no change | Nothing | Yes | ok |
| O heads-up moved | Moves flight to Mon 10 Mar | Yes | Yesterday's headline said snow Wed 12 Mar; today "snow now Tue 11 Mar, so the day to fly has moved" later. The "so" reads backwards |
| P heads-up faded | Cancels flight, releases car | Yes for that storm | Does not say another storm is being watched behind it (blend 14 in from Thu 29 Feb; fly call came four days later) |
| Q fly, park closed | Unclear: books a cancellable flight, then has no rule for tonight | Not clear either way | "If the park reopens before the snow" cannot happen: closed "until at least noon Fri 12 Feb", snow starts Fri 12 Feb, he must fly Thu 11. Headline, subject and "Odds 8 in 10" still say FLY. "Closure risk HIGH ... fallback" while already closed |
| Q2 fly, park unread | Checks the page, books | Yes | "check it before you go" should be "before you book the room" |
| R away | Nothing | Yes | ok |
| R2 away, stay overlaps | Nothing | Yes | "while you are away" when he is still home and the fly day is before the away dates; say the trip would run into them |
| S season over | Nothing | Yes | "should be switched off" by whom; not emailed, subject "no storm" |
| U fly, timing conflict | Line 2 "fly today", line 3 "Do now: ... tomorrow", subject "FLY TOMORROW": most will fly tomorrow | No: European 45 of 50 (at its own fly bar) has snow tomorrow. Flying tomorrow risks arriving in it | Two opposite orders in consecutive lines. "Snow starts Thu 21 Jan" stated flat. Room dates not given for the fly-today choice |
| V late by rain | Passes | Either | "Rain risk low." in a message about rain. "Odds: thin" right after "would be a fly call" and "rain alone never came with an inch of snow" |
| W fly, American short | Books flight; may also book the room | Flight yes; room should wait for the re-read | Line 2 "re-read before you pay for the room", line 3 "Do now: ... book the valley room" |
| X fly, European only | Sees "FLY TOMORROW" in capitals as the first words; may fly | No: American 12 of 31, one forecast may be misread | Headline and subject lead with his trigger words. The re-read (the real first step) is line 2 |
| Y under the bar | Relaxes | By his rule yes | "No storm worth chasing in the forecast" while 26 of 50 and 16 of 31 call snow from Thu 7 Jan (22 in). Tomorrow can only be "late" |
| ZA quiet, European missing | Nothing | Yes | Subject says half a read twice |
| ZB quiet, American missing | Asks for a re-read if he reads line 2 | Yes | Line 1 "No storm worth chasing" before "not an all-clear". Subject identical to ZA |
| ZC tracking, park closed | Stays | Yes | Park text says guests may remain; message says ask the front desk. Later "If the park closes" while it is closed |
| Z possible after heads-up | Passes or goes | Either | "keep the flight and car one more day ... then cancel": the flight he holds IS tomorrow's; does not say cancel before it leaves |

Email flags: all right on the 33 except two judgement calls. H (and to a lesser degree G) is emailed for a
quiet day with nothing to do; S asks for something (switch the watch off) and is not emailed, under the
subject "no storm".

---

## 1. Messages that could cause a wrong decision, worst first

**1. U (fly, timing conflict): flying a day late.**
At fault: `Warning: the European forecast (45 of 50) starts the snow tomorrow (Wed 20 Jan), your travel day. To be sure of being in before it, fly today.` followed at once by `Do now: get on a flight to Fresno tomorrow (Wed 20 Jan), ...`, under the subject `FLY TOMORROW (Wed 20 Jan)`.
Two opposite orders. The European forecast is at 45 of 50, its own fly bar, a day earlier. The only plan that is safe under both forecasts is today.
Fix (when the other forecast would fly today and has 6 in 10 or more):
- Line 1: `Storm watch: FLY. Today if you can, tomorrow (Wed 20 Jan) at the latest.`
- Line 2: `The forecasts differ on the start: European (45 of 50) has snow tomorrow, Wed 20 Jan; American (29 of 31) Thu 21 Jan.`
- Line 3: `Do now, first choice: fly to Fresno today, sleep in Fresno, Mariposa or El Portal, enter by Highway 140 tomorrow morning. Second choice: the earliest flight tomorrow and drive straight in. Either way: valley room from tomorrow night through the night of Sun 24 Jan, AWD with chains.`
- Replace `Snow starts Thu 21 Jan.` with `Snow starts Wed 20 Jan (European) or Thu 21 Jan (American).`
- Subject: `FLY: today if you can, tomorrow (Wed 20 Jan) at the latest`.

**2. X (fly tomorrow, European only): flying when he should not.**
At fault: `Storm watch: FLY TOMORROW by the European forecast alone (Wed 17 Feb). It has no track record: treat it as a possible storm, your call.` and the subject `fly tomorrow, European forecast only (Wed 17 Feb) [half a read]`.
His rule is "fly only on FLY TOMORROW" and those are the first words he sees. The American has 12 of 31 and one forecast may be misread.
Fix: `Storm watch: possible storm, not a fly call: your call.` / `One of the two forecasts may be misread (they disagree wildly on total water): ask Claude for a re-read before deciding. If the American then agrees, this becomes a fly call.` / `Only the European forecast says go (47 of 50, to fly Wed 17 Feb); the American, which made every tested fly call, has 12 of 31.` Subject: `possible storm, European forecast only: re-read needed`.

**3. Q (fly, park closed): flying to a closed park, or no decision at all.**
At fault: `If the park reopens before the snow: get on a flight to Fresno tomorrow (Thu 11 Feb), ...` The park text in the same message says closed "until at least noon Fri 12 Feb", the day the snow starts; he would have to fly on Thu 11. The condition can never be met in time, the headline and subject still say FLY TOMORROW, and nothing says what to do tonight.
Fix: Line 1 `Storm watch: the forecast says fly tomorrow (Thu 11 Feb), BUT THE PARK IS CLOSED (closed for a winter storm until at least noon Fri 12 Feb).` Line 2 `Do now: book only what you can cancel: tomorrow's flight (for credit) and the car. Not the valley room.` Line 3 `Decide tonight: check the park's page at 9 PM Eastern. Still closed: cancel both. Reopened: fly tomorrow and book the room then (through the night of Mon 15 Feb).` Change the odds line to `Odds: about 8 in 10 if you can get in.` Drop `Closure risk HIGH: ...` when the park is already closed (keep only `Hold a refundable room in El Portal in case it reopens late.`). Subject: `fly tomorrow by the forecast, but the park is closed`.

**4. C (late, fly today, possible grade, European-led): flying when he should not.**
At fault: `Odds: the prize followed about 3 times in 4 across strong and possible bets together (a small record; closures not counted). Expect less at this strength.` The call rests on the European forecast alone (American 2 of 31), the blend is under 5 in, and 1 C warmer leaves 15 of 50. The POSSIBLE kind adds "European forecast alone, which has no track record"; this kind does not.
Fix: after the Strength line add `This rests on the European forecast alone, which has no track record: the American has 2 of 31 and the Weather Service blend is under 5 in.` Replace the odds line with `Odds: unknown for a European-only bet. The 3-in-4 record is for American-led ones.` Subject: `late, a flight today still works (possible grade, European only)`; for D: `... (as strong as a fly call)`.

**5. W (fly, American short): paying for the room before the re-read.**
At fault: `Do now: get on a flight to Fresno tomorrow (Wed 3 Feb), book the valley room from tomorrow night through the night of Sun 7 Feb, and pick up the AWD with chains.` directly under `Ask Claude for a re-read before you pay for the room.`
Fix: `Do now: book tomorrow's flight (Wed 3 Feb) on a fare you can cancel and the AWD with chains, and ask Claude for a re-read. Book the valley room (through the night of Sun 7 Feb) when the re-read confirms.` Same for the "a day old" variant.

**6. Z, and the same line in B, L, X (possible): losing the fare, or waiting for a call that cannot come.**
At fault: `If you pass: keep the flight and car one more day in case tomorrow firms up, then cancel.` and `If you pass: nothing to cancel. Tomorrow's read may firm up.`
In a POSSIBLE, tomorrow is the last dry day: tomorrow's read cannot be FLY TOMORROW for this storm, only "late, a flight today still works". In Z the flight he holds is tomorrow's, so "keep it one more day, then cancel" means cancelling after it has left unless he reads it very carefully.
Fix (heads-up before): `If you pass today: keep tomorrow's flight and the car until tomorrow's 7 AM read. If it has not firmed up, cancel both before the flight leaves.` Fix (no heads-up): `If you pass: nothing to cancel. Tomorrow is the last dry day, so the most tomorrow's read can offer is a same-day flight.`

**7. H and G (quiet day with a note): flying on a quiet day.**
At fault: `Its readings of this size paid a bit over half the time.` (and `about 6 times in 10` for the 5 in size). "Paid" is undefined, and the figure reads better than a POSSIBLE's "about 1 in 4" although the level is two steps lower. H does not show that the forecasts stand at 2 of 31 and 2 of 50. G gives a clear morning "around Fri 7 Mar" and, two lines up, stays of "about 8 days, up to 14". Both are emailed.
Fix: first line `No fly call today and nothing you need to do. For information:`; blend line `... On past mornings when it read like this, a clear morning with fresh snow followed a bit over half the time. Both forecasts are far under your bar today (American 2 of 31, European 2 of 50).`; when both notes fire add `The blend has the clear morning around Fri 7 Mar; the long-spell record says allow about 8 days.` Email only when the blend reads 5 in or more or the long spell fires.

**8. G2 (the morning after a note): a traveller turning back.**
At fault: `No storm worth chasing in the forecast.` and `Yesterday's note has run its course: its travel day was today, and the snow it described is now a day closer. Nothing to do.`
If he flew on the note he reads this at the airport as "it is off". The snow is still coming.
Fix: `No call today.` / `Yesterday's note: its day to fly was today, so it is closed for anyone at home. The snow it described is still due (from Wed 5 Mar). If you flew on it, carry on.`

**9. ZB (quiet, American missing): relaxing when he should not.**
At fault: the first line `No storm worth chasing in the forecast.` comes before `This is not an all-clear.` and the subject is the same as ZA's.
Fix: lead with `Not an all-clear: the American forecast, which makes the fly calls, could not be read. Ask Claude for a re-read this morning.` then `The European forecast alone shows no storm.` Subject: `American forecast not read: ask for a re-read`.

**10. Y and I (quiet at UNDER THE BAR / WATCHING): relaxing when he should not.**
At fault: `No storm worth chasing in the forecast. (Both forecasts read.)` In Y, 26 of 50 and 16 of 31 call snow from Thu 7 Jan with tomorrow the last dry day; a POSSIBLE at 30 of 50 gets a twelve-line message, this gets "no storm".
Fix: keep that sentence for verdict `none` only. UNDER THE BAR: `Nothing to act on. Under the bar: 26 of 50 European and 16 of 31 American versions have snow from Thu 7 Jan and a clear morning around Sun 10 Jan. Tomorrow is the last dry day, so the most tomorrow's read can offer is a same-day flight.` WATCHING: `Nothing to act on. Watching: 15 of 31 American versions have a storm with a clear day around Sat 2 Mar.`

**11. F2 (under way, he flew yesterday): wrong nights.**
At fault: `If you travelled on the earlier option: clear morning most likely Tue 22 Dec; stay through Wed 23 Dec.` Yesterday said room through Tue 22 Dec, fly home Wed 23 Dec. Today's read adds a night and the message does not say that it changed, nor the new fly-home day (Thu 24 Dec in the JSON).
Fix: put his line first: `If you flew yesterday: you are in ahead of it. Clear morning most likely Tue 22 Dec. Today's read adds a night: keep the room through the night of Wed 23 Dec and fly home Thu 24 Dec or later (yesterday: Tue 22 / Wed 23).` then the at-home line.

**12. P (heads-up faded): small.** At fault: nothing wrong, but it is silent on the storm behind. Add when the blend or a forecast shows one: `Another storm is being watched behind it (around Sat 2 Mar): keep the flight credit.`

**13. M (fly, late season): small.** At fault: `Odds: about 8 in 10 ...` with the late-season line far below. Fix: when `late_season` is set put `Late season: ...` right under "Do now" and change the odds line to `Odds of the storm and the clear morning: about 8 in 10. Odds the snow is still on the ground that morning are lower after mid-March.`

---

## 2. Bugs in message.py

1. **Lines 166-180, FLY/POSSIBLE:** the "fly today" warning and the "Do now: ... tomorrow" action are both printed; the action, the headline (160) and the subject never change. Case U.
2. **Line 166:** the fly-today warning fires for any other-forecast count that is not null, however weak. Built test: `Warning: the European forecast (4 of 50) starts the snow tomorrow ... fly today.` on a clean American fly call. Should key on its share (or `wet_tomorrow_share`).
3. **Lines 160-162, 195:** a European-only FLY TOMORROW keeps the capital words in the headline and "fly tomorrow" in the subject. Case X.
4. **Line 158, `euro_only`:** true whenever the American level is anything but FLY TOMORROW / POSSIBLE, including LATE. Built test (American 28 of 31, a day earlier): prints `This comes from the European forecast alone` and, in the same message, `the American forecast (28 of 31) starts the snow tomorrow`.
5. **Lines 224-241, late fly-today:** no European-only line and the American-led odds are quoted whatever the source. Case C.
6. **Line 178 with 186, and `closure()` line 67:** park closed keeps the FLY headline, the unconditional odds and "Closure risk HIGH ... fallback". Case Q. Line 67 `If the park closes` and line 110 `ask the front desk whether guests may stay` print when the park is closed and the park text already answers. Case ZC.
7. **Lines 92-94 against 177-179:** half-read tail says wait before paying for the room; the action says book it. Case W.
8. **Line 193 / `heads_up_rows` (114-119):** (a) "Tomorrow's read may firm up" is not possible in a POSSIBLE (B, L, X, Z); (b) it looks back 8 rows for any HEADS-UP and ignores a fade in between: built test (heads-up, then a quiet day, then possible) still prints `keep the flight and car one more day` after the man was told to cancel.
9. **Lines 204-206, heads-up no change:** returns before `lead()`, so a newly closed park and a half read are dropped from the body, the mail is off, and only `[half a read]` reaches the subject. Built test from N2 with park closed and the American a day old: body is the one "No change" line.
10. **`flight_day` (121-127) with line 214:** when the other forecast's fly day is tomorrow the message says the call "would come on the morning of" today. Built test from J: `The fly-or-not call would come on the morning of Fri 7 Mar, to fly Sat 8 Mar` on Fri 7 Mar, with "Do now: book a flight for Sat 8 Mar".
11. **Line 262, under way:** `any(HEADS-UP in rows[:4])` with no storm match. Built test (heads-up storm still behind the current one): `If you booked the flight at the heads-up, cancel it for credit` and next line `Behind it, a heads-up ... Book a flight for that day`.
12. **Lines 294-300, faded:** (a) only yesterday's row is looked at: built test with the heads-up two mornings back and no row yesterday prints plain `No storm worth chasing`, no cancel line, no mail; (b) the same storm at the same strength moving from 3 days out (bar 5 in 10) to 2 days out (bar 6 in 10) is announced as faded: built test from Y prints `The heads-up for snow starting Thu 7 Jan has faded. ... cancel ...` then `A weaker signal remains for snow starting Thu 7 Jan (26 of 50 European versions): nothing to act on yet.`
13. **Lines 156, 200, 225, 243, `away_overlap`:** tests fly day to `stay_through`, not to `fly_home_from`. Built test: stay through Sat 26 Dec, fly home Sun 27 Dec (first away day) gives a full FLY TOMORROW message. A long spell ("the stay could run past ...") is not counted either.
14. **Line 46, `blend()`:** a blend that failed or is absent prints nothing. Case M (`nbm: timed out`), also N1, Q, U, V, W, X, Z. He cannot tell "agrees" from "not read".
15. **Line 319:** subject core `no storm, but only half a read` plus the flag ` [half a read]`. Cases ZA, ZB. And ZA (no action) and ZB (action) get the same subject.
16. **Line 236:** `o['calling'] / o['counted']` with counted 0 raises ZeroDivisionError (built test). **Line 156:** a FLY/POSSIBLE with no `best.why` raises KeyError (built test). `main()` has no fallback, so a crash on a fly morning means no message. Wrap `build()` and send `Storm watch: the message could not be built (verdict: <verdict>). Ask Claude.` with email on.
17. **Line 138:** the season-over line is added to any kind, including a fly call (built test), and names nobody to do it. Case S.
18. **Lines 182, 210, 218:** the "snow starts" date is always the lead forecast's, even when the message tells him to plan on the other one. Cases U (line 182) and J (headline and subject say Wed 12 Mar, the plan is on Mon 10 Mar).
19. **Line 236 (case D) and `counts()` at line 253 (case E):** "the European forecast was not read" is printed a second time when the half-read line has already said it.
20. **Line 181:** the March line prints only for a full fly call up to 24 Feb, and nothing covers a storm stay that overlaps his own 3-7 Mar booking (built test, fly Tue 2 Mar: told to book a valley room he already holds).
21. **Line 289, tracking moved later:** `Extend the room through ...` with no word on the flight home (built test).

---

## 3. Wording changes, most valuable first

1. U, X, Q, C, W, the two "If you pass" lines: as in section 1.
2. Quiet first line. Now: `No storm worth chasing in the forecast. (Both forecasts read.)` for none, WATCHING and UNDER THE BAR alike. Replace as in section 1 item 10.
3. ZB order and subject: section 1 item 9.
4. Quiet note. Now: `No fly call today, but worth knowing:` and `Its readings of this size paid a bit over half the time.` Replace as in section 1 item 7.
5. Late by light weather. Now: `Odds: thin. Counting mornings like this as on time added one prize in ten winters, and two misses in four on a longer record.` Replace: `Odds: unproven. Mornings like this are rare in the record: treating them as fly calls would have won one more trip in ten winters, and on the longer record 2 of 4 such trips missed.`
6. "Rain risk". Now: `Rain risk low.` (inside V, a message about rain; and under A's and C's "near the rain / snow line"). Replace the label everywhere: `Risk the storm itself falls as rain on the valley floor: low.`
7. Temperature warning in a fly call. Now: `Warning: near the rain / snow line. If 1 C warmer, only 27 of 31 versions would call it.` Replace: `Warning: near the rain / snow line. 1 C warmer and it is 27 of 31, one short of the fly bar.`
8. Fly action. Now: `Do now: get on a flight to Fresno tomorrow (Wed 28 Feb), book the valley room from tomorrow night through the night of Mon 4 Mar, and pick up the AWD with chains.` Replace: `Book now: a flight to Fresno for tomorrow (Wed 28 Feb), the valley room from tomorrow night through the night of Mon 4 Mar, an AWD with chains at Fresno.`
9. Fly odds. Now: `Odds: about 8 in 10 (8 of 8 in a small record); about 7 in 10 counting park closures.` Replace: `Odds: about 8 in 10 (all 8 past calls like this paid, but 8 is few); about 7 in 10 once park closures are counted.` When rain risk is some / high add it to this line, not three lines below.
10. Counts line. Now: `28 of 31 American versions (right at the bar of 28); the European forecast 37 of 51.` Replace: `Agreement: 28 of 31 American versions call it (the fly bar is 28); European 37 of 51.`
11. Late fly-today. Now: `In the record a flight today was at the gate before any snow every time, but snow came later that day 7 times in 10: be at the gate by late morning.` Replace: `In the record, flying today got you to the park entrance tomorrow before any snow every time, but snow came later that day 7 times in 10: be through the entrance by late morning tomorrow (Sun 20 Dec).`
12. Heads-up with two timings (J). Now: `Storm watch: heads-up. Snow looks set to start Wed 12 Mar.` + `The American forecast starts the snow earlier (Mon 10 Mar), so plan on its timing ...` Replace: `Storm watch: heads-up. Snow looks set to start between Mon 10 Mar (American) and Wed 12 Mar (European): plan on the earlier.` Subject: `heads-up: book a flight for Sun 9 Mar`. And wherever the call morning is tomorrow: `the fly-or-not call would come tomorrow morning (Sat 8 Mar)`. Move "Do now" to line 2.
13. Heads-up moved (O). Now: `Snow now looks set to start Tue 11 Mar, so the day to fly has moved to Mon 10 Mar (it was Sun 9 Mar).` Replace: `The day to fly has moved one day later, to Mon 10 Mar (it was Sun 9 Mar): the earliest start for the snow is now Tue 11 Mar. Move the flight and the car.`
14. F2: section 1 item 11. G2: item 8. P: item 12.
15. Possible odds. Now: `Odds: about 1 in 4 with the park open.` Replace: `Odds: about 1 in 4, before counting park closures.` With the European alone (L): `Odds: unknown: the 1 in 4 is for American-led possibles.` With the blend's own fly reading (B): add `The blend's own fly reading paid about 6 times in 10 on its own.`
16. Possible subject. Now: `possible storm (fly Mon 20 Feb)`. Replace: `possible storm, your call (would fly Mon 20 Feb)`; with the American missing (L): `possible storm, could be a fly call: re-read needed`.
17. March line. Now: `Your March bookings (lodge 3-7 Mar, flight, Jeep) move for free only until Wed 24 Feb.` It is line 3 or 4 of a fly call and says nothing to do. Move it to the end and say what it is for, e.g. `Reminder: your March trip (lodge 3-7 Mar, flight, Jeep) can be moved or dropped for free only until Wed 24 Feb.`
18. Heads-up closure line (N1). Now: `Hold a refundable room in El Portal as a fallback.` Replace in a heads-up: `If this becomes a fly call, add a refundable room in El Portal as a fallback.`
19. Tracking with the park closed (ZC): print the park text and drop both "ask the front desk" sentences when the text answers; never print `If the park closes` while it is closed.
20. Missing blend: `Weather Service blend: not read today.`
21. Season over (S). Now: `The storm season is over: this watch should be switched off.` Replace: `The storm season is over. Tell Claude to switch this watch off.` Email it once.
22. Away (R2). Now: `... around Tue 29 Dec, while you are away. Nothing to do.` Replace when the fly day is before the away dates: `... around Tue 29 Dec. The trip would run into your time away (27 Dec - 4 Jan). Nothing to do.`
23. Q2. Now: `check it before you go`. Replace: `check it before you book the room`.
24. Small: `Aim at Mon 4 Mar` -> `Clear morning still most likely Mon 4 Mar`; `the earlier option` -> `yesterday's option`; `Snow: about 13 in on this reading, which runs low.` -> `Snow: about 13 in by the forecast, which usually reads low.`

---

## 4. Kinds of morning not among the 33 that message.py would handle badly

Each was built from a case by changing the JSON or rows and run through `build()` (`exp.py`, `exp3.py`).

1. **Fly call with rain risk some / high.** Prints `Do now ...`, `Odds: about 8 in 10 ...` and, two lines from the end, `Rain risk high: about 1.4 C at snow level, 14 of 30 versions too warm for snow on the floor. Storms this warm gave real snow about 1 time in 3.` Nothing near the top.
2. **Fly call whose flight home is the first away day** (or a long spell that runs into the away dates). Prints a full `FLY TOMORROW ... fly home Sun 27 Dec or later`.
3. **Heads-up, no change, but the park has closed or a forecast is missing.** Prints only `No change: still a heads-up ...`, not emailed.
4. **Heads-up where the second forecast would fly tomorrow.** Prints `The fly-or-not call would come on the morning of Fri 7 Mar, to fly Sat 8 Mar` on Fri 7 Mar: he books for tomorrow on a 17-of-31 forecast and no fly-or-not answer can ever come.
5. **Heads-up, then the same storm 2 days out at the same strength (UNDER THE BAR).** Prints `has faded ... cancel it` and `A weaker signal remains for snow starting Thu 7 Jan (26 of 50 European versions): nothing to act on yet.` There is no "yet": tomorrow is the travel day.
6. **Heads-up, a missed morning, then quiet.** Prints `No storm worth chasing in the forecast.` No cancel line, no mail.
7. **Heads-up that slips three days or more.** Prints a fresh heads-up with `Do now: (1) book a flight ...` and nothing about the flight he already holds for the old day.
8. **Heads-up, then "late, a flight today still works" or "late by a dusting".** Prints the late message with no word about the flight he holds (it is for tomorrow or later, so now the wrong day) and no "if you pass, cancel it".
9. **Storm under way with a heads-up storm behind it that was already announced.** Prints `cancel it for credit` and then `Book a flight for that day`.
10. **Possible after a heads-up that faded in between.** Prints `keep the flight and car one more day` to a man who was told to cancel.
11. **Possible or fly call with a second, later storm at heads-up level.** `calls` is read only in the under-way branch, so the later storm is not mentioned until the first is over.
12. **Fly call with a weak second forecast that starts earlier.** Prints `Warning: the European forecast (4 of 50) starts the snow tomorrow ... fly today.`
13. **European-led possible or fly call with the American strong but a day earlier.** Prints `This comes from the European forecast alone` and the fly-today warning naming `the American forecast (28 of 31)`; action still "tomorrow".
14. **Late fly-today, or late by light weather, with the park closed.** Prints `If the park reopens before the snow: fly to Fresno today ...`: same dead condition as Q, with hours to decide.
15. **Quiet note on a morning when the American forecast is missing.** Prints the note first and the "not an all-clear ... this could be a fly call" line last.
16. **Fly call for 1-7 March 2027.** Prints `book the valley room` with no word that he already holds a lodge for 3-7 Mar, a flight and a Jeep.
17. **Tracking, clear morning moved later.** Prints `Extend the room through Wed 6 Mar` and `the European forecast has Mon 4 Mar` (two days apart, no comment), nothing on the flight home.
18. **Tracking after a call he did not travel on** (if the watcher tracks after a POSSIBLE or a late option). Prints `Keep the room through ..., as planned.` to a man at home.
19. **Missing or odd JSON** (`counted` 0 for the other forecast in a late fly-today; no `best.why` on a fly call). Crashes; no message is sent.
20. **Fly call on a morning the watcher also flags season over.** Prints the fly call and ends `The storm season is over: this watch should be switched off.`

---

## 5. Verdict per kind

| Kind | Verdict |
|---|---|
| fly (plain: A, M, Q2) | Ready with small fixes (action wording, odds line, rain-risk label, blend-missing line, late-season order) |
| fly with a timing conflict (U) | Not ready |
| fly with the park closed (Q) | Not ready |
| fly on half a read (W) | Ready with small fixes (room after the re-read) |
| fly_european_only (X) | Not ready (headline and subject) |
| possible (B, L, Z) | Ready with small fixes (both "If you pass" lines, odds wording, subject) |
| heads_up (J, N1) | Ready with small fixes (two-timing headline, "tomorrow morning", El Portal line; the call-morning-is-today case must be fixed) |
| heads_up_no_change (N2) | Ready with small fixes (must not drop park closed / half a read) |
| heads_up_moved (O) | Ready with small fixes |
| heads_up_faded (P) | Ready with small fixes (same-storm-under-the-bar case, missed-morning case) |
| late_fly_today, strong (D) | Ready with small fixes ("at the gate", duplicate line, held flight after a heads-up) |
| late_fly_today, possible grade or European-led (C) | Not ready |
| late_light_weather (E, V) | Ready with small fixes (odds sentence, rain-risk label) |
| late_under_way (F, F2) | Ready with small fixes (traveller's line first, say what changed; cancel line needs a storm match) |
| tracking (K, ZC) | Ready with small fixes (park-closed wording, flight home when the morning moves) |
| quiet (I, Y, S, ZA, ZB, G2) | Ready with small fixes (WATCHING / UNDER THE BAR wording, ZB order and subject, G2 line, season-over line) |
| quiet_note (G, H) | Not ready ("paid", odds that outrank a possible, no forecast counts, two durations, emailed) |
| away (R, R2) | Ready (one edge: flight home on the first away day) |
