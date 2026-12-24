# Drill 3, reviewer v3: the storm-watch messages read as their reader would

Method: every message was rebuilt from its case JSON with `message.py` (33 of 33 identical to `messages/*.txt`, text and
kind / email / subject). Every weekday in every message and subject was recomputed with code (0 wrong). Every count,
date, inch figure and forecast name was checked by hand against `out` (0 wrong). Kind is right for the JSON and the
earlier rows in all 33. So: no factual error anywhere. What is wrong is order, emphasis, contradiction between lines,
and things left out. Hypothetical mornings in the last-but-one section were run through `build()` (script `hypo.py`
in this folder); what they print is quoted from those runs.

Not checkable from the JSON (constants in message.py): "about 1 in 4 with the park open", "7 times in 10",
"1 time in 12", "3 times in 4", "about half of these go on to a fly call", "paid about 6 times in 10 / a bit over
half", "1 time in 3", "about 8 days, up to 14". "8 of 8 ... 8 in 10 ... 7 in 10" matches the JSON's `track_record`.

## 1. Messages that could cause a wrong decision, worst first

1. **U (fly, timing conflict)**: flying a day late. Line 2: "Warning: the European forecast (45 of 50) starts the
   snow tomorrow (Wed 20 Jan), your travel day. To be sure of being in before it, fly today." Line 3: "Do now: get on
   a flight to Fresno tomorrow (Wed 20 Jan), book the valley room from tomorrow night ...". Two orders, and the one
   marked "Do now" plus the headline and subject all say tomorrow. 45 of 50 is the European forecast's own fly bar.
   Fix: one order. "Do now: fly TODAY if you can (sleep in Fresno, Mariposa or El Portal, enter by Highway 140
   tomorrow morning, valley room from tomorrow night through the night of Sun 24 Jan). If you cannot, take the first
   flight tomorrow and be at the gate by late morning." Headline and subject: "FLY, today if you can, tomorrow
   (Wed 20 Jan) at the latest".
2. **Q (fly, park closed)**: flying to a shut gate. Headline "Storm watch: FLY TOMORROW (Thu 11 Feb)." and subject
   "FLY TOMORROW (Thu 11 Feb) [park closed]" (the flag is last, where a phone cuts it off). The park text says closed
   "until at least noon Fri 12 Feb", which is the day the snow starts, so "If the park reopens before the snow" cannot
   be known before he has to board. Line 2 says "not the valley room", line 3 says "book the valley room from tomorrow
   night". "Odds: about 8 in 10 ...; about 7 in 10 counting park closures" is printed unchanged with the park closed.
   Fix: headline "Storm watch: fly call for tomorrow (Thu 11 Feb), BUT THE PARK IS CLOSED (until at least noon
   Fri 12 Feb)." Subject "PARK CLOSED: fly call for Thu 11 Feb on hold". Then: "Book only what you can cancel: the
   flight for credit and the car. Do not pay for a valley room. Check the park's page tonight; if it is still closed,
   going means waiting outside the gate (El Portal) for it to reopen." Drop the odds line or say "Odds do not apply
   while the park is closed."
3. **X (fly, European only, suspect read)**: flying when he should not. He flies on the words FLY TOMORROW and the
   message opens "Storm watch: FLY TOMORROW by the European forecast alone (Wed 17 Feb)." The American forecast reads
   12 of 31 with 0 mm of water (probably misread). Fix: "Storm watch: possible storm, not a fly call. Only the
   European forecast says fly tomorrow (Wed 17 Feb); it has no track record." and move "ask Claude for a re-read
   before acting" into that first line.
4. **C (late, fly today, possible grade)**: flying on a weak bet. Same headline and subject as the 31-of-31 case D:
   "late, but a flight TODAY still gets you in" / "late, but a flight today still works". It is 32 of 50 European
   only, American 2 of 31, 15 of 50 if 1 C warmer, blend 4.6 in. No "European forecast alone, no track record" line
   (the possible branch has one), and "Odds: the prize followed about 3 times in 4 ..." is the number he will
   remember. Fix: headline "Storm watch: late and weak. A flight TODAY would still get you in, but this is a
   possible-grade bet from the European forecast alone (no track record). Not a call." Subject carries the grade:
   "late, weak option to fly today" vs "late, strong option to fly today". For possible grade replace the odds line
   with "Odds: well under the 3 in 4 of the strong late bets; unknown for the European forecast alone."
5. **F2 (under way, he travelled yesterday)**: leaving before the clear morning. Yesterday: "Stay through Tue 22
   Dec. Fly home Wed 23 Dec or later." Today: "If you travelled on the earlier option: clear morning most likely
   Tue 22 Dec; stay through Wed 23 Dec." The stay moved a night and the flight home moved to Thu 24 Dec; neither is
   said, and the message's first sentence ends "nothing to do". Fix: "If you travelled yesterday: clear morning most
   likely Tue 22 Dec. Keep the room one more night, through Wed 23 Dec (it was Tue 22 Dec), and fly home Thu 24 Dec
   or later."
6. **ZB (quiet, American missing)**: relaxing when he should not. Line 1 "No storm worth chasing in the forecast."
   then "this could be a fly call ... This is not an all-clear." Subject "no storm, but only half a read [half a
   read]". Fix line 1: "No all-clear today: the American forecast, which makes the fly calls, could not be read. The
   European forecast shows no storm." Subject: "NOT an all-clear: American forecast missing".
7. **W (fly, short American run)**: paying for a room on a call that may not stand. "Ask Claude for a re-read
   before you pay for the room." followed by "Do now: ... book the valley room from tomorrow night ...". Fix: "Do
   now: book the flight (a fare you can cancel for credit) and the AWD with chains, and ask Claude for a re-read. Pay
   for the valley room (tomorrow night through the night of Sun 7 Feb) once the re-read confirms."
8. **Z, B, L, X (the "If you pass" line)**: "Tomorrow's read may firm up." It cannot firm up into a fly call for
   this storm: tomorrow is the last dry day, so the best tomorrow can bring is the late "fly TODAY" option. In Z,
   "keep the flight and car one more day in case tomorrow firms up, then cancel": the flight he holds from the
   heads-up IS tomorrow's (Wed 13 Jan); the line does not say so, nor that he must cancel before it departs.
   Fix (no heads-up): "If you pass: nothing to cancel. If the storm firms up, tomorrow's message will be a late
   option to fly that same day." Fix (after a heads-up): "If you are unsure: keep tomorrow's flight and the car until
   tomorrow's 7 AM message. If it firms up, you fly on it; if not, cancel both before the flight departs."
9. **L (possible, American missing)**: "This comes from the European forecast alone, which has no track record."
   then "Odds: about 1 in 4 with the park open." (the JSON's own track_record says none). This morning is in truth
   a fly-call morning (case A, same date, 28 of 31 American). The half-read line handles it well, but the subject
   "possible storm (fly Wed 28 Feb) [half a read]" hides it. Fix: "Odds: unknown." Subject: "possible storm, could
   be a fly call: American forecast missing".
10. **K / ZC (tracking)**: flight home on a possible clear morning. "Keep the room through Mon 4 Mar, as planned."
   Today's read has the window Mon 4 / Tue 5 Mar, stay through Tue 5, fly home Wed 6 (3 of 50 versions on Tue 5, so
   a small risk); the message never names a flight-home day. Fix: add "Do not fly home before the afternoon of
   Tue 5 Mar." ZC also tells him to "ask the front desk whether guests may stay" when the park text already says
   "guests in the park may remain", and ends "If the park closes, ..." when it is closed.
11. **Y, I (quiet)**: relaxing. "No storm worth chasing in the forecast. (Both forecasts read.)" Y has 26 of 50
   European and 16 of 31 American versions calling an 18-23 in storm two days out; I has the blend at 14 in from
   Thu 29 Feb (the fly call of case A four days later). Same ten words as a dead-calm day. Fix in section 3, item 8.
12. **E, V (late by a dusting / rain)**: no wrong action (he stays home by his rule), but the line he needs most,
   "Odds: thin. Counting mornings like this as on time added one prize in ten winters, and two misses in four on a
   longer record.", cannot be read at 7 AM, and it sits next to "Without that light weather this would be a fly call"
   and (E) "Its own timing also says fly tomorrow."
13. **G, H (quiet note)**: "about 4.8 in" / "about 4.4 in ... Its readings of this size paid a bit over half the
   time." Under his 5 in bar, not said; "a bit over half" reads as an invitation. No stay length given.
14. **J (heads-up)**: "Weather Service blend: about 31 in on the valley floor ... It agrees." then "Closure risk
   low." He will not believe one of the two. (Same in K: blend 36 in, closure line "17 in".)

## 2. Bugs in message.py

1. FLY branch, lines 166-167 vs 177-179: the "fly today" warning does not change `act`, headline or subject. Case U.
2. `park_lines` line 108 vs line 178: "not the valley room" then "book the valley room"; headline, subject order and
   the odds line (186) ignore `park == 'closed'`. Case Q.
3. Line 162: the European-only headline starts with the trigger words "FLY TOMORROW". Case X.
4. Line 188: a POSSIBLE that is European-only prints "Odds: about 1 in 4" after line 176 says no track record. Case L.
5. Line 193: "Tomorrow's read may firm up" is false for the on-time call. Cases B, L, X, Z. And `heads_up_rows`
   (114-119) checks only the storm's start date: not which day the heads-up flight was booked for, nor whether the
   heads-up has since faded and he cancelled (`days=8` is never used). Hypotheticals g and t.
6. LATE fly-today, lines 226-241: no European-only caveat and the same headline / subject for both grades (case C);
   "The European forecast was not read." (236) repeats the half-read line (case D); line 236 divides by `counted`
   without the zero / None guard that `counts()` has.
7. LATE under way, lines 258-269: (a) line 261 gives a new `stay_through` without saying it changed and drops
   `fly_home_from` (case F2); (b) `lead()` is never called, so a closed or unread park is not mentioned to a man who
   may be inside (hypothetical r); (c) line 262 takes any HEADS-UP in the last 4 rows as "the" heads-up, so with a
   heads-up for a later storm it prints "cancel it for credit" and, two lines on, "Book a flight for that day"
   (hypothetical a); (d) any LATE without `fly_today` / `early_weather` is called "under way", even with
   `late_kind` "storm starts tomorrow" (hypothetical q).
8. TRACKING, lines 273-291: (a) `aim` is `first_dry_day_after_snow`, which in the stored JSONs can be days before
   the payoff day (D: 9 Dec vs 12 Dec; E: 9 Dec vs 12 Dec; I: 27 Feb vs 2 Mar): a dry gap would be announced as "the
   clear morning has moved" (hypothetical c); (b) today's `stay_through` / `fly_home_from` are ignored and no flight
   home is ever named, including on "Extend the room" (case K); (c) no away check (hypothetical m); (d) nothing read
   prints "no longer shows the storm you were called for" (hypothetical d); (e) `closure(inside=True)` says "If the
   park closes" when `park == 'closed'`, and line 110 ignores a park text that already answers the question (ZC).
9. Lines 205-206: the no-change heads-up returns before the park and half-read lines, yet the subject keeps
   "[half a read]" (hypothetical i).
10. Line 207: the moved heads-up has no "the other forecast starts the snow earlier" line, so the sentence can
   read "Snow now looks set to start Thu 13 Mar, so the day to fly has moved to Tue 11 Mar" (hypothetical b). A
   heads-up for a different storm (start more than 2 days away from yesterday's) is a fresh "book a flight" with no
   word about the flight already held (hypothetical j).
11. Lines 294-300: "faded" needs a row dated exactly yesterday; one missed morning and he is never told to cancel
   (hypothetical p).
12. Lines 315-319: one sentence for none / WATCHING / UNDER THE BAR (I, Y); it is also line 1 when the American
   forecast is missing (ZB); the quiet subject already says "half a read" and `flags` adds "[half a read]" (ZA, ZB).
13. Lines 156 and 200: the away test covers fly day to `stay_through`, not `fly_home_from` (hypothetical e); in a
   heads-up it uses the EARLIER forecast's fly day, so a storm he could fly to on the lead forecast's timing is
   silenced as "while you are away" (hypothetical u).
14. Line 181: the March line is printed only for a fly call read 1 Jan to 24 Feb; a call or heads-up from 25 Feb to
   7 Mar says nothing about the lodge, flight and Jeep he already holds for 3-7 Mar (hypothetical k).
15. Lines 158-159: a European-led FLY with the American forecast at POSSIBLE is a full fly call with "8 of 8" odds,
   though every tested call was American-led (hypothetical f; `track_record` in the JSON is never read).
16. `closure()` lines 59-67 ignores `nbm_largest_3day_floor_in` (J: 31.4 with level LOW; K: 35.8).
17. `clear_line` lines 38-41 prints "(could be X)" when 0 versions have X clear (C: 0 of 32; all built cases), and
   "could be" hides that X is the EARLIER day.
18. `flight_day` lines 121-127 ignores another forecast (5 in 10 or more) whose fly day is today or past: no warning
   in a heads-up (hypothetical s).
19. Lines 244-249 never read `early_weather.today` / `.tomorrow`: "Flying tomorrow means driving in through ..." is
   printed even if tomorrow were dry. "Without that light weather" is used for rain (case V).
20. `main()`: the rows query has no morning filter ("the newest row of each morning" would be the 3:45 PM read if
   that is logged under the same prefix), so "yesterday" could be the afternoon's verdict. To confirm, not shown by
   a case. `load_out` cuts at the last "VERDICT": fine only if that line comes after the JSON.

## 3. Wording changes, most valuable first

1. U. "Do now: get on a flight to Fresno tomorrow (Wed 20 Jan), ..." -> the single order in section 1, item 1.
2. Q. "Storm watch: FLY TOMORROW (Thu 11 Feb)." -> "Storm watch: fly call for tomorrow (Thu 11 Feb), BUT THE PARK
   IS CLOSED (...)." and the text in section 1, item 2.
3. X. "Storm watch: FLY TOMORROW by the European forecast alone (Wed 17 Feb). It has no track record: treat it as a
   possible storm, your call." -> "Storm watch: possible storm, not a fly call. Only the European forecast says fly
   tomorrow (Wed 17 Feb), and it has no track record. Your call."
4. C / D. "Storm watch: late, but a flight TODAY still gets you in. An option, not a call: your choice." ->
   strong: "Storm watch: one day late, but strong. A flight TODAY still gets you in before the snow. An option, not
   a call." weak: "Storm watch: late and weak. A flight TODAY would still get you in, but this is below your bar."
   Put "If you go: fly to Fresno today ..." second: it is the only thing with a clock on it.
5. "If you pass: nothing to cancel. Tomorrow's read may firm up." and "If you pass: keep the flight and car one more
   day in case tomorrow firms up, then cancel." -> the two replacements in section 1, item 8.
6. ZB. "No storm worth chasing in the forecast." -> "No all-clear today: the American forecast, which makes the
   fly calls, could not be read. The European forecast shows no storm."
7. E / V. "Odds: thin. Counting mornings like this as on time added one prize in ten winters, and two misses in four
   on a longer record." -> "Odds: unproven, about even at best. Mornings like this were tried only four times on the
   longer record: two paid, two did not."
8. I / Y. "No storm worth chasing in the forecast. (Both forecasts read.)" -> WATCHING: "Nothing to act on. Watching
   a possible storm around Sat 2 Mar (15 of 31 American versions); too far off or too weak to call." UNDER THE BAR:
   "Nothing to act on. A storm is forecast from Thu 7 Jan, but only about half the versions give 5 in and a clear
   morning (26 of 50 European, 16 of 31 American): under your bar." Keep the present sentence for level none.
9. F2. "Too late to get in ahead of it: nothing to do." + "If you travelled on the earlier option: ..." -> "If you
   are at home: too late to get in ahead of it, nothing to do. If you travelled yesterday: ..." (text in section 1,
   item 5).
10. K / ZC. Add after "Keep the room through Mon 4 Mar, as planned.": "Fly home no earlier than the afternoon of
   Tue 5 Mar." ZC: "The park is closed right now (...; guests in the park may remain). Stay put; if you are still
   on the way, check the park's page before driving up." and drop the closure-risk line when the park is closed.
   "Storm watch: on track." with a closed park -> "Storm watch: storm on track, park closed."
11. W. "Ask Claude for a re-read before you pay for the room." + "Do now: ... book the valley room ..." -> section 1,
   item 7.
12. All fly / possible. "Do now: get on a flight to Fresno tomorrow (Wed 28 Feb), book the valley room from tomorrow
   night through the night of Mon 4 Mar, and pick up the AWD with chains." -> "Do now: book a flight to Fresno for
   tomorrow (Wed 28 Feb), the valley room from tomorrow night through the night of Mon 4 Mar, and an AWD with
   chains." ("Do now ... tomorrow" and "pick up" are tomorrow's acts; today's act is booking.)
13. "Your March bookings (lodge 3-7 Mar, flight, Jeep) move for free only until Wed 24 Feb." -> "If this trip
   replaces your 3-7 March trip, move or cancel that lodge, flight and Jeep by Wed 24 Feb; after that it costs."
   Put it below the snow and clear-morning line, not above.
14. G / H. "The Weather Service blend shows about 4.4 in on the valley floor: ... Its readings of this size paid a
   bit over half the time." -> "The Weather Service blend shows about 4.4 in on the valley floor (under your 5 in):
   tomorrow dry, snow from Sun 20 Dec, clear around Tue 22 Dec. Readings of 3 in or more gave a clear morning with
   fresh snow a bit over half the time." Add "You would stay through about Tue 22 Dec."
15. "Snow: about 13 in on this reading, which runs low." -> "Snow: the forecast's own figure is about 13 in; real
   totals in cold storms run about double." And name each snow figure once: A prints 13 in, 18 in and 17 in on
   three lines; K prints 36 in and 17 in.
16. J. Print the blend's three-day figure in the closure line: "Closure risk low on the two forecasts (10-11 in in
   three days), but the Weather Service blend has about 31 in: treat as WATCH."
17. O. "Snow now looks set to start Tue 11 Mar, so the day to fly has moved to Mon 10 Mar (it was Sun 9 Mar)." ->
   add "(yesterday's Sun 9 Mar was the American forecast's earlier timing, which has now moved a day later)."
18. J. "Storm watch: heads-up. Snow looks set to start Wed 12 Mar." then book Sun 9 Mar -> "Storm watch: heads-up.
   Snow looks set to start Wed 12 Mar, or as early as Mon 10 Mar (American forecast). Plan on the earlier day."
19. "Afternoon read after 3:45 PM Eastern, for information only." -> "A second read comes after 3:45 PM Eastern. It
   does not change this call." (Does it arrive by itself, or must he ask? Say which.)
20. A. "Warning: near the rain / snow line. If 1 C warmer, only 27 of 31 versions would call it." -> "Close call
   on temperature: 1 C warmer and it is 27 of 31, one short of a fly call." Move below "Do now".
21. C. "The American forecast has 2 of 31, under 6 in 10." -> "The American forecast has only 2 of 31."
   O: "17 of 51, under 6 in 10" -> "17 of 51 (about 1 in 3)".
22. C / D. "In the record a flight today was at the gate before any snow every time, but snow came later that day
   7 times in 10: be at the gate by late morning." -> "Be through the gate by late morning tomorrow: in past cases
   the snow never began before then, but 7 times in 10 it began later that day."
23. E / V. "Storm watch: late, but only by a dusting." -> "Storm watch: no fly call, because a dusting falls today
   and tomorrow, before you could arrive. The real snow starts Sat 10 Dec." V: "Without that light weather" ->
   "Without that rain".
24. S. "The storm season is over: this watch should be switched off." -> "The storm season is over: tell Claude to
   switch this watch off." (and email it once).
25. G2. "Yesterday's note has run its course: its travel day was today, and the snow it described is now a day
   closer. Nothing to do." -> "Yesterday's note is closed: its travel day was today. Nothing to do."
26. Jargon to replace where it stands alone: "the prize" (a clear morning with fresh snow), "paid", "a
   possible-grade bet", "Half a read" for the suspect case (both were read: "Suspect read"), "Aim at".
27. Subjects: B / L / Z "possible storm (fly Mon 20 Feb)" reads as an order -> "possible storm, your call (would fly
   Mon 20 Feb)". ZA / ZB: drop the doubled "[half a read]".

Is the first thing he must do in the first three lines? Yes: A, B, K, L, M, N1, O, P, Q2, W, X, Z, ZC. No: U (two
orders in lines 2-3), Q (line 3 undoes line 2), C and D (the "If you go: fly to Fresno today" line is fifth in
both), E (line 5), V (line 4), J (line 4). Fly messages run 185-239 words; lines 1-4 carry the decision, the rest is evidence. A blank
line between the two would help.

Email flag and subject: no must-not-miss message among the 33 goes unemailed; no pure nothing-to-do message is
emailed (G / H are optional notes with a travel day of tomorrow: fair). Wrong subjects: Q (flag last), U (hides
"fly today"), C / D (grade hidden), L (hides "could be a fly call"), ZB ("no storm"), ZA / ZB (doubled flag),
Q2 (does not say the park page was unread). S asks for an action and is not emailed.

## 4. Kinds of morning not among the 33 that message.py would handle badly (run through build(); letters = hypo.py)

- (a) Storm under way, with a heads-up 1-4 mornings ago that was for the NEXT storm. Prints: "If you booked the
  flight at the heads-up, cancel it for credit, and release the car." then "Behind it, a heads-up: snow looks set to
  start again Fri 8 Jan. ... Book a flight for that day ...". Cancels the flight he should keep.
- (c) Tracking with a dry day before the main snow. Prints: "Storm watch: the clear morning has moved to Fri 1 Mar
  (it was Mon 4 Mar). Aim at Fri 1 Mar: 22 of 31 American versions have it dry; the European forecast has Mon 4
  Mar." He may rebook the flight home early. Tracking should follow the payoff day, not the first dry day.
- (d) Tracking on a morning when neither forecast is read. Prints: "Storm watch: today's forecast no longer shows
  the storm you were called for. The watch has nothing more to add: go by the sky and the park's page." with subject
  "the storm has dropped out of the forecast [half a read]". False, and he is in the valley.
- (m) Tracking that slips into the away dates. Prints: "Extend the room through Mon 28 Dec." No word that he
  cannot be there 27 Dec - 4 Jan.
- (e) Fly call whose flight home is the first away day. Prints the full fly message with "Stay through Sat 26 Dec;
  fly home Sun 27 Dec or later" and "the stay could run past Sat 26 Dec". Should say he must be home by 26 Dec, or
  treat it as away.
- (u) Heads-up where the lead forecast's fly day is after the away dates but the other forecast's is inside them.
  Prints: "A storm ... around Sun 10 Jan, while you are away. Nothing to do." No email. A heads-up he could use.
- (h) The morning after a possible that followed a heads-up, storm gone. Prints only: "No storm worth chasing in
  the forecast. (Both forecasts read.)", not emailed, while the flight he was told to keep departs that day.
- (p) Heads-up, then a morning with no row, then quiet. Prints the same ten words; he is never told to cancel.
- (g) Possible after a heads-up whose flight was booked for a different day (heads-up said fly Thu 14 Jan, possible
  says fly Wed 13 Jan). Prints: "If you pass: keep the flight and car one more day in case tomorrow firms up, then
  cancel." The flight he keeps lands on the day the snow starts. It should say "move the flight to Wed 13 Jan".
- (t) Possible after a heads-up that had already faded (flight cancelled two days ago). Prints the same "keep the
  flight and car" line.
- (j) A heads-up for a second storm the day after a heads-up for another. Prints a fresh "Do now: (1) book a flight
  to Fresno for Mon 18 Jan ..." and nothing about the flight for Thu 14 Jan.
- (b) Heads-up moved because the other forecast came earlier. Prints: "Snow now looks set to start Thu 13 Mar, so
  the day to fly has moved to Tue 11 Mar (it was Mon 10 Mar)." The reason is missing.
- (i) Heads-up, no change, with the park closed and the American forecast missing. Prints only the no-change
  sentence, subject "heads-up, no change [half a read]", not emailed.
- (r) Under way, he travelled yesterday, park closed with all roads shut. Prints the same two lines as F2: nothing
  about the park.
- (l) Late, fly today, strong grade, European only, American 2 of 31. Prints: "Strength: 47 of 50 European versions,
  as strong as a fly call, one day late." and "about 3 times in 4". The fly branch would call this untested.
- (f) European-led fly call with the American forecast at possible (20 of 31). Prints a full "FLY TOMORROW" with
  "Odds: about 8 in 10 (8 of 8 in a small record)". That record is American-led calls. Is this intended?
- (k) Fly call on 1 Mar 2027 (stay through 6 Mar). Prints the standard "book the valley room" with no word about
  the lodge, flight and Jeep he already holds for 3-7 Mar.
- (o) Heads-up that reaches the decision morning at the same strength (26 of 50), now "under the bar". Prints:
  "The heads-up for snow starting Thu 7 Jan has faded. ... A weaker signal remains for snow starting Thu 7 Jan ...:
  nothing to act on yet." It did not fade and there is no "yet": no on-time call can come for it. Better: "did not
  firm up; no call will come for it; cancel."
- (q) LATE with the storm starting tomorrow but no `fly_today` key. Prints "A storm is under way".
- (s) Heads-up while the other forecast (28 of 50) starts the snow tomorrow. No warning line.

## 5. Verdict per kind

- fly (A, M, Q2, W): ready with small fixes (Do-now wording, W's room line, closure HIGH higher up in Q2).
- fly with the other forecast's snow on the travel day (U): not ready.
- fly with the park closed (Q): not ready.
- fly_european_only (X): not ready (headline).
- possible (B, L, Z): ready with small fixes (the pass line, odds for European-only, subject).
- heads_up (J, N1): ready with small fixes. heads_up_no_change (N2): ready. heads_up_moved (O): ready with small
  fixes. heads_up_faded (P): ready.
- late_fly_today: strong grade (D) ready with small fixes; possible grade or European-only (C): not ready.
- late_light_weather (E, V): ready with small fixes (the odds sentence must be rewritten).
- late_under_way: at home (F) ready; travelled (F2) ready with small fixes; with a heads-up in the rows: not ready
  (bug 7c).
- tracking (K, ZC): ready with small fixes on these two mornings; not ready for a dry gap, an unread morning or the
  away dates (bugs 8a, 8c, 8d).
- quiet: level none (S, ZA) ready; WATCHING / UNDER THE BAR (I, Y) ready with small fixes; American missing (ZB)
  not ready (first line and subject). G2 ready.
- quiet_note (G, H): ready with small fixes.
- away (R, R2): ready; the flight-home edge (e) and the heads-up edge (u) need the code change.
