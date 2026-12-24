# Review of the storm-watch instructions, from 13 replayed mornings

Text under test: `drill/prompt.txt` (trigger trig_016X7CbW4T2EWxPuP85MW82U, `derived_state.prompt`).
Messages: `drill/messages/<case>.txt`. Nothing was sent, run or written outside `drill/`.
Steps 1 and 4 and the email section were not carried out. Assumed: park page open with no warning; on the four
`reread_advised: true` cases (B, D, E, L) the two re-reads were assumed to come back the same, so the half-read line leads.

How (a) was checked: every "Www D Mon" in every message was recomputed from the case year with a script (0 wrong of 58
dated tokens); every weekday-only word in a blend line was compared with the weekday of `nbm.storm.starts` /
`clear_likely`; every "N of M" and every decimal was compared with the JSON field it came from.

## Per case

### A  2024-02-27  FLY TOMORROW (American-led, 28 of 31)  393 words
(a) All right. Wed 28 Feb, Thu 29 Feb, Sun 3 Mar, Mon 4 Mar, Tue 5 Mar; 28/31, bar 28, above 0, other 37/51,
    1 C warmer 27/31, snow 12.8, blend 18.4 (Fri 1 Mar, Sun 3 Mar), closure 16.7 vs 16, rain 0.5 C and 0/31.
    One number is right but arguably the wrong one: "the other forecast 37 of 51" is the European count on the `best`
    row (first day Sun 3 Mar). On the row for the day he is told to aim at (Mon 4 Mar) the European count is 45 of 51.
(b) Nothing missing. Present and odd because the instructions require it: "(0 above the bar of 28)"; "fly home from
    Tue 5 Mar at the earliest, and keep Tue 5 Mar free" (the same day twice); the March-bookings reminder "until 24 Feb"
    on a morning after 24 Feb.
(c) Guesses: weekday only in the blend line ("snow from Fri"); "It agrees." although the blend starts the snow a day later
    and clears a day earlier than the call; "about 12.8 in" (round or not); whether the reminder still applies.
(d) He knows to fly: the first line does it. But line 2 is "only 27 of 31 versions would call it" before he has been
    told the bar is 28, so it reads as either alarming or meaningless. 13 lines is a lot at 7 AM; the three things he must
    do sit in line 7. "about 12.8 in ... runs low" then "about 18.4 in" one line later: two numbers, no word on which to
    believe. The closure sentence ("with a room inside you were allowed to stay in Feb 2026 and would have been sent out
    with a refund in Mar 2024") needs two reads.
(e) 393.

### B  2023-02-19  POSSIBLE (American-led 23 of 31; European missing; half-read)  217 words
(a) All right. Mon 20, Tue 21, Sat 25, Sun 26, Mon 27 Feb; 23/31, 5 short of 28, 1 C warmer 23/31, blend 14.4
    (Tue 21, Sat 25), rain -4.6 C and 0/31.
(b) Missing by my reading of "in fewer lines": the snow amount, the spare day, any list of what to book if he goes.
    Required and wrong for this morning: "Otherwise keep the flight and car held one more day ... then cancel" when no
    heads-up was ever sent, so nothing is held.
(c) Guesses: "<above_strong_bar> above the bar" with -5 (I wrote "5 short of the bar"); what "the other forecast <n> of
    <m>" becomes when it is null (I wrote "could not be read"); which of (b)-(g) survive "fewer lines"; order of the
    half-read line against "lead with the verdict".
(d) Mostly. "Treat today's level as a floor, not an all-clear" directly above "Below your bar, your call" pulls two ways.
    "about 1 time in 4 with the park open (4 or 5 of 8-9 on paper)" is hard to parse: 4 or 5 of 8-9 is half, not a quarter.
(e) 217.

### C  2026-12-19  LATE, fly today, grade possible (European-led 32 of 50)  213 words
(a) All right. Sun 20 Dec, Tue 22 Dec; 32/50, other 2/31, blend 4.6 (Sun 20, Tue 22), rain -0.1 C and 0/50.
(b) Nothing the fly-today item requires is missing. Not allowed for, and it matters: the count falls to 15 of 50 if 1 C
    warmer and the American forecast is at 2 of 31, and the item asks for neither a temperature warning nor a plain
    "the other forecast does not see it".
(c) No real guess beyond blend weekday-only.
(d) Misleading as instructed. "A possible-grade bet, below your bar" is followed three sentences later by "The prize
    followed about 3 times in 4". A tired reader keeps the 3 in 4. The instruction gives one prize rate for both grades;
    the POSSIBLE rule elsewhere says about 1 in 4. "2 of 31" for the other forecast goes by without comment.
(e) 213.

### D  2022-12-07  LATE, fly today, grade strong (American 31 of 31; European missing; half-read)  234 words
(a) All right. Thu 8 Dec, Mon 12 Dec, Tue 13 Dec; 31/31; blend 9.3 (Sat 10, Mon 12); rain 0.3 C and 5/31.
(b) I left "It agrees." off the blend line. Nothing else missing.
(c) Guess: the blend has the floor snow starting Sat 10 Dec, the call has it starting Thu 8 Dec. The instructions give
    two endings ("It agrees." / "It reads lower than the call.") and neither is true of a blend that agrees on the
    amount and the clear day but starts two days later. Also "9 in 10 agree" is the required wording for 31 of 31.
(d) He knows what to do. Likely misread: "The snow starts tomorrow (Thu 8 Dec)" and, five lines down, "snow from Sat",
    with nothing to say why they differ (the blend counts only snow that reaches the floor).
(e) 234.

### E  2022-12-08  LATE, late only by a dusting, would be strong (American 30 of 31; European missing; half-read)  254 words
(a) All right. Sat 10 Dec, Mon 12 Dec, Fri 9 Dec, Tue 13 Dec; 30/31; blend 11.3 (Sat 10, Mon 12); rain "some",
    1.2 C, 10/31.
(b) Closure-risk and rain-risk lines are present because the early-weather item says so, although the two lines' own
    headers do not list this kind of message.
(c) Guesses: the form of "the counts" (the item only says "Then the counts"); what "the bookings are as for FLY
    TOMORROW" covers (I gave flight, room, car and left out the odds, Highway 140 and the March reminder); the label
    "Rain risk: some" (the template is only written for "low"); whether "Information, not a reason on its own to stay
    home." is something to say or a note to the agent; "tomorrow" = Fri 9 Dec comes from `fly_tomorrow_arrives`, a field
    the instructions never name, because `fly_on` is null.
(d) Weak. "Counting mornings like this as on time added one prize in ten winters, and two misses in four on the longer
    record" will not be understood by anyone who did not write the test. He is told it would be a fly-tomorrow call, then
    "Information, not a call", and given no odds for going. Verdict of the message: unclear.
(e) 254.

### F  2026-12-20  LATE, storm under way (European 47 of 50)  36 words
(a) All right. Tue 22 Dec; 47/50.
(b) No blend line. "The blend line (on every ... LATE ... message)" says it belongs; "one or two lines" says it does not.
    I followed the item for this exact case.
(c) That one guess.
(d) Fine. Nothing to do, and it says so.
(e) 36.

### G  2025-03-03  WATCHING, long spell fires AND the blend's own fly-tomorrow fires  108 words
(a) Numbers right: 19/31; blend 4.8, Wed (5 Mar), Fri (7 Mar). No dated tokens at all, which is itself a fault: "tomorrow",
    "Wed", "Fri" and "the next 7 days" with no date anywhere.
(b) Both notes are given, each in its own required wording, so the message says "No fly call today." and then "No storm
    worth chasing by the watcher's own rule." back to back.
(c) Guess: what to do when (i) and (ii) both fire; each is written as a replacement for the quiet line. Guess: whether
    either was "said yesterday" (see overall: the earlier rows cannot show it).
(d) No. Two openers that say nothing is on, then two reasons he might go, no date, and no sentence saying what going
    would mean (fly tomorrow, Tue 4 Mar). "tomorrow is the last dry day" reads like a nudge to fly. "Readings like this
    ... paid about 6 times in 10" is attached to a 4.8 in reading; the record it quotes is for the blend's 5 in+ reading
    (`nbm.level_5in` is "none" here). The European forecast has tomorrow wet in 90% of versions.
(e) 108.

### H  2026-12-18  WATCHING, the blend's own fly-tomorrow fires  48 words
(a) Right: 4.4, Sun (20 Dec), Tue (22 Dec). No dates.
(b) As required.
(c) Whether it had been said the day before (not knowable from the rows).
(d) Half. Same two faults as G: "paid about 6 times in 10" on a 4.4 in reading (`level_5in` "none"), and "your choice"
    without saying the choice is a flight tomorrow, Sat 19 Dec.
(e) 48.

### I  2024-02-23  WATCHING, nothing fires  10 words
(a) n/a. (b) Exactly the one line. (c) Only that `status` is "partial", not "ok" (the artefact). (d) Fine. (e) 10.

### J  2025-03-07  HEADS-UP, new (European-led 38 of 51; American 21 of 31)  191 words
(a) All right. Wed 12 Mar, Mon 10 Mar, Tue 11 Mar; 38/51, 21/31; blend 31.4 (Wed 12, Sat 15); rain 0.5 C, 9/51.
(b) Everything listed is there. Not said, because the instructions do not ask: the American forecast has its own
    heads-up in `calls` with the snow starting Mon 10 Mar, fly day Sun 9 Mar and decision morning Sat 8 Mar (tomorrow).
    The message has him book a flight for Tue 11 Mar. If the American timing is the right one, that flight is two days
    late. Also not said: the likely clear day (Sat 15 Mar) or how long the stay would be, which is what "tell your boss"
    needs.
(c) Guesses: whether "You cannot check the lodge's rooms yourself" is to be told to Phil (I left it out); blend weekday
    only.
(d) He knows what to book. "Closure risk: low." two lines under "about 31.4 in on the valley floor" will be read as a
    mistake. The level comes from the two forecasts' own readings (10.1 and 11.2 in), and the instructions call the blend's
    number "a number to show, never a level" without saying where to show it or how to square the two.
(e) 191.

### K  2024-02-29  TRACKING, two days after the FLY TOMORROW of 27 Feb  167 words
(a) All right. Mon 4 Mar, Sun 3 Mar, Tue 5 Mar; 47/51, 19/31, 49/51; blend 35.8 (Thu 29 Feb, Mon 4 Mar); closure 16.7.
(b) I added "The park's conditions page shows the park open, with no closure warning." under "anything on the park's page".
(c) Guesses: that sentence; how to say `next_payoff_day` (its `first_day` is Sun 3 Mar, a day before the dry day, because
    a payoff row covers "that day or the next"); "snow from Thu" where Thu is today.
(d) Mostly. Two problems. First, the call two days earlier said "stay through Mon 4 Mar, fly home from Tue 5 Mar";
    this one says "Stay through Tue 5 Mar" and nothing marks that as a change, because the tracking rule is always "the
    day after it" while the fly-tomorrow rule is `stay_through`. Second, "hold a refundable room in El Portal as a
    fallback" is told to a man who is already inside the valley in the storm.
(e) 167.

### L  2024-02-27  POSSIBLE (European-led 45 of 51; American missing; half-read). Same morning as A.  303 words
(a) All right. Wed 28 Feb, Thu 29 Feb, Mon 4 Mar, Tue 5 Mar, Wed 6 Mar; 45/51, 1 short of 46, 43/51; blend 18.4;
    closure 16.7; rain 0 C, 5/51.
(b) No long-spell line: `long_spell.fires` is null (not true) when the American forecast is missing. The European-alone
    warning ends "Treat it as a possible, not a sure call." on a message whose headline already is "possible storm".
(c) Guesses: null `fires`; the "-1 above the bar" wording; "keep the flight and car held" with nothing held.
(d) This is the worst message of the 13. With both forecasts read, this exact morning is a FLY TOMORROW (case A).
    Here he reads "possible storm. Below your bar, your call." and a 1 in 4 bet. The only hint is "Treat today's level as
    a floor, not an all-clear", which does not say that the missing forecast is the one every strong call has come from,
    that the true level may well be FLY TOMORROW, or that a re-read is worth having before he decides. The instructions
    know this (their own parenthesis says so) and do not let the message say it.
(e) 303.

### M  2027-03-24  FLY TOMORROW, built case, late season, no blend block  380 words
(a) All right. Thu 25, Fri 26, Sun 28, Mon 29, Tue 30 Mar; 29/31, 1 above 28, other 44/50, 1 C warmer 29/31, snow 18;
    closure 22.5 and 18; rain -3.1 C and 0 of 29.
(b) No blend line: there is no `nbm` key at all. The reminder about the March bookings is there as required, and on
    24 Mar 2027 it is stale twice over: the lodge dates (3-7 Mar) and the free-move date (24 Feb) are both past.
(c) Guesses: a missing `nbm` block treated like `nbm.error`; "0 of 29" taken from `rain_risk.counted` (29) although
    `why.counted` is 31; "about 18 in" for 18.0.
(d) He knows to fly. Same faults as A: Tue 30 Mar is both the first day home and the day to keep free. The stale
    reminder at the bottom will cost him a minute of worry.
(e) 380.

## Overall

### Instruction lines that caused trouble

1. "If it is still degraded, the FIRST line of your message is "Half a read today: ... Treat today's level as a floor,
   not an all-clear." and then the normal message. (On the stored strong-call mornings, losing the American forecast would
   have turned the call into a possible or into nothing.)"
   The parenthesis is the important part and it is not something the message may say. Case L is case A with the American
   forecast removed: FLY TOMORROW became "possible storm. Below your bar". "Not an all-clear" is also the wrong phrase on
   top of a possible or a fly-today message.
2. "lead with the verdict" / "the FIRST line of your message is "Half a read today" / "that is the FIRST line of the
   message: "The park is closed right now". Three things each claim the first line. No order is given.
3. "(ii) if `nbm_own_fly_tomorrow` is true, say instead: ... Readings like this from the blend paid about 6 times in 10."
   The flag is true on a 3 in+ reading (G: 4.8 in, H: 4.4 in, `level_5in` "none"). The record in `nbm_note` is for the
   5 in+ reading (10 of 16, 8 with the park open). The line also never says that taking the choice means flying tomorrow.
4. "Two things can add to a quiet day, each at most once per storm (check the earlier rows ...)". Step 3's query returns
   only `verdict` and `best.why`. On a quiet day `best` is null, so the rows hold nothing about whether a long-spell or
   blend note went out yesterday. The rule cannot be followed; the note will repeat every quiet morning it fires.
   The same sentence does not say what to do when (i) and (ii) both fire (G).
5. "fly home from <fly_home_from> at the earliest, and keep <spare_day> free". In all 13 cases the two fields are the same
   date. The sentence names one day as both.
6. "<above_strong_bar> above the bar of <strong_bar>". It is 0 in A, -5 in B, -1 in L, -13 in C.
7. "(window <the two days>; it came on the later day more often than not)" is fixed text, while `clear_day_most_likely`
   is the first day of the window in B, D, E, F, K and L. On a fly-tomorrow morning like those it would say "aim at the
   first day" and "the later day more often" in one breath. `versions_clear_on_first_day` /
   `versions_clear_only_the_day_after` are in the JSON and unused.
8. "The prize followed about 3 times in 4" in the fly-today item, said for grade "strong" and grade "possible" alike (C).
9. "LATE with late_kind "storm under way" and no early_weather: one or two lines" against "The blend line (on every
   HEADS-UP, POSSIBLE, FLY TOMORROW, LATE and TRACKING message ...)".
10. "add "It agrees." when that fits the call, or "It reads lower than the call."" No ending for a blend that agrees on
    amount and clear day but starts the snow on another day (D: Sat against Thu; A and L: Fri against Thu).
11. "snow from <storm.starts weekday>, clear around <storm.clear_likely weekday>" against the header's "dates with
    weekday". Followed literally the blend line carries no dates (K: "snow from Thu" is today; G and H have no date in
    the whole message).
12. "otherwise keep the flight and car held one more day ..., then cancel" (POSSIBLE). Assumes a heads-up came first.
    In B and L none did.
13. "Remind him his March bookings (lodge 3-7 Mar, American flight, Turo Jeep) move for free only until 24 Feb." No end
    date and no year. It will be said on every FLY TOMORROW to 15 April.
14. "Give the warnings of (a), then the dates and counts as for FLY TOMORROW in fewer lines". Which lines go is left to
    the reader; (d) snow amount and (e) what to book are not mentioned, so a POSSIBLE he decides to take comes with no
    booking list.
15. "For LOW say only "Closure risk: low."" with "`nbm_largest_3day_floor_in`, a number to show, never a level". J shows
    31.4 in from the blend and "Closure risk: low." together.
16. "to stay through the day after it" (TRACKING) against "Plan to stay through <stay_through>" (FLY TOMORROW). In the
    A then K pair the stay grows by a day with no word that it changed.
17. "Then the counts" (early-weather LATE) and "the bookings are as for FLY TOMORROW": neither says which lines.
18. "Information, not a reason on its own to stay home." and "You cannot check the lodge's rooms yourself": each can be
    read as words for Phil or as a note to the agent.
19. "none, WATCHING or UNDER THE BAR, status ok: exactly one line". Nothing covers `status` "partial" with
    `reread_advised` false, which is what every replayed quiet case had (here only through the artefact, but a live short
    run could do the same).
20. "say "forecast versions"" while every quoted template says "versions" or "American versions".

### Fields the instructions name that are missing, or named differently, in the JSON

- `nbm`, `nbm_own_fly_tomorrow` and `closure_risk.nbm_largest_3day_floor_in` are absent altogether in M. The instructions
  only cover `nbm.error`.
- `long_spell.fires` is null in L (American missing). The instructions say true / false.
- `fly_on` and `decision_morning` are null on every LATE row. "If he goes he flies tomorrow" in the early-weather item has
  to take its date from `early_weather.fly_tomorrow_arrives`, which the instructions never name.
- `storm_starts` is null when the storm is under way (E, F, K), also inside `other_forecast`.
- `other_forecast.calling` / `counted` are null when that forecast was not read (B, D, E, L). "the other forecast <n> of
  <m>" has no wording for it.
- `rain_risk.counted` is 29 in M while `why.counted` is 31. "<versions_too_warm> of <counted>" does not say which.
- `temperature_edge` is a sentence, not numbers; the "<n> of <m>" in its template come from `if_1c_warmer`.
- `track_record` on an American-led POSSIBLE (B) reads "8 of 8 such calls got the prize": the strong-call record on a
  call that is not strong. Unused by the POSSIBLE rule, but wrong if anyone quotes it.
- `late_season` (M) already carries the April sentence in March; the instructions say to add it only in April.
- `earlier_call` has `clear_day`, as named. `earlier_calls`, `forecast_level_today`, `why.last_dry_day`,
  `why.versions_clear_on_first_day`, `why.versions_clear_only_the_day_after`, `fly_today.tested`, `early_weather.tested`,
  `long_spell.european`, `nbm.level_5in` / `level_3in`, `nbm.floor_snow_in_by_day` exist and are not named (only
  `forecast_level_today` is used by a rule).
- Never present in any of the 13 cases, so their names and shapes are untested: `timing_conflict`, `short_run`,
  `nbm.error`, `season_over` true, a HEADS-UP inside `calls` behind a LATE, `closure_risk` HIGH, `late_only_by` "rain".
- Rules the 13 cases never exercised: the Tetons-away one-liner, a faded heads-up, "No change: still a heads-up", a moved
  fly day, UNDER THE BAR, the failure message, park closed, April.

### What two readers could follow differently

Blend line on a storm-under-way message. Both quiet-day notes firing at once. Weekday only or weekday and date in the
blend line. When to write "It agrees.". Rounding of "about N in" (12.8 or 13). Wording for a zero or negative
`above_strong_bar`. Which lines "in fewer lines" drops on a POSSIBLE. Order of half-read, park-closed and verdict lines.
Whether closure-risk and rain-risk lines go on an early-weather LATE. What "anything on the park's page" means when the
page shows nothing. Whether the lodge-check sentence and "not a reason on its own to stay home" are for Phil. Whether the
March reminder still applies after 24 Feb. "Keep the flight and car held" with nothing held. A missing blend block.
A null `long_spell.fires`. Which "counted" in the rain line. Whether to mention the other forecast's different storm start
on a heads-up. "he" or "you".

### The five changes that would most improve the messages

1. Half-read: say what is missing and what it means for the level, and put the lines in a fixed order (park closed, then
   half-read, then verdict). When the American forecast is the one missing, the line should say that every tested strong
   call came from it, that today's level could really be FLY TOMORROW, and when the next read comes. Drop "not an
   all-clear" on anything above a quiet day. (Case L.)
2. Heads-up: when the other forecast's own storm start or fly day differs from the leader's, say so and book the
   cancellable flight for the earlier fly day, or at least name both. Add the likely clear day and the length of stay.
   (Case J: flight booked for Tue 11 Mar while the American forecast flies Sun 9 Mar.)
3. Quiet-day notes: only quote "paid about 6 times in 10" when the blend's own 5 in+ reading fires (`nbm.level_5in` =
   "FLY"), or give the 3 in+ record; add dates and the plain sentence "going would mean flying tomorrow, <date>"; write
   one merged form for when the long-spell and blend notes both fire; and make "once per storm" checkable by adding
   `long_spell.fires` and `nbm_own_fly_tomorrow` to the step-3 query. (Cases G, H.)
4. Fly-today option: do not put "the prize followed about 3 times in 4" next to a possible-grade bet without saying it is
   one figure for both grades; carry over from FLY TOMORROW the 1 C warmer count and the plain statement when the other
   forecast is under 6 in 10. (Case C: 15 of 50 if 1 C warmer and 2 of 31 on the other forecast, neither flagged.)
5. Repair the templates that produce nonsense or stale text: one day named as both first-day-home and spare day; "0 above
   the bar" / negative bars ("right at the bar", "N short of the bar"); the fixed "later day more often than not"; "keep
   the flight and car held" when nothing was held; the March reminder with no end date (stop it after 24 Feb 2027);
   dates as well as weekdays in the blend line, with a third ending for "starts later / earlier than the call"; a rule
   for the blend line on storm-under-way; one stay-through rule shared by FLY TOMORROW and TRACKING. While there, cap the
   FLY TOMORROW message: A and M run to about 390 words and the three actions sit in line 7 (line 5 in M).
