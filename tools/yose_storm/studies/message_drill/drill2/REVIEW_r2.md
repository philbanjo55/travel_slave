# Drill 2, reader r2: review

How the messages were made: `build.py` fills the rules' quoted wording from each case's JSON (weekdays computed, never typed), then applies the word limit. `check.py` re-reads every finished message: 109 dates, every weekday right, every date present in the case JSON (or = read + 1), no bare weekday, no bare date. Numbers not literally in the JSON are only rounded inches (12.8 -> 13, 35.8 -> 36, 22.5 -> 23) and the rules' own fixed numbers.

Four readings I had to choose, used in every case (each is a place another reader may differ):
- R1 word limit: counted the kind's own lines only, from the verdict line down; the park line and the half-read line are not counted.
- R2 "never a warning": the lines I never cut are the "Warning:" lines, the park / half-read lead lines, and a RISKS line at WATCH, HIGH, some or high. Everything else is cut bottom-up, whole lines only.
- R3 email subject: the message's first line, with a repeated "Storm watch:" dropped. When a park or half-read line leads, that line is the subject.
- R4 re-reads (step 3): B, D, E, X have `reread_advised` true and no note that the re-reads were done; I took the given JSON as the last run.

## Per case

(a) numbers / dates / weekdays, (b) could not give or guessed, (c) 7 AM reader, (d) words of the kind's lines against the limit (before cuts -> after; whole message in brackets when a lead line adds to it).

**A FLY TOMORROW** (a) all right. (b) Closure reason: "<reason from closure_risk.reasons, under 15 words>": the raw reason is 27 words with "ecmwf 16.7 in"; I wrote "forecast 3-day snow on the valley floor, European about 17 in". Where "Rain risk low." goes (before or after the closure line) is not said. MARCH BOOKINGS fired on a 2024 morning ("only when `read` is 24 Feb 2027 or earlier" has no start date; its "Wed 24 Feb" is fixed text); the word limit then removed it. (c) He knows to fly. He does not get the odds, the blend (18 in, agrees), the long-spell line, Highway 140 or the afternoon read: all cut. "27 of 31 if 1 C warmer" appears twice. Two snow figures (13 in, 17 in) with no link. (d) 262 -> 169 of 190, six lines cut; the last cut (blend, 22 words) was for 1 word over (191).

**B POSSIBLE, European unread** (a) right. (b) R4. (c) Clear. The blend's own fly reading (`nbm_own_fly_tomorrow` true, "5 in+", about 6 in 10) is never shown on a POSSIBLE, so "Odds: about 1 in 4" is all he sees. Subject line is the half-read line, not "possible storm". (d) 159 of 170, no cut (176 with the lead line: a reader who counts it cuts the afternoon-read line).

**C LATE, fly today, possible grade** (a) right. (b) nothing missing. (c) He still reads "possible-grade bet, below your bar", but the limit removed "An option, not a call: your choice", the odds with "Expect less for a bet at this strength", and the risks line. "about 5 in ... It reads lower" (4.6 rounds up to the number the rule calls the line). "If 1 C warmer: 15 of 50" halves the count with no warning line in this kind. European-alone call (American 2 of 31): this kind has no such warning. No fly-home date in this kind. (d) 202 -> 160 of 170, three lines cut.

**D LATE, fly today, strong grade, European unread** (a) right. (b) R4. (c) Reads as a fly call: "9 in 10 versions agree, the same as a fly call" and "31 of 31", with "An option, not a call", the odds and the risks cut. The blend line was cut for ONE word over (171 vs 170), and it held the one fact that matters for flying today: the blend starts the snow Sat 10 Dec, two days after "The snow starts tomorrow (Thu 8 Dec)". (d) 205 -> 141 of 170, four lines cut (158 with lead).

**E LATE, only by a dusting, European unread** (a) right. (b) R4. (c) "Without that light weather this would be a fly call" followed by "If you go: fly tomorrow", and the limit removed the only caveat ("thin record ... Information, not a call: your choice") and the blend. What stays is "Rain risk some ... real snow about 1 time in 3" beside "would be a fly call": two opposite signals, no verdict on which to trust. Likely wrong reading: this is nearly a fly call. (d) 190 -> 132 of 150, three lines cut (149 with lead).

**F LATE, storm under way** (a) right. (b) none. (c) Clear. "47 of 50 versions" does not say which forecast (European; the American has 3 of 31). If he took yesterday's fly-today option (case C is the day before) he is at the gate and is told "Too late ... nothing to do". An email goes out for a nothing-to-do line. (d) 36 of 45.

**G Quiet-day note, both flags** (a) right. (b) Whether the park page is read for a note (step 5 names "a quiet line") is not said. (c) The limit cut the last line, the only one that says what acting means: "Going on this would mean flying tomorrow (Tue 4 Mar). Information, not a call: your choice." "about 5 in" (4.8) is shown with the 3-in pay-off wording. (d) 106 -> 90 of 90, one line cut.

**H Quiet-day note, blend** (a) right. (b) none. (c) Clear. No stay length or return date, with the away period a week off. (d) 59 of 90.

**I Quiet** (a) no numbers. (b) none. (c) Clear. (d) 10, no limit. Email: no.

**J HEADS-UP, new** (a) right; stay "about 5 days" = fly_on to fly_home_from as the rule says. (b) `calls` holds a second, American-led HEADS-UP (fly Sun 9 Mar, decision morning Sat 8 Mar); the rules use only W. (c) WRONG FOR THIS MORNING: line 2 says the call "would come on the morning of Mon 10 Mar, to fly Tue 11 Mar", line 3-4 tell him to book Sun 9 Mar. The call for a Sunday flight has to come Sat 8 Mar, tomorrow. He will think he has until Monday. "A stay of about 5 days" is 7 from the flight he is told to book. "Closure risk low" was cut, but had it stayed it would sit under a 31 in blend. "About half of these go on to a fly call" was cut. (d) 185 -> 169 of 170, two lines cut.

**K TRACKING** (a) right. (b) JSON also has `earlier_calls` (a list); rules name only `earlier_call`. (c) "Storm watch: on track." is the headline over a 36 in blend and a closure watch; "Hold a refundable room in El Portal as a fallback" comes after he is already in the valley. Today's own facts say stay through Tue 5 Mar; the rule keeps "Stay through Mon 4 Mar, as planned". (d) 103 of 120.

**L POSSIBLE, American unread** (a) right. (b) none (drill note: re-reads done). (c) Three framing lines before any action: "this could be a fly call", "possible storm. Below your bar", "Treat it as a possible, not a sure call" (circular on a POSSIBLE). The lines cut by the limit include the afternoon read, the thing he most needs on a half-read. Stay-home risk: this is morning A with the American forecast missing, a real fly call; the half-read line does say so. (d) 216 -> 163 of 170, five lines cut (206 with lead).

**M FLY TOMORROW, late season** (a) right. (b) 22.5 in: "whole numbers" does not say which way a half goes; I wrote 23. (c) The limit cut the LATE SEASON line ("Be on the spot at first light"), the one line special to this morning, plus long spell and Highway 140. The unread blend is passed over in silence, as the rules say. (d) 226 -> 179 of 190, three lines cut.

**N Quiet (note told yesterday)** (a) none. (b) "the same flag": here both were true yesterday; with one of two told, the rule does not say. (c) Yesterday: "flying tomorrow (Mon 3 Mar)". Today both flags still stand and tomorrow is still the last dry day, and he reads "No storm worth chasing". He will think yesterday's information has gone. (d) 10. Email: no.

**O HEADS-UP, no change** (a) right. (b) Yesterday's row holds only W's storm_starts and fly_on; it cannot show whether he was told to book Sun 9 Mar (the other forecast's day). (c) Fine if yesterday's message was J's. (d) 11. Email: no.

**P Quiet, heads-up faded** (a) right. (b) none. (c) Clear and right for the Sun 25 Feb flight. He may also read it as "nothing is coming": the blend has 14 in starting Thu 29 Feb, and four days later is morning A. (d) 23. Email: yes.

**Q FLY TOMORROW, park closed** (a) right. (b) GUESS: the page says "until at least Friday at noon"; the style rule bans a bare weekday, so I wrote "Fri 12 Feb", assuming the coming Friday. (c) CONTRADICTORY AND UNSAFE: line 1 says the park is closed until at least noon Fri 12 Feb, line 3 says "Do now: get on a flight to Fresno tomorrow. Book the valley room from tomorrow night". He cannot enter Thu 11 Feb, and the snow starts Fri 12 Feb. The rules give no word on what a closure does to a call. The email subject is the park line, so FLY TOMORROW is not in it. March-bookings deadline cut by the limit. (d) 227 -> 182 of 190, three lines cut (198 with lead).

**R While away** (a) right. (b) none. (c) Clear. Emailed although "Nothing to do". (d) 24.

**S Quiet, season over** (a) none. (b) Email: the message is not "the plain quiet line" once the season line is added, so I said yes; that sends an email every day until the watch is switched off, and the subject (first line) does not carry the season notice. (c) Clear. (d) 21.

**T Run failed** (a) none. (b) "<what failed, in a few plain words>": I wrote "neither forecast could be downloaded". The rules file would add "I could not read the park's alerts page" (page empty, not a quiet line); the task says "your whole message is", so I left it out. (c) Clear. (d) 25.

**U FLY TOMORROW, timing conflict** (a) right. (b) none. (c) COULD LEAD TO A WRONG DECISION: the European forecast (45 of 50, 90% wet tomorrow) starts the storm Wed 20 Jan, the travel day, and would have flown today. The message gives one vague line ("the other forecast has snow or rain on your travel day"), then "Do now: get on a flight to Fresno tomorrow" and "Snow starts Thu 21 Jan" as fact, and the counts line "the European forecast 45 of 50" reads as agreement. Nothing says "consider flying today". (d) 236 -> 188 of 190, four lines cut.

**V LATE, only by rain** (a) right. (b) none. (c) The limit cut the caveat ("thin record ... not a call"), "Rain risk low." and then the COUNTS line: he gets no version counts at all. What is left reads "Without that light weather this would be a fly call ... If you go: fly tomorrow". Had "Rain risk low." stayed it would sit under "late, but only by rain". The European forecast (40 of 50, storm under way, 80% wet tomorrow) is not conveyed. (d) 197 -> 143 of 150, three lines cut.

**W FLY TOMORROW, short American run** (a) right. (b) MISSING FIELD: the rules' warning "`short_run`: Warning: too few versions arrived for a sure count" needs W.`short_run`; this JSON has no such field, so the warning was left out. (c) WRONG DIRECTION: the half-read line says "today's level may read LOWER than it really is: this could be a fly call" above a FLY TOMORROW. The real doubt is the other way: 25 of 26 at a bar lowered to 25; if the 5 missing versions say no it is 25 of 31, under the bar of 28. Subject line is the half-read, not FLY TOMORROW. (d) 224 -> 179 of 190, three lines cut (224 with lead).

**X FLY TOMORROW, European only** (a) right; 22.5 written as 23. (b) GUESS: `degraded` is "the American forecast reads 0 mm of water ... one of the two may be misread", which fits none of "<could not be read / is a day old / is short>"; I wrote my own sentence. R4. (c) "Today's level may read a little low" is wrong here: if the European is the misread one, the level is too HIGH. Header says FLY TOMORROW and "Do now: get on a flight", the warning says treat it as a possible. The odds line ("about 8 in 10 ... 8 of 8") was cut by the limit by luck; when it stays it contradicts "no track record" two lines above. The American forecast starts the storm two days later (Sat 20 Feb): no line for that. (d) 234 -> 177 of 190, four lines cut (216 with lead).

**Y Quiet** (a) none. (b) none. (c) Clear. (d) 10. Email: no.

## Overall

### Could a message lead him to a wrong decision? Yes, six ways

1. **U (fly too late).** A FLY TOMORROW while the other forecast, 45 of 50 versions, starts the storm on the travel day. The message tells him to fly tomorrow and does not say that flying today is the safe answer.
2. **Q (fly into a closed park).** "The park is closed right now" and "Do now: get on a flight to Fresno tomorrow" in the same message, with no rule that connects them.
3. **W (fly on a count that may be under the bar).** The caveat points the wrong way ("may read LOWER") and the short-run warning is missing because the field is.
4. **D, C, E, V (an option read as a call).** The word limit always removes the "not a call: your choice" line first in all three LATE kinds, because it is the bottom line.
5. **J (miss the decision).** Told to book Sun 9 Mar and that the call comes Mon 10 Mar.
6. **L, N, P (stay home or relax).** Smaller: L depends on him acting on "ask for a re-read"; N and P say "no storm" or "faded" while the notes or a later storm still stand.

### Rule lines that caused trouble, in order of harm

1. "Stay inside the word limit given for each kind. If over, cut from the bottom of that kind's list, never a warning." The limits are below the fixed wording. 13 of 25 messages were cut, 44 lines in all. LATE-with-fly-today is 175 to 180 words with nothing optional (limit 170), so it can never fit; LATE-with-early-weather is 143 to 149 (limit 150), so a blend line or any risk line not at low puts it over; the two-flag quiet note is 106 (limit 90); FLY TOMORROW is 143 bare but the closure-watch line alone is 51 words, which makes 191 before anything optional, so every FLY TOMORROW with a closure watch is over (M, Q, U, W, X: 224 to 236; A 262). What sits at the bottom is what goes: Highway 140, the afternoon read, the March deadline, late season, the odds, and every "not a call" line. Whole-line cuts overshoot: D lost a 30-word blend line and A a 22-word one, each for 1 word over.
2. "never a warning" (same line). Not defined. I kept WATCH / HIGH / some risk lines; a reader who keeps only "Warning:" lines cuts the closure line instead and keeps the odds and blend (A, E, L, V, X differ; V ends at 107 words with no closure line, E loses its rain-risk line).
3. FLY TOMORROW line 2 "`timing_conflict`: Warning: the other forecast has snow or rain on your travel day." No count, no forecast name, no action (U).
4. First lines 1 "Park closed ... 'The park is closed right now (...)'" with nothing on what it does to the call (Q).
5. Half-read: "if `american_forecast_degraded` is present: 'Every tested fly call came from the American forecast, so today's level may read LOWER ... this could be a fly call.'" Wrong on a FLY TOMORROW (W). And "otherwise: 'Today's level may read a little low.'" is wrong when the fault is a possible misread (X).
6. HEADS-UP line 3 "Then use the earlier day as the flight day in line 4" while line 2 keeps W's `decision_morning`, `fly_on` and stay length (J).
7. FLY TOMORROW line 7, the fixed odds "about 8 in 10 ... (8 of 8 in a small record)", given even when line 2 says the call is European-only with no track record (X).
8. Half-read line: "<could not be read / is a day old / is short (<n> of <m> versions)>" does not cover the `degraded` text in X.
9. "`short_run`" is named in W but absent from the JSON on the short-run morning (W).
10. Quiet-day note: "Skip the note ... if yesterday's earlier row had the same flag true (already told)" gives "No storm worth chasing" on a morning both flags still stand (N).
11. "MARCH BOOKINGS (only when `read` is 24 Feb 2027 or earlier ...)": no start date, and its place at the bottom means the limit removes it on every closure-watch morning (A, Q, U, W, X).
12. "Inches as whole numbers ... except under 3 in": 22.5 unspecified; 4.6 and 4.8 print as "about 5 in" next to "It reads lower" (the under-5 rule) and the 3-in pay-off wording (C, G).
13. COUNTS "Then, when `if_1c_warmer` is present": it is always present, so the line repeats the count on most mornings (M, Q, U, W, X) and repeats the warning on A.

### Contradictions between the task prompt and the rules file

- Step 2 "your whole message is: ..." against rules first-line 1 ("If the page could not be read and the message is anything but a quiet line: ...") and "End of season" (add a last line).
- Step 5 does not read the park page for "a 'No change' line or a storm-under-way line"; the rules' could-not-read line applies to "anything but a quiet line", so by the rules those two would always carry it. A quiet-day note, a while-away line and a faded-heads-up line are not placed on either side.
- Email: exempt only the exact text "No storm worth chasing in the forecast. (Both forecasts read.)". The rules make other quiet outcomes: bracket dropped after a half-read, heads-up faded, quiet plus the season-over line (emailed daily), while-away and storm-under-way "nothing to do" lines (emailed).
- Email subject "Storm watch: <the message's first line ...>": most first lines already begin "Storm watch:", and with a park or half-read line first the subject loses the verdict (B, D, E, L, Q, W, X).
- Step 6 "Do not add advice, lines or numbers that it does not give" against rules that require my own words: the closure reason, the park page summary, the half-read cause "in plain words", TRACKING line 7 "one sentence on what it shows instead".
- Rules "He flies only on FLY TOMORROW" against LATE "If you go: fly to Fresno today".
- Step 3 re-reads only for `reread_advised`; the rules then tell him "Ask Claude for a re-read later this morning" after the task has already re-read twice.

### Places two readers would write different messages

- Whether lead lines count toward the limit (changes B, L, Q, W, X; L loses WHEN and COUNTS if they do).
- What "a warning" is when cutting, and whether a cut may be part of a line.
- The closure reason sentence and the rounding of 16.7 and 22.5.
- Order of the two RISKS lines when one is not low.
- Whether the half-read "Then" sentences share the half-read line.
- X's half-read sentence; T's "what failed"; Q's park summary and its "Friday".
- The email subject (doubling, shortening, which line) and whether S is emailed.
- Whether A gets the March line at all.
- N when only one of two flags was told yesterday.

### Kinds of morning the rules still do not cover

- A call while the park is closed, or closed on the day he would enter.
- A FLY TOMORROW or POSSIBLE whose other forecast would fly today (timing conflict) or starts the storm days later.
- The day after a LATE fly-today option (C then F): TRACKING follows only FLY TOMORROW and POSSIBLE.
- Two HEADS-UPs in `calls`; a heads-up whose only change is the other forecast's fly day.
- A heads-up faded on a morning that also has a quiet-day note flag; a faded heads-up with a later storm in view.
- `nbm_own_fly_tomorrow` true on a POSSIBLE or LATE (B, E).
- Both forecasts degraded at once; a `degraded` text outside the three templates; a day-old forecast (no case).
- A trip whose stay, not its fly day, overlaps the away period; the last away day (Sun 3 Jan) with a fly day of Mon 4 Jan.
- `season_over` true with a verdict that is not quiet.
- LATE kinds: no warnings list (temperature edge, European-alone) and no fly-home date.
- Yesterday's run missing, so "yesterday's row" does not exist.

### Changes I would make, most valuable first

1. Fix the limits to the wording: either raise each limit to the full template plus its longest optional lines, or drop the limits and shorten the fixed sentences (the 51-word closure line first). Name the lines that are never cut: every warning, every RISKS line not at low, LATE SEASON, the odds, and every "not a call" line.
2. Timing conflict: say which forecast, its count and its start day, and give the action: "The European forecast (45 of 50) starts the snow tomorrow (Wed 20 Jan), your travel day. To be sure of being in before it, fly today."
3. Park closed: a rule for each kind. For a call: say he cannot enter until the stated time, compare it with `storm_starts`, and replace "Do now" with what to do instead.
4. Half-read: one sentence per verdict. On FLY TOMORROW from a short run: "the count may be HIGHER than a full read". Keep "may read lower" only when the verdict is below FLY TOMORROW. Add a template for "one of the two may be misread".
5. HEADS-UP with an earlier flight day: line 2 must use the earlier day's decision morning, fly day and stay length.
6. Put the verdict in the email subject always ("Storm watch: FLY TOMORROW Wed 17 Feb (half a read)"), and define the subject per kind so it is not doubled.
7. Make the watcher emit `short_run`, or have the rule read `degraded` / counted < expected.
8. European-only FLY TOMORROW: replace the fixed odds line with "No track record for a European-only call".
9. Quiet-day note told yesterday: write "Yesterday's note still stands: flying tomorrow (<date>) is now the day" in place of the plain quiet line.
10. Small: MARCH BOOKINGS gets a start date and moves up beside "Do now"; say which way a half inch rounds and never print "about 5 in" for a blend under 5; give `if_1c_warmer` only when it differs from the count; add a fly-home date to the LATE kinds; say who gets emailed for "nothing to do" lines and after season over.
